"""Nodo µEQ: stampa uno share JSON per riga quando la finestra regge."""

from __future__ import annotations

import json
import os
import sys
import time
import uuid

from .protocol import WINDOW_MS, first_share


def main() -> None:
    node_id = os.environ.get("UEQ_NODE") or uuid.uuid4().hex[:8]
    tick = 1
    nonce = 0
    print(f"nodo {node_id} · Equihash(48,3) · finestra {WINDOW_MS} ms", file=sys.stderr)
    while True:
        nonce = (nonce + 1) & 0xFFFFFFFF
        ts = int(time.time() * 1000)
        indices, elapsed = first_share(node_id, ts, nonce, tick)
        if indices is None:
            print(f"pulse {elapsed} ms senza share", file=sys.stderr)
            continue
        share = {
            "v": 1,
            "type": "heartbeat_share",
            "tick": tick,
            "elapsed_ms": elapsed,
            "proof": {
                "node_id": node_id,
                "asset": "xzSOL",
                "proof_asset": "uEQ",
                "ts": ts,
                "window_ms": WINDOW_MS,
                "nonce": nonce,
                "indices": indices,
                "diff_bits": 8,
            },
        }
        print(json.dumps(share, separators=(",", ":")), flush=True)
        tick += 1


if __name__ == "__main__":
    main()
