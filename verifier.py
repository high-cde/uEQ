import json
import sys


def verify_share(msg: dict, max_window_ms: int = 48, expected_indices: int = 8) -> dict:
    proof = msg.get("proof", {})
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

    accepted = valid_window and valid_indices and valid_hash
    return {
        "node_id": proof.get("node_id"),
        "tick": msg.get("tick"),
        "accepted": accepted,
        "reward_share": 1 if accepted else 0,
        "reason": "ok" if accepted else "invalid_proof",
    }


if __name__ == "__main__":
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
            res = verify_share(data)
            total_shares += res["reward_share"]
            res["total_shares"] = total_shares
            print(json.dumps(res), flush=True)
