# Chain di test µEQ: fork di Zebra con Equihash(144,5) `ZDOS_uEQ` (BOZZA · ZDOS1.3)

Decisione di doc del 5/12/2026: preparare una testnet **privata** derivata da Zebra (Zcash Foundation), con Equihash(144,5) e personalizzazione BLAKE2b `ZDOS_uEQ`.
**Niente mainnet, niente genesis su mainnet, niente nodi pubblici, niente listing.** Gira solo su macchine proprie, in locale.

## Base
- Zebra **v7.2.0** (commit `d4f8d4c`), MIT/Apache-2.0: le licenze e le attribuzioni upstream restano. Le nostre modifiche sono di ZDOS1.3 (MIT).
- Crate `equihash` 0.3.1 (librustzcash, MIT/Apache-2.0), messo in `vendor/` tramite `[patch.crates-io]`.

## Patch (`patches/`)
| File | Cosa cambia |
| --- | --- |
| `0001-zdos-ueq-equihash-144-5.patch` | crate equihash: `is_valid_solution_personal(prefix, n, k, …)` con prefisso di 8 byte al posto di `ZcashPoW` (con `ZcashPoW` il comportamento non cambia). zebra-chain: costanti `ZDOS_N=144`, `ZDOS_K=5`, `ZDOS_PERSONAL=b"ZDOS_uEQ"`, variante `Solution::Zdos([u8;100])` (32 indici × 25 bit), `Network::is_zdos()` (testnet configurata con nome `ZdosUeqTestnet`), dimensione header per rete. zebra-state: dimensione della soluzione ZDOS. zebra-consensus: un blocco con soluzione ZDOS fuori dalla rete ZDOS, o una soluzione Zcash sulla rete ZDOS, viene rifiutato (`BlockError::WrongEquihashParams`). Test nel crate: i vettori Zcash passano ancora con `ZcashPoW` e falliscono con `ZDOS_uEQ`. |

Parametri di rete (in `zebrad-zdos-testnet.toml`, testnet configurata di Zebra, quindi senza patch):
- nome `ZdosUeqTestnet`, magic `5a 44 51 31` («ZDQ1»), P2P `127.0.0.1:28233`, RPC `127.0.0.1:28232`;
- tutti gli upgrade attivi dal blocco 1 (Orchard/NU5 e NU6 dal blocco 1);
- `funding_streams = []` e `lockbox_disbursements = []`: **nessun founders reward, nessun dev fund, nessun premine**;
- coinbase trasparente non spendibile direttamente: va schermata, come in Zcash.

## Verificato sulla box (5/12/2026)
- `git apply --check` della patch su Zebra v7.2.0 pulito: OK.
- `cargo check -p zebra-consensus` e `cargo check -p zebrad` (Rust 1.100.0): OK.
- Test del crate equihash patchato: 18 passati, di cui 2 nuovi ZDOS (i vettori Zcash passano con `ZcashPoW` e falliscono con `ZDOS_uEQ`).
- `cargo build --bin zebrad` (debug): OK. Con `zebrad-zdos-testnet.toml` il nodo parte come `ZdosUeqTestnet` (magic `5a445131`, solo 127.0.0.1, senza peer) e aspetta il genesis. Prova fatta con un genesis_hash di prova.
- Non ancora: genesis, mining di blocchi 144,5, transazioni Orchard su questa rete.

## Cosa manca, detto onestamente
1. **Genesis**: Zebra non crea il genesis da solo, lo riceve dai peer oppure lo ha nel codice (come per Regtest). Va minato un blocco genesis con Equihash(144,5) `ZDOS_uEQ` e messo nel codice (patch 0002, da fare), poi il suo hash va scritto in `genesis_hash`.
2. **Solver 144,5**: il miner interno di Zebra supporta solo 200,9 (`tromp::solve_200_9`). Per minare servono un solver C parametrico (tromp/equihash compilato con `-DWN=144 -DWK=5` e personalizzazione `ZDOS_uEQ`) oppure un miner GPU che accetta una personalizzazione diversa (lolMiner/GMiner per 144,5) tramite `getblocktemplate`. Va scelto e provato.
3. **Emissione**: la patch tiene la curva di Zcash (sussidio e halving). La bozza di 10 milioni (vedi `docs/PLAN.md`) richiede una patch 0003 a `subsidy.rs`, solo dopo l'ok di doc sui numeri.
4. `Solution::for_proposal()` usa ancora la dimensione Zcash: da adattare per `getblocktemplate` in modalità proposta.
5. **Nota ASIC**: esistono ASIC per 144,5 (es. Antminer Z15). La personalizzazione cambia l'hash ma non blocca un ASIC riprogrammabile. Su una rete piccola resta il rischio di attacco 51%.

## Come compilare (solo su macchine proprie)
```bash
sudo apt-get install -y build-essential libclang-dev protobuf-compiler
git clone --branch v7.2.0 https://github.com/ZcashFoundation/zebra.git && cd zebra
mkdir -p vendor && curl -sL https://static.crates.io/crates/equihash/equihash-0.3.1.crate | tar xz -C vendor && mv vendor/equihash-0.3.1 vendor/equihash
git apply ../uEQ/chain/patches/0001-zdos-ueq-equihash-144-5.patch
cargo check -p zebra-consensus            # controllo veloce
cargo build --release --bin zebrad         # 30-60 minuti, ~20 GB su disco
./target/release/zebrad -c ../uEQ/chain/zebrad-zdos-testnet.toml start   # dopo il genesis (passo 1)
```

## Rapporto con ZNOTE e L$D
- Fase attuale: ZNOTE (registro con àncora su Solana) usa µEQ(48,3) come share, attivo in testnet su https://x-zdos.it/launcher/znote/.
- Questa chain è il Livello 2: se arrivano miner veri, i saldi ZNOTE ancorati potrebbero migrare 1:1. Il bridge verso Solana resta lock-and-mint con autorità sul multisig di doc, senza chiavi sul server.
