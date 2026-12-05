# Il trend come allarme per il target piccolo

Idea da provare: usare il segnale dell'EA TrendPortfolio (trend a 20, 60, 120 e 250 giorni) non per operare, ma come allarme che chiude le operazioni in perdita quando il trend va contro di loro. Metodo di base: un'operazione da 0,01 lotti sull'oro all'inizio di ogni ora, target 12 pip, chiusura sul rimbalzo dopo 100 pip contro al 50% di recupero, costo 0,20 $ per operazione. Codice: `research/allerta.py`.

## In breve

- **Nessuna versione guadagna.** Le 8 varianti fissate prima dei test perdono tutte, in tutti i periodi: 2021-2023, 2024-2026 e XAUUSDT (dal 15/12/2025, i dati più realistici).
- **Le perdite grandi si riducono.** Operando solo a favore del trend, nel 2024-2026 la peggiore operazione passa da -572 $ a -223 $ e il calo massimo del conto da -6.277 $ a -3.277 $.
- **Ma si perde lo stesso.** Sul periodo XAUUSDT (1,0 anni): -1.238 $ solo a favore del trend, -1.751 $ con l'allarme, -2.612 $ con l'EA attuale.
- **Perché:** anche a favore del trend vince l'88% delle operazioni, ma le perdenti costano in media -10,23 $ contro circa +1 $ delle vincenti. In media -0,30 $ per operazione.
- **L'allarme che chiude appena l'operazione va in perdita sembra il migliore, ma non è realistico.** È la variante scelta sul 2021-2023 (-233 $; poi -493 $ nel 2024-2026 e -1.278 $ su XAUUSDT). Nella simulazione i prezzi sono 4 al minuto e il 19% delle operazioni contro il trend arriva al target prima che scatti l'allarme. Con un broker vero lo spread mette ogni operazione in perdita appena aperta, quindi l'allarme chiuderebbe subito tutte quelle contro il trend pagando il costo: stima -2.743 $ nel 2024-2026 e -1.751 $ su XAUUSDT.

![Conto con e senza il trend](allerta.png)

## Tutte le varianti

Risultati in $ per 0,01 lotti. Le ultime quattro colonne sono del 2024-2026. La riga "stima con lo spread vero" non è una variante in più: è la regola "allarme appena in perdita" con il costo che avrebbe con un broker vero.

| Regola | 2021-2023 | 2024-2026 | XAUUSDT | $ per operazione | Vincenti | Peggiore operazione | Calo massimo del conto |
|---|---:|---:|---:|---:|---:|---:|---:|
| Direzione casuale, nessun allarme (EA attuale) | -545 | -5.102 | -2.612 | -0,29 | 89% | -572 | -6.277 |
| Solo a favore del trend, nessun allarme | -1.344 | -1.124 | -1.238 | -0,07 | 90% | -223 | -3.277 |
| Direzione casuale, allarme appena in perdita | -233 | -493 | -1.278 | -0,03 | 61% | -223 | -2.167 |
| Direzione casuale, allarme appena in perdita: stima con lo spread vero | -1.990 | -2.743 | -1.751 | -0,16 | 51% | -223 | -3.575 |
| Solo a favore del trend, allarme appena in perdita | -1.547 | -1.124 | -1.238 | -0,07 | 90% | -223 | -3.277 |
| Direzione casuale, allarme a 50 pip di perdita | -2.358 | -4.025 | -2.012 | -0,23 | 84% | -223 | -4.769 |
| Solo a favore del trend, allarme a 50 pip di perdita | -1.543 | -1.124 | -1.238 | -0,07 | 90% | -223 | -3.277 |
| Direzione casuale, allarme a 100 pip di perdita | -1.767 | -3.994 | -2.018 | -0,23 | 89% | -223 | -5.034 |
| Solo a favore del trend, allarme a 100 pip di perdita | -1.563 | -1.124 | -1.238 | -0,07 | 90% | -223 | -3.277 |

## Anno per anno

| Regola | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|
| Direzione casuale, nessun allarme (EA attuale) | +1.001 | -780 | -766 | +1.245 | -3.686 | -2.660 |
| Solo a favore del trend, nessun allarme | +523 | -534 | -1.333 | +1.739 | -1.510 | -1.352 |
| Direzione casuale, allarme appena in perdita | +697 | -118 | -813 | +1.370 | -499 | -1.364 |
| Direzione casuale, allarme appena in perdita: stima con lo spread vero | +454 | -876 | -1.568 | +380 | -1.346 | -1.778 |
| Solo a favore del trend, allarme appena in perdita | +496 | -678 | -1.365 | +1.739 | -1.510 | -1.352 |
| Direzione casuale, allarme a 50 pip di perdita | +520 | -1.272 | -1.606 | +106 | -2.108 | -2.023 |
| Solo a favore del trend, allarme a 50 pip di perdita | +499 | -677 | -1.365 | +1.739 | -1.510 | -1.352 |
| Direzione casuale, allarme a 100 pip di perdita | +839 | -1.259 | -1.348 | +556 | -2.516 | -2.034 |
| Solo a favore del trend, allarme a 100 pip di perdita | +499 | -682 | -1.380 | +1.739 | -1.510 | -1.352 |

## Perché il trend non basta

- **Il trend aiuta solo quando il mercato ha una direzione chiara.** Nel 2024-2026 (oro in forte salita), senza allarme, un'operazione contro il trend rende in media -0,53 $, una a favore -0,07 $ (su XAUUSDT -0,68 $ e -0,30 $). Nel 2021-2023, con l'oro senza una direzione chiara, è andata al contrario: +0,02 $ contro il trend, -0,12 $ a favore.
- **Ma anche a favore del trend si perde.** Il target porta +1 $ al netto dei costi; quando il prezzo va contro di 100 pip si esce in perdita di molti dollari. Con un'operazione ogni ora i costi da soli sono circa 1.200 $ l'anno per 0,01 lotti.
- **Nel TrendPortfolio il trend funziona** perché la posizione resta aperta per settimane o mesi e guadagna sui grandi movimenti. Con un target di 12 pip quei movimenti non si prendono: si prendono solo le perdite quando il prezzo va contro.
- Le soglie di 50 e 100 pip funzionano come uno stop che scatta solo con il trend contro. Tagliano le perdite più grandi, ma con 50 pip il 45% delle operazioni chiuse dall'allarme nel 2024-2026 sarebbe arrivato al target.
- L'allarme può anche peggiorare una singola operazione: se il trend gira contro quando l'operazione è già molto in perdita, chiude subito invece di aspettare il rimbalzo. Nel 2021-2023 la peggiore operazione è -193 $ con l'allarme, -152 $ senza.

## Dettagli

- Periodo: dal 15/08/2021 (serve un anno di storia per la media a 250 giorni) al 30/11/2026. 2021-2023 = 2,4 anni, 2024-2026 = 2,9 anni, XAUUSDT = 1,0 anni.
- Segnale: media dei segni dei rendimenti a 20, 60, 120 e 250 giorni (come l'EA TrendPortfolio), con le chiusure fino al giorno prima (giorno di borsa dalle 17 alle 17 di New York). Trend contro un buy = segnale negativo; contro un sell = positivo. Con il segnale a zero non c'è trend: "solo a favore del trend" non entra e l'allarme non scatta.
- Allarme: con il trend contro, se la perdita supera la soglia chiude al livello della soglia (nei gap al prezzo del momento); se il trend gira contro quando l'operazione è già oltre la soglia, chiude al prezzo del momento. Altrimenti valgono il target e la chiusura sul rimbalzo.
- Direzione casuale: nella tabella il risultato è la media esatta di buy e sell di ogni ora. Nel grafico e nel calo massimo è una sequenza casuale fissa di buy e sell (la stessa per tutte le varianti), quindi i numeri finali del grafico sono un po' diversi.
- Prima del 15/12/2025 il prezzo è quello di PAXG, i cui minuti spesso fermi rendono ottimisti i risultati con target piccolo (vedi `results/ingressi.md`).
