import json
import sys
from pathlib import Path

def verify_share(
    msg: dict,
    seen_ticks: dict,
    max_window_ms: int = 48,
    expected_indices: int = 8,
) -> dict:
    proof = msg.get("proof", {})
    node_id = proof.get("node_id")
    tick = msg.get("tick")
    indices = proof.get("indices", [])
    window_ms = proof.get("window_ms", 0)
    digest = proof.get("hash", "")

    valid_window = 0 < window_ms <= max_window_ms
    valid_indices = (
        isinstance(indices, list)
        and len(indices) == expected_indices
        and all(isinstance(x, int) and 0 <= x <= 255 for x in indices)
    )
    valid_hash = isinstance(digest, str) and len(digest) >= 16
    valid_tick = isinstance(tick, int) and tick > seen_ticks.get(node_id, 0)

    accepted = bool(node_id) and valid_window and valid_indices and valid_hash and valid_tick
    if accepted:
        seen_ticks[node_id] = tick

    reason = "ok"
    if not accepted:
        if not valid_tick:
            reason = "replay_or_stale_tick"
        else:
            reason = "invalid_proof"

    return {
        "node_id": node_id,
        "tick": tick,
        "accepted": accepted,
        "reward_share": 1 if accepted else 0,
        "reason": reason,
    }


if __name__ == "__main__":
    log_path = Path("/data/data/com.termux/files/home/zdos-staging/shares.jsonl")
    seen_ticks = {}
    total_shares = 0

    for line in sys.stdin:
        line = line.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            data = json.loads(line)
        except json.DecodeError:
            continue
        if data.get("type") == "heartbeat_share":
            res = verify_share(data, seen_ticks)
            total_shares += res["accepted"]
            res["total_shares"] = total_shares
            out = json.dumps(res)
            with log_path.open("a", encoding="utf-8") as lf:
                lf.write(out + "\n")
            print(out, flush=True)
