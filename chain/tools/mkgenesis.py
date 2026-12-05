#!/usr/bin/env python3
"""Mina il blocco genesis di ZdosUeqTestnet (Equihash 144,5 ZDOS_uEQ) · ZDOS1.3 · MIT.
Solo sulla box di chi lo esegue. Coinbase: valore 0 su script OP_RETURN (non spendibile): nessun premine, nessun founders reward.
Uso: mkgenesis.py [--bits 203fffff] [--time <unix>] [--solver ./solver/eq144]
Scrive genesis.hex (blocco serializzato) e stampa l'hash del blocco (ordine di visualizzazione, come in zebrad.toml)."""
import argparse, hashlib, os, struct, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "solver"))
import eqverify

# scriptSig del coinbase di genesis, obbligatorio in Zebra (GENESIS_COINBASE_SCRIPT_SIG, uguale a Zcash)
GENESIS_SCRIPT_SIG = bytes.fromhex("04ffff071f0104455a6361736830623963346565663862376363343137656535303031653335303039383462366665613335363833613763616331343161303433633432303634383335643334")
OUT_SCRIPT = b"\x6a" + bytes([len(b"ZdosUeqTestnet ZDOS1.3 genesis")]) + b"ZdosUeqTestnet ZDOS1.3 genesis"   # OP_RETURN: non spendibile

def sha256d(b): return hashlib.sha256(hashlib.sha256(b).digest()).digest()

def coinbase_tx() -> bytes:
    assert len(GENESIS_SCRIPT_SIG) == 77
    return (struct.pack("<I", 1) + b"\x01" + bytes(32) + b"\xff\xff\xff\xff" + bytes([77]) + GENESIS_SCRIPT_SIG + b"\xff\xff\xff\xff"
            + b"\x01" + struct.pack("<q", 0) + bytes([len(OUT_SCRIPT)]) + OUT_SCRIPT + struct.pack("<I", 0))

def target_from_bits(bits: int) -> int:
    exp, man = bits >> 24, bits & 0x7fffff
    return man << (8 * (exp - 3))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bits", default="203fffff")
    ap.add_argument("--time", type=int, default=int(time.time()))
    ap.add_argument("--solver", default=os.path.join(os.path.dirname(__file__), "..", "solver", "eq144"))
    ap.add_argument("--out", default="genesis.hex")
    a = ap.parse_args()
    bits = int(a.bits, 16); tx = coinbase_tx(); merkle = sha256d(tx)
    prefix = struct.pack("<I", 4) + bytes(32) + merkle + bytes(32) + struct.pack("<II", a.time, bits)
    assert len(prefix) == 108
    tgt = target_from_bits(bits); start = 0
    while True:
        r = subprocess.run(["nice", "-n", "19", a.solver, prefix.hex(), str(start), "1"], capture_output=True, text=True, check=True)
        start += 1
        for line in r.stdout.split():
            pass
        for line in r.stdout.strip().splitlines():
            nonce_hex, sol_hex = line.split()
            nonce, sol = bytes.fromhex(nonce_hex), bytes.fromhex(sol_hex)
            if not eqverify.verify(prefix, nonce, sol):
                continue
            header = prefix + nonce + bytes([len(sol)]) + sol
            h = sha256d(header)
            if int.from_bytes(h, "little") <= tgt:
                block = header + b"\x01" + tx
                open(a.out, "w").write(block.hex() + "\n")
                print("GENESIS_HASH", h[::-1].hex()); print("MERKLE", merkle[::-1].hex()); print("NONCE_N", start - 1); print("TIME", a.time); print("BITS", a.bits)
                return
        print("nonce", start - 1, "nessuna soluzione sotto il bersaglio, riprovo", file=sys.stderr)

if __name__ == "__main__":
    main()
