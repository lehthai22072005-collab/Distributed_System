"""Server mock Primary/Replica để SV3 tự chạy demo, dữ liệu chỉ trong RAM.

Code thật của SV1/SV2 được kết nối qua --mode external; không dùng lớp này.
"""
import copy
import json
import socketserver
import threading
from .transport import MAX_PACKET, ProxyError


class MockStorageCluster:
    """Fixtures for SV1/SV2, not their persistent/process-separated implementation."""
    def __init__(self, primary_port=9000, replica_ports=(9001, 9002)):
        self.primary_store = {}
        self.replica_stores = {1: {}, 2: {}}
        self.version_counter = 0
        self.applied_versions = {1: 0, 2: 0}
        self.replica_alive = {1: True, 2: True}
        self.replica_lag = {1: False, 2: False}
        self.lock = threading.RLock()
        self.servers = []
        self.threads = []
        class Server(socketserver.ThreadingTCPServer):
            allow_reuse_address = True
            daemon_threads = True
        owner = self
        def handler_for(replica):
            class Handler(socketserver.StreamRequestHandler):
                def handle(self):
                    self.connection.settimeout(3)
                    try:
                        raw = self.rfile.readline(MAX_PACKET+1)
                        if not raw.endswith(b'\n') or len(raw)>MAX_PACKET:
                            raise ProxyError('Yêu cầu cần kết thúc bằng newline và tối đa 1 MiB.')
                        request = json.loads(raw)
                        response = owner.handle(replica, request)
                    except (OSError, ValueError, KeyError, TypeError, ProxyError) as exc:
                        response = {'status':'ERROR', 'error':str(exc)}
                    try:
                        self.wfile.write(json.dumps(response, ensure_ascii=False).encode()+b'\n')
                    except OSError:
                        pass
            return Handler
        try:
            for role, port in [(0, primary_port), (1, replica_ports[0]), (2, replica_ports[1])]:
                self.servers.append(Server(('127.0.0.1', port), handler_for(role)))
        except OSError:
            for server in self.servers:
                server.server_close()
            raise
        self.primary_addr = self.servers[0].server_address
        self.replica_addrs = {i:self.servers[i].server_address for i in (1,2)}
        for server in self.servers:
            thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval':.1}, daemon=True)
            thread.start()
            self.threads.append(thread)

    def handle(self, replica, request):
        if not isinstance(request, dict):
            raise ProxyError('Yêu cầu phải là object.')
        action, key = request.get('action'), request.get('key')
        if not isinstance(key, str) or not key or len(key)>200:
            raise ProxyError('Key phải có 1–200 ký tự.')
        with self.lock:
            if replica and not self.replica_alive[replica]:
                # This is a simulated connection failure, not a killed OS process.
                raise ProxyError('Replica đang offline (mô phỏng).')
            if not replica and action in ('PUT','DELETE'):
                self.version_counter += 1
                entry = {'value':request.get('value') if action=='PUT' else None,
                         'version':self.version_counter, 'deleted':action=='DELETE'}
                self.primary_store[key] = entry
                for rid in (1,2):
                    if self.replica_alive[rid] and not self.replica_lag[rid]:
                        self._catch_up(rid)
                return {'status':'OK', **entry, 'applied_version':self.version_counter}
            if action != 'GET':
                raise ProxyError('Operation không được hỗ trợ trên node này.')
            store = self.primary_store if not replica else self.replica_stores[replica]
            entry = store.get(key, {'value':None,'version':0,'deleted':False})
            return {'status':'NOT_FOUND' if key not in store or entry['deleted'] else 'OK',
                    **entry, 'applied_version':self.version_counter if not replica else self.applied_versions[replica]}

    def _catch_up(self, rid):
        # Full snapshot, so the global applied watermark has no gaps.
        self.replica_stores[rid] = copy.deepcopy(self.primary_store)
        self.applied_versions[rid] = self.version_counter

    def toggle_lag(self, rid):
        with self.lock:
            self.replica_lag[rid] = not self.replica_lag[rid]
            if not self.replica_lag[rid] and self.replica_alive[rid]:
                self._catch_up(rid)
            return self.replica_lag[rid]

    def toggle_alive(self, rid):
        with self.lock:
            self.replica_alive[rid] = not self.replica_alive[rid]
            if self.replica_alive[rid] and not self.replica_lag[rid]:
                self._catch_up(rid)
            return self.replica_alive[rid]

    def reset(self):
        with self.lock:
            # Keep versions monotonic for this running primary, even across demos.
            self.primary_store.clear()
            self.replica_stores = {1:{},2:{}}
            self.replica_alive = {1:True,2:True}
            self.replica_lag = {1:False,2:False}
            self.applied_versions = {1:self.version_counter,2:self.version_counter}

    def snapshot(self):
        with self.lock:
            return copy.deepcopy({'primary':self.primary_store,'r1':self.replica_stores[1],
                                  'r2':self.replica_stores[2],'alive':self.replica_alive,
                                  'lag':self.replica_lag,'applied_versions':self.applied_versions})

    def close(self):
        for server in self.servers:
            server.shutdown()
            server.server_close()
        for thread in self.threads:
            thread.join(2)
