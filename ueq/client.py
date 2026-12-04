"""Miner µEQ per ZNOTE (TESTNET) · ZDOS1.3 · MIT.

Gira SOLO sul tuo hardware. Mai sul VPS ZDOS, mai nel browser di altri.

    python3 -m ueq.client --token-file ~/.znote-token --own-hardware [--shares 5]

Il token è la sessione SIWS di zdos-firma (pagina /launcher/znote/ → «Token miner»).
Il server assegna node_id, ts e tick; qui si cerca il nonce. Ogni share stampato
è una riga JSON compatibile con verifier.py e con «Accredita».
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import socket
import sys
import time
import urllib.error
import urllib.request

from .protocol import DIFF_BITS, WINDOW_MS, _difficulty, build_header, solve

API = "https://x-zdos.it/launcher/znote/api"


def call(url: str, token: str, body: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method="POST" if body is not None else "GET")
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("User-Agent", "ueq-client/1")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except Exception:
            return e.code, {"error": str(e)}


def mine(job: dict, deadline: float) -> dict | None:
    target = int(job["target"])
    nonce = random.randrange(0, 2**32)
    while time.time() < deadline:
        nonce = (nonce + 1) & 0xFFFFFFFF
        header = build_header(job["node_id"], job["ts"], nonce, job["tick"])
        t0 = time.perf_counter()
        sols = solve(header)
        elapsed = max(1, round((time.perf_counter() - t0) * 1000))
        for idx in sols:
            if not _difficulty(header, idx):
                continue
            msg = header + b"".join(int(i).to_bytes(4, "little") for i in idx)
            if int.from_bytes(hashlib.blake2b(msg, digest_size=4).digest(), "big") < target:
                return {
                    "v": 1, "type": "heartbeat_share", "tick": job["tick"],
                    "elapsed_ms": min(elapsed, WINDOW_MS),
                    "proof": {"node_id": job["node_id"], "asset": "xzSOL", "proof_asset": "uEQ", "ts": job["ts"],
                              "window_ms": WINDOW_MS, "nonce": nonce, "indices": idx, "diff_bits": DIFF_BITS},
                }
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description="Miner µEQ per ZNOTE testnet (solo hardware tuo)")
    ap.add_argument("--api", default=os.environ.get("ZNOTE_API", API))
    ap.add_argument("--token", default=os.environ.get("ZNOTE_TOKEN"))
    ap.add_argument("--token-file")
    ap.add_argument("--shares", type=int, default=5)
    ap.add_argument("--own-hardware", action="store_true")
    a = ap.parse_args()
    if not a.own_hardware:
        sys.exit("Rifiuto di partire: aggiungi --own-hardware per confermare che è hardware tuo.")
    host = socket.gethostname().lower()
    if "vmi" in host or "contabo" in host or "zdos-vps" in host:
        sys.exit("Questo sembra il VPS ZDOS: qui il mining è vietato.")
    token = a.token or (open(os.path.expanduser(a.token_file)).read().strip() if a.token_file else None)
    if not token:
        sys.exit("Serve il token della sessione firma (--token-file o ZNOTE_TOKEN).")
    ok = 0
    for _ in range(a.shares):
        code, job = call(a.api + "/ueq/job", token)
        if code != 200:
            print(f"job: {code} {job.get('error')}", file=sys.stderr)
            break
        share = mine(job, time.time() + job.get("ttlSec", 120) - 5)
        if share is None:
            print("job scaduto senza share", file=sys.stderr)
            continue
        print(json.dumps(share, separators=(",", ":")), flush=True)
        code, res = call(a.api + "/ueq/submit", token, {"jobId": job["jobId"], "share": share})
        print(f"submit: {code} {json.dumps(res, ensure_ascii=False)}", file=sys.stderr)
        ok += 1 if res.get("accepted") else 0
    print(f"accettati {ok}/{a.shares}", file=sys.stderr)


if __name__ == "__main__":
    main()
