"""Test di regressione µEQ (ZDOS1.3). Avvio: python3 -m unittest discover -s tests"""

import copy
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ueq.protocol import DIFF_BITS, WINDOW_MS, build_header, first_share, solve, verify_share  # noqa: E402


def make_share(node="test-node", tick=1):
    nonce = 0
    while True:
        nonce += 1
        ts = int(time.time() * 1000)
        header = build_header(node, ts, nonce, tick)
        from ueq.protocol import _difficulty

        for idx in solve(header):
            if _difficulty(header, idx):
                return {
                    "v": 1, "type": "heartbeat_share", "tick": tick, "elapsed_ms": 10,
                    "proof": {"node_id": node, "asset": "xzSOL", "proof_asset": "uEQ", "ts": ts,
                              "window_ms": WINDOW_MS, "nonce": nonce, "indices": idx, "diff_bits": DIFF_BITS},
                }


class ProtocolTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.share = make_share()

    def test_valid(self):
        self.assertTrue(verify_share(self.share)["accepted"])

    def test_replay_tick(self):
        self.assertEqual(verify_share(self.share, last_tick=1)["reason"], "replay_or_stale_tick")

    def test_tampered_index(self):
        s = copy.deepcopy(self.share)
        s["proof"]["indices"][0] ^= 1
        self.assertFalse(verify_share(s)["accepted"])

    def test_other_node_cannot_steal(self):
        s = copy.deepcopy(self.share)
        s["proof"]["node_id"] = "thief"
        self.assertFalse(verify_share(s)["accepted"])

    def test_stale_ts(self):
        now = self.share["proof"]["ts"] + 10 * 60 * 1000
        self.assertEqual(verify_share(self.share, 0, now, 120000)["reason"], "stale_ts")
        self.assertTrue(verify_share(self.share, 0, self.share["proof"]["ts"], 120000)["accepted"])

    def test_elapsed_is_self_reported(self):
        # Documenta il limite: un worker lento può dichiarare 1 ms e passa.
        s = copy.deepcopy(self.share)
        s["elapsed_ms"] = 1
        self.assertTrue(verify_share(s)["accepted"])


if __name__ == "__main__":
    unittest.main()
