"""One sample per timer tick. No service restarts or process signalling."""
import http.client
import json
import os
import time
from pathlib import Path

USER = Path('/sys/fs/cgroup/user.slice')
AGENTS = USER / 'user-1000.slice/user@1000.service/app.slice/app-t3code.slice'
STATE = Path.home() / '.local/state/selfops/t3-guard'
BOOT = Path('/proc/sys/kernel/random/boot_id')


def probe():
    start = time.monotonic()
    conn = http.client.HTTPConnection('127.0.0.1', 3773, timeout=2)
    try:
        conn.request('GET', '/')
        status = conn.getresponse().status
    except (OSError, http.client.HTTPException):
        status = 0
    finally:
        conn.close()
    return status, round((time.monotonic() - start) * 1000)


def sample(path):
    def read(name):
        return (path / ('memory.' + name)).read_text().strip()

    events = dict(line.split() for line in read('events').splitlines())
    pressure = {}
    for line in read('pressure').splitlines():
        kind, *values = line.split()
        pressure[kind] = float(dict(v.split('=') for v in values)['avg10'])
    high = read('high')
    return dict(bytes=int(read('current')), limit=None if high == 'max' else int(high),
                psi=pressure, inode=path.stat().st_ino,
                events={k: int(events[k]) for k in ('high', 'max', 'oom', 'oom_kill')})


def evaluate(prev, now):
    if prev.get('boot') != now['boot'] or not 0 <= now['time'] - prev.get('time', 0) <= 75:
        prev = {}
    reasons = []
    if now['status'] != 200 or now['ms'] >= 1000:
        reasons.append('http')
    hot = False
    for name in ('user', 'agents'):
        group = now[name]
        if not group:
            continue
        old = prev.get(name) or {}
        baseline = old.get('events', {}) if old.get('inode') == group['inode'] else {}
        delta = group['delta'] = {k: max(0, v - baseline.get(k, v))
                                  for k, v in group['events'].items()}
        if delta['oom'] or delta['oom_kill']:
            reasons.append(name + '-oom')
        pressure = group['psi']['full'] >= 5 or group['psi']['some'] >= 15
        if pressure or delta['high'] >= 100 or delta['max']:
            reasons.append(name + '-pressure')
        if name == 'agents':
            near = group['limit'] and group['bytes'] >= group['limit'] * 0.95
            hot = bool(near and (pressure or delta['high'] >= 100 or delta['max']))
    now['reasons'] = reasons
    now['bad'] = prev.get('bad', 0) + 1 if reasons else 0
    now['hot'] = prev.get('hot', 0) + 1 if hot else 0
    now['cool'] = 0 if hot else prev.get('cool', 0) + 1
    now['guard'] = now['hot'] >= 3 or (bool(prev.get('guard')) and now['cool'] < 2)
    now['alert'] = now['bad'] >= 3 or any(r.endswith('-oom') for r in reasons)
    return now


def save(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(data)
    tmp.replace(path)


def publish(directory, prev, now):
    gate = directory / 'hold'
    if now['guard']:
        save(gate, str(now['time'] + 90))
    else:
        gate.unlink(missing_ok=True)
    save(directory / 'latest.json', json.dumps(now) + '\n')
    if now['alert'] or now['guard']:
        save(directory / 'last-alert.json', json.dumps(now) + '\n')
        if (not prev.get('alert') or now['guard'] != prev.get('guard')
                or now['bad'] % 10 == 0 or any(r.endswith('-oom') for r in now['reasons'])):
            print('<4>T3 guard ' + json.dumps(now))
    elif prev.get('alert') or prev.get('guard'):
        print('<6>T3 guard recovered')


def main():
    os.umask(0o077)
    STATE.mkdir(parents=True, exist_ok=True)
    try:
        prev = json.loads((STATE / 'latest.json').read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        prev = {}
    status, ms = probe()
    try:
        agents = sample(AGENTS)
    except FileNotFoundError:
        agents = None  # systemd removes empty slices
    now = evaluate(prev, dict(time=int(time.time()), boot=BOOT.read_text().strip(),
                              status=status, ms=ms, user=sample(USER), agents=agents))
    if now['guard'] or now['alert']:
        scopes = []
        for path in AGENTS.glob('app-t3code-agents.slice/*slice/*.scope'):
            try:
                scopes.append((int((path / 'memory.current').read_text()), path.name))
            except FileNotFoundError:
                continue
        now['largest_scopes'] = sorted(scopes, reverse=True)[:3]
    publish(STATE, prev, now)


if __name__ == '__main__':
    main()
