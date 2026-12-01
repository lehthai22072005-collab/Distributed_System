"""Giao tiếp TCP JSON, giới hạn gói, timeout và kiểm tra version/địa chỉ."""
import json
import socket
import time

MAX_PACKET = 1_048_576


class ProxyError(Exception):
    pass


def version(value, name='version'):
    if type(value) is not int or value < 0:
        raise ProxyError(f'{name} phải là số nguyên không âm.')
    return value


def endpoint(value):
    try:
        host, raw_port = value.rsplit(':', 1)
        port = int(raw_port)
        if not host or not 1 <= port <= 65535:
            raise ValueError()
        return host, port
    except (ValueError, AttributeError) as exc:
        raise ValueError('Địa chỉ phải có dạng host:port, port từ 1 đến 65535.') from exc


def tcp_rpc(address, payload, timeout=1.2):
    """One JSON request/connection. Accept complete JSON, even legacy non-newline replies."""
    request = json.dumps(payload, ensure_ascii=False).encode() + b'\n'
    if len(request) > MAX_PACKET:
        raise ProxyError('Yêu cầu TCP quá lớn.')
    deadline = time.monotonic() + timeout
    with socket.create_connection(address, timeout=timeout) as sock:
        sock.settimeout(max(.001, deadline-time.monotonic()))
        sock.sendall(request)
        raw = bytearray()
        while len(raw) <= MAX_PACKET:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('Hết thời gian chờ phản hồi TCP.')
            sock.settimeout(remaining)
            chunk = sock.recv(min(65536, MAX_PACKET + 1 - len(raw)))
            if not chunk:
                break
            raw.extend(chunk)
            try:
                response = json.loads(raw.decode('utf-8'))
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue
            if not isinstance(response, dict):
                raise ProxyError('Phản hồi TCP phải là JSON object.')
            return response
    raise ProxyError('Phản hồi TCP rỗng, không hoàn chỉnh hoặc quá lớn.')
