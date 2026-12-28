import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import repair
import sync


class TestRepair(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        paths = tuple(Path(tmp.name).resolve() / name for name in ('old', 'new'))
        self.session = sync.Session('codex', 'id', 'now', '', paths[1], paths)
        for i, path in enumerate(paths):
            item = dict(type='UserMessage', id=str(i), content=[dict(type='text', text='again')])
            event = dict(type='item_completed', item=item)
            rows = [dict(type='session_meta', payload=dict(id='id')),
                    dict(type='event_msg', timestamp=f'2026-12-01T00:00:0{i}Z', payload=event)]
            path.write_text(''.join(json.dumps(row) + '\n' for row in rows))
        self.source = list(repair.messages(paths, 'id'))
        self.first, self.next = self.source

    def thread(self, *items):
        return dict(space_id='default', thread_id='codex-id', total_messages=len(items),
                    messages=[dict(m, id=str(i)) for i, m in enumerate(items)])

    @patch('repair.append')
    def test_append_and_replay(self, append):
        after = self.thread(*self.source)
        cli = Mock(side_effect=[self.thread(self.first), {}, after, after])
        self.assertEqual(repair.recover(self.session, cli), 'appended')
        append.assert_called_once_with('codex-id', 1, [self.next], {})
        self.assertEqual(repair.recover(self.session, cli), 'unchanged')

    @patch('repair.append')
    def test_reviewed_duplicate_only(self, append):
        cli = Mock(return_value=self.thread(self.first))
        digest = repair.duplicate_key(self.source)
        self.assertEqual(repair.recover(self.session, cli, digest), 'unchanged')
        append.assert_not_called()

    @patch('repair.append')
    def test_reject_mismatch(self, append):
        for thread in (self.thread(dict(self.first, content='other')),
                       dict(self.thread(self.first), space_id='other'),
                       dict(self.thread(self.first), total_messages=2)):
            with self.assertRaises(repair.HistoryConflict):
                repair.recover(self.session, Mock(return_value=thread))
        append.assert_not_called()

    @patch('repair.append')
    def test_readback_required(self, append):
        cli = Mock(side_effect=[self.thread(self.first), {}, self.thread(self.first)])
        with self.assertRaises(repair.HistoryConflict):
            repair.recover(self.session, cli)

    def test_attachments(self):
        image = dict(self.next, has_image=True)
        with self.assertRaises(repair.HistoryConflict):
            repair.suffix([self.first, image], [self.first])
        self.assertEqual(repair.suffix([self.first, image], self.source), [])

    def test_wrong_session(self):
        with self.assertRaises(repair.HistoryConflict):
            list(repair.messages(self.session.paths, 'other'))

    def test_earlier_segment_change(self):
        stamp = self.session.fingerprint()
        with self.session.paths[0].open('a') as stream:
            stream.write('\n')
        self.assertNotEqual(stamp, self.session.fingerprint())
