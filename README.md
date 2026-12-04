# µEQ — ZPulse staging

Moneta di prova dell'ecosistema ZDOS. Non è un asset su mainnet: è il protocollo di share, verificabile in locale.

- **µEQ** è la prova. Un share accettato vale 1 µEQ.
- **xzSOL** è il premio di rete: `0.05` xzSOL per µEQ.
- Algoritmo: **Equihash(48, 3)** su **BLAKE2b-48**, lista di `8192` indici, soluzione di **8 indici**, finestra di **48 ms**, difficoltà **8 bit**.

Il vecchio staging confrontava solo un taglio di BLAKE2b, che il worker poteva falsificare da solo. Ora il verifier ricostruisce l'header e controlla le collisioni XOR a ogni round.

## Nodo

```bash
python3 worker.py
python3 worker.py | python3 verifier.py
python3 stats.py
```

`UEQ_NODE` fissa l'id. `UEQ_LOG` sposta `shares.jsonl` (default: la directory corrente). Uno share fuori dai 48 ms viene scartato con `window_exceeded`.

## Mining su ZNOTE (testnet)

µEQ è l'algoritmo di mining di ZNOTE. Il server assegna `node_id`, `ts` e `tick`, il miner cerca il nonce sul **proprio hardware**:

```bash
python3 -m ueq.client --token-file ~/.znote-token --shares 5 --own-hardware
```

Il token è la sessione firma (SIWS) da https://x-zdos.it/launcher/znote/. Mai mining sul server ZDOS né nel browser dei visitatori.

## Deploy

```bash
./deploy.sh [host] [user] [dir]
```

Default invariati: `kali@192.168.1.211:~/zdos-staging`.

## Header (128 byte)

| offset | campo |
| --- | --- |
| 0 | `uEQ/48/3` |
| 8 | `48` uint32 LE |
| 12 | `3` uint32 LE |
| 16 | node id, 32 byte |
| 48 | `xzSOL` |
| 56 | `uEQ` |
| 64 | timestamp ms, uint64 LE |
| 72 | finestra `48` |
| 76 | nonce uint32 LE |
| 80 | tick uint32 LE |

`H(i) = BLAKE2b-48(header ‖ uint32le(i))`. La difficoltà è il primo byte di `BLAKE2b-32(header ‖ indici)` a zero.

## Licenza

MIT, © 2026 ZDOS1.3. Vedi `LICENSE`.
