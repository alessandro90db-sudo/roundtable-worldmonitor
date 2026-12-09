# 16 simboli del broker: target piccolo e trend con i costi veri

Dati veri del broker: barre da 1 minuto di 16 simboli dal 4/1/2021 al 9/12/2026, salvate in MT5 con lo script `mt5/EsportaDati.mq5`. Costi veri del conto di oggi: lo spread medio dei tick ora per ora (ultimi 5 giorni) e gli swap; nessuna commissione. Regole fissate prima di vedere i risultati.

## In breve

- **Il target piccolo non funziona su nessuno dei 16 simboli.** Si vince dall'86,5% al 90,4% delle operazioni; per stare in pari servirebbe dal 90,6% al 95,1%. Vale nel 2021-2023 e nel 2024-2026, con la direzione casuale e a favore del trend, con il target a 3, 6 o 12 volte lo spread.
- **Perché: prima dei costi il guadagno medio è quasi zero.** Il prezzo non torna indietro abbastanza da pagare lo spread. Il costo si paga a ogni operazione, il guadagno non arriva.
- **Il trend dell'EA TrendPortfolio, prima dei costi, guadagna poco:** conto da 10.000 $, 15 simboli, dal 16/03/2022 al 09/12/2026: 12.515 $ (+25,1%, circa +4,9% l'anno).
- **Con spread e swap di oggi fa circa zero:** 9.724 $ (−2,8%), con un calo massimo del 20%. Gli swap costano circa 476 $ l'anno: tenere aperti i CFD per giorni costa caro. Senza swap il conto finirebbe a 12.192 $.
- **Con 10.000 $ l'EA non riesce a fare quello che deve.** Per molti simboli il lotto minimo è più grande della posizione giusta, e l'EA non apre niente: l'oro è stato in posizione solo il 5% dei giorni, US30 mai. Con i lotti veri il conto finisce a 10.184 $.
- **Tenere solo i simboli andati bene prima non aiuta:** i 7 simboli in guadagno nel 2022-2023 fanno −4,3% nel 2024-2026; tutti insieme +0,2%.

## 1. Target piccolo, simbolo per simbolo

Un'operazione all'inizio di ogni ora, target 6 volte lo spread delle 16 (sull'oro 0,96 $, come i 12 pip degli studi precedenti), stop a 8 volte il target, costo = spread di quell'ora. "Si vince" = operazioni chiuse al target; "servirebbe" = quota di vincite che serve per pareggiare con questo target, questo stop e questo spread.

**Direzione casuale** (media esatta di buy e sell):

| Simbolo | Si vince 2021-2023 | Si vince 2024-2026 | Servirebbe | $ l'anno con il lotto minimo, 2024-2026 |
|---|---:|---:|---:|---:|
| XAUUSD | 88,9% | 88,1% | 90,8% | −1.404 |
| XAGUSD | 89,2% | 89,0% | 90,8% | −7.941 |
| USOIL | 88,7% | 88,4% | 90,7% | −185 |
| US500 | 88,0% | 88,4% | 90,7% | −221 |
| NAS100 | 88,3% | 88,3% | 90,8% | −3.775 |
| US30 | 88,2% | 87,3% | 91,4% | −1.012 |
| GER40 | 88,1% | 88,0% | 92,4% | −1.145 |
| UK100 | 89,0% | 89,3% | 95,0% | −1.706 |
| JPN225 | 88,1% | 88,0% | 90,6% | −1.980 |
| EURUSD | 89,2% | 89,3% | 91,3% | −438 |
| GBPUSD | 89,4% | 89,3% | 92,0% | −683 |
| USDJPY | 88,7% | 88,7% | 91,8% | −428 |
| AUDUSD | 89,2% | 89,3% | 91,3% | −389 |
| USDCAD | 89,3% | 89,0% | 91,8% | −495 |
| USDCHF | 89,9% | 89,6% | 92,4% | −730 |
| NZDUSD | 89,5% | 89,0% | 91,2% | −571 |

**Solo a favore del trend** (segnale dell'EA TrendPortfolio; dal 2022, quando c'è un anno di storia):

| Simbolo | Si vince 2022-2023 | Si vince 2024-2026 | Servirebbe | $ l'anno con il lotto minimo, 2024-2026 |
|---|---:|---:|---:|---:|
| XAUUSD | 88,7% | 88,8% | 90,8% | −913 |
| XAGUSD | 86,5% | 90,0% | 90,8% | −2.864 |
| USOIL | 88,7% | 87,9% | 90,7% | −171 |
| US500 | 88,3% | 88,8% | 90,7% | −168 |
| NAS100 | 88,3% | 88,5% | 90,8% | −3.185 |
| US30 | 88,2% | 86,7% | 91,4% | −987 |
| GER40 | 88,2% | 88,1% | 92,4% | −975 |
| UK100 | 87,7% | 89,9% | 95,0% | −1.378 |
| JPN225 | 88,1% | 88,4% | 90,6% | −1.463 |
| EURUSD | 89,6% | 88,9% | 91,3% | −467 |
| GBPUSD | 89,9% | 89,0% | 92,0% | −611 |
| USDJPY | 88,9% | 88,7% | 91,8% | −366 |
| AUDUSD | 88,7% | 88,8% | 91,3% | −405 |
| USDCAD | 89,5% | 89,1% | 91,8% | −399 |
| USDCHF | 90,4% | 89,2% | 92,4% | −763 |
| NZDUSD | 89,1% | 88,8% | 91,2% | −481 |

Simboli che guadagnano in tutti e due i periodi:

| Target | Direzione casuale | A favore del trend |
|---|---:|---:|
| 3 volte lo spread | 0 su 16 | 0 su 16 |
| 6 volte lo spread | 0 su 16 | 0 su 16 |
| 12 volte lo spread | 0 su 16 | 0 su 16 |

Prima dei costi il guadagno medio per operazione va dal −45% al +35% dello spread: anche dove è positivo (XAGUSD, UK100, EURUSD, GBPUSD, AUDUSD, USDCAD, USDCHF, NZDUSD) non arriva a pagarlo.

## 2. Trend: l'EA TrendPortfolio sui simboli del broker

Simboli: XAUUSD, XAGUSD, USOIL, US500, US30, GER40, UK100, JPN225, EURUSD, GBPUSD, USDJPY, AUDUSD, USDCAD, USDCHF, NZDUSD. Fuori: NAS100 (il file esportato è il CFD sul future: ogni tre mesi, al cambio di contratto, il prezzo salta di circa l'1%).

Conto da 10.000 $, stessi parametri dell'EA (rischio 8% l'anno), ribilancio alle 16. Lotti veri = come l'EA: per difetto al passo del broker, niente sotto il lotto minimo. Lotti ideali = qualsiasi frazione, come un conto molto grande.

| Prova | 16/03/2022–2023 | 2024-2026 | Conto alla fine | Calo massimo | Mesi in guadagno |
|---|---:|---:|---:|---:|---:|
| Lotti ideali, senza costi e senza swap | +5,6% | +18,5% | 12.515 $ | −11,9% | 55% |
| Lotti ideali, senza swap | +4,3% | +16,9% | 12.192 $ | −12,7% | 55% |
| Lotti ideali (qualsiasi frazione) | −3,0% | +0,2% | 9.724 $ | −20,1% | 47% |
| Lotti veri, come l'EA con 10.000 $ | +4,0% | −2,0% | 10.184 $ | −10,9% | 53% |
| Lotti ideali, spread doppio | −4,1% | −1,1% | 9.485 $ | −21,5% | 47% |
| Lotti veri, spread doppio | +2,7% | −2,3% | 10.033 $ | −12,0% | 55% |
| Lotti ideali, rischio 4% | −1,2% | +0,1% | 9.885 $ | −10,7% | 47% |
| Lotti veri, rischio 4% | +0,5% | −0,3% | 10.013 $ | −3,7% | 43% |
| Lotti ideali, rischio 12% | −4,9% | −0,7% | 9.449 $ | −27,9% | 47% |
| Lotti veri, rischio 12% | +3,4% | −8,4% | 9.473 $ | −22,4% | 47% |
| Solo i simboli in guadagno nel 2022-2023, lotti ideali | +11,6% | −4,3% | 10.679 $ | −13,5% | 59% |
| Solo i simboli in guadagno nel 2022-2023, lotti veri | +11,6% | +0,4% | 11.194 $ | −10,0% | 53% |

**Anno per anno:**

| Anno | Lotti ideali, senza costi e senza swap | Lotti ideali, senza swap | Lotti ideali (qualsiasi frazione) | Lotti veri, come l'EA con 10.000 $ |
|---|---:|---:|---:|---:|
| 2022 (da metà marzo) | +9,2% | +8,8% | +7,7% | +8,6% |
| 2023 | −3,3% | −4,1% | −9,9% | −4,3% |
| 2024 | +5,8% | +5,2% | −1,2% | +2,3% |
| 2025 | +13,8% | +13,3% | +6,2% | −2,9% |
| 2026 (fino al 9/12) | −1,6% | −2,0% | −4,5% | −1,4% |

**Simbolo per simbolo** (lotti ideali, $ guadagnati o persi; swap già compresi):

| Simbolo | 2022-2023 | 2024-2026 | di cui swap | Giorni in posizione con 10.000 $ |
|---|---:|---:|---:|---:|
| XAUUSD | −153 | +637 | −213 | 5% |
| XAGUSD | −357 | +257 | −233 | 2% |
| USOIL | −269 | −270 | −319 | 86% |
| US500 | +115 | +204 | −302 | 78% |
| US30 | −137 | −29 | −278 | 0% |
| GER40 | +72 | −196 | −208 | 12% |
| UK100 | −414 | +2 | −347 | 59% |
| JPN225 | +212 | +300 | −117 | 4% |
| EURUSD | +87 | +206 | −46 | 84% |
| GBPUSD | +314 | −451 | −28 | 69% |
| USDJPY | +553 | −108 | +67 | 67% |
| AUDUSD | −123 | −63 | −80 | 78% |
| USDCAD | −125 | −148 | −7 | 84% |
| USDCHF | +106 | −31 | −139 | 83% |
| NZDUSD | −178 | −289 | −6 | 79% |
| **Totale** | −297 | +20 | −2.256 | |

**Con più soldi sul conto** (lotti veri; prova aggiunta dopo, solo per capire, non per scegliere):

| Conto | In tutto | Calo massimo | Oro in posizione |
|---|---:|---:|---:|
| 10.000 $ | +1,8% | −10,9% | 5% dei giorni |
| 25.000 $ | −4,7% | −18,9% | 43% dei giorni |
| 50.000 $ | −5,1% | −20,7% | 65% dei giorni |
| 100.000 $ | −3,8% | −20,1% | 81% dei giorni |
| 250.000 $ | −3,3% | −20,0% | 86% dei giorni |

Con conti più grandi l'EA apre tutte le posizioni giuste e il risultato si avvicina a quello con i lotti ideali. Con 10.000 $ va un po' meglio solo per caso: apre poche posizioni.

## 3. Cosa vuol dire

- Il target piccolo perde su tutti i simboli per lo stesso motivo dell'oro: si paga lo spread a ogni operazione e il prezzo non ha una tendenza a tornare indietro che lo ripaghi. Cambiare simbolo non aiuta.
- Il trend ha un piccolo vantaggio prima dei costi, ma su questo conto i costi per tenere aperte le posizioni (swap) se lo mangiano. Per tenerlo servono costi di mantenimento più bassi e un conto abbastanza grande per aprire le posizioni giuste.
- Nessuna delle due strade, così com'è, è un modo per guadagnare con questo conto.

## Regole e limiti

- Regole fissate prima dei test: vedi l'inizio di `research/simboli.py`.
- Dentro ogni barra da 1 minuto il percorso del prezzo è stimato come nel tester di MT5 ("1 minute OHLC"); le barre sono prezzi bid, lo spread si paga una volta per operazione.
- Spread: la media dei tick degli ultimi 5 giorni, ora per ora. Gli spread salvati nelle barre vecchie non si usano: fino al 2024 sulle valute sono molto più bassi di quelli che il conto paga oggi.
- Swap: quelli di oggi, usati per tutti gli anni. In passato erano diversi (per esempio con i tassi a zero nel 2021): è una stima.
- GER40: dati dal 10/01/2022 (il server non ne ha di più vecchi).
- Il trend parte il 16/03/2022: servono 250 + 60 giorni di storia.
