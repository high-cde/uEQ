import json
from collections import defaultdict
from pathlib import Path

log_path = Path("/data/data/com.termux/files/home/zdos-staging/shares.jsonl")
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

for nid in sorted(totals.keys() | ko_cnt.keys()):
    print(f"node_id={nid} | shares={totals[nid]} | ok={ok_cnt[nid]} | ko={ko_cnt[nid]}")
