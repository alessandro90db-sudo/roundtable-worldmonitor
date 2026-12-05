# Correggere il target piccolo, un passo alla volta

Domanda: con tutti i dati e gli studi fatti, si può correggere il metodo del target piccolo fino a farlo guadagnare? Le correzioni vengono dagli studi precedenti e sono state fissate prima di guardare i risultati, aggiunte una sopra l'altra:

1. **solo a favore del trend** (segnale dell'EA TrendPortfolio): le perdite grandi venivano dalle operazioni contro il trend (`results/allerta.md`);
2. **lasciare correre i guadagni:** niente target, stop a 100 pip che segue il prezzo. È il contrario del target piccolo: perdita piccola, guadagno libero;
3. **un'operazione alla volta:** meno operazioni, meno costi.

Una correzione funziona solo se guadagna in tutti e tre i periodi: 2021-2023, 2024-2026 e XAUUSDT (dal 15/12/2025, i dati più realistici). Oro, 0,01 lotti, costo 0,20 $ per operazione. Codice: `research/correzioni.py`.

## In breve

- **Nessuna versione guadagna in tutti e tre i periodi**, nemmeno le 5 varianti della prova di solidità.
- **Con le tre correzioni si perde molto meno:** -1.597 $ nel 2021-2023, +1.140 $ nel 2024-2026, +421 $ su XAUUSDT (EA attuale: -545 $ nel 2021-2023, -5.102 $ nel 2024-2026, -2.612 $ su XAUUSDT). Guadagna solo nel 2025 e nel 2026; perde nel 2021, 2022, 2023 e nel 2024.
- **Nel 2021-2023, con l'oro senza una direzione chiara, perdono tutte.** Un metodo che segue il trend guadagna con i grandi movimenti e perde quando il prezzo va su e giù.
- **La versione più semplice fa meglio:** tenere sempre 0,01 lotti nella direzione del trend, senza target né stop: -141 $ nel 2021-2023, +2.662 $ nel 2024-2026, +584 $ su XAUUSDT. Batte la versione corretta in tutti e tre i periodi, ma anche lei perde un po' nel 2021-2023. È quello che fa l'EA TrendPortfolio, che in più usa molti mercati insieme e regola i lotti con la volatilità.
- **Il 9 su 10 non si può tenere.** Corretto, il metodo vince il 37% delle operazioni: le vincenti portano in media +10,22 $, le perdenti costano -5,82 $ (2024-2026). È il contrario di prima.
- Per confronto, tenere l'oro sempre comprato: +251 $ nel 2021-2023, +1.614 $ nel 2024-2026, -667 $ su XAUUSDT.

![La curva corretta](correzioni.png)

## Tutti i risultati

Risultati in $ per 0,01 lotti. Dalla colonna "Operazioni l'anno" in poi i numeri sono del 2024-2026.

| Regola | 2021-2023 | 2024-2026 | XAUUSDT | Operazioni l'anno | Vincenti | Media vincenti | Media perdenti | Peggiore operazione | Calo massimo del conto | Aperte insieme (max) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0. EA attuale (direzione casuale, target 12 pip, chiusura sul rimbalzo) | -545 | -5.102 | -2.612 | 6.003 | 89% | +1,03 | -10,69 | -572 | -6.277 | 20 |
| 1. + solo a favore del trend | -1.344 | -1.124 | -1.238 | 5.206 | 90% | +1,04 | -9,61 | -223 | -3.277 | 22 |
| 2. + lasciare correre i guadagni (stop che segue il prezzo a 100 pip, niente target) | -4.673 | +3.073 | -70 | 5.206 | 37% | +10,11 | -5,70 | -79 | -4.234 | 92 |
| 3. + un'operazione alla volta | -1.597 | +1.140 | +421 | 2.108 | 37% | +10,22 | -5,82 | -31 | -1.360 | 1 |
| Un'operazione alla volta, stop che segue il prezzo a 50 pip | -1.485 | +1.214 | +849 | 3.806 | 37% | +5,36 | -3,03 | -29 | -1.515 | 1 |
| Un'operazione alla volta, stop che segue il prezzo a 200 pip | -878 | +2.525 | +398 | 845 | 39% | +21,25 | -11,94 | -74 | -788 | 1 |
| Un'operazione alla volta, stop 50 pip e target 150 pip | -1.259 | +727 | -123 | 2.240 | 26% | +15,06 | -5,24 | -74 | -920 | 1 |
| Un'operazione alla volta, stop 100 pip e target 300 pip | -827 | +2.479 | +78 | 1.021 | 27% | +30,31 | -10,27 | -74 | -1.193 | 1 |
| Un'operazione alla volta, stop 200 pip e target 600 pip | -672 | +3.245 | +383 | 356 | 29% | +60,56 | -20,41 | -71 | -1.141 | 1 |
| Riferimento: tenere sempre 0,01 lotti nella direzione del trend | -141 | +2.662 | +584 | | | | | | -1.193 | 1 |
| Riferimento: tenere sempre 0,01 lotti comprati | +251 | +1.614 | -667 | | | | | | -2.118 | 1 |

## Anno per anno

| Regola | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|
| 0. EA attuale (direzione casuale, target 12 pip, chiusura sul rimbalzo) | +1.001 | -780 | -766 | +1.245 | -3.686 | -2.660 |
| 1. + solo a favore del trend | +523 | -534 | -1.333 | +1.739 | -1.510 | -1.352 |
| 2. + lasciare correre i guadagni (stop che segue il prezzo a 100 pip, niente target) | -3.207 | +1.248 | -2.715 | -3.424 | +6.416 | +81 |
| 3. + un'operazione alla volta | -412 | -582 | -603 | -1.252 | +1.861 | +531 |
| Un'operazione alla volta, stop che segue il prezzo a 50 pip | -551 | -398 | -537 | -1.400 | +1.639 | +975 |
| Un'operazione alla volta, stop che segue il prezzo a 200 pip | -200 | -386 | -292 | +5 | +2.135 | +385 |
| Un'operazione alla volta, stop 50 pip e target 150 pip | -367 | -506 | -386 | -483 | +1.304 | -93 |
| Un'operazione alla volta, stop 100 pip e target 300 pip | -150 | -415 | -261 | +282 | +2.124 | +73 |
| Un'operazione alla volta, stop 200 pip e target 600 pip | -303 | -136 | -233 | +831 | +2.147 | +267 |
| Riferimento: tenere sempre 0,01 lotti nella direzione del trend | -131 | +24 | -34 | +512 | +1.588 | +563 |
| Riferimento: tenere sempre 0,01 lotti comprati | +55 | -13 | +208 | +600 | +1.702 | -688 |

## Cosa significa

- Sul totale 2021-2026 ogni correzione perde meno della precedente (-5.647 $, -2.468 $, -1.600 $, -457 $), ma solo tenere la posizione nella direzione del trend guadagna (+2.521 $). Il metodo corretto è diventato un sistema che segue il trend: guadagna con i grandi movimenti e perde quando il prezzo va su e giù.
- Lasciare correre i guadagni con un'operazione ogni ora (correzione 2) accumula fino a 92 operazioni aperte insieme: -4.673 $ nel 2021-2023, +3.073 $ nel 2024-2026, -70 $ su XAUUSDT. Troppo rischio; un'operazione alla volta lo riduce.
- **Uscire presto costa.** Con stop e target grandi (200/600 pip) il risultato è migliore che con stop e target piccoli (50/150) in tutti e tre i periodi (-672 $ nel 2021-2023, +3.245 $ nel 2024-2026, +383 $ su XAUUSDT, contro -1.259 $ nel 2021-2023, +727 $ nel 2024-2026, -123 $ su XAUUSDT). Uno stop vicino esce troppo presto e paga i costi molte volte (correzione 3: circa 2.108 operazioni l'anno).
- In pratica la correzione che funziona meglio nei nostri dati è seguire il trend tenendo la posizione: l'EA TrendPortfolio, già in prova sul conto demo. Anche lì ci sono mesi e anni negativi.

## Dettagli

- Periodo: dal 15/08/2021 (serve un anno di storia per il segnale del trend) al 30/11/2026. 2021-2023 = 2,4 anni, 2024-2026 = 2,9 anni, XAUUSDT = 1,0 anni. L'oro è passato da 1.772 a 3.637 $.
- Trend: media dei segni dei rendimenti a 20, 60, 120 e 250 giorni, con le chiusure fino al giorno prima (giorno di borsa dalle 17 alle 17 di New York). Con il segnale a zero non si entra.
- Stop che segue il prezzo: parte a 100 pip dal prezzo di entrata e si sposta con il prezzo migliore raggiunto, mai indietro. Stop e target sono eseguiti al loro livello, nei gap al primo prezzo.
- Un'operazione alla volta: la successiva si apre all'inizio della prima ora dopo la chiusura, se il trend non è zero.
- Le operazioni sono contate nel periodo in cui si aprono; i riferimenti, che tengono sempre la posizione, con la variazione del conto in ogni periodo.
- EA attuale: nella tabella la media esatta di buy e sell di ogni ora; nel grafico e nel calo massimo una sequenza casuale fissa di buy e sell.
- **Swap esclusi.** Tenendo la posizione nella direzione del trend si pagano circa 300 notti di swap l'anno (con la correzione 3 circa 234): con uno swap di esempio di 0,30 $ a notte per 0,01 lotti sono circa 90 $ l'anno in meno. Lo swap vero dipende dal broker e dai tassi.
- Prima del 15/12/2025 il prezzo è quello di PAXG (vedi `results/ingressi.md`).
