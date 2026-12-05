# Chain di test µEQ: fork di Zebra con Equihash(144,5) `ZDOS_uEQ` (testnet privata funzionante · ZDOS1.3)

Decisione di doc del 5/12/2026: preparare una testnet **privata** derivata da Zebra (Zcash Foundation), con Equihash(144,5) e personalizzazione BLAKE2b `ZDOS_uEQ`.
**Niente mainnet, niente genesis su mainnet, niente nodi pubblici, niente listing.** Gira solo su macchine proprie, in locale.

## Base
- Zebra **v7.2.0** (commit `d4f8d4c`), MIT/Apache-2.0: le licenze e le attribuzioni upstream restano. Le nostre modifiche sono di ZDOS1.3 (MIT).
- Crate `equihash` 0.3.1 (librustzcash, MIT/Apache-2.0), messo in `vendor/` tramite `[patch.crates-io]`.

## Patch (`patches/`)
| File | Cosa cambia |
| --- | --- |
| `0001-zdos-ueq-equihash-144-5.patch` | crate equihash: `is_valid_solution_personal(prefix, n, k, …)` con prefisso di 8 byte al posto di `ZcashPoW` (con `ZcashPoW` il comportamento non cambia). zebra-chain: costanti `ZDOS_N=144`, `ZDOS_K=5`, `ZDOS_PERSONAL=b"ZDOS_uEQ"`, variante `Solution::Zdos([u8;100])` (32 indici × 25 bit), `Network::is_zdos()` (testnet configurata con nome `ZdosUeqTestnet`), dimensione header per rete. zebra-state: dimensione della soluzione ZDOS. zebra-consensus: un blocco con soluzione ZDOS fuori dalla rete ZDOS, o una soluzione Zcash sulla rete ZDOS, viene rifiutato (`BlockError::WrongEquihashParams`). Test nel crate: i vettori Zcash passano ancora con `ZcashPoW` e falliscono con `ZDOS_uEQ`. |
| `0002-zdos-genesis-mining-rpc.patch` | `zdos_genesis_block()` + file `block-zdos-0.txt` (genesis minato, vedi sotto), committato all'avvio come per Regtest; `Solution::for_proposal_on(network)` (soluzione nulla da 100 byte su ZDOS) usata dalle proposte di `getblocktemplate`; `SyncStatus` considera la rete ZDOS isolata come "vicina al tip" (senza peer, altrimenti `getblocktemplate` risponde «not synced»); mempool attivo dal genesis. |

Parametri di rete (in `zebrad-zdos-testnet.toml`, testnet configurata di Zebra, quindi senza patch):
- nome `ZdosUeqTestnet`, magic `5a 44 51 31` («ZDQ1»), P2P `127.0.0.1:28233`, RPC `127.0.0.1:28232`;
- tutti gli upgrade attivi dal blocco 1 (Orchard/NU5 e NU6 dal blocco 1);
- `funding_streams = []` e `lockbox_disbursements = []`: **nessun founders reward, nessun dev fund, nessun premine**;
- coinbase trasparente non spendibile direttamente: va schermata, come in Zcash.

## Genesis e blocchi minati (5/12/2026, solo sulla box)
- **Hash genesis `ZdosUeqTestnet`**: `2d1ec530533d354bca45f816be690d33b4b9ada8647490f86ec5141f88fa64a9` (merkle `a849a957…ba888b`, nBits `0x203fffff`, nonce 7° tentativo del solver, tempo 1796430433).
- Coinbase di genesis: valore **0** su output `OP_RETURN` («ZdosUeqTestnet ZDOS1.3 genesis»), quindi non spendibile: **nessun premine, nessun founders reward**. Lo scriptSig resta la costante di Zcash (Zebra la impone).
- Blocco serializzato in `genesis-zdos.hex` (uguale a `block-zdos-0.txt` della patch 0002).
- Blocchi 1-4 minati in locale via `getblocktemplate` → solver → `submitblock`, tutti accettati da zebrad; `getblockcount = 4`, tip `2d656b5e5c47a73117fe94c143aa990ffdff540631c1d2e92ce6cc5762caa612`. I blocchi 1-4 hanno hash `0e078f4d…b312`, `28140319…ea4c`, `266f32e3…df48`, `2d656b5e…a612`. Coinbase trasparente di 6,25 coin per blocco (curva di Zcash dopo Blossom, 21 milioni totali), indirizzo di test con chiave solo sulla box. La chain di prova è effimera (`ephemeral = true`): si rifà con gli stessi comandi.
- **Emissione**: invariata, curva di Zcash (21 milioni), nessuna patch al sussidio.
- **Difficoltà**: `target_difficulty_limit` impostato a ~2^254 *solo per questa testnet privata* (il limite Zcash 2^251 richiederebbe ~16 min/blocco col solver semplice); la difficoltà poi si adatta con l'algoritmo di Zcash. Non è un parametro di sicurezza.

## Solver (`solver/`) e strumenti (`tools/`)
- `solver/eq144.c`: solver Wagner per Equihash(144,5) con personalizzazione `ZDOS_uEQ`, C puro, ~3,5 GB RAM, ~15 s per nonce (1 thread). Verificato con `solver/eqverify.py` (verificatore indipendente in Python che replica le regole di Zebra). Non è ottimizzato: serve a provare la chain, non a competere con GPU/ASIC.
- `tools/mkgenesis.py`: costruisce e mina il genesis (coinbase OP_RETURN, merkle, nonce, controllo hash ≤ target).
- `tools/mine.py`: mina N blocchi su uno zebrad locale (RPC `127.0.0.1:28232`), un solver alla volta con `nice -n 19`.

## Come riprodurre (solo su macchine proprie, locale)
```bash
cd uEQ/chain/solver && gcc -O3 -march=native -o eq144 eq144.c           # solver
# zebrad: vedi "Come compilare" (applicare 0001 e poi 0002), poi:
nice -n 10 zebrad -c ../zebrad-zdos-testnet.toml start &                 # RPC 127.0.0.1:28232, senza cookie (solo locale)
python3 ../tools/mine.py --blocks 4                                      # stampa altezza, hash, getblockcount
# per rifare un genesis diverso: python3 ../tools/mkgenesis.py --out genesis.hex  (poi aggiornare block-zdos-0.txt e genesis_hash)
```
Dopo la prova: `pkill zebrad`. Non lasciare il miner acceso.

## Cosa manca, detto onestamente
1. **Solver lento**: 1 thread CPU, ~15 s/nonce. Per una rete vera servono un solver ottimizzato o miner GPU che accettino la personalizzazione `ZDOS_uEQ` (lolMiner/GMiner per 144,5 la supportano in generale, da provare con questa stringa).
2. **Nessun peer / nessun nodo pubblico** (voluto): propagazione, seed e sincronizzazione con più nodi non provate. Il bypass «not synced» vale solo perché la rete è isolata: con più nodi va rivisto.
3. **Transazioni Orchard/Sapling** non ancora provate sulla chain (solo coinbase).
4. **Difficoltà** di partenza e `target_difficulty_limit` da fissare per una rete vera; il valore attuale è da test.
5. **Nota ASIC**: esistono ASIC per 144,5 (es. Antminer Z15). La personalizzazione cambia l'hash ma non blocca un ASIC riprogrammabile; su una rete piccola resta il rischio 51%.
6. **Compilazione completa** di Zebra con le patch: build release riuscita sulla box (circa 4 minuti dopo la cache); i test automatici completi dell'intero workspace non sono stati rieseguiti.

## Come compilare (solo su macchine proprie)
```bash
sudo apt-get install -y build-essential libclang-dev protobuf-compiler
git clone --branch v7.2.0 https://github.com/ZcashFoundation/zebra.git && cd zebra
mkdir -p vendor && curl -sL https://static.crates.io/crates/equihash/equihash-0.3.1.crate | tar xz -C vendor && mv vendor/equihash-0.3.1 vendor/equihash
git apply ../uEQ/chain/patches/0001-zdos-ueq-equihash-144-5.patch
git apply ../uEQ/chain/patches/0002-zdos-genesis-mining-rpc.patch
cargo check -p zebra-consensus            # controllo veloce
cargo build --release --bin zebrad         # 30-60 minuti, ~20 GB su disco
./target/release/zebrad -c ../uEQ/chain/zebrad-zdos-testnet.toml start   
```

## Rapporto con ZNOTE e L$D
- Fase attuale: ZNOTE (registro con àncora su Solana) usa µEQ(48,3) come share, attivo in testnet su https://x-zdos.it/launcher/znote/.
- Questa chain è il Livello 2: se arrivano miner veri, i saldi ZNOTE ancorati potrebbero migrare 1:1. Il bridge verso Solana resta lock-and-mint con autorità sul multisig di doc, senza chiavi sul server.
