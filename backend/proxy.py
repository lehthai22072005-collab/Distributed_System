"""PHẦN CHÍNH CỦA SV3: RYW, Monotonic Reads, cache và automatic failover.

Thứ tự đọc để giải thích: reset_session → _write → _acceptable → _return_read → get.
"""
import copy
import threading
import time
from .transport import ProxyError, tcp_rpc, version


class SmartClientProxy:
    """One instance = one client session. Operations in that session are serialized."""
    def __init__(self, primary_addr=('127.0.0.1',9000), replica_addrs=None, timeout=1.2):
        self.primary_addr = primary_addr
        self.replica_addrs = replica_addrs or {1:('127.0.0.1',9001),2:('127.0.0.1',9002)}
        self.timeout = timeout
        self.lock = threading.RLock()
        self.reset_session()

    def reset_session(self):
        with self.lock:
            self.preferred_replica = 1
            self.write_versions, self.read_versions, self.local_cache = {}, {}, {}
            self.write_floor = self.read_floor = 0
            self.enable_cache = False
            self.metrics = dict(total_requests=0,failover_events=0,failover_attempts=0,
                                monotonic_violations_blocked=0,ryw_violations_blocked=0,cache_hits=0)
            self.logs = []

    def log(self, text, tag='INFO'):
        with self.lock:
            self.logs.append({'time':time.strftime('%H:%M:%S'),'text':text,'tag':tag})
            self.logs = self.logs[-100:]

    def _socket_rpc(self, host, port, payload, timeout=None):
        return tcp_rpc((host,port), payload, self.timeout if timeout is None else timeout)

    def _write(self, key, value=None, deleted=False):
        with self.lock:
            self.metrics['total_requests'] += 1
            action = 'DELETE' if deleted else 'PUT'
            self.log(f'{action}({key}) → Primary {self.primary_addr}', 'CLIENT')
            try:
                # Chốt một bản riêng trước khi gửi: caller sửa dict/list sau PUT
                # không được làm cache khác dữ liệu đã được Primary xác nhận.
                value = copy.deepcopy(value)
                response = self._socket_rpc(*self.primary_addr, {'action':action,'key':key,'value':value})
                if response.get('status')!='OK':
                    raise ProxyError(response.get('error','Primary không xác nhận ghi thành công.'))
                new_version = version(response.get('version'))
                if new_version<=self.write_floor or new_version<=self.read_floor:
                    raise ProxyError('Primary trả version không tăng so với lịch sử phiên; cần kiểm tra primary/epoch.')
                self.write_versions[key] = new_version
                self.write_floor = new_version
                # Retain tombstones as versioned negative cache entries.
                self.local_cache[key] = dict(status='NOT_FOUND' if deleted else 'OK', value=value,
                                             version=new_version, deleted=deleted,applied_version=new_version)
                self.log(f'PRIMARY ACK: {action} {key} v{new_version}; cập nhật V_write.', 'SUCCESS')
                return dict(status='OK',version=new_version,deleted=deleted)
            except (OSError, ProxyError, ValueError) as exc:
                self.log(f'{action} chưa được xác nhận: {exc}. Không tự retry ghi.', 'ERR')
                return {'status':'ERROR','error':str(exc),'outcome':'UNCONFIRMED'}

    def put(self, key, value):
        return self._write(key,value)

    def delete(self, key):
        return self._write(key,deleted=True)

    def _acceptable(self, key, record, source):
        ver = version(record.get('version'))
        applied = version(record.get('applied_version'), 'applied_version')
        if applied < ver:
            raise ProxyError('applied_version nhỏ hơn version của bản ghi.')
        ryw = ver < self.write_versions.get(key,0) or applied < self.write_floor
        mr = ver < self.read_versions.get(key,0) or applied < self.read_floor
        if ryw:
            self.metrics['ryw_violations_blocked'] += 1
            self.log(f'READ-YOUR-WRITES BLOCKED: {source} v{ver}, applied={applied}; write floor={self.write_floor}.', 'SYNC')
        if mr:
            self.metrics['monotonic_violations_blocked'] += 1
            self.log(f'MONOTONIC READS BLOCKED: {source} v{ver}, applied={applied}; read floor={self.read_floor}.', 'SYNC')
        return not (ryw or mr)

    def _return_read(self, key, record, source):
        self.read_versions[key] = max(self.read_versions.get(key,0),record['version'])
        self.read_floor = max(self.read_floor,record['applied_version'])
        self.local_cache[key] = copy.deepcopy(record)
        self.log(f'READ {record["status"]}: {key}={record["value"]!r}, v{record["version"]}, applied={record["applied_version"]} từ {source}', 'SUCCESS')
        return {**record,'source':source}

    def get(self, key):
        with self.lock:
            self.metrics['total_requests'] += 1
            self.log(f'GET({key}); write floor={self.write_floor}, read floor={self.read_floor}', 'CLIENT')
            cached = self.local_cache.get(key)
            if self.enable_cache and cached and self._acceptable(key,cached,'Local Cache'):
                self.metrics['cache_hits'] += 1
                return self._return_read(key,cached,'Local Cache')
            order = [self.preferred_replica, 3-self.preferred_replica]
            candidates = [(f'Replica {rid}',self.replica_addrs[rid]) for rid in order]
            candidates.append(('Primary',self.primary_addr))
            transport_failed = False
            for source,address in candidates:
                try:
                    result = self._socket_rpc(*address, {'action':'GET','key':key,
                        'min_version':max(self.write_versions.get(key,0),self.read_versions.get(key,0)),
                        'min_applied_version':max(self.write_floor,self.read_floor)})
                    if result.get('status') not in ('OK','NOT_FOUND'):
                        raise ProxyError(result.get('error','Node trả lỗi.'))
                    # Missing metadata is rejected, never assumed to be a fresh value.
                    record = dict(status=result['status'],value=result.get('value'),
                                  version=version(result.get('version')),
                                  applied_version=version(result.get('applied_version'),'applied_version'),
                                  deleted=bool(result.get('deleted',False)))
                    if record['status']=='NOT_FOUND':
                        record['value']=None
                    if not self._acceptable(key,record,source):
                        continue
                    if transport_failed:
                        self.metrics['failover_events'] += 1
                        self.log(f'FAILOVER SUCCESS → {source}', 'SUCCESS')
                    return self._return_read(key,record,source)
                except (OSError, ProxyError, ValueError) as exc:
                    self.metrics['failover_attempts'] += 1
                    transport_failed = True
                    self.log(f'FAILOVER: {source} không phục vụ được: {exc}; thử node kế tiếp.', 'ERR')
            self.log('Không có node/cache đủ mới. Chặn đọc để giữ consistency.', 'ERR')
            return dict(status='ERROR',value=None,source='None',error='Không có bản sao đáp ứng lịch sử phiên; thử lại sau.')

    def snapshot(self):
        with self.lock:
            return copy.deepcopy(dict(v_write=self.write_versions,v_read=self.read_versions,
                write_floor=self.write_floor,read_floor=self.read_floor,cache=self.local_cache,
                cache_enabled=self.enable_cache,preferred_replica=self.preferred_replica,
                metrics=self.metrics,logs=self.logs,
                addresses={'primary':'%s:%s'%self.primary_addr,
                           'r1':'%s:%s'%self.replica_addrs[1],'r2':'%s:%s'%self.replica_addrs[2]}))
