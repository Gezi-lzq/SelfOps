"""用本机 Mihomo 和合成订阅验证四级切换，不读取生产配置或访问公网。"""
import http.server
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from unittest.mock import patch

import yaml

MAIN = '🔰 选择节点'
ORDER = ['paid', '[备用] paid', '免费', 'DIRECT']
SCRIPT = Path(__file__).with_name('update-mihomo-subscription').read_text()
RENDER = SCRIPT.split('<<\'PY\'\n', 1)[1].split('\nPY\n', 1)[0]


def render(root, primary, backup, local=False):
    target = root / 'candidate'
    cache = root / 'last-good'
    run = subprocess.run

    def invoke(cmd, **kwargs):
        if cmd[0] == '/usr/sbin/runuser':
            assert local
            return subprocess.CompletedProcess(cmd, 0, stdout=yaml.safe_dump(primary).encode())
        if cmd[0] == 'curl':
            assert not local
            value = backup if '-A' in cmd else primary
            if value is None:
                raise subprocess.CalledProcessError(28, ['curl'])
            return subprocess.CompletedProcess(cmd, 0, stdout=yaml.safe_dump(value).encode())
        assert cmd[:3] == ['/usr/local/bin/mihomo', '-t', '-d']
        return run([*cmd[:3], root, *cmd[4:]], **kwargs)

    with patch.dict(os.environ, MIHOMO_SUBSCRIPTION_URL='local' if local else 'https://primary.invalid',
                    MIHOMO_AGGREGATE=str(int(local)), MIHOMO_BACKUP_URL='' if local else 'https://backup.invalid'), \
            patch.object(sys, 'argv', ['-', target, cache]), patch.object(subprocess, 'run', invoke):
        exec(RENDER, {})
    return yaml.safe_load(target.read_bytes())


class Probe(http.server.BaseHTTPRequestHandler):
    def do_CONNECT(self):
        # 模拟隧道内的 HEAD，不转发到网络。
        if self.server.available:
            self.wfile.write(b'HTTP/1.1 200 Connection established\r\n\r\n')
            self.handle_one_request()

    def do_HEAD(self):
        time.sleep(0.005)
        self.send_response(200)
        self.end_headers()

    def log_message(self, *_):
        pass


def failover(root, group):
    servers = [http.server.HTTPServer(('127.0.0.1', 0), Probe) for _ in ORDER]
    for server in servers:
        server.available = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        controller = f'127.0.0.1:{sock.getsockname()[1]}'
    group.update(url=f'http://127.0.0.1:{servers[-1].server_port}/', interval=1, timeout=500)
    nodes = [dict(name=name, type='http', server='127.0.0.1', port=s.server_port)
             for name, s in zip(ORDER[:-1], servers)]
    config = {'external-controller': controller, 'proxies': nodes, 'proxy-groups': [group],
              'rules': ['MATCH,' + MAIN]}
    (root / 'config.yaml').write_text(yaml.safe_dump(config, allow_unicode=True))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    proc = subprocess.Popen(['/usr/local/bin/mihomo', '-d', root], stdout=subprocess.DEVNULL)
    try:
        for idx in (0, 1, 2, 3, 0):
            for i, server in enumerate(servers):
                server.available = i >= idx
            deadline = time.monotonic() + 7
            while time.monotonic() < deadline:
                time.sleep(0.15)
                try:
                    with opener.open('http://' + controller + '/proxies', timeout=1) as resp:
                        proxies = json.load(resp)['proxies']
                except OSError:
                    continue
                if proxies[MAIN]['now'] == ORDER[idx] and all(proxies[n]['history'] for n in ORDER):
                    print('selected:', ORDER[idx])
                    break
            else:
                raise AssertionError('expected ' + ORDER[idx])
    finally:
        proc.terminate()
        proc.wait(timeout=5)
        for server in servers:
            server.shutdown()
            server.server_close()


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    node = dict(type='ss', server='127.0.0.1', port=1, cipher='aes-128-gcm', password='fixture')
    primary = {'port': 7890, 'socks-port': 7891, 'mode': 'rule', 'rules': ['MATCH,' + MAIN],
               'proxies': [dict(node, name=n) for n in ['免费', 'paid']],
               'proxy-groups': [{'name': MAIN, 'type': 'select', 'proxies': ['免费', 'paid']}]}
    backup = {'proxies': [dict(node, name='paid'), dict(node, name='剩余流量')],
              'rules': ['MATCH,REJECT'], 'listeners': [{'name': 'unexpected'}]}
    merged = render(root, primary, backup)
    assert merged['proxy-groups'][0]['proxies'] == ORDER
    assert 'listeners' not in merged and merged['rules'][-1] == 'MATCH,' + MAIN
    (root / 'last-good').write_text(yaml.safe_dump(merged))
    assert render(root, None, backup) == render(root, primary, None) == merged
    assert render(root, {}, {'proxies': []}) == merged
    changed = dict(backup, proxies=[dict(node, name='new')])
    assert render(root, None, changed)['proxy-groups'][0]['proxies'][1] == '[备用] new'
    policy = {'+.example.org': 'tcp://127.0.0.1:5353'}
    ai = {'name': '🤖 AI 节点', 'type': 'select', 'proxies': ['paid']}
    aggregate = dict(primary, dns={'nameserver-policy': policy})
    aggregate['proxy-groups'] = [ai, *primary['proxy-groups']]
    local = render(root, aggregate, None, local=True)
    assert local['dns']['proxy-server-nameserver-policy'] == local['dns']['nameserver-policy'] == policy
    assert local['proxy-groups'][0] == ai and local['tun']['enable']
    assert '100.64.0.0/10' in local['tun']['route-exclude-address']
    assert local['rules'][0].endswith('argotunnel.com,DIRECT')
    failover(root, merged['proxy-groups'][0])
