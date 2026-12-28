#!/usr/bin/env python3
"""订阅静态服务：监听回环地址，只在 URL 路径携带正确 token 时才返回订阅文件。

配合 Cloudflare Named Tunnel 把 proxy.gezi.fyi 回源到本端口。用法：

    python3 -I serve.py [输出文件路径]
"""
import hmac
import http.server
import os
import pathlib
import sys


def load_env(path):
    vals = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        vals[key.strip()] = value
    return vals


ENV_PATH = pathlib.Path(os.environ.get("PROXY_ENV", str(pathlib.Path.home() / ".config/selfops/proxy/subscription.env")))
ENV = load_env(ENV_PATH)
TOKEN = ENV.get("SERVE_TOKEN", "")
FILE_PATH = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.home() / ".local/state/proxy/clash.yaml"
ALLOWED_NAMES = {"clash.yaml", "clash", "sub", "proxy.yaml", "config.yaml"}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        parts = [p for p in self.path.split("?")[0].split("/") if p]
        ok = (
            TOKEN
            and len(parts) == 2
            and hmac.compare_digest(parts[0], TOKEN)
            and parts[1] in ALLOWED_NAMES
            and FILE_PATH.exists()
        )
        if ok:
            body = FILE_PATH.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/yaml; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            body = b"not found\n"
            self.send_response(404)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, *_):
        pass  # 不把 token 写进日志


def main():
    port = int(os.environ.get("PROXY_PORT", "8980"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"serving {FILE_PATH} on 127.0.0.1:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()