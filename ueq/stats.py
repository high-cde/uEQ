"""Somma gli share accettati. Default: 0.05 xzSOL per µEQ."""

from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from pathlib import Path

from .protocol import XZSOL_PER_SHARE


def main() -> None:
    log_path = Path(os.environ.get("UEQ_LOG", "shares.jsonl"))
    raw = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("XZSOL_PER_SHARE", str(XZSOL_PER_SHARE))
    try:
        rate = float(raw)
    except ValueError:
        rate = XZSOL_PER_SHARE

    totals: dict[str, int] = defaultdict(int)
    ok_cnt: dict[str, int] = defaultdict(int)
    ko_cnt: dict[str, int] = defaultdict(int)
    if log_path.exists():
        for line in log_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            node_id = row.get("node_id") or "unknown"
            if row.get("accepted"):
                totals[node_id] += int(row.get("reward_share", 0))
                ok_cnt[node_id] += 1
            else:
                ko_cnt[node_id] += 1

    print(f"Rate: {rate} xzSOL / share")
    grand_shares = 0
    grand_xz = 0.0
    for node_id in sorted(set(totals) | set(ko_cnt)):
        shares = totals[node_id]
        reward = shares * rate
        grand_shares += shares
        grand_xz += reward
        print(
            f"node_id={node_id} | shares={shares} | xzSOL={reward:.6f} | ok={ok_cnt[node_id]} | ko={ko_cnt[node_id]}"
        )
    print(f"TOTAL | shares={grand_shares} | xzSOL={grand_xz:.6f}")


if __name__ == "__main__":
    main()
