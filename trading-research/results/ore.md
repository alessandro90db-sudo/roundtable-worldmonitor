# Ore: le idee dentro la giornata con 20 anni di storia

Le famiglie della fabbrica (orari fissi, rotture e finte rotture di fasce orarie, movimenti forti) sull'ora piena, sulle barre da 1 ora del broker. Parte A: valute e argento, scelta sul 2007-2017 e verifica sul 2018-2026. Parte B: indici, oro, petrolio e platino (barre da 1 ora solo dal 2019), scelta sul 2019-2022 e verifica sul 2023-2026. Costi: spread di oggi (chi compra lo paga all'ingresso, chi vende all'uscita). Regole fissate prima, in testa a `research/ore.py`, con le correzioni F-I dopo la prima prova.

## In breve

- **La prima prova aveva un errore.** Passavano 191 idee e ne reggevano 76, ma erano quasi tutte vendite chiuse alle 23:59: a quell'ora il broker allarga lo spread per il cambio di giornata e il prezzo delle barre scende per finta (in media 1,2 spread nella barra delle 23:00, in 18 mercati su 19), poi dopo la mezzanotte risale. Una vendita vera chiusa a quell'ora paga di più, non di meno. Corretto (uscita alle 23:00, vendite con lo spread dell'uscita, niente ingressi prima delle 03:00, idee simili con i pesi del paniere) e rifatto tutto: i numeri qui sotto sono quelli corretti.
- **Provate 9.178 idee (604.830 varianti)** su 19 mercati della parte A e 19 della parte B.
- **Parte A: nel 2007-2017 sembravano ottime 113 idee** (t di almeno 3); nel 2018-2026 le stesse fanno in media t = +0,1. **Passano la verifica 37 idee su 4.900**; per fortuna ne passerebbero al massimo circa 2.
- **Parte B: nel 2019-2022 sembravano ottime 19 idee** (t di almeno 3); nel 2023-2026 le stesse fanno in media t = +1,4. **Passano la verifica 55 idee su 4.278**; per fortuna ne passerebbero al massimo circa 13.
- **Delle 92 idee che passano**: 18 spinta del mercato, 22 debole nella scelta, 36 falsata dalle barre da 1 ora, 16 regge.
- **Le idee che reggono, tutte insieme (2.386 operazioni l'anno, 9 gruppi di idee simili), con l'1% a operazione (diviso nel gruppo):** anno tipico +92%, anno peggiore -29%, calo massimo 55%.
- **Le idee che reggono, tutte insieme (2.386 operazioni l'anno, 9 gruppi di idee simili), con il 2% a operazione (diviso nel gruppo):** anno tipico +199%, anno peggiore -57%, calo massimo 81%.

## 0. Il cambio di giornata

Di quanto si muove in media il prezzo delle barre (il bid) dentro la barra di ogni ora, in spread di oggi, nei 19 mercati della parte A dal 2008. Un movimento vero in media è quasi zero; qui il prezzo scende prima della mezzanotte e risale dopo: è lo spread che si allarga, non il mercato.

| Barra delle | Movimento medio (spread) | Mercati in discesa |
|---|---:|---:|
| 21:00 | +0,11 | 8 su 19 |
| 22:00 | +0,02 | 10 su 19 |
| 23:00 | -1,18 | 18 su 19 |
| 00:00 | +1,12 | 1 su 19 |
| 01:00 | +1,16 | 0 su 19 |
| 02:00 | +0,05 | 8 su 19 |
| 03:00 | +0,10 | 7 su 19 |

## 1. Per famiglia

| Parte | Famiglia | Idee | t media nella scelta | t media nella verifica | Guadagnano nella verifica | Passano |
|---|---|---:|---:|---:|---:|---:|
| A | estremo | 340 | -0,4 | -1,3 | 19% | 0 |
| A | finta | 399 | -0,9 | -2,5 | 6% | 0 |
| A | orario | 3.762 | -2,3 | -3,1 | 8% | 13 |
| A | rottura | 399 | +0,1 | -0,9 | 33% | 24 |
| B | estremo | 300 | -0,2 | -1,0 | 24% | 0 |
| B | finta | 333 | -0,8 | -1,4 | 18% | 2 |
| B | orario | 3.312 | -1,4 | -1,8 | 18% | 27 |
| B | rottura | 333 | +0,5 | -0,4 | 44% | 26 |

## 2a. Parte A: le 10 più belle del 2007-2017

| Mercato | Idea | Uscita | Operazioni | t 2007-2017 | t 2018-2026 | Media 2018-2026 (R) |
|---|---|---|---:|---:|---:|---:|
| GBPUSD | rottura: giorno prima | stop 0,20 escursioni, target 2 volte lo stop, chiusura dopo 1 ora | 2.401 + 1.948 | +6,1 | +1,4 | +0,02 |
| GBPUSD | rottura: prima ora europea 10-11, solo sell | stop 0,5 fasce, target 5 volte lo stop, chiusura dopo 1 ora | 1.673 + 1.420 | +5,6 | +2,2 | +0,06 |
| EURJPY | rottura: notte asiatica 01-10, solo sell | stop 1,0 fasce, target 2 volte lo stop, chiusura dopo 4 ore | 1.089 + 960 | +5,5 | +1,5 | +0,03 |
| EURJPY | rottura: notte asiatica 01-09, solo sell | stop 0,5 fasce, target 3 volte lo stop, chiusura dopo 4 ore | 1.276 + 1.042 | +5,3 | +0,9 | +0,03 |
| USDZAR | alle 12:00 sempre sell | stop 1,00 escursioni, target 1 volte lo stop, chiusura alle 23:00 | 2.636 + 2.320 | +5,2 | -1,7 | -0,02 |
| USDZAR | finta rottura: Tokyo 02-05, solo buy | stop 1,00 escursioni, target 1 volte lo stop, chiusura dopo 4 ore | 1.334 + 1.387 | +5,2 | +1,0 | +0,01 |
| EURJPY | rottura: notte asiatica 01-09 | stop 0,5 fasce, target 3 volte lo stop, chiusura dopo 4 ore | 2.348 + 2.013 | +5,1 | +0,8 | +0,02 |
| USDZAR | alle 13:00 sempre sell | stop 1,00 escursioni, target 2 volte lo stop, chiusura alle 23:00 | 2.638 + 2.320 | +5,1 | -1,7 | -0,02 |
| GBPUSD | rottura: giorno prima, solo buy | stop 0,20 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 1.357 + 1.105 | +5,0 | +1,6 | +0,03 |
| USDZAR | rottura: prima ora europea 10-11, solo sell | stop 1,00 escursioni, target 1 volte lo stop, chiusura alle 23:00 | 1.636 + 1.311 | +4,8 | +0,6 | +0,01 |

## 2b. Parte B: le 10 più belle del 2019-2022

| Mercato | Idea | Uscita | Operazioni | t 2019-2022 | t 2023-2026 | Media 2023-2026 (R) |
|---|---|---|---:|---:|---:|---:|
| Dow Jones | rottura: prima ora europea 10-11, solo buy | stop 0,5 fasce, target 1 volte lo stop, chiusura dopo 1 ora | 612 + 652 | +4,4 | +3,2 | +0,10 |
| Dow Jones | rottura: prima ora europea 10-11 | stop 0,5 fasce, target 1 volte lo stop, chiusura dopo 1 ora | 967 + 982 | +4,2 | +3,2 | +0,08 |
| Russell 2000 | rottura: New York 15-17 | stop 0,20 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 975 + 935 | +3,9 | +2,2 | +0,05 |
| USDCNH | rottura: giorno prima, solo sell | stop 0,20 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 439 + 467 | +3,9 | +0,0 | +0,00 |
| Brent | rottura: prima ora europea 10-11, solo buy | stop 0,5 fasce, target 1 volte lo stop, chiusura dopo 1 ora | 683 + 689 | +3,7 | +0,9 | +0,03 |
| USDCNH | rottura: giorno prima | stop 0,20 escursioni, target 5 volte lo stop, chiusura dopo 4 ore | 820 + 859 | +3,7 | +0,4 | +0,02 |
| S&P 500 | rottura: New York 15-17 | stop 0,20 escursioni, target 3 volte lo stop, chiusura alle 23:00 | 986 + 982 | +3,5 | +2,8 | +0,14 |
| Dow Jones | rottura: notte asiatica 01-10, solo buy | stop 0,5 fasce, target 1 volte lo stop, chiusura dopo 4 ore | 491 + 543 | +3,4 | -1,1 | -0,05 |
| China A50 | rottura: giorno prima | stop 0,20 escursioni, target 5 volte lo stop, chiusura dopo 1 ora | 865 + 870 | +3,4 | +2,9 | +0,12 |
| Dow Jones | alle 14:00 a favore del movimento degli ultimi 240 minuti | stop 1,00 escursioni, target 1 volte lo stop, chiusura alle 23:00 | 1.029 + 1.015 | +3,4 | -0,7 | -0,01 |

## 3. Le idee che passano

| Parte | Mercato | Idea | Uscita | Operazioni nella verifica | Media (R) | t nella scelta | t nella verifica | Da pessimisti | Anni col mercato contro (R) | Giudizio |
|---|---|---|---|---:|---:|---:|---:|---:|---|---|
| A | USDJPY | rottura: giorno prima, solo sell | stop 0,20 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 944 | +0,12 | +3,3 | +5,5 | -15,5 | 9 su 10 (+84,4) | falsata dalle barre da 1 ora |
| A | USDJPY | rottura: Europa 10-12, solo buy | stop 1,0 fasce, nessun target, chiusura dopo 4 ore | 1.378 | +0,14 | +2,5 | +4,0 | +1,1 | 6 su 10 (+36,1) | regge |
| A | USDZAR | rottura: notte asiatica 01-09, solo buy | stop 0,5 fasce, target 5 volte lo stop, chiusura dopo 4 ore | 1.480 | +0,16 | +1,3 | +3,7 | -12,1 | 4 su 7 (+17,0) | falsata dalle barre da 1 ora |
| A | USDCAD | rottura: New York 15-17 | stop 0,5 fasce, nessun target, chiusura dopo 1 ora | 2.130 | +0,08 | +1,7 | +3,5 | -15,3 | - | falsata dalle barre da 1 ora |
| B | Nikkei 225 | rottura: giorno prima, solo buy | stop 0,50 escursioni, target 5 volte lo stop, chiusura alle 23:00 | 512 | +0,15 | +2,2 | +3,3 | +2,7 | 1 su 1 (+6,5) | regge |
| B | Dow Jones | rottura: prima ora europea 10-11, solo sell | stop 0,5 fasce, nessun target, chiusura dopo 1 ora | 609 | +0,16 | +2,9 | +3,3 | -13,8 | 7 su 7 (+163,8) | falsata dalle barre da 1 ora |
| B | S&P 500 | rottura: New York 15-17, solo sell | stop 0,20 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 596 | +0,10 | +2,4 | +3,2 | -12,1 | 7 su 7 (+85,4) | falsata dalle barre da 1 ora |
| B | Dow Jones | rottura: prima ora europea 10-11, solo buy | stop 0,5 fasce, target 1 volte lo stop, chiusura dopo 1 ora | 652 | +0,10 | +4,4 | +3,2 | -16,5 | 1 su 1 (+22,8) | falsata dalle barre da 1 ora |
| A | USDJPY | rottura: giorno prima | stop 0,20 escursioni, target 1 volte lo stop, chiusura dopo 4 ore | 1.903 | +0,06 | +4,7 | +3,2 | -13,4 | - | falsata dalle barre da 1 ora |
| B | Dow Jones | rottura: prima ora europea 10-11 | stop 0,5 fasce, target 1 volte lo stop, chiusura dopo 1 ora | 982 | +0,08 | +4,2 | +3,2 | -17,3 | - | falsata dalle barre da 1 ora |
| A | USDJPY | alle 09:00 a favore del movimento dall'apertura di oggi | stop 0,35 escursioni, target 5 volte lo stop, chiusura alle 23:00 | 2.319 | +0,09 | +1,8 | +3,2 | +3,2 | - | regge |
| A | USDZAR | rottura: notte asiatica 01-10, solo buy | stop 0,5 fasce, nessun target, chiusura dopo 4 ore | 1.234 | +0,13 | -2,1 | +3,2 | -8,8 | 4 su 7 (-77,6) | spinta del mercato |
| A | USDJPY | alle 05:00 sempre buy | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 2.320 | +0,13 | -0,0 | +3,1 | +3,1 | 5 su 10 (-43,8) | spinta del mercato |
| A | USDJPY | rottura: New York 15-17, solo buy | stop 0,5 fasce, nessun target, chiusura alle 23:00 | 1.226 | +0,13 | -0,0 | +3,1 | -8,3 | 5 su 10 (+9,4) | debole nella scelta |
| B | Oro | alle 08:00 a favore del movimento degli ultimi 240 minuti | stop 0,50 escursioni, target 3 volte lo stop, chiusura alle 23:00 | 1.018 | +0,10 | +1,2 | +3,0 | +3,0 | - | regge |
| A | USDJPY | rottura: Tokyo 02-05, solo buy | stop 1,0 fasce, target 2 volte lo stop, chiusura dopo 4 ore | 1.086 | +0,06 | +3,7 | +3,0 | +1,8 | 9 su 10 (+46,6) | regge |
| A | USDJPY | rottura: prima ora europea 10-11 | stop 0,5 fasce, target 2 volte lo stop, chiusura alle 23:00 | 2.160 | +0,09 | +0,9 | +2,9 | -13,0 | - | debole nella scelta |
| B | S&P 500 | rottura: New York 15-17, solo buy | stop 0,20 escursioni, target 3 volte lo stop, chiusura alle 23:00 | 651 | +0,16 | +3,3 | +2,9 | -4,7 | 1 su 1 (+29,6) | falsata dalle barre da 1 ora |
| B | China A50 | rottura: giorno prima | stop 0,20 escursioni, target 5 volte lo stop, chiusura dopo 1 ora | 870 | +0,12 | +3,4 | +2,9 | -23,9 | - | falsata dalle barre da 1 ora |
| B | Dow Jones | rottura: New York 15-17 | stop 0,20 escursioni, target 2 volte lo stop, chiusura alle 23:00 | 955 | +0,12 | +2,8 | +2,9 | -6,6 | - | falsata dalle barre da 1 ora |
| B | Russell 2000 | rottura: New York 15-17, solo sell | stop 0,20 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 550 | +0,09 | +2,4 | +2,9 | -11,9 | 7 su 7 (+85,1) | falsata dalle barre da 1 ora |
| B | Nikkei 225 | rottura: New York 15-17, solo buy | stop 0,5 fasce, target 1 volte lo stop, chiusura alle 23:00 | 631 | +0,11 | +2,5 | +2,8 | -11,0 | 0 su 1 (-5,2) | spinta del mercato |
| B | Nikkei 225 | rottura: giorno prima | stop 0,20 escursioni, nessun target, chiusura dopo 1 ora | 863 | +0,08 | +3,2 | +2,8 | -9,2 | - | falsata dalle barre da 1 ora |
| B | S&P 500 | rottura: New York 15-17 | stop 0,20 escursioni, target 3 volte lo stop, chiusura alle 23:00 | 982 | +0,14 | +3,5 | +2,8 | -4,9 | - | falsata dalle barre da 1 ora |
| A | USDJPY | rottura: prima ora europea 10-11, solo buy | stop 0,5 fasce, nessun target, chiusura dopo 4 ore | 1.345 | +0,15 | +2,8 | +2,8 | -11,7 | 6 su 10 (+50,7) | falsata dalle barre da 1 ora |
| A | USDJPY | alle 06:00 sempre buy | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 2.320 | +0,11 | +1,2 | +2,8 | +2,8 | 6 su 10 (-19,6) | spinta del mercato |
| A | USDJPY | rottura: New York 15-17 | stop 0,5 fasce, nessun target, chiusura dopo 1 ora | 2.048 | +0,06 | -0,6 | +2,7 | -14,1 | - | debole nella scelta |
| A | USDJPY | alle 04:00 sempre buy | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 2.320 | +0,12 | -0,3 | +2,7 | +2,7 | 6 su 10 (-53,1) | spinta del mercato |
| B | Nikkei 225 | alle 06:00 sempre buy | stop 1,00 escursioni, target 3 volte lo stop, chiusura alle 23:00 | 1.019 | +0,04 | +1,0 | +2,6 | +2,6 | 0 su 1 (-0,2) | spinta del mercato |
| B | Nikkei 225 | alle 04:00 sempre buy | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 1.019 | +0,16 | +1,5 | +2,6 | +2,6 | 1 su 1 (+28,8) | regge |
| A | USDJPY | rottura: Tokyo 02-05 | stop 1,0 fasce, target 2 volte lo stop, chiusura dopo 4 ore | 1.946 | +0,04 | +4,7 | +2,6 | +2,6 | - | regge |
| A | GBPJPY | rottura: giorno prima, solo buy | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 1.152 | +0,15 | +2,4 | +2,6 | -4,4 | 7 su 9 (+74,6) | falsata dalle barre da 1 ora |
| B | Nikkei 225 | rottura: New York 15-17 | stop 0,5 fasce, target 1 volte lo stop, chiusura alle 23:00 | 975 | +0,08 | +2,4 | +2,6 | -12,6 | - | falsata dalle barre da 1 ora |
| A | USDJPY | rottura: giorno prima, solo buy | stop 0,20 escursioni, target 3 volte lo stop, chiusura dopo 4 ore | 1.163 | +0,09 | +4,6 | +2,5 | -7,7 | 7 su 10 (+22,1) | falsata dalle barre da 1 ora |
| A | GBPJPY | rottura: prima ora europea 10-11, solo buy | stop 0,5 fasce, nessun target, chiusura dopo 4 ore | 1.406 | +0,13 | +3,7 | +2,5 | -14,6 | 8 su 9 (+241,9) | falsata dalle barre da 1 ora |
| B | Nikkei 225 | alle 03:00 sempre buy | stop 0,35 escursioni, nessun target, chiusura alle 23:00 | 1.019 | +0,11 | +1,2 | +2,5 | +2,5 | 0 su 1 (-7,1) | spinta del mercato |
| B | Oro | alle 04:00 a favore del movimento dalla chiusura di ieri | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 1.018 | +0,17 | -0,0 | +2,5 | +2,5 | - | debole nella scelta |
| B | Dow Jones | rottura: New York 15-17, solo sell | stop 0,20 escursioni, target 3 volte lo stop, chiusura dopo 1 ora | 571 | +0,09 | +2,8 | +2,5 | -9,4 | 7 su 7 (+119,9) | falsata dalle barre da 1 ora |
| A | USDJPY | alle 07:00 sempre buy | stop 1,00 escursioni, nessun target, chiusura alle 23:00 | 2.320 | +0,03 | +0,3 | +2,5 | +2,5 | 5 su 10 (-22,1) | spinta del mercato |
| B | Nikkei 225 | finta rottura: Europa 10-12, solo buy | stop 0,35 escursioni, target 2 volte lo stop, chiusura alle 23:00 | 503 | +0,11 | -0,5 | +2,5 | +2,5 | 0 su 1 (-19,1) | spinta del mercato |
| B | Oro | alle 17:00 a favore del movimento dall'apertura di oggi | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 1.017 | +0,12 | +0,6 | +2,5 | +2,5 | - | debole nella scelta |
| B | Nikkei 225 | alle 07:00 sempre buy | stop 0,50 escursioni, target 5 volte lo stop, chiusura alle 23:00 | 1.019 | +0,07 | +1,6 | +2,4 | +2,4 | 1 su 1 (+3,7) | regge |
| A | EURJPY | rottura: prima ora europea 10-11 | stop 0,5 fasce, nessun target, chiusura dopo 4 ore | 2.200 | +0,10 | +3,8 | +2,4 | -12,1 | - | falsata dalle barre da 1 ora |
| A | USDJPY | alle 03:00 sempre buy | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 2.320 | +0,11 | -0,8 | +2,4 | +2,4 | 3 su 10 (-153,0) | spinta del mercato |
| B | Oro | rottura: giorno prima, solo buy | stop 0,20 escursioni, target 5 volte lo stop, chiusura alle 23:00 | 513 | +0,21 | +2,6 | +2,4 | -2,0 | 2 su 3 (+28,7) | falsata dalle barre da 1 ora |
| B | Nikkei 225 | rottura: Tokyo 02-05, solo buy | stop 0,5 fasce, nessun target, chiusura alle 23:00 | 422 | +0,21 | +0,9 | +2,4 | +0,2 | 0 su 1 (-3,9) | spinta del mercato |
| B | Oro | rottura: New York 15-17, solo buy | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 499 | +0,16 | +2,3 | +2,4 | -3,0 | 2 su 3 (+30,9) | falsata dalle barre da 1 ora |
| A | USDJPY | alle 11:00 a favore del movimento dall'apertura di oggi | stop 0,35 escursioni, nessun target, chiusura alle 23:00 | 2.314 | +0,06 | +1,3 | +2,4 | +2,4 | - | regge |
| B | Oro | rottura: giorno prima | stop 0,5 fasce, target 5 volte lo stop, chiusura alle 23:00 | 855 | +0,10 | +2,1 | +2,4 | +1,3 | - | regge |
| A | GBPJPY | rottura: giorno prima | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 1.916 | +0,11 | +3,0 | +2,4 | -6,2 | - | falsata dalle barre da 1 ora |
| B | Oro | rottura: Tokyo 02-05, solo buy | stop 1,00 escursioni, target 1 volte lo stop, chiusura alle 23:00 | 560 | +0,06 | +2,0 | +2,4 | +2,4 | 2 su 3 (+1,5) | regge |
| B | Oro | alle 12:00 a favore del movimento dall'apertura di oggi | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 1.017 | +0,15 | +0,8 | +2,4 | +2,4 | - | debole nella scelta |
| A | EURJPY | rottura: giorno prima, solo sell | stop 0,20 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 980 | +0,05 | +3,7 | +2,4 | -18,2 | 9 su 12 (+46,2) | falsata dalle barre da 1 ora |
| B | Oro | alle 14:00 a favore del movimento dall'apertura di oggi | stop 1,00 escursioni, target 3 volte lo stop, chiusura alle 23:00 | 1.017 | +0,04 | +0,9 | +2,4 | +2,4 | - | debole nella scelta |
| A | USDJPY | alle 14:00 a favore del movimento dall'apertura di oggi | stop 0,20 escursioni, nessun target, chiusura dopo 4 ore | 2.317 | +0,08 | +0,9 | +2,4 | +2,4 | - | debole nella scelta |
| B | Dow Jones | rottura: giorno prima, solo sell | stop 0,20 escursioni, target 3 volte lo stop, chiusura dopo 1 ora | 451 | +0,08 | +3,4 | +2,4 | -14,9 | 6 su 7 (+82,1) | falsata dalle barre da 1 ora |
| B | Oro | alle 14:00 a favore del movimento dalla chiusura di ieri | stop 1,00 escursioni, target 3 volte lo stop, chiusura alle 23:00 | 1.017 | +0,04 | +0,9 | +2,4 | +2,4 | - | debole nella scelta |
| B | Oro | alle 05:00 a favore del movimento degli ultimi 240 minuti | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 1.017 | +0,16 | +0,4 | +2,4 | +2,4 | - | debole nella scelta |
| B | Oro | alle 05:00 a favore del movimento dall'apertura di oggi | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 1.017 | +0,16 | +0,4 | +2,4 | +2,4 | - | debole nella scelta |
| B | Oro | alle 12:00 a favore del movimento dalla chiusura di ieri | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 1.017 | +0,15 | +0,8 | +2,3 | +2,3 | - | debole nella scelta |
| B | Oro | alle 05:00 a favore del movimento dalla chiusura di ieri | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 1.017 | +0,16 | -0,1 | +2,3 | +2,3 | - | debole nella scelta |
| A | USDJPY | alle 13:00 a favore del movimento dall'apertura di oggi | stop 0,50 escursioni, nessun target, chiusura dopo 4 ore | 2.317 | +0,03 | +1,3 | +2,3 | +2,3 | - | regge |
| B | Oro | rottura: New York 15-17 | stop 0,20 escursioni, target 3 volte lo stop, chiusura alle 23:00 | 887 | +0,10 | +2,6 | +2,3 | -5,6 | - | falsata dalle barre da 1 ora |
| A | GBPJPY | rottura: notte asiatica 01-09, solo buy | stop 0,35 escursioni, target 5 volte lo stop, chiusura alle 23:00 | 1.278 | +0,08 | +2,8 | +2,3 | +1,3 | 6 su 9 (+56,9) | regge |
| B | Hang Seng | rottura: giorno prima | stop 0,20 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 860 | +0,06 | +2,8 | +2,3 | -19,4 | - | falsata dalle barre da 1 ora |
| B | S&P 500 | finta rottura: Tokyo 02-05, solo buy | stop 0,50 escursioni, target 3 volte lo stop, chiusura alle 23:00 | 479 | +0,11 | +1,8 | +2,3 | +2,3 | 0 su 1 (-1,9) | spinta del mercato |
| B | Oro | alle 09:00 a favore del movimento dall'apertura di oggi | stop 0,35 escursioni, nessun target, chiusura alle 23:00 | 1.018 | +0,10 | -0,4 | +2,2 | +2,2 | - | debole nella scelta |
| A | EURJPY | rottura: prima ora europea 10-11, solo sell | stop 0,5 fasce, nessun target, chiusura dopo 4 ore | 1.301 | +0,13 | +4,2 | +2,2 | -8,5 | 10 su 12 (+282,1) | falsata dalle barre da 1 ora |
| A | AUDJPY | rottura: Tokyo 02-05, solo buy | stop 0,5 fasce, target 2 volte lo stop, chiusura alle 23:00 | 1.176 | +0,09 | +3,4 | +2,2 | -4,3 | 5 su 7 (+45,9) | falsata dalle barre da 1 ora |
| B | Dow Jones | alle 09:00 a favore del movimento degli ultimi 60 minuti | stop 0,35 escursioni, target 1 volte lo stop, chiusura alle 23:00 | 1.004 | +0,07 | +0,3 | +2,2 | +2,1 | - | debole nella scelta |
| A | USDJPY | rottura: Europa 10-12 | stop 1,0 fasce, nessun target, chiusura alle 23:00 | 2.179 | +0,08 | +0,5 | +2,2 | +2,2 | - | debole nella scelta |
| A | USDJPY | alle 17:00 sempre buy | stop 1,00 escursioni, target 2 volte lo stop, chiusura alle 23:00 | 2.320 | +0,01 | -0,2 | +2,2 | +2,2 | 4 su 10 (-12,0) | spinta del mercato |
| B | Oro | alle 10:00 a favore del movimento dalla chiusura di ieri | stop 0,35 escursioni, nessun target, chiusura alle 23:00 | 1.015 | +0,09 | -0,6 | +2,2 | +2,2 | - | debole nella scelta |
| A | USDJPY | alle 18:00 sempre buy | stop 1,00 escursioni, nessun target, chiusura alle 23:00 | 2.320 | +0,01 | -0,4 | +2,2 | +2,2 | 4 su 10 (-1,2) | spinta del mercato |
| B | Russell 2000 | rottura: New York 15-17 | stop 0,20 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 935 | +0,05 | +3,9 | +2,2 | -15,1 | - | falsata dalle barre da 1 ora |
| A | USDJPY | alle 08:00 sempre buy | stop 1,00 escursioni, nessun target, chiusura alle 23:00 | 2.320 | +0,02 | +1,0 | +2,2 | +2,2 | 5 su 10 (-14,5) | spinta del mercato |
| B | Nikkei 225 | alle 12:00 sempre buy | stop 0,50 escursioni, target 5 volte lo stop, chiusura alle 23:00 | 1.018 | +0,05 | +0,6 | +2,1 | +2,1 | 0 su 1 (-15,7) | spinta del mercato |
| B | Nikkei 225 | rottura: notte asiatica 01-09 | stop 0,20 escursioni, target 5 volte lo stop, chiusura alle 23:00 | 537 | +0,16 | +1,7 | +2,1 | -0,1 | - | falsata dalle barre da 1 ora |
| B | Nikkei 225 | alle 09:00 sempre buy | stop 1,00 escursioni, target 3 volte lo stop, chiusura alle 23:00 | 1.019 | +0,03 | +0,0 | +2,1 | +2,1 | 0 su 1 (-7,6) | spinta del mercato |
| B | Oro | alle 15:00 a favore del movimento dalla chiusura di ieri | stop 1,00 escursioni, target 2 volte lo stop, chiusura alle 23:00 | 1.016 | +0,03 | +0,5 | +2,1 | +2,1 | - | debole nella scelta |
| A | EURJPY | rottura: notte asiatica 01-10 | stop 0,5 fasce, target 5 volte lo stop, chiusura dopo 4 ore | 1.903 | +0,06 | +4,6 | +2,1 | -8,7 | - | falsata dalle barre da 1 ora |
| B | Nikkei 225 | alle 05:00 sempre buy | stop 0,35 escursioni, nessun target, chiusura alle 23:00 | 1.019 | +0,08 | +1,0 | +2,1 | +2,1 | 1 su 1 (+18,7) | regge |
| B | CAC 40 | alle 16:00 contro del movimento dalla chiusura di ieri | stop 1,00 escursioni, nessun target, chiusura alle 23:00 | 1.003 | +0,03 | +0,3 | +2,1 | +2,1 | - | debole nella scelta |
| B | Oro | alle 10:00 a favore del movimento dall'apertura di oggi | stop 0,35 escursioni, target 5 volte lo stop, chiusura alle 23:00 | 1.017 | +0,09 | -0,4 | +2,1 | +2,1 | - | debole nella scelta |
| A | USDJPY | alle 09:00 a favore del movimento dalla chiusura di ieri | stop 0,35 escursioni, target 5 volte lo stop, chiusura alle 23:00 | 2.318 | +0,06 | +1,5 | +2,1 | +2,1 | - | regge |
| B | Dow Jones | rottura: Europa 10-12, solo sell | stop 0,5 fasce, target 3 volte lo stop, chiusura dopo 1 ora | 602 | +0,08 | +2,1 | +2,1 | -14,6 | 6 su 7 (+70,2) | falsata dalle barre da 1 ora |
| B | Nikkei 225 | alle 08:00 sempre buy | stop 0,20 escursioni, target 3 volte lo stop, chiusura alle 23:00 | 1.019 | +0,10 | +0,8 | +2,0 | +2,0 | 1 su 1 (+11,1) | debole nella scelta |
| B | Russell 2000 | alle 12:00 sempre buy | stop 0,20 escursioni, nessun target, chiusura dopo 4 ore | 1.018 | +0,08 | +0,8 | +2,0 | +2,0 | 0 su 1 (-2,2) | spinta del mercato |
| A | EURJPY | rottura: giorno prima, solo buy | stop 0,5 fasce, nessun target, chiusura alle 23:00 | 1.164 | +0,07 | +2,9 | +2,0 | -0,0 | 4 su 8 (+3,5) | falsata dalle barre da 1 ora |
| B | Nikkei 225 | rottura: notte asiatica 01-10 | stop 0,20 escursioni, target 5 volte lo stop, chiusura alle 23:00 | 502 | +0,16 | +1,7 | +2,0 | +0,2 | - | falsata dalle barre da 1 ora |
| B | Oro | alle 11:00 a favore del movimento dalla chiusura di ieri | stop 0,20 escursioni, nessun target, chiusura alle 23:00 | 1.018 | +0,13 | +1,6 | +2,0 | +2,0 | - | regge |
| B | Dow Jones | alle 21:00 a favore del movimento degli ultimi 60 minuti | stop 0,20 escursioni, target 1 volte lo stop, chiusura dopo 4 ore | 977 | +0,05 | +0,6 | +2,0 | +1,3 | - | debole nella scelta |

Da pessimisti: la t della verifica se, quando lo stop è dentro una barra da 1 ora, si esce sempre allo stop.

## 4. Le idee che reggono, tutte insieme

**le 16 idee che reggono, insieme, con i pesi del paniere (9 gruppi)**: 47.389 operazioni (2.386 l'anno, dal 2007), in media +0,04 R, t = +11,6.

| Rischio per operazione | 100 € dal 2007 a oggi | Calo massimo | Anno peggiore | Anno tipico | Anni in perdita | Dopo 5 anni (a metà dei casi) | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € | Conti azzerati in 15 anni |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1% | 266,6 milioni € | 55% | -29% | +92% | 2 su 20 | 3.989 € | 35.862 € | 8 (ci arriva il 99% dei percorsi) | 0% |
| 2% | più di 1.000 miliardi € | 81% | -57% | +199% | 3 su 20 | 54.569 € | 20.898 € | 5 (ci arriva il 100% dei percorsi) | 0% |
| 3% | più di 1.000 miliardi € | 93% | -77% | +267% | 4 su 20 | 244.248 € | 17.475 € | 4 (ci arriva il 100% dei percorsi) | 0% |
| 5% | più di 1.000 miliardi € | 99% | -96% | +213% | 5 su 20 | 361.544 € | 20.041 € | 4 (ci arriva il 95% dei percorsi) | 4% |
| 10% | 0 € (conto azzerato) | 100% | -100% | -85% | 12 su 20 | 0 € (conto azzerato) | - | - | 100% |
