#!/usr/bin/env python3
"""Mina N blocchi su zebrad ZdosUeqTestnet via getblocktemplate/submitblock · ZDOS1.3 · MIT.
Solo locale (RPC 127.0.0.1). CPU limitata: solver lanciato con nice -n 19, un processo per volta.
Uso: mine.py --blocks 5 [--rpc http://127.0.0.1:28232] [--solver ../solver/eq144]"""
import argparse, hashlib, json, os, struct, subprocess, sys, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "solver"))
import eqverify

def rpc(url, method, params=None):
    req = urllib.request.Request(url, json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or []}).encode(), {"content-type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=60))
    if r.get("error"): raise RuntimeError(r["error"])
    return r["result"]

def sha256d(b): return hashlib.sha256(hashlib.sha256(b).digest()).digest()
def rev(h): return bytes.fromhex(h)[::-1]
def cs(n): return bytes([n]) if n < 253 else b"\xfd" + struct.pack("<H", n)

def mine_one(url, solver):
    t = rpc(url, "getblocktemplate")
    prefix = (struct.pack("<I", t["version"]) + rev(t["previousblockhash"]) + rev(t["defaultroots"]["merkleroot"])
              + rev(t["defaultroots"]["blockcommitmentshash"]) + struct.pack("<I", t["curtime"]) + rev(t["bits"]))
    assert len(prefix) == 108
    target = int(t["target"], 16); start = 0
    while True:
        out = subprocess.run(["nice", "-n", "19", solver, prefix.hex(), str(start), "1"], capture_output=True, text=True, check=True).stdout
        start += 1
        for line in out.strip().splitlines():
            n_hex, s_hex = line.split(); nonce, sol = bytes.fromhex(n_hex), bytes.fromhex(s_hex)
            if not eqverify.verify(prefix, nonce, sol): continue
            header = prefix + nonce + cs(len(sol)) + sol
            if int.from_bytes(sha256d(header), "little") <= target:
                txs = [t["coinbasetxn"]["data"]] + [x["data"] for x in t["transactions"]]
                block = header + cs(len(txs)) + b"".join(bytes.fromhex(x) for x in txs)
                return t["height"], sha256d(header)[::-1].hex(), rpc(url, "submitblock", [block.hex()])

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--blocks", type=int, default=3)
    ap.add_argument("--rpc", default="http://127.0.0.1:28232"); ap.add_argument("--solver", default=os.path.join(os.path.dirname(__file__), "..", "solver", "eq144"))
    a = ap.parse_args()
    for _ in range(a.blocks):
        h, hh, res = mine_one(a.rpc, a.solver)
        print(f"altezza {h} hash {hh} submitblock={res}", flush=True)
    print("getblockcount =", rpc(a.rpc, "getblockcount"), "best =", rpc(a.rpc, "getbestblockhash"))
