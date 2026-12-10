# Operazioni di più giorni: tante idee sulle valute dal 2007

Seconda parte della fabbrica di strategie: operazioni da 1 a 10 giorni sui 42 mercati a pronti del broker, barre da 1 ora dal 2007. Per indici, oro, petrolio e platino però il broker ha una sola barra al giorno fino al 2018: senza la barra delle 02:00 non c'è nessuna operazione nel 2007-2017. Restano 19 mercati con 20 anni di barre da 1 ora: le valute e l'argento. Costi: spread e swap di oggi. Regole fissate prima (in testa a `research/giorni.py`); i controlli dei punti E e F sono stati aggiunti dopo aver visto quante idee passano, e possono solo togliere idee.

## In breve

- **Provate 874 idee (76.590 varianti)**: IBS, RSI a 2 giorni, serie di chiusure, rotture dei massimi e minimi, giorni forti, giorni della settimana, fine mese.
- **Nel 2007-2017 sembravano ottime 11 idee** (t di almeno 3). Nel 2018-2026 le stesse fanno in media t = +0,8; ne guadagna il 73%.
- **Passano la verifica 22 idee su 874** (guadagno chiaro nel 2018-2026, in almeno 6 anni su 9, anche con costi doppi). Per fortuna ne passerebbero al massimo circa 12.
- **Delle 22 idee che passano, 9 sono solo la spinta del mercato** (comprano o vendono sempre e perdono negli anni in cui il mercato va contro), 3 erano deboli nel 2007-2017 e **10 reggono**.
- **Le idee che reggono, tutte insieme (282 operazioni l'anno), con l'1% a operazione:** anno tipico +40%, anno peggiore -11%, calo massimo 39%; 2.000 € al mese in più di 15 anni.
- **Le idee che reggono, tutte insieme (282 operazioni l'anno), con il 2% a operazione:** anno tipico +82%, anno peggiore -30%, calo massimo 67%; 2.000 € al mese in 11 anni.
- **Con gli swap del passato** (tassi di allora, punto 6) passano 22 idee e ne reggono 9; insieme, con il 2% a operazione: anno tipico +62%, anno peggiore -32%, calo massimo 65%; 2.000 € al mese in 14 anni.

## 1. Per famiglia

| Famiglia | Idee | t media 2007-2017 (scelta) | t media 2018-2026 | Guadagnano nel 2018-2026 | Passano |
|---|---:|---:|---:|---:|---:|
| fine mese | 19 | +0,7 | -0,4 | 16% | 0 |
| giorno forte | 114 | +0,8 | -0,4 | 38% | 3 |
| ibs | 57 | +0,2 | -1,0 | 16% | 1 |
| ibs sopra media 200 | 19 | +1,1 | -0,7 | 26% | 0 |
| rottura | 342 | +0,6 | -0,6 | 36% | 7 |
| rsi2 | 57 | +0,2 | -0,3 | 39% | 3 |
| rsi2 sopra media 200 | 19 | +1,3 | +0,1 | 42% | 2 |
| serie3 | 57 | +0,5 | -0,5 | 35% | 2 |
| settimana | 190 | +0,5 | -0,5 | 36% | 4 |

## 2. Le 10 più belle del 2007-2017

| Mercato | Idea | Uscita | Operazioni | t 2007-2017 | t 2018-2026 | Media 2018-2026 (R) |
|---|---|---|---:|---:|---:|---:|
| USDJPY | chiusura al massimo/minimo di 55 giorni, a favore, solo buy | stop 2,0 escursioni, nessun target, chiusura dopo 10 giorni | 195 + 229 | +4,9 | +0,8 | +0,06 |
| EURUSD | chiusura al massimo/minimo di 55 giorni, a favore, solo sell | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 217 + 164 | +4,3 | -1,2 | -0,09 |
| USDSEK | RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 262 + 294 | +3,9 | +2,4 | +0,12 |
| USDSEK | chiusura al massimo/minimo di 10 giorni, contro, solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 382 + 408 | +3,7 | +2,7 | +0,12 |
| USDSEK | chiusura al massimo/minimo di 20 giorni, contro, solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 252 + 270 | +3,7 | +0,8 | +0,05 |
| USDJPY | chiusura al massimo/minimo di 20 giorni, contro, solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 5 giorni | 341 + 184 | +3,6 | +2,8 | +0,16 |
| EURAUD | chiusura al massimo/minimo di 20 giorni, a favore, solo sell | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 432 + 289 | +3,4 | -1,2 | -0,06 |
| USDSEK | IBS (chiusura vicino al minimo: buy, al massimo: sell), solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 555 + 548 | +3,3 | +2,4 | +0,09 |
| EURUSD | chiusura al massimo/minimo di 20 giorni, a favore, solo sell | stop 2,0 escursioni, nessun target, chiusura dopo 10 giorni | 349 + 305 | +3,2 | +0,4 | +0,02 |
| EURAUD | dopo un giorno forte, a favore, solo sell | stop 1,0 escursioni, target 1 volte lo stop, chiusura dopo 2 giorni | 143 + 100 | +3,1 | -1,9 | -0,15 |

## 3. Le idee che passano

| Mercato | Idea | Uscita | Operazioni 2018-2026 | Vinte | Media (R) | Costi doppi (R) | t 2007-2017 | t 2018-2026 | Anni in guadagno | Anni col mercato contro: in guadagno (R) | Giudizio |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| GBPJPY | buy il lunedì | stop 1,0 escursioni, target 2 volte lo stop, chiusura dopo 3 giorni | 465 | 55% | +0,16 | +0,15 | +0,2 | +3,6 | 8 su 9 | 6 su 9 (+17,5) | debole nel 2007-2017 |
| EURGBP | chiusura al massimo/minimo di 10 giorni, contro, solo sell | stop 2,0 escursioni, nessun target, chiusura dopo 5 giorni | 361 | 60% | +0,13 | +0,12 | +1,9 | +3,6 | 7 su 9 | 4 su 9 (-0,2) | spinta del mercato |
| USDSGD | dopo un giorno forte, a favore, solo buy | stop 2,0 escursioni, nessun target, chiusura dopo 10 giorni | 138 | 55% | +0,30 | +0,28 | +0,5 | +3,1 | 8 su 9 | 6 su 11 (+15,3) | debole nel 2007-2017 |
| USDJPY | RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo buy | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 5 giorni | 250 | 63% | +0,13 | +0,13 | +2,9 | +2,9 | 6 su 9 | 6 su 10 (+22,0) | regge |
| USDJPY | dopo 3 chiusure di fila contro, solo buy | stop 1,0 escursioni, target 1 volte lo stop, chiusura dopo 10 giorni | 208 | 59% | +0,19 | +0,18 | +2,0 | +2,8 | 7 su 9 | 7 su 10 (-4,0) | spinta del mercato |
| EURGBP | chiusura al massimo/minimo di 20 giorni, contro, solo sell | stop 2,0 escursioni, nessun target, chiusura dopo 5 giorni | 234 | 59% | +0,13 | +0,12 | +1,2 | +2,8 | 6 su 9 | 3 su 9 (-6,1) | spinta del mercato |
| USDJPY | chiusura al massimo/minimo di 20 giorni, contro, solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 5 giorni | 184 | 63% | +0,16 | +0,16 | +3,6 | +2,8 | 7 su 9 | 7 su 10 (+25,9) | regge |
| EURJPY | chiusura al massimo/minimo di 55 giorni, contro, solo buy | stop 2,0 escursioni, nessun target, chiusura dopo 10 giorni | 113 | 57% | +0,24 | +0,24 | +0,8 | +2,7 | 8 su 9 | 4 su 8 (-4,4) | spinta del mercato |
| USDSEK | chiusura al massimo/minimo di 10 giorni, contro, solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 408 | 53% | +0,12 | +0,11 | +3,7 | +2,7 | 7 su 9 | 4 su 8 (+2,5) | regge |
| USDJPY | buy il venerdì | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 5 giorni | 463 | 58% | +0,09 | +0,08 | +0,6 | +2,7 | 8 su 9 | 5 su 10 (-16,5) | spinta del mercato |
| USDJPY | buy il lunedì | stop 0,5 escursioni, nessun target, chiusura dopo 10 giorni | 463 | 24% | +0,33 | +0,31 | +0,9 | +2,6 | 6 su 9 | 2 su 10 (-72,7) | spinta del mercato |
| USDCAD | dopo 3 chiusure di fila contro, solo buy | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 1 giorno | 219 | 57% | +0,06 | +0,05 | +1,4 | +2,5 | 8 su 9 | 8 su 11 (+8,8) | regge |
| USDSEK | IBS (chiusura vicino al minimo: buy, al massimo: sell), solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 548 | 52% | +0,09 | +0,08 | +3,3 | +2,4 | 6 su 9 | 4 su 8 (-22,9) | spinta del mercato |
| USDJPY | chiusura al massimo/minimo di 10 giorni, contro, solo buy | stop 2,0 escursioni, nessun target, chiusura dopo 5 giorni | 296 | 60% | +0,11 | +0,11 | +2,9 | +2,4 | 7 su 9 | 7 su 10 (+13,4) | regge |
| NZDUSD | chiusura al massimo/minimo di 20 giorni, a favore, solo sell | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 5 giorni | 338 | 58% | +0,09 | +0,08 | +1,2 | +2,4 | 7 su 9 | 5 su 9 (-3,2) | spinta del mercato |
| USDSEK | RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 294 | 54% | +0,12 | +0,11 | +3,9 | +2,4 | 7 su 9 | 5 su 8 (+17,3) | regge |
| USDZAR | RSI2 solo buy, sopra la media di 200 giorni | stop 0,5 escursioni, target 1 volte lo stop, chiusura dopo 3 giorni | 119 | 61% | +0,20 | +0,17 | +2,5 | +2,2 | 7 su 9 | 4 su 6 (+1,1) | regge |
| EURGBP | RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo sell | stop 0,5 escursioni, target 2 volte lo stop, chiusura dopo 2 giorni | 266 | 46% | +0,17 | +0,13 | +1,0 | +2,1 | 8 su 9 | 6 su 9 (+4,4) | regge |
| USDCAD | buy il martedì | stop 2,0 escursioni, nessun target, chiusura dopo 10 giorni | 463 | 51% | +0,10 | +0,09 | +0,8 | +2,1 | 6 su 9 | 2 su 11 (-46,6) | spinta del mercato |
| USDCHF | dopo un giorno forte, a favore, solo sell | stop 0,5 escursioni, target 2 volte lo stop, chiusura dopo 3 giorni | 118 | 45% | +0,28 | +0,22 | +0,7 | +2,1 | 8 su 9 | 6 su 9 (+10,2) | debole nel 2007-2017 |
| GBPUSD | RSI2 solo buy, sopra la media di 200 giorni | stop 1,0 escursioni, target 2 volte lo stop, chiusura dopo 1 giorno | 116 | 56% | +0,11 | +0,10 | +1,3 | +2,1 | 7 su 9 | 5 su 8 (+4,9) | regge |
| USDCHF | dopo un giorno forte, a favore | stop 0,5 escursioni, target 2 volte lo stop, chiusura dopo 3 giorni | 260 | 42% | +0,18 | +0,14 | +1,8 | +2,0 | 9 su 9 | - | regge |

## 4. Gestione aggressiva

Rischio fisso a operazione con interesse composto, leva massima 1:1000, partenza 100 €. Le operazioni aperte insieme si sommano.

**USDJPY: chiusura al massimo/minimo di 55 giorni, a favore, solo buy** (rischio che fa crescere di più: 35,9% col 2007-2017, 4,8% col 2018-2026)

| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | Calo massimo dal 2018 |
|---|---:|---:|---:|---:|
| 2% | 380 € | 106 € | 1% | 40% |
| 5% | 1.280 € | 67,41 € | -4% | 74% |
| 20% | 449 € | 0 € (conto azzerato) | - | 100% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |

**EURUSD: chiusura al massimo/minimo di 55 giorni, a favore, solo sell** (rischio che fa crescere di più: 30,5% col 2007-2017, 0,0% col 2018-2026)

| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | Calo massimo dal 2018 |
|---|---:|---:|---:|---:|
| 2% | 317 € | 69,26 € | -4% | 54% |
| 5% | 921 € | 29,92 € | -13% | 88% |
| 20% | 72,90 € | 0 € (conto azzerato) | - | 100% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |

**USDSEK: RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo buy** (rischio che fa crescere di più: 27,0% col 2007-2017, 16,6% col 2018-2026)

| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | Calo massimo dal 2018 |
|---|---:|---:|---:|---:|
| 2% | 296 € | 183 € | 7% | 34% |
| 5% | 992 € | 293 € | 13% | 70% |
| 20% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |

**GBPJPY: buy il lunedì** (rischio che fa crescere di più: 0,8% col 2007-2017, 18,6% col 2018-2026)

| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | Calo massimo dal 2018 |
|---|---:|---:|---:|---:|
| 2% | 97,98 € | 423 € | 17% | 20% |
| 5% | 63,69 € | 2.673 € | 44% | 44% |
| 20% | 0 € (conto azzerato) | 121.211 € | 121% | 94% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |

**EURGBP: chiusura al massimo/minimo di 10 giorni, contro, solo sell** (rischio che fa crescere di più: 11,3% col 2007-2017, 28,3% col 2018-2026)

| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | Calo massimo dal 2018 |
|---|---:|---:|---:|---:|
| 2% | 171 € | 242 € | 10% | 22% |
| 5% | 230 € | 705 € | 24% | 48% |
| 20% | 0 € (conto azzerato) | 167 € | 6% | 100% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |

**USDSGD: dopo un giorno forte, a favore, solo buy** (rischio che fa crescere di più: 3,9% col 2007-2017, 29,1% col 2018-2026)

| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | Calo massimo dal 2018 |
|---|---:|---:|---:|---:|
| 2% | 108 € | 211 € | 9% | 10% |
| 5% | 95,05 € | 510 € | 20% | 24% |
| 20% | 2,82 € | 2.757 € | 45% | 74% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |

**USDJPY: RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo buy** (rischio che fa crescere di più: 20,7% col 2007-2017, 24,3% col 2018-2026)

| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | Calo massimo dal 2018 |
|---|---:|---:|---:|---:|
| 2% | 199 € | 187 € | 7% | 20% |
| 5% | 418 € | 402 € | 17% | 45% |
| 20% | 0 € (conto azzerato) | 149 € | 5% | 99% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |

**USDJPY: dopo 3 chiusure di fila contro, solo buy** (rischio che fa crescere di più: 10,9% col 2007-2017, 19,4% col 2018-2026)

| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | Calo massimo dal 2018 |
|---|---:|---:|---:|---:|
| 2% | 179 € | 205 € | 8% | 21% |
| 5% | 295 € | 482 € | 19% | 46% |
| 20% | 0 € (conto azzerato) | 182 € | 7% | 97% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |

**EURGBP: chiusura al massimo/minimo di 20 giorni, contro, solo sell** (rischio che fa crescere di più: 8,4% col 2007-2017, 26,4% col 2018-2026)

| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | Calo massimo dal 2018 |
|---|---:|---:|---:|---:|
| 2% | 132 € | 175 € | 6% | 21% |
| 5% | 133 € | 343 € | 15% | 47% |
| 20% | 0 € (conto azzerato) | 136 € | 3% | 99% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |

**USDJPY: chiusura al massimo/minimo di 20 giorni, contro, solo buy** (rischio che fa crescere di più: 26,7% col 2007-2017, 25,4% col 2018-2026)

| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | Calo massimo dal 2018 |
|---|---:|---:|---:|---:|
| 2% | 248 € | 174 € | 6% | 16% |
| 5% | 704 € | 341 € | 15% | 36% |
| 20% | 0 € (conto azzerato) | 272 € | 12% | 94% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |

**EURJPY: chiusura al massimo/minimo di 55 giorni, contro, solo buy** (rischio che fa crescere di più: 5,2% col 2007-2017, 29,5% col 2018-2026)

| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | Calo massimo dal 2018 |
|---|---:|---:|---:|---:|
| 2% | 111 € | 165 € | 6% | 19% |
| 5% | 73,64 € | 294 € | 13% | 43% |
| 20% | 0 € (conto azzerato) | 135 € | 3% | 98% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |

**USDSEK: chiusura al massimo/minimo di 10 giorni, contro, solo buy** (rischio che fa crescere di più: 21,9% col 2007-2017, 15,5% col 2018-2026)

| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | Calo massimo dal 2018 |
|---|---:|---:|---:|---:|
| 2% | 319 € | 223 € | 9% | 51% |
| 5% | 857 € | 327 € | 14% | 88% |
| 20% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |

**USDJPY: buy il venerdì** (rischio che fa crescere di più: 4,0% col 2007-2017, 18,0% col 2018-2026)

| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | Calo massimo dal 2018 |
|---|---:|---:|---:|---:|
| 2% | 118 € | 211 € | 9% | 16% |
| 5% | 126 € | 549 € | 21% | 37% |
| 20% | 0 € (conto azzerato) | 3.406 € | 48% | 92% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |

**tutte le 22 idee che passano insieme**

| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | Calo massimo dal 2018 |
|---|---:|---:|---:|---:|
| 2% | 12.809 € | 16,9 milioni € | 284% | 80% |
| 5% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |
| 20% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | - | 100% |

## 5. Le idee che reggono, su tutta la storia (2007-2026)

Rischio fisso a operazione, operazioni sovrapposte come nella realtà. "Anno tipico" = la crescita di un anno a metà dei casi; i percorsi di 15 anni sono fatti di anni veri estratti a caso. Il conto che rende 2.000 € al mese è quello che, crescendo come l'anno tipico, guadagna 2.000 € al mese.

| Idea | Operazioni l'anno | Media (R) | t | Rischio | Anno tipico | Anno peggiore | Calo massimo | 2.000 € al mese dopo (anni) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| USDJPY: RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo buy | 32 | +0,11 | +4,1 | 10% | +36% | -67% | 91% | più di 15 |
| USDJPY: chiusura al massimo/minimo di 20 giorni, contro, solo buy | 27 | +0,15 | +4,6 | 10% | +31% | -59% | 68% | più di 15 |
| USDSEK: chiusura al massimo/minimo di 10 giorni, contro, solo buy | 46 | +0,15 | +4,5 | 5% | +34% | -72% | 88% | più di 15 |
| USDCAD: dopo 3 chiusure di fila contro, solo buy | 28 | +0,03 | +2,7 | 35% | +27% | -70% | 82% | più di 15 |
| USDJPY: chiusura al massimo/minimo di 10 giorni, contro, solo buy | 40 | +0,10 | +3,8 | 10% | +7% | -67% | 91% | più di 15 |
| USDSEK: RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo buy | 32 | +0,17 | +4,4 | 5% | +22% | -53% | 70% | più di 15 |
| USDZAR: RSI2 solo buy, sopra la media di 200 giorni | 15 | +0,20 | +3,4 | 10% | +6% | -29% | 61% | più di 15 |
| EURGBP: RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo sell | 34 | +0,11 | +2,1 | 5% | +16% | -40% | 62% | più di 15 |
| GBPUSD: RSI2 solo buy, sopra la media di 200 giorni | 12 | +0,09 | +2,4 | 35% | +41% | -67% | 97% | più di 15 |
| USDCHF: dopo un giorno forte, a favore | 29 | +0,16 | +2,7 | 10% | +12% | -48% | 82% | più di 15 |

Per ogni idea il rischio che fa crescere di più dopo 5 anni senza azzerare più dell'1% dei conti.

**le 10 idee che reggono, insieme**: 5.603 operazioni (282 l'anno), in media +0,13 R, t = +10,1.

| Rischio per operazione | 100 € dal 2007 a oggi | Calo massimo | Anno peggiore | Anno tipico | Anni in perdita | Dopo 5 anni (a metà dei casi) | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € | Conti azzerati in 15 anni |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1% | 53.411 € | 39% | -11% | +40% | 4 su 20 | 487 € | 70.508 € | più di 15 (ci arriva il 3% dei percorsi) | 0% |
| 2% | 6,0 milioni € | 67% | -30% | +82% | 4 su 20 | 1.687 € | 39.006 € | 11 (ci arriva l'87% dei percorsi) | 0% |
| 5% | 370,3 milioni € | 99% | -87% | +157% | 5 su 20 | 4.712 € | 24.449 € | 7 (ci arriva il 90% dei percorsi) | 2% |
| 10% | 0 € (conto azzerato) | 100% | -100% | -91% | 12 su 20 | 0 € (conto azzerato) | - | - | 100% |
| 20% | 0 € (conto azzerato) | 100% | -100% | -100% | 20 su 20 | 0 € (conto azzerato) | - | - | 100% |
| 35% | 0 € (conto azzerato) | 100% | -100% | -100% | 20 su 20 | 0 € (conto azzerato) | - | - | 100% |

## 6. Con gli swap del passato

Gli swap di oggi valgono per tutti gli anni solo per comodità: negli anni passati i tassi erano diversi. Rifatta tutta la prova con gli swap spostati mese per mese con i tassi del passato.

Passano 22 idee; 7 sono la spinta del mercato, 6 erano deboli nel 2007-2017, **9 reggono**:

| Mercato | Idea | Uscita | t 2007-2017 | t 2018-2026 |
|---|---|---|---:|---:|
| EURGBP | chiusura al massimo/minimo di 10 giorni, contro, solo sell | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 5 giorni | +1,5 | +3,7 |
| USDJPY | chiusura al massimo/minimo di 20 giorni, contro, solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 5 giorni | +3,2 | +2,7 |
| USDJPY | RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo buy | stop 1,0 escursioni, target 1 volte lo stop, chiusura dopo 10 giorni | +2,5 | +2,7 |
| USDCAD | dopo 3 chiusure di fila contro, solo buy | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 1 giorno | +1,0 | +2,4 |
| USDSEK | RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | +3,4 | +2,3 |
| USDJPY | chiusura al massimo/minimo di 10 giorni, contro, solo buy | stop 2,0 escursioni, nessun target, chiusura dopo 5 giorni | +2,3 | +2,3 |
| USDZAR | RSI2 solo buy, sopra la media di 200 giorni | stop 0,5 escursioni, target 1 volte lo stop, chiusura dopo 3 giorni | +2,4 | +2,2 |
| GBPUSD | RSI2 solo buy, sopra la media di 200 giorni | stop 1,0 escursioni, target 2 volte lo stop, chiusura dopo 1 giorno | +1,3 | +2,0 |
| USDCHF | dopo un giorno forte, a favore | stop 0,5 escursioni, target 2 volte lo stop, chiusura dopo 3 giorni | +1,8 | +2,0 |

**le 9 idee che reggono, insieme** (swap del passato): 5.044 operazioni (254 l'anno), in media +0,11 R, t = +9,3.

| Rischio per operazione | 100 € dal 2007 a oggi | Calo massimo | Anno peggiore | Anno tipico | Anni in perdita | Dopo 5 anni (a metà dei casi) | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € | Conti azzerati in 15 anni |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1% | 18.200 € | 38% | -14% | +30% | 3 su 20 | 373 € | 91.506 € | più di 15 (ci arriva meno dell'1% dei percorsi) | 0% |
| 2% | 1,2 milioni € | 65% | -32% | +62% | 4 su 20 | 1.123 € | 48.471 € | 14 (ci arriva il 70% dei percorsi) | 0% |
| 5% | 310,5 milioni € | 99% | -87% | +163% | 5 su 20 | 5.059 € | 23.793 € | 7 (ci arriva il 91% dei percorsi) | 1% |
| 10% | 0 € (conto azzerato) | 100% | -100% | -51% | 11 su 20 | 0 € (conto azzerato) | - | - | 100% |
| 20% | 0 € (conto azzerato) | 100% | -100% | -100% | 19 su 20 | 0 € (conto azzerato) | - | - | 100% |
| 35% | 0 € (conto azzerato) | 100% | -100% | -100% | 20 su 20 | 0 € (conto azzerato) | - | - | 100% |
