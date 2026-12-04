"""Legge share JSON da stdin e accoda quelli validi su shares.jsonl."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from .protocol import verify_share


def main() -> None:
    log_path = Path(os.environ.get("UEQ_LOG", "shares.jsonl"))
    seen: dict[str, int] = {}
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
        result = verify_share(data, seen.get(node_id, 0))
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
