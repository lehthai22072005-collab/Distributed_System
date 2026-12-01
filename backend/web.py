"""HTTP API nối giao diện với proxy; không triển khai thuật toán consistency ở đây."""
import json
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from .transport import ProxyError, endpoint
from .demo_scenarios import run_demo

FRONTEND_FILE = Path(__file__).resolve().parent.parent / 'frontend' / 'index.html'


def create_http_server(proxy, cluster=None, host='127.0.0.1', port=8090):
    # Đọc giao diện từ file riêng; đường dẫn không phụ thuộc thư mục mở terminal.
    html_page = FRONTEND_FILE.read_text(encoding='utf-8')

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, payload, content_type='application/json; charset=utf-8'):
            raw = payload.encode() if isinstance(payload,str) else json.dumps(payload,ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header('Content-Type',content_type)
            self.send_header('Content-Length',str(len(raw)))
            self.end_headers()
            try:
                self.wfile.write(raw)
            except (BrokenPipeError,ConnectionResetError):
                pass

        def do_GET(self):
            path = urlparse(self.path).path
            if path=='/':
                return self.reply(200,html_page,'text/html; charset=utf-8')
            if path=='/api/state':
                with proxy.lock:
                    data=proxy.snapshot()
                    data['mode']='demo' if cluster else 'external'
                    data['mock']=cluster.snapshot() if cluster else {'primary':{},'r1':{},'r2':{},'alive':{},'lag':{}}
                return self.reply(200,data)
            if path=='/metrics':
                return self.reply(200,proxy.snapshot()['metrics'])
            self.reply(404,{'status':'ERROR','error':'Không có endpoint này.'})

        def do_POST(self):
            parsed=urlparse(self.path)
            qs=parse_qs(parsed.query,keep_blank_values=True)
            def field(name):
                if name not in qs or len(qs[name])!=1:
                    raise ValueError('Thiếu hoặc lặp tham số '+name)
                return qs[name][0]
            def key_field():
                key=field('key')
                if not key or len(key)>200:
                    raise ValueError('Key phải có 1–200 ký tự.')
                return key
            try:
                origin=self.headers.get('Origin')
                if origin and origin not in ('http://'+self.headers.get('Host',''),'https://'+self.headers.get('Host','')):
                    return self.reply(403,{'status':'ERROR','error':'Nguồn request không hợp lệ.'})
                if len(self.path.encode())>262144:
                    return self.reply(414,{'status':'ERROR','error':'Request quá lớn.'})
                with proxy.lock:
                    path=parsed.path
                    if path=='/api/put':
                        result=proxy.put(key_field(),field('val'))
                    elif path=='/api/get':
                        result=proxy.get(key_field())
                    elif path=='/api/delete':
                        result=proxy.delete(key_field())
                    elif path in ('/api/mock_lag','/api/mock_kill'):
                        if cluster is None:
                            raise ValueError('Không có mock trong chế độ external.')
                        rid=int(field('rid'))
                        if rid not in (1,2):
                            raise ValueError('Replica ID phải là 1 hoặc 2.')
                        state=cluster.toggle_lag(rid) if path.endswith('lag') else cluster.toggle_alive(rid)
                        proxy.log(f'MOCK {path}: replica {rid} → {state}', 'INFO')
                        result=dict(status='OK',enabled=state)
                    elif path=='/api/config_cache':
                        enabled=field('en')
                        if enabled not in ('true','false'):
                            raise ValueError('en phải là true hoặc false.')
                        proxy.enable_cache=enabled=='true'
                        result=dict(status='OK',cache_enabled=proxy.enable_cache)
                    elif path=='/api/config_pref':
                        preferred=int(field('pref'))
                        if preferred not in (1,2):
                            raise ValueError('Replica ID phải là 1 hoặc 2.')
                        proxy.preferred_replica=preferred
                        result=dict(status='OK',preferred_replica=preferred)
                    elif path=='/api/net_config':
                        addresses=[endpoint(field(k)) for k in ('p','r1','r2')]
                        if cluster is not None and addresses!=[cluster.primary_addr,cluster.replica_addrs[1],cluster.replica_addrs[2]]:
                            raise ValueError('Dùng --mode external để ghép nhóm; không trộn trạng thái mock với server LAN.')
                        current=[proxy.primary_addr,proxy.replica_addrs[1],proxy.replica_addrs[2]]
                        if addresses == current:
                            # Lưu lại cấu hình cũ không có nghĩa là mở phiên mới.
                            result=dict(status='OK',session_reset=False,
                                        message='Địa chỉ không đổi; giữ nguyên lịch sử phiên và cache.')
                        else:
                            proxy.primary_addr=addresses[0]
                            proxy.replica_addrs={1:addresses[1],2:addresses[2]}
                            proxy.reset_session()
                            proxy.log('Đổi cluster: đã mở phiên mới, xóa cache/lịch sử phiên cũ.')
                            result=dict(status='OK',session_reset=True,
                                        message='Đã đổi địa chỉ và mở phiên mới.')
                    elif path in ('/api/demo_test1','/api/demo_test2','/api/demo_test3'):
                        result=run_demo(int(path[-1]),proxy,cluster)
                    else:
                        return self.reply(404,{'status':'ERROR','error':'Không có endpoint này.'})
                self.reply(503 if result.get('status')=='ERROR' else 200,result)
            except (ValueError,KeyError,ProxyError) as exc:
                self.reply(400,{'status':'ERROR','error':str(exc)})

        def log_message(self, *_):
            pass
    return ThreadingHTTPServer((host,port),Handler)
