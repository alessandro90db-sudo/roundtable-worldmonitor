# Operazioni di più giorni su indici, oro, petrolio e platino

Le idee di `research/giorni.py` (IBS, RSI a 2 giorni, serie di chiusure, rotture, giorni forti, giorni della settimana, fine mese) sui 18 mercati che fino a novembre 2018 hanno una sola barra al giorno: in quei giorni si entra e si esce al primo prezzo del giorno. Scelta fino al 2017, verifica sul 2018-2026. Sempre da pessimisti (se lo stop è dentro una barra, si esce allo stop), swap del passato, chi vende paga lo spread dell'uscita. Regole fissate prima, in testa a `research/giorni_b.py`.

## In breve

- **Provate 811 idee (37.260 varianti)** su 18 mercati.
- **Fino al 2017 sembravano ottime 21 idee** (t di almeno 3). Nel 2018-2026 le stesse fanno in media t = -0,0; ne guadagna il 52%.
- **Passano la verifica 23 idee su 811**; per fortuna ne passerebbero al massimo circa 6.
- **Delle 23 idee che passano**: 6 spinta del mercato, 8 deboli nella scelta, 1 vive dello swap del petrolio di oggi (punto F), **8 reggono**.
- **Le idee che reggono, insieme (249 operazioni l'anno, 7 gruppi di idee simili), con l'1% a operazione (diviso nel gruppo):** anno tipico +37%, anno peggiore -12%, calo massimo 43%.
- **Le idee che reggono, insieme (249 operazioni l'anno, 7 gruppi di idee simili), con il 2% a operazione (diviso nel gruppo):** anno tipico +62%, anno peggiore -28%, calo massimo 68%.

## 1. Per famiglia

| Famiglia | Idee | t media fino al 2017 (scelta) | t media 2018-2026 | Guadagnano nel 2018-2026 | Passano |
|---|---:|---:|---:|---:|---:|
| fine mese | 18 | +0,5 | -0,1 | 44% | 0 |
| giorno forte | 108 | +0,4 | -0,5 | 36% | 3 |
| ibs | 54 | +0,1 | -1,1 | 20% | 0 |
| ibs sopra media 200 | 18 | +0,6 | -0,3 | 33% | 0 |
| rottura | 308 | +0,2 | -0,7 | 35% | 10 |
| rsi2 | 54 | +0,1 | -0,6 | 30% | 0 |
| rsi2 sopra media 200 | 17 | +1,6 | -0,0 | 53% | 0 |
| serie3 | 54 | +0,2 | -1,0 | 24% | 1 |
| settimana | 180 | +0,2 | -0,7 | 30% | 9 |

## 2. Le 10 più belle fino al 2017

| Mercato | Idea | Uscita | Operazioni | t fino al 2017 | t 2018-2026 | Media 2018-2026 (R) |
|---|---|---|---:|---:|---:|---:|
| CAC 40 | chiusura al massimo/minimo di 20 giorni, contro, solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 167 + 209 | +4,5 | +1,0 | +0,07 |
| S&P 500 | RSI2 solo buy, sopra la media di 200 giorni | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 2 giorni | 98 + 140 | +4,4 | +0,7 | +0,04 |
| Russell 2000 | RSI2 solo buy, sopra la media di 200 giorni | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 2 giorni | 71 + 132 | +4,3 | -0,1 | -0,00 |
| CAC 40 | chiusura al massimo/minimo di 55 giorni, contro, solo buy | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 10 giorni | 67 + 106 | +4,2 | -0,9 | -0,08 |
| S&P 500 | chiusura al massimo/minimo di 10 giorni, contro, solo buy | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 10 giorni | 218 + 299 | +4,1 | +0,6 | +0,03 |
| Nikkei 225 | chiusura al massimo/minimo di 20 giorni, a favore, solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 299 + 355 | +3,9 | -0,4 | -0,02 |
| Nikkei 225 | chiusura al massimo/minimo di 55 giorni, a favore, solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 226 + 217 | +3,9 | -1,2 | -0,08 |
| AEX | chiusura al massimo/minimo di 20 giorni, contro, solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 138 + 193 | +3,6 | +1,3 | +0,10 |
| S&P 500 | RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo buy | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 5 giorni | 156 + 222 | +3,6 | +1,6 | +0,08 |
| Russell 2000 | IBS (chiusura vicino al minimo: buy, al massimo: sell), solo buy | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 5 giorni | 240 + 455 | +3,6 | +0,7 | +0,02 |

## 3. Le idee che passano

| Mercato | Idea | Uscita | Operazioni 2018-2026 | Media (R) | Costi doppi (R) | t fino al 2017 | t 2018-2026 | Senza swap a favore | Anni in guadagno | Anni col mercato contro: in guadagno (R) | Giudizio |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Brent | chiusura al massimo/minimo di 55 giorni, a favore, solo buy | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 5 giorni | 237 | +0,22 | +0,22 | +3,0 | +5,3 | +4,5 | 8 su 9 | 7 su 8 (+25,7) | regge |
| WTI | chiusura al massimo/minimo di 10 giorni, a favore, solo buy | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 10 giorni | 532 | +0,16 | +0,16 | +0,6 | +4,4 | +3,7 | 6 su 9 | 5 su 8 (+37,1) | debole nella scelta |
| WTI | chiusura al massimo/minimo di 55 giorni, a favore, solo buy | stop 1,0 escursioni, target 1 volte lo stop, chiusura dopo 10 giorni | 271 | +0,25 | +0,23 | +1,1 | +4,2 | +3,8 | 6 su 9 | 5 su 8 (+37,5) | regge |
| Oro | chiusura al massimo/minimo di 20 giorni, a favore, solo buy | stop 2,0 escursioni, target 1 volte lo stop, chiusura dopo 10 giorni | 356 | +0,17 | +0,09 | +0,5 | +3,7 | +3,7 | 7 su 9 | 2 su 7 (-28,7) | spinta del mercato |
| WTI | buy il lunedì | stop 1,0 escursioni, nessun target, chiusura dopo 10 giorni | 461 | +0,27 | +0,26 | +0,7 | +3,2 | +2,8 | 7 su 9 | 4 su 8 (+61,0) | debole nella scelta |
| IBEX 35 | chiusura al massimo/minimo di 20 giorni, contro, solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 193 | +0,23 | +0,17 | +1,0 | +2,9 | +2,9 | 7 su 9 | 5 su 7 (+27,9) | regge |
| Brent | buy il lunedì | stop 1,0 escursioni, nessun target, chiusura dopo 10 giorni | 458 | +0,25 | +0,24 | +1,1 | +2,8 | +2,1 | 8 su 9 | 5 su 8 (-10,3) | spinta del mercato |
| Brent | buy il venerdì | stop 2,0 escursioni, nessun target, chiusura dopo 10 giorni | 453 | +0,13 | +0,12 | +1,2 | +2,7 | +1,7 | 7 su 9 | 4 su 8 (-25,1) | spinta del mercato |
| WTI | buy il martedì | stop 2,0 escursioni, nessun target, chiusura dopo 10 giorni | 463 | +0,13 | +0,12 | +1,0 | +2,6 | +2,0 | 7 su 9 | 3 su 8 (-2,5) | spinta del mercato |
| Brent | buy il mercoledì | stop 0,5 escursioni, nessun target, chiusura dopo 3 giorni | 461 | +0,21 | +0,19 | +2,6 | +2,5 | +2,1 | 8 su 9 | 7 su 8 (+33,2) | regge |
| WTI | buy il mercoledì | stop 0,5 escursioni, nessun target, chiusura dopo 10 giorni | 461 | +0,29 | +0,27 | +2,1 | +2,5 | +2,0 | 6 su 9 | 4 su 8 (+91,4) | regge |
| WTI | buy il giovedì | stop 1,0 escursioni, nessun target, chiusura dopo 10 giorni | 463 | +0,20 | +0,19 | +1,0 | +2,4 | +2,0 | 7 su 9 | 5 su 8 (+35,1) | debole nella scelta |
| Hang Seng | dopo 3 chiusure di fila contro, solo sell | stop 0,5 escursioni, nessun target, chiusura dopo 1 giorno | 275 | +0,17 | +0,15 | +0,0 | +2,4 | +2,4 | 8 su 9 | 6 su 8 (+8,4) | debole nella scelta |
| Brent | chiusura al massimo/minimo di 20 giorni, a favore, solo buy | stop 0,5 escursioni, target 2 volte lo stop, chiusura dopo 5 giorni | 348 | +0,18 | +0,16 | +2,1 | +2,4 | +2,0 | 8 su 9 | 6 su 8 (+22,0) | regge |
| Oro | buy il venerdì | stop 1,0 escursioni, nessun target, chiusura dopo 1 giorno | 454 | +0,08 | +0,05 | +2,7 | +2,3 | +2,3 | 8 su 9 | 5 su 7 (+11,5) | regge |
| Brent | chiusura al massimo/minimo di 55 giorni, contro, solo buy | stop 0,5 escursioni, nessun target, chiusura dopo 10 giorni | 117 | +0,57 | +0,54 | -0,4 | +2,2 | +2,0 | 8 su 9 | 5 su 8 (+20,8) | debole nella scelta |
| Brent | buy il martedì | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 462 | +0,09 | +0,09 | +1,6 | +2,1 | +1,1 | 7 su 9 | 4 su 8 (-16,2) | spinta del mercato |
| Euro Stoxx 50 | chiusura al massimo/minimo di 20 giorni, contro, solo buy | stop 2,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 199 | +0,15 | +0,09 | +2,1 | +2,1 | +2,1 | 6 su 9 | 2 su 5 (+2,8) | regge |
| Brent | chiusura al massimo/minimo di 10 giorni, contro, solo buy | stop 0,5 escursioni, nessun target, chiusura dopo 2 giorni | 346 | +0,18 | +0,16 | -0,0 | +2,1 | +1,9 | 7 su 9 | 4 su 8 (+1,3) | debole nella scelta |
| FTSE MIB | chiusura al massimo/minimo di 10 giorni, a favore, solo buy | stop 1,0 escursioni, nessun target, chiusura dopo 10 giorni | 557 | +0,16 | +0,04 | +0,3 | +2,1 | +2,1 | 7 su 9 | 2 su 5 (+21,9) | debole nella scelta |
| Nikkei 225 | dopo un giorno forte, a favore, solo buy | stop 0,5 escursioni, nessun target, chiusura dopo 10 giorni | 172 | +0,54 | +0,48 | +1,7 | +2,1 | +2,1 | 7 su 9 | 1 su 3 (-4,0) | spinta del mercato |
| China A50 | dopo un giorno forte, contro | stop 0,5 escursioni, nessun target, chiusura dopo 2 giorni | 266 | +0,22 | +0,17 | +0,4 | +2,0 | +2,0 | 7 su 9 | - | debole nella scelta |
| WTI | dopo un giorno forte, a favore, solo buy | stop 1,0 escursioni, target 2 volte lo stop, chiusura dopo 10 giorni | 132 | +0,25 | +0,23 | +1,1 | +2,0 | +1,8 | 6 su 9 | 5 su 8 (+18,5) | swap del petrolio |

Senza swap a favore: la t del 2018-2026 con gli swap che si incassano messi a zero (conta per l'energia, punto F).

## 4. Le idee che reggono, insieme

**le 8 idee che reggono, insieme, con i pesi del paniere (7 gruppi)**: 4.847 operazioni (249 l'anno, dal 2007), in media +0,18 R, t = +8,1.

| Rischio per operazione | 100 € dal 2007 a oggi | Calo massimo | Anno peggiore | Anno tipico | Anni in perdita | Dopo 5 anni (a metà dei casi) | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € | Conti azzerati in 15 anni |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1% | 101.336 € | 43% | -12% | +37% | 3 su 20 | 536 € | 75.493 € | più di 15 (ci arriva il 16% dei percorsi) | 0% |
| 2% | 7,9 milioni € | 68% | -28% | +62% | 3 su 20 | 1.547 € | 48.669 € | 12 (ci arriva l'83% dei percorsi) | 0% |
| 3% | 81,7 milioni € | 84% | -44% | +68% | 4 su 20 | 2.701 € | 45.264 € | 9 (ci arriva il 91% dei percorsi) | 0% |
| 5% | 67,3 milioni € | 97% | -72% | +66% | 7 su 20 | 2.668 € | 46.162 € | 9 (ci arriva l'84% dei percorsi) | 0% |
| 10% | 0 € (conto azzerato) | 100% | -100% | -27% | 12 su 20 | 0 € (conto azzerato) | - | - | 88% |
