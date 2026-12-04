import json
import os
import sys
from collections import defaultdict
from pathlib import Path

log_path = Path("/data/data/com.termux/files/home/zdos-staging/shares.jsonl")

rate_arg = sys.argv[1] if len(sys.argv) > 1 else os.getenv("XZSOL_PER_SHARE", "0.05")
try:
    xzsol_per_share = float(rate_arg)
except ValueError:
    xzsol_per_share = 0.05

totals = defaultdict(int)
ok_cnt = defaultdict(int)
ko_cnt = defaultdict(int)

if log_path.exists():
    for line in log_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        nid = row.get("node_id") or "unknown"
        if row.get("accepted"):
            totals[nid] += int(row.get("reward_share", 0))
            ok_cnt[nid] += 1
        else:
            ko_cnt[nid] += 1

print(f"Rate: {xzsol_per_share} xzSOL / share")
grand_shares = 0
grand_xzsol = 0.0

for nid in sorted(totals.keys() | ko_cnt.keys()):
    sh = totals[nid]
    reward = sh * xzsol_per_share
    grand_shares += sh
    grand_xzsol += reward
    print(f"node_id={nid} | shares={sh} | xzSOL={reward:.6f} | ok={ok_cnt[nid]} | ko={ko_cnt[nid]}")

print(f"TOTAL | shares={grand_shares} | xzSOL={grand_xzsol:.6f}")
