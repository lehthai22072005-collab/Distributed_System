"""Điểm chạy đồ án Track C / SV3.

Chạy: python3 final_trackC_student3.py
Logic chính: backend/proxy.py. Giao diện: frontend/index.html.
"""
from backend.cli import main

# Giữ các import cũ hoạt động khi dùng file này như thư viện middleware.
from backend.proxy import SmartClientProxy
from backend.transport import ProxyError, endpoint, tcp_rpc, version
from backend.web import create_http_server
from backend.mock_cluster import MockStorageCluster
from backend.demo_scenarios import run_demo


if __name__ == '__main__':
    raise SystemExit(main())
