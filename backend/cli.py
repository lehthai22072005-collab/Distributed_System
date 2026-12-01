"""Đọc tham số, chọn demo/external và quản lý vòng đời server."""
import argparse
import signal
from .transport import endpoint
from .proxy import SmartClientProxy
from .web import create_http_server
from .mock_cluster import MockStorageCluster


def main(argv=None):
    parser=argparse.ArgumentParser(description='Track C / SV3 — Smart Client Proxy. Không cần pip/database cho demo.')
    parser.add_argument('--mode',choices=['demo','external'],default='demo',help='demo: mock local; external: chỉ proxy, kết nối SV1/SV2')
    parser.add_argument('--host',default='127.0.0.1',help='Địa chỉ bind dashboard, mặc định localhost')
    parser.add_argument('--port',type=int,default=8090,help='Port dashboard')
    parser.add_argument('--primary',type=endpoint,default=('127.0.0.1',9000))
    parser.add_argument('--replica1',type=endpoint,default=('127.0.0.1',9001))
    parser.add_argument('--replica2',type=endpoint,default=('127.0.0.1',9002))
    parser.add_argument('--timeout',type=float,default=1.2,help='Timeout mỗi RPC, giây')
    args=parser.parse_args(argv)
    if not 1<=args.port<=65535 or not .05<=args.timeout<=30:
        parser.error('Port phải 1–65535; timeout phải 0.05–30 giây.')
    # Docker gửi SIGTERM khi stop; dùng cùng luồng dọn tài nguyên như Ctrl+C.
    def stop(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop)
    cluster=None
    server=None
    try:
        if args.mode=='demo':
            if any(addr[0]!='127.0.0.1' for addr in (args.primary,args.replica1,args.replica2)):
                parser.error('Demo chỉ dùng IP 127.0.0.1. Dùng --mode external cho LAN.')
            cluster=MockStorageCluster(args.primary[1],(args.replica1[1],args.replica2[1]))
        proxy=SmartClientProxy(args.primary,{1:args.replica1,2:args.replica2},args.timeout)
        server=create_http_server(proxy,cluster,args.host,args.port)
        print(f'Track C / SV3 [{args.mode}] — http://{args.host}:{args.port}',flush=True)
        print('Ctrl+C để dừng. Mỗi phiên dashboard dùng một SmartClientProxy.',flush=True)
        server.serve_forever(poll_interval=.2)
    except KeyboardInterrupt:
        print('\nĐã dừng Track C.')
    except OSError as exc:
        print(f'Không khởi động được: {exc}. Kiểm tra port đang dùng hoặc đổi --port/--primary/--replica1/--replica2.')
        return 1
    finally:
        if server:
            server.server_close()
        if cluster:
            cluster.close()
    return 0
