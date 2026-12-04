import hashlib
import json
import time
import uuid

NODE_ID = str(uuid.uuid4())[:8]
ASSET = "xzSOL"
PROOF_ASSET = "uEQ"

def make_proof(window_ms: int = 48, indices_count: int = 8) -> dict:
    ts = round(time.time(), 3)
    raw = f"{NODE_ID}:{ASSET}:{PROOF_ASSET}:{window_ms}:{ts}".encode("utf-8")
    digest = hashlib.blake2b(raw, digest_size=32).hexdigest()
    indices = [int(digest[i:i+2], 16) for i in range(0, indices_count * 2, 2)]
    return {
        "node_id": NODE_ID,
        "asset": ASSET,
        "proof_asset": PROOF_ASSET,
        "ts": ts,
        "window_ms": window_ms,
        "indices": indices,
        "hash": digest[:16],
    }

if __name__ == "__main__":
    print(f"Avvio worker {NODE_ID} ({ASSET} / {PROOF_ASSET}) — Ctrl+C per fermare")
    tick = 0
    while True:
        tick += 1
        proof = make_proof(window_ms=48, indices_count=8)
        payload = {"type": "heartbeat_share", "tick": tick, "proof": proof}
        print(json.dumps(payload), flush=True)
        time.sleep(5)
