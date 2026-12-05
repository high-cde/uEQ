"""Verificatore indipendente Equihash(n,k) con personalizzazione BLAKE2b (ZDOS1.3, MIT).
Replica la verifica di Zebra/zcash: hash_i = BLAKE2b-(512/n*n/8)(personal=pers8||n||k)(input||nonce||le32(i/ (512/n)))[...]."""
import hashlib, struct

def hash_index(prefix_nonce: bytes, i: int, n: int, k: int, pers8: bytes) -> int:
    per = 512 // n
    out = hashlib.blake2b(prefix_nonce + struct.pack("<I", i // per), digest_size=per * n // 8,
                          person=pers8 + struct.pack("<II", n, k)).digest()
    s = (i % per) * n // 8
    return int.from_bytes(out[s:s + n // 8], "big")

def indices_from_minimal(sol: bytes, n: int, k: int):
    bl = n // (k + 1) + 1
    total = int.from_bytes(sol, "big"); nb = len(sol) * 8
    cnt = 1 << k
    assert cnt * bl == nb, "lunghezza soluzione errata"
    return [(total >> (nb - bl * (j + 1))) & ((1 << bl) - 1) for j in range(cnt)]

def verify(prefix: bytes, nonce: bytes, sol: bytes, n=144, k=5, pers8=b"ZDOS_uEQ") -> bool:
    idx = indices_from_minimal(sol, n, k)
    if len(set(idx)) != len(idx):
        return False
    pn = prefix + nonce
    rows = [(hash_index(pn, i, n, k, pers8), [i]) for i in idx]
    cb = n // (k + 1)
    for r in range(k):
        nxt = []
        for p in range(0, len(rows), 2):
            (h1, i1), (h2, i2) = rows[p], rows[p + 1]
            if i1[0] >= i2[0]:
                return False
            x = h1 ^ h2
            if (x >> (n - cb * (r + 1))) != 0:   # i primi cb*(r+1) bit devono essere zero
                return False
            nxt.append((x, i1 + i2))
        rows = nxt
    return rows[0][0] == 0

if __name__ == "__main__":
    import sys
    p, nn, s = (bytes.fromhex(a) for a in sys.argv[1:4])
    print("VALIDA" if verify(p, nn, s) else "NON VALIDA")
