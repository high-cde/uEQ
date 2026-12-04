import hashlib
import json
import sys
from pathlib import Path


def expected_proof(proof: dict, indices_count: int = 8):
    node_id = proof.get("node_id", "")
    asset = proof.get("asset", "xzSOL")
    proof_asset = proof.get("proof_asset", "uEQ")
    window_ms = proof.get("window_ms", 0)
    ts = proof.get("ts", "")
    raw = f"{node_id}:{asset}:{proof_asset}:{window_ms}:{ts}".encode("utf-8")
    digest = hashlib.blake2b(raw, digest_size=32).hexdigest()
    indices = [int(digest[i:i+2], 16) for i in range(0, indices_count * 2, 2)]
    return digest[:16], indices


def verify_share(msg: dict, seen_ticks: dict, max_window_ms: int = 48, expected_indices: int = 8) -> dict:
    proof = msg.get("proof", {})
    node_id = proof.get("node_id")
    tick = msg.get("tick")
    indices = proof.get("indices", [])
    window_ms = proof.get("window_ms", 0)
    digest = proof.get("hash", "")

    valid_window = isinstance(window_ms, int) and 0 < window_ms <= max_window_ms
    valid_tick = isinstance(tick, int) and tick > seen_ticks.get(node_id, 0)
    exp_hash, exp_idx = expected_proof(proof, expected_indices)
    valid_indices = isinstance(indices, list) and len(indices) == expected_indices and indices == exp_idx
    valid_hash = isinstance(digest, str) and digest == exp_hash

    accepted = bool(node_id) and valid_window and valid_indices and valid_hash and valid_tick
    if accepted:
        seen_ticks[node_id] = tick

    if not accepted:
        reason = "replay_or_stale_tick" if not valid_tick else ("window_exceeded" if not valid_window else "blake2b_mismatch")
    else:
        reason = "ok"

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
        except json.JSONDecodeError:
            continue
        if data.get("type") == "heartbeat_share":
            res = verify_share(data, seen_ticks)
            total_shares += res["reward_share"]
            res["total_shares"] = total_shares
            out = json.dumps(res)
            with log_path.open("a", encoding="utf-8") as lf:
                lf.write(out + "\n")
            print(out, flush=True)
