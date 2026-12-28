from contextlib import redirect_stdout
from dataclasses import replace
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import sync


class TestSync(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.executescript('''CREATE TABLE checkpoints(id TEXT PRIMARY KEY, fingerprint TEXT);
                                 CREATE TABLE health(name TEXT PRIMARY KEY, status TEXT);''')
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        file = root / 'session.jsonl'
        file.touch()
        self.item = sync.Session('codex', 'id', datetime.now(timezone.utc).isoformat(), str(root), file)

    def test_hosts(self):
        for host in ('codex', 'claude-code', 'pi', 'antigravity'):
            s = replace(self.item, host=host)
            self.assertEqual(s.arguments()[:6], ['t', 'capture', '--from', host, '--session-id', 'id'])
            self.assertEqual(s.arguments()[-4:-2], ['--space-id', 'default'])
            self.assertEqual(s.key, 'id' if host == 'antigravity' else host + '-id')
            self.assertEqual('--sync' in s.arguments(), host != 'codex')

    @patch('sync.hook_health', return_value='trusted')
    @patch('sync.discover', return_value=[])
    @patch('sync.nmem')
    def test_destination(self, nmem, discover, hooks):
        target = dict(id='default', kind='personal')
        other = dict(id='other', kind='personal')
        for mode, spaces, expected in [
            ('local', [other, target], 0),
            ('local', [target], 0),
            ('local', [other], 1),
            ('local', [dict(target, kind='shared')], 1),
            ('local', [target, target], 1),
            ('remote', [target], 1),
        ]:
            with self.subTest(mode=mode, spaces=spaces), redirect_stdout(StringIO()):
                discover.reset_mock()
                nmem.side_effect = [dict(status='ok', mode=mode), dict(spaces=spaces)]
                self.assertEqual(sync.run(self.db, True), expected)
                self.assertEqual(discover.called, expected == 0)

    @patch('sync.subprocess.run')
    def test_recovery_space(self, run):
        run.return_value.returncode = 0
        sync.check_history(self.item)
        args = run.call_args.args[0]
        self.assertEqual(args[args.index('--space-id') + 1], 'default')

    @patch('sync.capture', side_effect=[TimeoutError(), 'created', 'appended'])
    def test_retry_change_and_skip(self, capture):
        sessions = [self.item]
        self.assertEqual(sync.reconcile(self.db, sessions, True), {'codex': 1})
        self.assertEqual(sync.reconcile(self.db, sessions), {'failed': 1})
        self.assertEqual(sync.reconcile(self.db, sessions), {'created': 1})
        self.assertFalse(sync.reconcile(self.db, sessions))
        self.item.path.write_text('update')
        self.assertEqual(sync.reconcile(self.db, sessions), {'appended': 1})
        self.assertEqual(capture.call_count, 3)

    @patch('sync.capture', return_value='created')
    def test_baseline_only_once(self, capture):
        old = replace(self.item, updated='2020-01-01T00:00:00Z')
        self.assertEqual(sync.reconcile(self.db, [old]), {'baseline': 1})
        self.assertEqual(sync.reconcile(self.db, [old, replace(old, sid='other')]), {'created': 1})
        capture.assert_called_once()

    @patch('sync.time.sleep')
    @patch('sync.nmem')
    def test_validate_queue(self, nmem, sleep):
        queued = dict(status='enqueued', session_id='id', queue_key='q', coalesced=True)
        ack = dict(thread_id='codex-id', total_messages=5, action='unchanged')
        result = dict(status='acknowledged', pending_count=0, acknowledgments=[ack])
        nmem.side_effect = [queued, dict(result, pending_count=1), result]
        self.assertEqual(sync.capture(self.item), 'unchanged')
        for override in [dict(thread_id='wrong'), dict(space_id='shared'), dict(action='failed')]:
            nmem.side_effect = [queued, dict(result, acknowledgments=[dict(ack, **override)])]
            with self.assertRaises(RuntimeError):
                sync.capture(self.item)
        nmem.side_effect = [queued, dict(status='failed', last_attempt_reason='codex_replaced_history')]
        with self.assertRaises(sync.HistoryConflict):
            sync.capture(self.item)

    def test_hook_alert_once_and_recovery(self):
        hook = dict(pluginId='nowledge-mem@nowledge-community', eventName='stop', enabled=True)
        out = StringIO()
        with redirect_stdout(out):
            for trust in ('modified', 'modified', 'trusted'):
                state = sync.stop_health([dict(hook, trustStatus=trust)])
                sync.alert(self.db, 'codex-stop', state, 'trusted')
        self.assertEqual(out.getvalue().count('<4>'), 1)
        self.assertEqual(out.getvalue().count('<6>'), 1)
        self.assertEqual(sync.stop_health([]), 'missing')
        self.assertEqual(sync.stop_health([dict(hook, enabled=False)]), 'disabled')

    def test_resumed_rollout(self):
        root = self.item.path.parent
        folder = root / '2026/12/23'
        folder.mkdir(parents=True)
        sid = 'a' * 36
        (folder / f'rollout-old-{sid}.jsonl').touch()
        latest = folder / f'rollout-new-{sid}_{"b" * 36}.jsonl'
        latest.touch()
        index = root / 'state.sqlite'
        self.assertIsNone(sync.rollout_index(root, index)[sid])
        db = sqlite3.connect(index)
        self.addCleanup(db.close)
        db.execute('CREATE TABLE threads(id TEXT, rollout_path TEXT)')
        db.execute('INSERT INTO threads VALUES (?,?)', (sid, str(latest)))
        db.commit()
        self.assertEqual(sync.rollout_index(root, index), {sid: latest})

    @patch('sync.capture', side_effect=[sync.HistoryConflict(), 'appended'])
    def test_history_conflict(self, capture):
        for _ in range(2):
            self.assertEqual(sync.reconcile(self.db, [self.item]), {'conflicts': 1})
        capture.assert_called_once()
        self.assertIsNone(self.db.execute('SELECT id FROM checkpoints').fetchone())
        self.item.path.write_text('update')
        self.assertEqual(sync.reconcile(self.db, [self.item]), {'appended': 1})
        self.assertIsNone(self.db.execute('SELECT id FROM conflicts').fetchone())
