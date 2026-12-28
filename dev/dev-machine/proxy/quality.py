"""在独立 Mihomo 进程中采样候选出口，按出口风险准入。"""
import base64
import hashlib
import http.client
import ipaddress
import json
import pathlib
import secrets
import socket
import ssl
import subprocess
import tempfile
import time

import yaml


def request(url, proxy=None):
    command = ['curl', '-qfsS', '--max-time', '10', '--max-filesize', '65536',
               '--proto', '=https', '--config', '-', url]
    settings = ''
    if proxy:
        port, password = proxy
        settings = f'proxy = "http://127.0.0.1:{port}"\nproxy-user = "probe:{password}"\nnoproxy = ""\n'
    return subprocess.run(command, input=settings, capture_output=True, text=True,
                          check=True, timeout=12).stdout


class ProbeError(RuntimeError):
    def __init__(self, stage, detail):
        super().__init__(f'{stage}:{detail}')
        self.stage = stage


def auth_handshake(proxy):
    """Only CONNECT to the local proxy and verify TLS. Never send HTTP to the origin."""
    port, password = proxy
    host = 'auth.openai.com'
    token = base64.b64encode(f'probe:{password}'.encode()).decode()
    connection = http.client.HTTPConnection('127.0.0.1', port, timeout=8)
    connection.set_tunnel(host, 443, headers={'Proxy-Authorization': 'Basic ' + token})
    try:
        connection.connect()
        with ssl.create_default_context().wrap_socket(connection.sock, server_hostname=host):
            pass
    finally:
        connection.close()


def sample(proxy):
    results = {}
    for index, host in enumerate(('www.cloudflare.com', 'chatgpt.com', None), 1):
        try:
            auth_handshake(proxy)
        except (OSError, http.client.HTTPException) as error:
            raise ProbeError('auth-tls', f'{index}:{type(error).__name__}') from error
        if host is None:
            break
        try:
            trace = request(f'https://{host}/cdn-cgi/trace', proxy)
        except subprocess.CalledProcessError as error:
            raise ProbeError('trace', f'{host}:curl-{error.returncode}') from error
        except subprocess.TimeoutExpired as error:
            raise ProbeError('trace', f'{host}:timeout') from error
        fields = dict(line.split('=', 1) for line in trace.splitlines() if '=' in line)
        address = ipaddress.ip_address(fields['ip'])
        if not address.is_global or address.is_multicast:
            raise ValueError('invalid exit')
        results[host] = (str(address), fields['loc'])
    return results


def exits(node, interface):
    allowed = set('name type server port cipher password uuid udp tls network ws-opts reality-opts '
                  'serverName servername sni client-fingerprint fingerprint flow skip-cert-verify ports mport'.split())
    if node['type'] not in ('vless', 'hysteria2', 'ss') or node.keys() - allowed:
        raise ValueError('unsupported node')
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        port = listener.getsockname()[1]
    password = secrets.token_hex(16)
    config = {'port': port, 'interface-name': interface, 'allow-lan': False, 'authentication': ['probe:' + password],
              'mode': 'rule', 'proxies': [dict(node, name='candidate')], 'rules': ['MATCH,candidate']}
    with tempfile.TemporaryDirectory() as directory:
        pathlib.Path(directory, 'config.yaml').write_text(yaml.safe_dump(config))
        with subprocess.Popen(['/usr/local/bin/mihomo', '-d', directory], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL) as process:
            try:
                for attempt in range(50):
                    if process.poll() is not None:
                        raise RuntimeError('probe startup')
                    try:
                        with socket.create_connection(('127.0.0.1', port), timeout=.2):
                            break
                    except OSError:
                        time.sleep(.1)
                else:
                    raise TimeoutError('probe startup')
                results = sample((port, password))
                if process.poll() is not None:
                    raise RuntimeError('probe stopped')
                return results
            finally:
                process.kill()


def lookup(address):
    result = json.loads(request('https://proxycheck.io/v3/' + address))
    if result['status'] != 'ok':
        raise ValueError('lookup failed')
    record = result[address]
    flags = record['detections']
    risk = flags['risk']
    if type(risk) is not int or not 0 <= risk <= 100:
        raise ValueError('invalid risk')
    blocked = [key for key in ('hosting', 'proxy', 'vpn', 'tor', 'compromised', 'scraper', 'anonymous')
               if flags[key] is not False]
    return {'country': record['location']['country_code'], 'network': record['network']['type'],
            'risk': risk, 'flags': blocked}


def stability(records, now):
    windows = {}
    for days in (7, 30):
        recent = [item for item in records if now - days * 86400 <= item['time'] <= now]
        changes = {host: sum(before['ips'][host] != after['ips'][host]
                             for before, after in zip(recent, recent[1:]))
                   for host in recent[-1]['ips']} if recent else {}
        windows[str(days)] = {'samples': len(recent), 'changes': changes,
                              'span_hours': (recent[-1]['time'] - recent[0]['time']) // 3600 if recent else 0}
    return windows


def priority(pair, previous):
    node, row = pair
    rates = []
    for window in row['history'].values():
        count = window['samples'] - 1
        changes = window['changes']
        rates.append((changes.get('chatgpt.com', 0) + 1) / (count + 2))
        rates.append((sum(changes.values()) + 1) / (count * len(changes) + 2))
    return node['name'] != previous, rates, row['multiple_exits'], -row['score'], node['name']


def assess(nodes, policy, previous=None, history=None):
    now = int(time.time())
    history = history if history is not None else {}
    for name in list(history):
        history[name] = [item for item in history[name] if now - 30 * 86400 <= item['time'] <= now]
        if not history[name]:
            del history[name]
    cache = {}
    report = []
    approved = []
    for node in nodes:
        row = {'name': node['name'], 'accepted': False, 'checks': {}}
        report.append(row)
        try:
            row['stage'] = 'probe'
            samples = exits(node, policy['interface'])
            row['auth_tls'] = '3/3'
            records = history.setdefault(node['name'], [])
            fingerprints = {host: hashlib.sha256(address.encode()).hexdigest()
                            for host, (address, country) in samples.items()}
            records.append({'time': now, 'ips': fingerprints})
            row['history'] = stability(records, now)
            row['stage'] = 'lookup'
            row['multiple_exits'] = len({address for address, country in samples.values()}) > 1
            for host, (address, country) in samples.items():
                if address not in cache:
                    cache[address] = lookup(address)
                row['checks'][host] = dict(cache[address], observed=country)
            checks = row['checks'].values()
            row['stage'] = 'complete'
            row['score'] = 100 - max(check['risk'] for check in checks)
            reasons = set()
            for check in checks:
                reasons.update(check['flags'])
                if check['country'] not in policy['allowed_countries'] or check['country'] != check['observed']:
                    reasons.add('region')
                if check['network'] not in policy['networks']:
                    reasons.add('network')
            if row['score'] < policy['min_score']:
                reasons.add('risk')
            if len({check['country'] for check in checks}) != 1:
                reasons.add('split-region')
            row['reasons'] = sorted(reasons)
            if not reasons:
                row['accepted'] = True
                approved.append((node, row))
        except ProbeError as error:
            row['stage'] = error.stage
            row['reasons'] = [str(error)]
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, RuntimeError, StopIteration) as error:
            row['reasons'] = ['unverified:' + type(error).__name__]
    approved.sort(key=lambda pair: priority(pair, previous))
    return [node for node, row in approved], report
