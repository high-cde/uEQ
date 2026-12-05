// eq144 · solver Equihash(144,5) con personalizzazione BLAKE2b "ZDOS_uEQ" · ZDOS1.3 · MIT
// Algoritmo di Wagner (generalized birthday), scritto da zero per la testnet privata ZdosUeqTestnet.
// NON è tromp: è semplice e usa circa 3,5 GB di RAM e un solo thread per nonce.
// Gira solo sul proprio hardware (mai sul VPS ZDOS).
//
// Uso: eq144 <prefisso-header-108-byte-hex> <nonce-iniziale-u64> <quanti-nonce> [personalizzazione-8-caratteri]
// Uscita (una riga per soluzione): <nonce-32-byte-hex> <soluzione-100-byte-hex>
// Il nonce a 32 byte = u64 little-endian nei primi 8 byte + 24 byte a zero.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define N_BITS 144
#define K_ROUNDS 5
#define COLL 24
#define IDX_BITS 25
#define NIDX (1u << IDX_BITS)       // 2^25 foglie
#define PROOF 32
#define CAPN (NIDX + NIDX / 8)

static const uint64_t IV[8] = {0x6a09e667f3bcc908ULL, 0xbb67ae8584caa73bULL, 0x3c6ef372fe94f82bULL, 0xa54ff53a5f1d36f1ULL,
                               0x510e527fade682d1ULL, 0x9b05688c2b3e6c1fULL, 0x1f83d9abfb41bd6bULL, 0x5be0cd19137e2179ULL};
static const uint8_t SIGMA[12][16] = {
    {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15}, {14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3},
    {11, 8, 12, 0, 5, 2, 15, 13, 10, 14, 3, 6, 7, 1, 9, 4}, {7, 9, 3, 1, 13, 12, 11, 14, 2, 6, 5, 10, 4, 0, 15, 8},
    {9, 0, 5, 7, 2, 4, 10, 15, 14, 1, 11, 12, 6, 8, 3, 13}, {2, 12, 6, 10, 0, 11, 8, 3, 4, 13, 7, 5, 15, 14, 1, 9},
    {12, 5, 1, 15, 14, 13, 4, 10, 0, 7, 6, 3, 9, 2, 8, 11}, {13, 11, 7, 14, 12, 1, 3, 9, 5, 0, 15, 4, 8, 6, 2, 10},
    {6, 15, 14, 9, 11, 3, 0, 8, 12, 2, 13, 7, 1, 4, 10, 5}, {10, 2, 8, 4, 7, 6, 1, 5, 15, 11, 9, 14, 3, 12, 13, 0},
    {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15}, {14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3}};

#define ROTR(x, n) (((x) >> (n)) | ((x) << (64 - (n))))
#define G(a, b, c, d, x, y) do { v[a] += v[b] + (x); v[d] = ROTR(v[d] ^ v[a], 32); v[c] += v[d]; v[b] = ROTR(v[b] ^ v[c], 24); \
    v[a] += v[b] + (y); v[d] = ROTR(v[d] ^ v[a], 16); v[c] += v[d]; v[b] = ROTR(v[b] ^ v[c], 63); } while (0)

static void compress(uint64_t h[8], const uint64_t m[16], uint64_t t, int last) {
    uint64_t v[16];
    for (int i = 0; i < 8; i++) { v[i] = h[i]; v[i + 8] = IV[i]; }
    v[12] ^= t; // t0 (t1 = 0)
    if (last) v[14] = ~v[14];
    for (int r = 0; r < 12; r++) {
        const uint8_t *s = SIGMA[r];
        G(0, 4, 8, 12, m[s[0]], m[s[1]]); G(1, 5, 9, 13, m[s[2]], m[s[3]]);
        G(2, 6, 10, 14, m[s[4]], m[s[5]]); G(3, 7, 11, 15, m[s[6]], m[s[7]]);
        G(0, 5, 10, 15, m[s[8]], m[s[9]]); G(1, 6, 11, 12, m[s[10]], m[s[11]]);
        G(2, 7, 8, 13, m[s[12]], m[s[13]]); G(3, 4, 9, 14, m[s[14]], m[s[15]]);
    }
    for (int i = 0; i < 8; i++) h[i] ^= v[i] ^ v[i + 8];
}
static uint64_t ld64(const uint8_t *p) { uint64_t x = 0; for (int i = 7; i >= 0; i--) x = (x << 8) | p[i]; return x; }

typedef struct { uint64_t a, b; uint32_t c, pad; } ent;   // 160 bit allineati a sinistra
typedef struct { uint32_t x, y; } ref;

static ent *T[2];
static ref *R[K_ROUNDS];      // R[r][j] = coppia in T_{r-1} che ha generato la voce j di T_r (r = 1..4)
static uint32_t *perm, *cnt;
static uint64_t counts[K_ROUNDS + 1];

static void hash_leaf(const uint64_t base[8], const uint8_t tail12[12], uint32_t j, uint8_t out[64]) {
    uint8_t blk[128] = {0};
    memcpy(blk, tail12, 12);
    blk[12] = j; blk[13] = j >> 8; blk[14] = j >> 16; blk[15] = j >> 24;
    uint64_t m[16], h[8];
    for (int i = 0; i < 16; i++) m[i] = ld64(blk + 8 * i);
    memcpy(h, base, sizeof h);
    compress(h, m, 144, 1);
    for (int i = 0; i < 8; i++) for (int k = 0; k < 8; k++) out[8 * i + k] = (uint8_t)(h[i] >> (8 * k));
}

static int expand(int r, uint32_t j, uint32_t *out) {          // restituisce il numero di indici scritti
    if (r == 0) { out[0] = j; return 1; }
    uint32_t l[PROOF], rr[PROOF];
    int nl = expand(r - 1, R[r][j].x, l), nr = expand(r - 1, R[r][j].y, rr);
    if (l[0] < rr[0]) { memcpy(out, l, nl * 4); memcpy(out + nl, rr, nr * 4); }
    else { memcpy(out, rr, nr * 4); memcpy(out + nr, l, nl * 4); }
    return nl + nr;
}
static int cmpu(const void *a, const void *b) { uint32_t x = *(const uint32_t *)a, y = *(const uint32_t *)b; return x < y ? -1 : x > y; }

static int print_solution(const uint8_t nonce[32], const uint32_t idx[PROOF]) {
    uint32_t s[PROOF]; memcpy(s, idx, sizeof s); qsort(s, PROOF, 4, cmpu);
    for (int i = 1; i < PROOF; i++) if (s[i] == s[i - 1]) return 0;      // indici ripetuti: scarta
    uint8_t enc[100] = {0};
    int bit = 0;
    for (int i = 0; i < PROOF; i++) for (int b = IDX_BITS - 1; b >= 0; b--, bit++)
        if ((idx[i] >> b) & 1) enc[bit >> 3] |= 0x80 >> (bit & 7);
    for (int i = 0; i < 32; i++) printf("%02x", nonce[i]);
    putchar(' ');
    for (int i = 0; i < 100; i++) printf("%02x", enc[i]);
    putchar('\n'); fflush(stdout);
    return 1;
}

static int solve(const uint8_t prefix[108], const uint8_t nonce[32], const uint8_t pers8[8]) {
    // stato BLAKE2b dopo il primo blocco di 128 byte (108 + 20 byte di nonce)
    uint64_t base[8]; memcpy(base, IV, sizeof base);
    uint8_t param[64] = {0};
    param[0] = 54; param[2] = 1; param[3] = 1;
    memcpy(param + 48, pers8, 8);
    param[56] = N_BITS; param[60] = K_ROUNDS;
    for (int i = 0; i < 8; i++) base[i] ^= ld64(param + 8 * i);
    uint8_t first[128]; memcpy(first, prefix, 108); memcpy(first + 108, nonce, 20);
    uint64_t m[16]; for (int i = 0; i < 16; i++) m[i] = ld64(first + 8 * i);
    compress(base, m, 128, 0);
    // T_0
    ent *src = T[0], *dst = T[1];
    uint32_t n = 0;
    for (uint32_t j = 0; n < NIDX; j++) {
        uint8_t o[64]; hash_leaf(base, nonce + 20, j, o);
        for (int s = 0; s < 3 && n < NIDX; s++, n++) {
            const uint8_t *p = o + 18 * s; ent e = {0};
            for (int i = 0; i < 8; i++) e.a = (e.a << 8) | p[i];
            for (int i = 8; i < 16; i++) e.b = (e.b << 8) | p[i];
            e.c = ((uint32_t)p[16] << 24) | ((uint32_t)p[17] << 16);
            src[n] = e;
        }
    }
    uint32_t nsrc = NIDX;
    for (int r = 0; r < K_ROUNDS; r++) {
        memset(cnt, 0, ((1u << COLL) + 1) * 4);
        for (uint32_t i = 0; i < nsrc; i++) cnt[(src[i].a >> 40) + 1]++;
        for (uint32_t k = 0; k < (1u << COLL); k++) cnt[k + 1] += cnt[k];
        { uint32_t *pos = (uint32_t *)malloc(((1u << COLL) + 1) * 4); memcpy(pos, cnt, ((1u << COLL) + 1) * 4);
          for (uint32_t i = 0; i < nsrc; i++) perm[pos[src[i].a >> 40]++] = i; free(pos); }
        uint32_t nd = 0; int last = (r == K_ROUNDS - 1);
        for (uint32_t k = 0; k < (1u << COLL); k++) {
            uint32_t lo = cnt[k], hi = cnt[k + 1], m2 = hi - lo;
            if (m2 < 2) continue;
            if (m2 > 40) { hi = lo + 40; }
            for (uint32_t x = lo; x < hi; x++) for (uint32_t y = x + 1; y < hi; y++) {
                const ent *A = &src[perm[x]], *B = &src[perm[y]];
                uint64_t xa = A->a ^ B->a, xb = A->b ^ B->b; uint32_t xc = A->c ^ B->c;
                if (last) {
                    if (xa || xb || xc) continue;                 // ultimo giro: collisione sugli ultimi 48 bit
                    uint32_t l[PROOF], rr[PROOF];
                    int nl = expand(r, perm[x], l), nr = expand(r, perm[y], rr);
                    uint32_t all[PROOF];
                    if (l[0] < rr[0]) { memcpy(all, l, nl * 4); memcpy(all + nl, rr, nr * 4); } else { memcpy(all, rr, nr * 4); memcpy(all + nr, l, nl * 4); }
                    counts[r + 1] += print_solution(nonce, all);
                    continue;
                }
                if (nd >= CAPN) continue;
                ent e; e.a = (xa << 24) | (xb >> 40); e.b = (xb << 24) | ((uint64_t)xc >> 8); e.c = xc << 24; e.pad = 0;
                dst[nd] = e; R[r + 1][nd].x = perm[x]; R[r + 1][nd].y = perm[y]; nd++;
            }
        }
        counts[r + 1] += last ? 0 : nd;
        if (last) break;
        nsrc = nd; ent *t = src; src = dst; dst = t;
    }
    return 0;
}

static int hexv(char c) { return c <= '9' ? c - '0' : (c | 32) - 'a' + 10; }
int main(int argc, char **argv) {
    if (argc < 4 || strlen(argv[1]) != 216) { fprintf(stderr, "uso: %s <prefisso-header-108B-hex> <nonce0-u64> <n-nonce> [pers8]\n", argv[0]); return 2; }
    uint8_t prefix[108]; for (int i = 0; i < 108; i++) prefix[i] = hexv(argv[1][2 * i]) * 16 + hexv(argv[1][2 * i + 1]);
    uint64_t n0 = strtoull(argv[2], 0, 10), cntn = strtoull(argv[3], 0, 10);
    uint8_t pers[8] = {'Z', 'D', 'O', 'S', '_', 'u', 'E', 'Q'};
    if (argc > 4) { if (strlen(argv[4]) != 8) { fprintf(stderr, "pers8 deve avere 8 caratteri\n"); return 2; } memcpy(pers, argv[4], 8); }
    T[0] = malloc(sizeof(ent) * (size_t)CAPN); T[1] = malloc(sizeof(ent) * (size_t)CAPN);
    for (int r = 1; r < K_ROUNDS; r++) R[r] = malloc(sizeof(ref) * (size_t)CAPN);
    perm = malloc(4 * (size_t)CAPN); cnt = malloc(4 * (((size_t)1 << COLL) + 1));
    if (!T[0] || !T[1] || !perm || !cnt) { fprintf(stderr, "memoria insufficiente\n"); return 3; }
    for (uint64_t i = 0; i < cntn; i++) {
        uint8_t nonce[32] = {0}; uint64_t v = n0 + i; for (int k = 0; k < 8; k++) nonce[k] = v >> (8 * k);
        solve(prefix, nonce, pers);
        fprintf(stderr, "nonce %llu: T1=%llu T2=%llu T3=%llu T4=%llu soluzioni=%llu\n", (unsigned long long)v,
                (unsigned long long)counts[1], (unsigned long long)counts[2], (unsigned long long)counts[3], (unsigned long long)counts[4], (unsigned long long)counts[5]);
        memset(counts, 0, sizeof counts);
    }
    return 0;
}
