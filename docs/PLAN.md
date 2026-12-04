# µEQ / ZNOTE — piano tecnico (bozza ZDOS1.3, 5/12/2026)

Stato: **studio e test solo locali.** Nessuna mainnet, nessun genesis, nessun listing, nessun post. Nessuna promessa di rendimento: µEQ e ZNOTE in testnet non hanno valore.

## 1. Cos'è oggi il repo uEQ
- Repo `high-cde/uEQ` (ramo `main`, 13 commit dal 4/12). **Pubblico** su GitHub, non privato. Nessun file LICENSE.
- Non è un fork di zcashd/zebra/Komodo: è un **protocollo di share in Python puro** (~250 righe, nessuna dipendenza, solo `hashlib`).
- Algoritmo: **Equihash(48,3)** su BLAKE2b (digest 6 byte, senza personalizzazione stile Zcash), lista 8192 indici, soluzione 8 indici, difficoltà extra 8 bit (`BLAKE2b-32(header‖indici)[0]==0`), finestra dichiarata 48 ms. Header 128 byte con node_id, ts, nonce, tick.
- Componenti: `worker.py` (solver Wagner semplificato), `verifier.py` (stdin→`shares.jsonl`, anti-replay per tick), `stats.py` (0,05 xzSOL per share), `deploy.sh` (scp su host LAN).
- Non c'è: blockchain, blocchi, UTXO, transazioni, firme, rete P2P, privacy. È una **prova di lavoro per share**, cioè il pezzo giusto per un registro tipo ZNOTE, non una moneta L1.

### Limiti trovati (test su box)
1. `elapsed_ms` è **dichiarato dal worker**: la finestra 48 ms non è verificabile (test `test_elapsed_is_self_reported`).
2. `ts` non era confrontato con l'orologio del verifier → aggiunto controllo opzionale `UEQ_MAX_SKEW_MS` (ramo `zdos-dev`).
3. Difficoltà fissa 8 bit: in Python ~0,4 share/s su un core; un solver nativo o GPU produce centinaia/migliaia di share/s → serve **target assegnato dal server** (job con challenge) e difficoltà adattiva, come ZNOTE.
4. `node_id` libero: chiunque crea infiniti nodi → l'identità deve essere il wallet (SIWS) e i tetti giornalieri di ZNOTE.
5. Anti-replay solo in memoria: si azzera al riavvio del verifier.
6. Equihash(48,3) usa pochi KB: nessuna resistenza ASIC/GPU, va bene come "prova leggera" per ESP32/vecchi PC, non come sicurezza di una chain.

## 2. Percorso consigliato (due livelli)
**Livello 1 — subito: µEQ come share di ZNOTE (Architettura A già scelta).**
- 1 share µEQ valida = credito nel registro ZNOTE (bozza 0,05 per share, halving, tetto 20/giorno per wallet).
- Il server **assegna il job** (challenge casuale + target), verifica e accredita. Il server **non mina**. Il mining gira solo sull'hardware di chi mina (ESP32, Raspberry, vecchi PC, GPU), **mai nel browser di chi visita** il sito.
- Radice Merkle dei saldi ancorata su Solana con Memo firmato da doc da Phantom. Nessuna chiave sul server.

**Livello 2 — dopo, solo se ci sono miner reali: L1 "stile Zcash" in testnet.**
- Base: **fork di Zebra (Rust, Zcash Foundation) + Zallet** per il wallet, perché zcashd è in dismissione (l'avviso `i-am-aware-zcashd-will-be-replaced-by-zebrad-and-zallet-in-2025` è obbligatorio già nella 6.20.0). zcashd 6.x resta utile come riferimento e per testnet veloci.
- Da cambiare: magic di rete, porte, HRP indirizzi, genesis nuovo, parametri Equihash e personalizzazione BLAKE2b (`ZDOS_uEQ`), nessun funding stream/dev fee.
- Privacy: solo **Orchard** (Halo 2, nessun trusted setup) + trasparente; niente Sprout, Sapling opzionale. Memo cifrati e indirizzi unificati come Zcash (provati in regtest, vedi §5).
- Licenze: Zebra/Zcash sono MIT/Apache-2.0 → mantenere i file LICENSE e le attribuzioni upstream; le nostre parti sotto ZDOS1.3. Nessun nome personale.
- Stima onesta: settimane-mesi di lavoro, più un audit esterno prima di qualsiasi valore reale.

## 3. Parametri Equihash proposti (bozza)
| Uso | n,k | Memoria solver | Note |
| --- | --- | --- | --- |
| Share µEQ (ESP32, vecchi PC) | 48,3 (attuale) | KB | leggera, nessuna difesa ASIC, solo con target dal server |
| L1 testnet | **144,5** | ~700 MB | adatta a GPU 2-4 GB e CPU con RAM, usata da Bitcoin Gold |
| alternativa | 192,7 | ~2-3 GB | più pesante, esclude GPU vecchie |
| Zcash | 200,9 | ~150 MB | dominata da ASIC |

**Nota ASIC, onesta:** esistono ASIC (es. Antminer Z15) che minano 144,5, 192,7 e 200,9. Cambiare parametri o personalizzazione **non** garantisce resistenza ASIC. Su una chain piccola chi affitta hashrate può fare un attacco 51%. Mitigazioni: checkpoint dei blocchi ancorati su Solana firmati da doc, conferme lunghe per il bridge, tetti bassi.

## 4. Emissione (BOZZA, da decidere con doc)
- Livello 1 (ZNOTE): resta la bozza attuale: 10.000.000 max, 6 decimali, 0,05 per share, halving per metà della minabile, riserva ZDOS ≤5% bloccata, **nessun premine**, tetto 20/giorno/wallet.
- Livello 2 (L1): proposta 10.000.000 con blocco 75 s e halving ~4 anni, **nessun founders reward**, nessun premine; eventuale migrazione 1:1 dai saldi ZNOTE ancorati.
- Nomi da unificare: oggi coesistono µEQ (unità di prova), xzSOL (premio nel repo e nell'app) e ZNOTE (registro scelto da doc). Proposta: **µEQ = share, ZNOTE = moneta accreditata** (0,05 ZNOTE per µEQ), e xzSOL tolto o riservato al wrapped su Solana.

## 5. Ponte verso Solana e L$D
- Lock-and-mint: saldo bloccato nel registro/L1 → token SPL "wZNOTE" con **autorità di conio sul multisig di doc** (Squads). Nessuna chiave sul server; il server prepara solo transazioni non firmate.
- Invarianti: wrapped ≤ bloccato, pagina pubblica proof-of-reserve, tetti bassi all'inizio.
- Swap con L$D/xZDOS/$DSN: solo via pool esistenti (es. Meteora) **dopo** ok di doc; nessuna liquidità creata da agenti.

## 6. Rischi
- **51% e centralizzazione** con pochi miner; il Livello 1 è dichiaratamente centralizzato (registro ZDOS).
- **Legale UE:** l'AMLR (Reg. UE 2024/1624) vieta dal **10/7/2027** a CASP e intermediari di gestire conti anonimi e asset con anonimizzazione; MiCA richiede white paper per offerte al pubblico. Una moneta schermata rischia **delisting** dagli exchange UE e problemi di on/off-ramp. Serve parere legale prima di qualsiasi valore reale. Mantenere viewing key e transazioni trasparenti disponibili.
- **Mining nel browser** dei visitatori: senza consenso è vietato/sanzionabile e blocca gli store; va tolto dall'app.
- **Marchio** ZNOTE non ancora verificato.
- Comunicazione: nessun confronto aggressivo con altri progetti (es. Pi Network) nei testi pubblici; solo fatti verificabili (mining reale, verifica aperta, nessun premine).

## 7. Prove fatte su box (5/12/2026)
- uEQ `main`: worker|verifier → share accettate (~0,4/s in Python), 6 test unitari verdi su `zdos-dev`.
- zcashd 6.20.0 regtest (riferimento Zcash, Equihash 48,5 in regtest): 101+ blocchi minati sulla box; shield coinbase → Orchard; invio Orchard→Orchard con memo cifrato; deshield Orchard→trasparente. Mining solo sulla box, mai sulla VPS.

## 8. Decisioni per doc
1. Nomi: µEQ = share, ZNOTE = moneta, ruolo di xzSOL.
2. Ok a collegare µEQ(48,3) come algoritmo share di ZNOTE (job dal server, target adattivo).
3. Ok a togliere il mining nel browser e la corsia XMR dall'app ZPulse.
4. Livello 2: sì/no a un fork Zebra in testnet con Equihash(144,5).
5. Licenza del repo uEQ (oggi assente) e se tenerlo pubblico.
6. Creazione del multisig Squads per il bridge (lo firma doc).
7. Parere legale (AMLR/MiCA) e verifica marchio prima di valore reale.

## 9. App ZPulse e allineamento al protocollo
- La versione nuova (anteprima grok-sandbox) richiede login Grok: non ispezionabile da qui. Analizzata la versione **pubblicata** su orchid-prairie-oasis-clear.grok.me (5/12, 00:28): non contiene ancora Verifica/Accredita/jsonl, quindi è la vecchia build.
- Nella build pubblicata: Web Worker `cold.worker` con BLAKE2b gira **nel browser del visitatore** (si ferma solo se la scheda va in background); corsie µEQ, xzSOL, ZEC, $DSN, $OV, **XMR** accreditate in `localStorage`; link a `x-zdos.it/pool/` (ora 404); usa ancora $OV.
- Allineamento proposto: (a) il browser non mina: solo **Verifica** e **Accredita** di share prodotti da `worker.py`/firmware sull'hardware proprio, oppure mining nel browser solo dopo un consenso esplicito e con l'avviso "usa la tua CPU"; (b) header identico a `ueq/protocol.py` (`uEQ/48/3`, 128 byte) e vettore di test condiviso nel repo; (c) il libro valido è quello del server ZNOTE, non `localStorage` (un saldo locale si modifica dalla console); (d) togliere corsia XMR, link pool e $OV→VELVET; (e) anti-replay per wallet, non per node_id libero; (f) footer ZDOS1.3 e pagine legali.
