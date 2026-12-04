"""Legge share JSON da stdin e accoda quelli validi su shares.jsonl."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from .protocol import verify_share


def main() -> None:
    log_path = Path(os.environ.get("UEQ_LOG", "shares.jsonl"))
    seen: dict[str, int] = {}
    # UEQ_MAX_SKEW_MS: scarta share con timestamp fuori finestra (0 = disattivo).
    skew = int(os.environ.get("UEQ_MAX_SKEW_MS", "0") or 0)
    total = 0
    for line in sys.stdin:
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        if data.get("type") != "heartbeat_share":
            continue
        node_id = (data.get("proof") or {}).get("node_id") or ""
        now = int(time.time() * 1000) if skew > 0 else None
        result = verify_share(data, seen.get(node_id, 0), now, skew if skew > 0 else None)
        if result["accepted"]:
            seen[node_id] = result["tick"]
            total += 1
        result["total_shares"] = total
        out = json.dumps(result, separators=(",", ":"))
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(out + "\n")
        print(out, flush=True)


if __name__ == "__main__":
    main()
