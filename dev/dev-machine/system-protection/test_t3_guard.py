import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import t3_guard as guard


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.state = {}

    def tick(self, full=0, usage=98, status=200, high=1000, oom=0, step=30, inode=1):
        def group(psi):
            return dict(bytes=usage, limit=100, inode=inode, psi=dict(some=psi, full=psi),
                        events=dict(high=high, max=0, oom=oom, oom_kill=0))
        self.state = guard.evaluate(self.state, dict(boot='abc', status=status, ms=10,
                                    time=self.state.get('time', 1000) + step,
                                    user=group(0), agents=group(full)))
        return self.state

    def test_http_alone(self):
        for _ in range(3):
            self.tick(status=0)
        self.assertTrue(self.state['alert'])
        self.assertFalse(self.state['guard'])

    @patch('builtins.print')
    def test_hold_and_recover(self, log):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            for i in range(5):
                prev = self.state
                now = self.tick(10 if i < 3 else 0)
                guard.publish(path, prev, now)
                self.assertEqual((path / 'hold').exists(), i in (2, 3))
                if i == 2:
                    self.assertEqual(int((path / 'hold').read_text()), now['time'] + 90)
            self.assertFalse(json.loads((path / 'latest.json').read_text())['guard'])
            self.assertTrue((path / 'last-alert.json').exists())
            self.assertIn('recovered', log.call_args.args[0])

    def test_delta_and_reset(self):
        self.assertFalse(self.tick()['alert'])
        for i in range(1, 4):
            self.tick(high=1000 + 100*i)
        self.assertTrue(self.state['guard'])
        self.assertFalse(self.tick(step=100)['guard'])
        self.assertEqual(self.tick(high=5000, inode=2)['hot'], 0)
        self.assertTrue(self.tick(oom=1, inode=2)['alert'])

    def test_pressure_with_headroom(self):
        for _ in range(3):
            self.tick(20, usage=60)
        self.assertTrue(self.state['alert'])
        self.assertFalse(self.state['guard'])
