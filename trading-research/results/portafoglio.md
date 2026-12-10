# Il paniere: tutte le idee che reggono sullo stesso conto

Tutto quello che ha passato le prove degli studi precedenti, sullo stesso conto dal 2007 al 2026: 9 idee di più giorni (studio `giorni`, con gli swap del passato) e 2 varianti dell'idea confermata dentro la giornata (studio `fabbrica`: USDJPY, buy alla rottura del massimo della notte asiatica). Nessuna idea nuova: qui si prova solo come gestire il rischio. Regole fissate prima, in testa a `research/portafoglio.py`.

## In breve

- **8.958 operazioni in 20 anni (451 l'anno)**, in media +0,12 R a operazione, t = +10,3.
- **Con il 2% a operazione** (rischio fisso): anno tipico +97%, anno peggiore -35%, calo massimo 60%; 100 € messi a inizio anno, dopo 5 anni: 3.371 € a metà dei casi, 274 € nel caso peggiore; 2.000 € al mese in 10 anni.
- **Con il 3% a operazione** (rischio fisso): anno tipico +155%, anno peggiore -53%, calo massimo 77%; 100 € messi a inizio anno, dopo 5 anni: 13.086 € a metà dei casi, 299 € nel caso peggiore; 2.000 € al mese in 7 anni.
- **Con il 4% e il freno** (metà rischio quando il conto è più del 25% sotto il massimo): anno tipico +117%, anno peggiore -25%, calo massimo 65%; 100 € messi a inizio anno, dopo 5 anni: 13.337 € a metà dei casi, 221 € nel caso peggiore; 2.000 € al mese in 7 anni.
- **Il tetto al rischio aperto frena troppo**: con il 2% anno tipico +22%.
- **Solo negli anni di verifica (2018-2026)**, con il 2%: anno tipico +106%, nessun anno in perdita (il peggiore +14%), calo massimo 38%.
- **Se metà del guadagno fosse fortuna**, con il 2%: anno tipico +37%, anno peggiore -56%, calo massimo 79%; i 2.000 € al mese in 15 anni li raggiunge il 14% dei percorsi.
- **Con 100 € serve un conto cent.** Su un conto standard il lotto minimo (0,01) rischia da 2 a 18 € a operazione: partendo con 100 € il conto si azzera in 9 partenze su 16. Per rischiare il 2% su un conto standard servono circa 1.410 €.
- **Una crescita del 70-80% al giorno non c'è**: il meglio che regge è il conto che raddoppia o triplica in un anno tipico, con cali che possono superare la metà del conto.

## 1. Le idee

| Idea | Operazioni | L'anno | Media (R) | t 2007-2026 | t 2018-2026 | Gruppo | Peso | Rischio del lotto minimo (conto standard, a metà dei casi) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EURGBP: chiusura al massimo/minimo di 10 giorni, contro, solo sell | 900 | 45 | +0,08 | +3,5 | +3,7 | 1 | 1,00 | 13,67 € |
| USDJPY: chiusura al massimo/minimo di 20 giorni, contro, solo buy | 525 | 27 | +0,14 | +4,1 | +2,7 | 2 | 0,50 | 14,10 € |
| USDJPY: RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo buy | 627 | 32 | +0,14 | +3,6 | +2,7 | 3 | 1,00 | 6,73 € |
| USDCAD: dopo 3 chiusure di fila contro, solo buy | 555 | 28 | +0,03 | +2,4 | +2,4 | 4 | 1,00 | 11,92 € |
| USDSEK: RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo buy | 556 | 32 | +0,16 | +4,0 | +2,3 | 5 | 1,00 | 17,77 € |
| USDJPY: chiusura al massimo/minimo di 10 giorni, contro, solo buy | 797 | 40 | +0,09 | +3,2 | +2,3 | 2 | 0,50 | 13,62 € |
| USDZAR: RSI2 solo buy, sopra la media di 200 giorni | 277 | 15 | +0,19 | +3,3 | +2,2 | 6 | 1,00 | 6,67 € |
| GBPUSD: RSI2 solo buy, sopra la media di 200 giorni | 227 | 12 | +0,09 | +2,4 | +2,0 | 7 | 1,00 | 8,61 € |
| USDCHF: dopo un giorno forte, a favore | 580 | 29 | +0,16 | +2,7 | +2,0 | 8 | 1,00 | 3,25 € |
| USDJPY: rottura: notte asiatica 01-10, solo buy | 1.850 | 93 | +0,17 | +4,3 | +3,3 | 9 | 0,50 | 1,53 € |
| USDJPY: rottura: notte asiatica 01-09, solo buy | 2.064 | 104 | +0,09 | +4,3 | +3,0 | 9 | 0,50 | 3,35 € |

Gruppo: idee con guadagni mensili simili (correlazione oltre 0,5); ogni idea di un gruppo di n rischia 1/n. Rischio del lotto minimo: quanti euro si perdono allo stop con 0,01 lotti.

## 2. Le gestioni, 2007-2026

| Gestione | Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rischio fisso | 1% | 92.699 € | 35% | +45% | -16% | 2 su 20 | 660 € | 190 € | 0 su 16 | 63.986 € | più di 15 (il 12% dei percorsi) |
| rischio fisso | 2% | 28,3 milioni € | 60% | +97% | -35% | 3 su 20 | 3.371 € | 274 € | 0 su 16 | 34.302 € | 10 (il 95% dei percorsi) |
| rischio fisso | 3% | 2,9 miliardi € | 77% | +155% | -53% | 3 su 20 | 13.086 € | 299 € | 0 su 16 | 24.654 € | 7 (il 99% dei percorsi) |
| rischio fisso | 4% | 104,3 miliardi € | 88% | +213% | -70% | 4 su 20 | 39.099 € | 248 € | 0 su 16 | 20.065 € | 5 (il 99% dei percorsi) |
| rischio fisso | 5% | più di 1.000 miliardi € | 94% | +265% | -83% | 5 su 20 | 91.916 € | 154 € | 0 su 16 | 17.556 € | 5 (il 99% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 1% | 4.049 € | 18% | +11% | -4% | 3 su 20 | 271 € | 120 € | 0 su 16 | 220.282 € | più di 15 |
| tetto al rischio aperto (3 operazioni) | 2% | 100.853 € | 34% | +22% | -10% | 3 su 20 | 648 € | 128 € | 0 su 16 | 120.566 € | più di 15 (il 10% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 3% | 1,6 milioni € | 47% | +31% | -17% | 5 su 20 | 1.368 € | 121 € | 0 su 16 | 88.730 € | 15 (il 58% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 4% | 15,5 milioni € | 59% | +38% | -25% | 5 su 20 | 2.563 € | 102 € | 0 su 16 | 74.225 € | 11 (l'81% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 5% | 97,5 milioni € | 69% | +42% | -34% | 6 su 20 | 4.275 € | 77,63 € | 0 su 16 | 67.085 € | 10 (l'87% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 1% | 52.675 € | 32% | +35% | -15% | 3 su 20 | 615 € | 148 € | 0 su 16 | 79.847 € | più di 15 (il 4% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 2% | 4,2 milioni € | 46% | +50% | -23% | 4 su 20 | 2.430 € | 162 € | 0 su 16 | 57.814 € | 12 (il 77% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 3% | 116,0 milioni € | 58% | +80% | -23% | 2 su 20 | 5.133 € | 240 € | 0 su 16 | 39.982 € | 9 (il 96% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 4% | 3,1 miliardi € | 65% | +117% | -25% | 4 su 20 | 13.337 € | 221 € | 0 su 16 | 29.900 € | 7 (il 99% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 5% | 6,8 miliardi € | 74% | +125% | -38% | 4 su 20 | 11.573 € | 180 € | 0 su 16 | 28.663 € | 7 (il 99% dei percorsi) |

Partenze: 100 € messi il 1° gennaio di ogni anno; il conto 5 anni dopo. Anni per arrivare al conto che rende 2.000 € al mese: percorsi di 15 anni fatti con gli anni veri estratti a caso (a metà dei percorsi; tra parentesi quanti ci arrivano).

## 3. Solo gli anni di verifica, 2018-2026

| Gestione | Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rischio fisso | 1% | 3.103 € | 21% | +49% | +9% | 0 su 9 | 704 € | 600 € | 0 su 5 | 59.079 € | più di 15 (il 21% dei percorsi) |
| rischio fisso | 2% | 61.588 € | 38% | +106% | +14% | 0 su 9 | 3.875 € | 2.878 € | 0 su 5 | 32.204 € | 9 (il 100% dei percorsi) |
| rischio fisso | 3% | 805.836 € | 53% | +166% | +15% | 0 su 9 | 16.956 € | 11.169 € | 0 su 5 | 23.568 € | 6 (il 100% dei percorsi) |
| rischio fisso | 4% | 7,1 milioni € | 64% | +221% | +12% | 0 su 9 | 59.578 € | 35.341 € | 0 su 5 | 19.587 € | 5 (il 100% dei percorsi) |
| rischio fisso | 5% | 42,6 milioni € | 74% | +266% | +5% | 0 su 9 | 169.094 € | 88.045 € | 0 su 5 | 17.525 € | 4 (il 100% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 1% | 493 € | 18% | +11% | -4% | 1 su 9 | 271 € | 215 € | 0 su 5 | 223.998 € | più di 15 |
| tetto al rischio aperto (3 operazioni) | 2% | 1.954 € | 34% | +22% | -10% | 1 su 9 | 643 € | 411 € | 0 su 5 | 121.698 € | più di 15 (il 7% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 3% | 6.279 € | 47% | +31% | -17% | 2 su 9 | 1.346 € | 695 € | 0 su 5 | 88.761 € | 15 (il 54% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 4% | 16.441 € | 58% | +38% | -25% | 2 su 9 | 2.496 € | 1.048 € | 0 su 5 | 73.432 € | 12 (il 78% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 5% | 35.231 € | 67% | +43% | -34% | 3 su 9 | 4.114 € | 1.414 € | 0 su 5 | 65.457 € | 10 (l'86% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 1% | 3.103 € | 21% | +49% | +9% | 0 su 9 | 704 € | 600 € | 0 su 5 | 59.079 € | più di 15 (il 21% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 2% | 27.172 € | 35% | +76% | +7% | 0 su 9 | 2.473 € | 1.590 € | 0 su 5 | 41.589 € | 10 (il 98% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 3% | 118.042 € | 44% | +86% | +4% | 0 su 9 | 5.486 € | 3.672 € | 0 su 5 | 37.555 € | 8 (il 100% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 4% | 473.287 € | 49% | +134% | +5% | 0 su 9 | 17.948 € | 8.576 € | 0 su 5 | 27.301 € | 7 (il 100% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 5% | 653.793 € | 58% | +135% | +1% | 0 su 9 | 15.278 € | 5.155 € | 0 su 5 | 27.040 € | 6 (il 100% dei percorsi) |

## 4. Se metà del guadagno fosse fortuna

Delle idee che passano una verifica, alcune passano per fortuna (negli studi di origine circa la metà di quelle che passano). Qui ogni operazione perde metà del guadagno medio della sua idea.

| Gestione | Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rischio fisso | 1% | 2.338 € | 50% | +20% | -31% | 7 su 20 | 262 € | 68,61 € | 0 su 16 | 127.901 € | più di 15 |
| rischio fisso | 2% | 18.428 € | 79% | +37% | -56% | 7 su 20 | 526 € | 35,47 € | 0 su 16 | 74.712 € | più di 15 (il 14% dei percorsi) |
| rischio fisso | 3% | 49.048 € | 92% | +48% | -75% | 8 su 20 | 810 € | 13,76 € | 0 su 16 | 59.849 € | più di 15 (il 38% dei percorsi) |
| rischio fisso | 4% | 42.331 € | 98% | +52% | -87% | 8 su 20 | 959 € | 3,96 € | 0 su 16 | 56.188 € | più di 15 (il 45% dei percorsi) |
| rischio fisso | 5% | 0 € (conto azzerato) | 100% | -100% | -100% | 19 su 20 | 874 € | 0 € (conto azzerato) | 2 su 16 | - | - |
| tetto al rischio aperto (3 operazioni) | 1% | 427 € | 35% | -1% | -14% | 11 su 20 | 150 € | 68,55 € | 0 su 16 | - | - |
| tetto al rischio aperto (3 operazioni) | 2% | 1.138 € | 62% | -4% | -28% | 11 su 20 | 200 € | 41,82 € | 0 su 16 | - | - |
| tetto al rischio aperto (3 operazioni) | 3% | 1.912 € | 80% | -9% | -40% | 11 su 20 | 234 € | 22,77 € | 0 su 16 | - | - |
| tetto al rischio aperto (3 operazioni) | 4% | 2.046 € | 91% | -15% | -52% | 11 su 20 | 245 € | 11,08 € | 0 su 16 | - | - |
| tetto al rischio aperto (3 operazioni) | 5% | 1.405 € | 96% | -22% | -62% | 12 su 20 | 228 € | 4,83 € | 0 su 16 | - | - |
| freno (metà rischio sotto il 25% dal massimo) | 1% | 1.137 € | 39% | +15% | -17% | 7 su 20 | 245 € | 73,49 € | 0 su 16 | 169.740 € | più di 15 |
| freno (metà rischio sotto il 25% dal massimo) | 2% | 7.753 € | 58% | +15% | -31% | 7 su 20 | 391 € | 54,68 € | 0 su 16 | 176.029 € | più di 15 (meno dell'1% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 3% | 32.070 € | 70% | +24% | -45% | 7 su 20 | 611 € | 43,33 € | 0 su 16 | 111.800 € | più di 15 (il 13% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 4% | 70.537 € | 81% | +33% | -56% | 7 su 20 | 908 € | 28,09 € | 0 su 16 | 83.384 € | più di 15 (il 29% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 5% | 196.956 € | 89% | +24% | -66% | 7 su 20 | 900 € | 17,30 € | 0 su 16 | 111.989 € | più di 15 (il 41% dei percorsi) |

## 5. Il lotto minimo con 100 €

Con 100 € il rischio voluto è di pochi euro, ma il lotto minimo di un conto standard (0,01 lotti) con stop di più giorni rischia di più. Qui si apre il lotto minimo quando serve (il rischio vero sale), gestione a rischio fisso.

**Conto standard (lotto minimo 0,01)**

| Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1% | 0 € (conto azzerato) | 100% | -100% | -100% | 19 su 20 | 0 € (conto azzerato) | 0 € (conto azzerato) | 9 su 16 |
| 2% | 0 € (conto azzerato) | 100% | -100% | -100% | 19 su 20 | 0 € (conto azzerato) | 0 € (conto azzerato) | 9 su 16 |
| 3% | 9,7 miliardi € | 99% | +218% | -70% | 4 su 20 | 811 € | 0 € (conto azzerato) | 8 su 16 |
| 4% | 491,0 miliardi € | 86% | +283% | -59% | 4 su 20 | 928 € | 0 € (conto azzerato) | 8 su 16 |
| 5% | più di 1.000 miliardi € | 93% | +352% | -70% | 4 su 20 | 2.303 € | 0 € (conto azzerato) | 7 su 16 |

Rischio vero dell'operazione tipica nel primo anno: 1% voluto → 2%, 2% voluto → 2%, 3% voluto → 3%, 4% voluto → 3%, 5% voluto → 3%.

**Conto cent (lotti 100 volte più piccoli)**

| Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1% | 88.354 € | 34% | +45% | -16% | 2 su 20 | 637 € | 180 € | 0 su 16 |
| 2% | 27,6 milioni € | 60% | +97% | -35% | 3 su 20 | 3.285 € | 267 € | 0 su 16 |
| 3% | 2,9 miliardi € | 76% | +155% | -53% | 3 su 20 | 12.841 € | 303 € | 0 su 16 |
| 4% | 102,6 miliardi € | 87% | +213% | -69% | 3 su 20 | 38.441 € | 245 € | 0 su 16 |
| 5% | più di 1.000 miliardi € | 94% | +265% | -83% | 5 su 20 | 90.911 € | 152 € | 0 su 16 |

Rischio vero dell'operazione tipica nel primo anno: 1% voluto → 0%, 2% voluto → 1%, 3% voluto → 1%, 4% voluto → 2%, 5% voluto → 2%.

## 6. Cosa vuol dire

- Il paniere è la cosa più solida trovata finora: tante idee diverse, ognuna verificata su anni che non erano serviti a sceglierla, e insieme molto più regolari di una sola.
- Non è un colpo grosso al giorno: sono circa 350 operazioni piccole l'anno, e il conto cresce con l'interesse composto. Più rischio fa crescere di più, ma i cali diventano enormi.
- I numeri del passato sono un massimo: le idee sono state scelte guardando anche gli anni di verifica, e alcune possono essere fortuna (punto 4).
- Per partire con 100 € serve un conto cent, altrimenti il lotto minimo fa rischiare troppo all'inizio (punto 5).
