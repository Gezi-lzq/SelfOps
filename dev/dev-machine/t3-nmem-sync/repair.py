"""Append only a verified Codex continuation to the local Default space."""
from datetime import datetime
import hashlib
from http.client import HTTPConnection, HTTPException
import json
from pathlib import Path


class HistoryConflict(Exception):
    pass


def messages(paths, sid):
    # Only completed conversation items belong in Mem. Tool calls and
    # injected protocol messages can contain private machine state.
    seen = set()
    previous = None
    for path in paths:
        with path.open() as stream:
            meta = json.loads(stream.readline())
            if meta['type'] != 'session_meta' or meta['payload']['id'] != sid:
                raise HistoryConflict()
            for line in stream:
                row = json.loads(line)
                event = row['payload']
                if row['type'] != 'event_msg' or event['type'] != 'item_completed':
                    continue
                item = event['item']
                role = {'UserMessage': 'user', 'AgentMessage': 'assistant'}.get(item['type'])
                if not role:
                    continue
                kinds = {part['type'].lower() for part in item['content']}
                if not kinds <= {'text', 'image'}:
                    raise HistoryConflict()
                text = ''.join(part['text'] for part in item['content']
                               if part['type'].lower() == 'text').strip()
                stamp = datetime.fromisoformat(row['timestamp'])
                if not text or not item['id'] or item['id'] in seen or (previous and stamp < previous):
                    raise HistoryConflict()
                previous = stamp
                seen.add(item['id'])
                message = dict(role=role, content=text, timestamp=row['timestamp'])
                if 'image' in kinds:
                    message['has_image'] = True
                yield message


def identity(message):
    return (message['role'], message['content'].strip(), datetime.fromisoformat(message['timestamp']))


def suffix(source, stored):
    if not stored:
        raise HistoryConflict()
    # Some threads were first captured after an earlier rollout ended.
    starts = [i for i, m in enumerate(source) if identity(m) == identity(stored[0])]
    if len(starts) != 1:
        raise HistoryConflict()
    tail = source[starts[0]:]
    if list(map(identity, tail[:len(stored)])) != list(map(identity, stored)):
        raise HistoryConflict()
    pending = tail[len(stored):]
    if any(m.get('has_image') for m in pending):
        raise HistoryConflict()
    return pending


def append(key, count, batch, status):
    # Send content in the body, never in process arguments or logs.
    config = json.loads((Path.home() / '.nowledge-mem/config.json').read_text())
    local = 'http://127.0.0.1:14242'
    if (config['apiUrl'].rstrip('/') != local or status['api_url'].rstrip('/') != local
            or status['mode'] != 'local' or status['status'] != 'ok'):
        raise HistoryConflict()
    token = hashlib.sha256(json.dumps([key, count, batch]).encode()).hexdigest()
    body = json.dumps(dict(messages=batch, space_id='default', expected_message_count=count,
                           idempotency_key='t3-' + token))
    conn = HTTPConnection('127.0.0.1', 14242, timeout=60)
    try:
        conn.request('POST', f'/threads/{key}/append', body, headers={
            'Authorization': 'Bearer ' + config['apiKey'], 'Content-Type': 'application/json'})
        response = conn.getresponse()
        if response.status == 409:
            raise HistoryConflict()
        if response.status != 200 or not json.load(response).get('success'):
            raise RuntimeError('append-failed')
    except HTTPException as exc:
        raise RuntimeError('append-failed') from exc
    finally:
        conn.close()


def duplicate_key(pair):
    return hashlib.sha256(json.dumps(pair, sort_keys=True).encode()).hexdigest()


def recover(session, nmem, reviewed=None):
    def read():
        thread = nmem('t', 'show', session.key, '--space-id', 'default', '-n', '10000')
        if (thread['thread_id'] != session.key or thread['space_id'] != 'default'
                or thread['total_messages'] != len(thread['messages'])):
            raise HistoryConflict()
        return thread['messages']

    if not session.paths or session.paths[-1] != session.path.resolve():
        raise HistoryConflict()
    before = read()
    # Ignore pre-archive segments only after locating the first stored event.
    if not before:
        raise HistoryConflict()
    first = identity(before[0])
    for index in range(len(session.paths) - 1, -1, -1):
        if any(identity(m) == first for m in messages([session.paths[index]], session.sid)):
            break
    else:
        raise HistoryConflict()
    source = list(messages(session.paths[index:], session.sid))
    if reviewed and duplicate_key(source[:2]) == reviewed:
        source.pop(1)
    batch = suffix(source, before)
    if not batch:
        return 'unchanged'
    append(session.key, len(before), batch, nmem('status'))
    after = read()
    if ([m['id'] for m in after[:len(before)]] != [m['id'] for m in before]
            or len(after) != len(before) + len(batch) or suffix(source, after)):
        raise HistoryConflict()
    return 'appended'
