"""gezi-dev: reconcile user-created T3 sessions with the local nmem capture queue."""
import argparse
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import sqlite3
import subprocess
import sys
import time

import repair
from repair import HistoryConflict

HOME = Path.home()
STATE = HOME / '.local/state/selfops/t3-nmem-sync'
T3 = HOME / '.t3/userdata'
SOURCES = {'codex': 'codex', 'claudeAgent': 'claude-code', 'pi': 'pi', 'antigravity': 'antigravity'}
QUERY = """
SELECT p.driver, json_extract(p.payload_json,'$.nativeThreadRef.nativeId'),
       p.updated_at, coalesce(json_extract(t.payload_json,'$.worktreePath'),j.workspace_root)
FROM orchestration_v2_projection_provider_threads p
JOIN orchestration_v2_projection_threads t USING(thread_id)
LEFT JOIN projection_projects j USING(project_id)
WHERE t.deleted_at IS NULL AND t.archived_at IS NULL AND p.owner_node_id IS NULL
  AND json_extract(t.payload_json,'$.createdBy')='user'
  AND json_extract(p.payload_json,'$.nativeThreadRef.strength')='strong'
ORDER BY p.updated_at DESC
"""


@dataclass(frozen=True)
class Session:
    host: str
    sid: str
    updated: str
    project: str
    path: Path | None
    paths: tuple[Path, ...] = ()

    @property
    def key(self):
        return self.sid if self.host == 'antigravity' else f'{self.host}-{self.sid}'

    def fingerprint(self):
        parts = [self.updated]
        if self.path:
            paths = list(self.paths) or [self.path]
            if self.host == 'antigravity':
                paths.append(Path(str(self.path) + '-wal'))
            for path in paths:
                try:
                    st = path.stat()
                    parts.append((st.st_size, st.st_mtime_ns))
                except FileNotFoundError:
                    parts.append(None)
        return json.dumps(parts)

    def arguments(self):
        if not self.path or not self.path.is_file():
            raise RuntimeError('missing-transcript')
        args = ['t', 'capture', '--from', self.host, '--session-id', self.sid]
        if self.host == 'codex' and self.project and Path(self.project).is_dir():
            args.extend(['--project', self.project])
        else:
            args.extend(['--sync', '--all-projects'])
        target = self.path.parent.parent if self.host == 'antigravity' else self.path
        return [*args, '--space-id', 'default', '--transcript-path', str(target)]


def rollout_index(root, database, segments=None):
    # Resuming a session can create multiple files with the same native ID.
    paths = {}
    for p in root.glob('*/*/*/rollout-*.jsonl'):
        sid = p.stem.split("_")[0][-36:]
        if segments is not None:
            segments.setdefault(sid, []).append(p)
        paths[sid] = None if sid in paths else p
    if database.exists():
        with closing(sqlite3.connect(database.as_uri() + '?mode=ro', uri=True)) as db:
            for sid, filename in db.execute('SELECT id, rollout_path FROM threads'):
                if sid in paths and paths[sid] is None:
                    current = Path(filename).resolve()
                    if (current.is_relative_to(root.resolve()) and current.is_file()
                            and current.stem.split("_")[0].endswith("-" + sid)):
                        paths[sid] = current
    return paths


def discover():
    segments = {}
    codex = rollout_index(HOME / '.codex/sessions', HOME / '.codex/state_5.sqlite', segments)
    with closing(sqlite3.connect((T3 / 'statev2.sqlite').as_uri() + '?mode=ro', uri=True)) as db:
        rows = db.execute(QUERY).fetchall()
    sessions = {}
    for driver, raw, updated, project in rows:
        if driver not in SOURCES or not raw:
            continue
        host = SOURCES[driver]
        sid = Path(raw).stem.split('_')[-1] if host == 'pi' else raw
        if not re.fullmatch(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}', sid):
            raise RuntimeError('unexpected-native-id')
        if host == 'codex':
            path = codex.get(sid)
        elif host == 'pi':
            path = Path(raw).resolve()
            if not path.is_relative_to((HOME / '.pi/agent/sessions').resolve()):
                path = None
        else:
            if host == 'claude-code':
                matches = list((HOME / '.claude/projects').glob(f'*/{sid}.jsonl'))
            else:
                matches = list((T3 / 'providers/antigravity').glob(f'*/antigravity-acp/conversations/{sid}.db'))
            path = matches[0] if len(matches) == 1 else None
        paths = ()
        if host == 'codex' and path:
            paths = tuple(p.resolve() for p in sorted(segments[sid]))
        session = Session(host, sid, updated, project, path, paths)
        sessions.setdefault(session.key, session)
    return sessions.values()


def nmem(*args):
    p = subprocess.run(['nmem', '--json', *args], capture_output=True, timeout=25, check=True)
    return json.loads(p.stdout)


def check_history(session):
    # Preview only. A resumed rollout may omit previously captured turns.
    if session.host != 'codex' or not session.path:
        return
    check = subprocess.run(['nmem', '--json', 't', 'recover', '--from', 'codex',
                            '--space-id', 'default',
                            '--session-id', session.sid, '--transcript-path', str(session.path),
                            '-p', session.project or str(HOME)], capture_output=True, timeout=25)
    if check.returncode and b'Stored history has occurrences absent' in check.stderr + check.stdout:
        raise HistoryConflict()


def capture(session):
    result = nmem(*session.arguments())
    if result.get('status') != 'enqueued' or result.get('session_id') != session.sid:
        raise RuntimeError('not-enqueued')
    for _ in range(20):
        time.sleep(1)
        info = nmem('t', 'capture-status', '--queue-key', result['queue_key'])
        if info.get('status') == 'failed':
            if info.get('last_attempt_reason') == 'codex_replaced_history':
                raise HistoryConflict()
            check_history(session)
            raise RuntimeError('capture-failed')
        if info.get('pending_count') or info.get('status') != 'acknowledged':
            continue
        for ack in info['acknowledgments']:
            if (ack['thread_id'] == session.key and ack.get('space_id') in (None, 'default')
                    and ack['action'] in ('created', 'appended', 'unchanged')
                    and ack.get('total_messages', 0) > 0):
                return ack['action']
        raise RuntimeError('unexpected-ack')
    raise RuntimeError('not-acknowledged')


def stop_health(hooks):
    stops = [h for h in hooks if h.get('pluginId') == 'nowledge-mem@nowledge-community'
             and h.get('eventName') == 'stop']
    if not stops:
        return 'missing'
    if not all(h.get('enabled') for h in stops):
        return 'disabled'
    return 'trusted' if all(h.get('trustStatus') == 'trusted' for h in stops) else 'review-required'


def hook_health():
    # Read Codex's computed trust state. Never mutate hook approvals.
    def timeout(*_):
        raise TimeoutError()

    with subprocess.Popen(['codex', 'app-server'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True) as proc:
        def send(method, params, request=None):
            msg = dict(method=method, params=params)
            if request:
                msg['id'] = request
            print(json.dumps(msg), file=proc.stdin, flush=True)
            if request:
                for line in proc.stdout:
                    response = json.loads(line)
                    if response.get('id') == request:
                        return response['result']
                raise EOFError()

        previous = signal.signal(signal.SIGALRM, timeout)
        signal.alarm(12)
        try:
            send('initialize', {'clientInfo': {'name': 'selfops', 'version': '1'},
                                'capabilities': {'experimentalApi': True}}, 1)
            send('initialized', {})
            result = send('hooks/list', {'cwds': [os.getcwd()]}, 2)
            return stop_health(result['data'][0]['hooks'])
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, previous)
            proc.terminate()
            try:
                proc.wait(3)
            except subprocess.TimeoutExpired:
                proc.kill()


def alert(db, name, status, healthy):
    old = db.execute('SELECT status FROM health WHERE name=?', (name,)).fetchone()
    if old != (status,):
        if old or status != healthy:
            priority = 6 if status == healthy else 4
            print(f'<{priority}>t3-nmem-sync {name}={status}', flush=True)
        with db:
            db.execute('INSERT OR REPLACE INTO health VALUES (?,?)', (name, status))


def reconcile(db, sessions, dry_run=False):
    db.execute('CREATE TABLE IF NOT EXISTS conflicts(id TEXT PRIMARY KEY, fingerprint TEXT)')
    db.execute('CREATE TABLE IF NOT EXISTS reviewed_duplicates(id TEXT PRIMARY KEY, digest TEXT)')
    conflicts = dict(db.execute('SELECT id, fingerprint FROM conflicts'))
    before = dict(db.execute('SELECT id, fingerprint FROM checkpoints'))
    first = not db.execute("SELECT 1 FROM health WHERE name='initialized'").fetchone()
    counts = Counter()
    for session in sessions:
        stamp = session.fingerprint()
        old = before.get(session.key)
        # Retry older conflicts once when the matching rules change.
        conflict_stamp = 'v2:' + stamp if session.paths else stamp
        if conflicts.get(session.key) == conflict_stamp:
            counts['conflicts'] += 1
            continue
        # Codex may compress old rollouts in place. Disappearance alone is not a new turn.
        if old == stamp or (old and not session.path and json.loads(old)[0] == session.updated):
            continue
        if first and datetime.fromisoformat(session.updated).timestamp() < time.time() - 86400:
            counts['baseline'] += 1
        elif dry_run:
            counts[session.host] += 1
            continue
        else:
            try:
                try:
                    if session.key in conflicts and session.paths:
                        raise HistoryConflict()
                    action = capture(session)
                except HistoryConflict:
                    if not session.paths:
                        raise
                    review = db.execute('SELECT digest FROM reviewed_duplicates WHERE id=?',
                                        (session.key,)).fetchone()
                    action = repair.recover(session, nmem, review[0] if review else None)
            except HistoryConflict:
                with db:
                    db.execute('INSERT OR REPLACE INTO conflicts VALUES (?,?)', (session.key, conflict_stamp))
                counts['conflicts'] += 1
                continue
            except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as exc:
                counts['failed'] += 1
                print(f'retry host={session.host} error={type(exc).__name__}', flush=True)
                continue
            counts[action] += 1
        if not dry_run:
            with db:
                db.execute('DELETE FROM conflicts WHERE id=?', (session.key,))
                db.execute('INSERT OR REPLACE INTO checkpoints VALUES (?,?)', (session.key, stamp))
    if not dry_run:
        with db:
            db.execute("INSERT OR IGNORE INTO health VALUES ('initialized','yes')")
    return counts


def run(db, dry_run):
    db.executescript('''
        CREATE TABLE IF NOT EXISTS checkpoints(id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS health(name TEXT PRIMARY KEY, status TEXT NOT NULL);
    ''')
    try:
        hooks = hook_health()
    except Exception:
        hooks = 'probe-failed'
    print('codex-stop=' + hooks, flush=True)
    if not dry_run:
        alert(db, 'codex-stop', hooks, 'trusted')
    try:
        status = nmem('status')
        spaces = nmem('spaces', 'list')['spaces']
        if (status.get('status') != 'ok' or status.get('mode') != 'local'
                or [s['kind'] for s in spaces if s['id'] == 'default'] != ['personal']):
            raise RuntimeError('destination')
        sessions = discover()
        counts = reconcile(db, sessions, dry_run)
    except Exception as exc:
        if not dry_run:
            alert(db, 'sync', 'preflight-failed', 'ok')
        print(f'check failed {type(exc).__name__}', flush=True)
        return 1
    print(f'eligible={len(sessions)} dry_run={dry_run} {dict(counts)}', flush=True)
    if not dry_run:
        alert(db, 'conflicts', str(counts['conflicts']), '0')
        alert(db, 'sync', 'retry' if counts['failed'] else 'ok', 'ok')
    return int(bool(counts['failed']))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    os.umask(0o077)
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (STATE / 'lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print('already running')
            return 0
        with closing(sqlite3.connect(STATE / 'state.sqlite')) as db:
            return run(db, args.dry_run)


if __name__ == '__main__':
    sys.exit(main())
