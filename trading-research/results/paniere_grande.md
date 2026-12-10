# Il paniere grande: 35 idee sullo stesso conto

Le 11 idee del [paniere di prima](portafoglio.md), più le 16 idee dentro la giornata che reggono nello [studio delle ore](ore.md) e le 8 idee di più giorni su indici, oro e petrolio dello [studio dei mercati con una barra al giorno](giorni_b.md): tutte sullo stesso conto dal 2007 al 2026, con le operazioni dei loro studi. Nessuna idea nuova e nessuna scelta nuova. Regole fissate prima, in testa a `research/portafoglio.py` (punto F); le prove dei costi (punto G) le ho aggiunte dopo aver visto i primi risultati, e possono solo peggiorarli.

## In breve

- **61.194 operazioni in 20 anni; oggi, con tutte le idee attive, circa 4.200 l'anno** (circa 17 per ogni giorno di borsa). In media +0,083 R a operazione (t = +16,9): un vantaggio piccolo, ripetuto migliaia di volte.
- **Come negli studi, il conto cresce moltissimo**: con lo 0,5% a operazione anno tipico +88%, anno peggiore +8%, calo massimo 31%; 100 € messi a inizio anno, dopo 5 anni: 4.276 € a metà dei casi, 562 € nel caso peggiore; 2.000 € al mese in 8 anni.
- **Ma il vantaggio è piccolo e dipende dai costi.** Con i costi doppi (uno spread in più a ogni operazione, come una scivolata) la media scende a +0,059 R; rifacendo anche le uscite da pessimisti (dentro ogni barra da 1 ora prima lo stop) a +0,045 R.
- **Le barre da 1 minuto danno ragione allo studio**: dal 2021, su USDJPY, oro e Nikkei, le 15 idee delle ore fanno in media +0,084 R a operazione sulle barre da 1 minuto, +0,086 R sulle barre da 1 ora come nello studio e +0,071 R da pessimisti (nelle 4 idee dove le due prove sono diverse: +0,102, +0,111 e +0,057). La prova da pessimisti è troppo severa: per le conclusioni uso i costi doppi.
- **Con i costi doppi e lo 0,5% a operazione**: anno tipico +58%, anno peggiore -12%, calo massimo 38%; 100 € messi a inizio anno, dopo 5 anni: 1.424 € a metà dei casi, 261 € nel caso peggiore; 2.000 € al mese in 12 anni.
- **Con i costi doppi e l'1% a operazione**: anno tipico +126%, anno peggiore -31%, calo massimo 64%; 100 € messi a inizio anno, dopo 5 anni: 11.747 € a metà dei casi, 466 € nel caso peggiore; 2.000 € al mese in 6 anni.
- **Solo negli anni di verifica** (dal 2018; per le idee di Nikkei e oro delle ore dal 2023), costi doppi, 0,5%: anno tipico +108%, 1 anno in perdita (il peggiore -4%), calo massimo 33%.
- **Solo negli anni di verifica** (dal 2018; per le idee di Nikkei e oro delle ore dal 2023), costi doppi, 1%: anno tipico +264%, 1 anno in perdita (il peggiore -14%), calo massimo 57%.
- **Se in più metà del guadagno fosse fortuna** (anni di verifica, costi doppi, 0,5%): anno tipico +55%, anno peggiore -27%, calo massimo 48%. Su tutti gli anni: anno tipico +24%, calo massimo 63%.
- **Rispetto al paniere di prima** (costi come negli studi, anni di verifica): le 11 idee con il 2% a operazione fanno un anno tipico di +106% con un calo massimo del 38%; il paniere grande con lo 0,5% fa +167% con un calo del 27%.
- **Il guadagno viene soprattutto da pochi mercati**: USDJPY 34%, Oro 15%, Brent 14% del totale (costi doppi). Molte idee comprano soltanto: le idee su USDJPY hanno guadagnato +786 R negli anni in cui è salito e +43 R in quelli in cui è sceso. Se questi mercati smettessero di salire, il conto crescerebbe molto meno.
- **Con 100 € serve un conto cent con tutti questi mercati.** Su un conto standard il lotto minimo rischia da 1 a 29 € a operazione: con lo 0,5% (diviso per i pesi), nel primo anno l'operazione tipica rischia lo 0,8% del conto invece dello 0,2% del conto cent, e 7 partenze su 16 si azzerano (sul conto cent 0). Per lo 0,5% su un conto standard servono circa 14.784 €.
- **Una crescita del 70-80% al giorno non c'è**: anche sulla carta, con il 3% a operazione, l'anno tipico è +1.084% con un calo massimo del 93%; con i costi doppi +299% e un calo del 99%.

## 1. Le idee

| Idea | Studio | Operazioni | L'anno | Media (R) | ... con i costi doppi | ... prudente | t, tutti gli anni | t, anni di verifica | Gruppo | Peso | Rischio del lotto minimo (conto standard) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EURGBP: chiusura al massimo/minimo di 10 giorni, contro, solo sell | più giorni, valute | 900 | 45 | +0,078 | +0,067 | +0,061 | +3,5 | +3,7 (dal 2018) | 1 | 1,00 | 13,67 € |
| USDJPY: chiusura al massimo/minimo di 20 giorni, contro, solo buy | più giorni, valute | 525 | 27 | +0,137 | +0,133 | +0,133 | +4,1 | +2,7 (dal 2018) | 2 | 0,50 | 14,10 € |
| USDJPY: RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo buy | più giorni, valute | 627 | 32 | +0,141 | +0,133 | +0,133 | +3,6 | +2,7 (dal 2018) | 3 | 1,00 | 6,73 € |
| USDCAD: dopo 3 chiusure di fila contro, solo buy | più giorni, valute | 555 | 28 | +0,030 | +0,022 | +0,022 | +2,4 | +2,4 (dal 2018) | 4 | 1,00 | 11,92 € |
| USDSEK: RSI a 2 giorni (sotto 10 buy, sopra 90 sell), solo buy | più giorni, valute | 556 | 32 | +0,157 | +0,139 | +0,139 | +4,0 | +2,3 (dal 2018) | 5 | 1,00 | 17,77 € |
| USDJPY: chiusura al massimo/minimo di 10 giorni, contro, solo buy | più giorni, valute | 797 | 40 | +0,088 | +0,083 | +0,083 | +3,2 | +2,3 (dal 2018) | 2 | 0,50 | 13,62 € |
| USDZAR: RSI2 solo buy, sopra la media di 200 giorni | più giorni, valute | 277 | 15 | +0,192 | +0,150 | +0,143 | +3,3 | +2,2 (dal 2018) | 6 | 1,00 | 6,67 € |
| GBPUSD: RSI2 solo buy, sopra la media di 200 giorni | più giorni, valute | 227 | 12 | +0,092 | +0,080 | +0,080 | +2,4 | +2,0 (dal 2018) | 7 | 1,00 | 8,61 € |
| USDCHF: dopo un giorno forte, a favore | più giorni, valute | 580 | 29 | +0,156 | +0,124 | +0,110 | +2,7 | +2,0 (dal 2018) | 8 | 1,00 | 3,25 € |
| USDJPY: rottura: notte asiatica 01-10, solo buy | dentro la giornata, barre da 1 minuto | 1.850 | 93 | +0,166 | +0,126 | +0,032 | +4,3 | +3,3 (dal 2018) | 9 | 0,50 | 1,53 € |
| USDJPY: rottura: notte asiatica 01-09, solo buy | dentro la giornata, barre da 1 minuto | 2.064 | 104 | +0,086 | +0,070 | +0,065 | +4,3 | +3,0 (dal 2018) | 9 | 0,50 | 3,35 € |
| USDJPY: rottura: Europa 10-12, solo buy | dentro la giornata, barre da 1 ora | 3.175 | 160 | +0,103 | +0,066 | -0,044 | +4,5 | +4,0 (dal 2018) | 10 | 1,00 | 1,67 € |
| Nikkei 225: rottura: giorno prima, solo buy | dentro la giornata, barre da 1 ora | 996 | 126 | +0,121 | +0,109 | +0,079 | +3,9 | +3,3 (dal 2023) | 11 | 0,25 | 18,29 € |
| USDJPY: alle 09:00 a favore del movimento dall'apertura di oggi | dentro la giornata, barre da 1 ora | 5.139 | 259 | +0,063 | +0,037 | +0,037 | +3,5 | +3,2 (dal 2018) | 12 | 0,33 | 2,35 € |
| Oro: alle 08:00 a favore del movimento degli ultimi 240 minuti | dentro la giornata, barre da 1 ora | 2.050 | 258 | +0,068 | +0,052 | +0,052 | +3,0 | +3,0 (dal 2023) | 13 | 1,00 | 12,46 € |
| USDJPY: rottura: Tokyo 02-05, solo buy | dentro la giornata, barre da 1 ora | 2.415 | 122 | +0,074 | +0,043 | +0,008 | +4,8 | +3,0 (dal 2018) | 14 | 0,50 | 1,97 € |
| Nikkei 225: alle 04:00 sempre buy | dentro la giornata, barre da 1 ora | 2.051 | 259 | +0,127 | +0,101 | +0,101 | +2,9 | +2,6 (dal 2023) | 11 | 0,25 | 7,39 € |
| USDJPY: rottura: Tokyo 02-05 | dentro la giornata, barre da 1 ora | 4.464 | 225 | +0,059 | +0,028 | +0,028 | +5,3 | +2,6 (dal 2018) | 14 | 0,50 | 2,02 € |
| Nikkei 225: alle 07:00 sempre buy | dentro la giornata, barre da 1 ora | 2.051 | 259 | +0,057 | +0,047 | +0,047 | +2,8 | +2,4 (dal 2023) | 11 | 0,25 | 18,48 € |
| USDJPY: alle 11:00 a favore del movimento dall'apertura di oggi | dentro la giornata, barre da 1 ora | 5.137 | 259 | +0,045 | +0,019 | +0,019 | +2,6 | +2,4 (dal 2018) | 12 | 0,33 | 2,35 € |
| Oro: rottura: giorno prima | dentro la giornata, barre da 1 ora | 1.723 | 217 | +0,095 | +0,076 | +0,029 | +3,2 | +2,4 (dal 2023) | 15 | 0,50 | 11,64 € |
| Oro: rottura: Tokyo 02-05, solo buy | dentro la giornata, barre da 1 ora | 1.114 | 140 | +0,051 | +0,045 | +0,045 | +3,1 | +2,4 (dal 2023) | 16 | 1,00 | 25,00 € |
| USDJPY: alle 13:00 a favore del movimento dall'apertura di oggi | dentro la giornata, barre da 1 ora | 5.146 | 259 | +0,024 | +0,007 | +0,007 | +2,5 | +2,3 (dal 2018) | 17 | 1,00 | 3,36 € |
| GBPJPY: rottura: notte asiatica 01-09, solo buy | dentro la giornata, barre da 1 ora | 2.687 | 135 | +0,088 | +0,061 | +0,015 | +3,6 | +2,3 (dal 2018) | 18 | 1,00 | 3,96 € |
| Nikkei 225: alle 05:00 sempre buy | dentro la giornata, barre da 1 ora | 2.051 | 259 | +0,061 | +0,046 | +0,046 | +2,2 | +2,1 (dal 2023) | 11 | 0,25 | 12,93 € |
| USDJPY: alle 09:00 a favore del movimento dalla chiusura di ieri | dentro la giornata, barre da 1 ora | 5.140 | 259 | +0,045 | +0,019 | +0,019 | +2,5 | +2,1 (dal 2018) | 12 | 0,33 | 2,35 € |
| Oro: alle 11:00 a favore del movimento dalla chiusura di ieri | dentro la giornata, barre da 1 ora | 2.050 | 258 | +0,116 | +0,080 | +0,080 | +2,6 | +2,0 (dal 2023) | 15 | 0,50 | 4,98 € |
| Brent: chiusura al massimo/minimo di 55 giorni, a favore, solo buy | più giorni, indici, oro e petrolio | 394 | 25 | +0,195 | +0,188 | +0,188 | +6,0 | +5,3 (dal 2018) | 19 | 1,00 | 2,90 € |
| WTI: chiusura al massimo/minimo di 55 giorni, a favore, solo buy | più giorni, indici, oro e petrolio | 424 | 26 | +0,191 | +0,174 | +0,174 | +4,0 | +4,2 (dal 2018) | 20 | 1,00 | 1,44 € |
| IBEX 35: chiusura al massimo/minimo di 20 giorni, contro, solo buy | più giorni, indici, oro e petrolio | 386 | 25 | +0,158 | +0,104 | +0,104 | +2,7 | +2,9 (dal 2018) | 21 | 0,50 | 29,38 € |
| Brent: buy il mercoledì | più giorni, indici, oro e petrolio | 845 | 52 | +0,228 | +0,201 | +0,201 | +3,6 | +2,5 (dal 2018) | 22 | 1,00 | 0,81 € |
| WTI: buy il mercoledì | più giorni, indici, oro e petrolio | 844 | 52 | +0,291 | +0,264 | +0,264 | +3,3 | +2,5 (dal 2018) | 23 | 1,00 | 0,82 € |
| Brent: chiusura al massimo/minimo di 20 giorni, a favore, solo buy | più giorni, indici, oro e petrolio | 592 | 37 | +0,194 | +0,165 | +0,165 | +3,2 | +2,4 (dal 2018) | 24 | 1,00 | 0,74 € |
| Oro: buy il venerdì | più giorni, indici, oro e petrolio | 995 | 51 | +0,080 | +0,052 | +0,052 | +3,5 | +2,3 (dal 2018) | 25 | 1,00 | 17,00 € |
| Euro Stoxx 50: chiusura al massimo/minimo di 20 giorni, contro, solo buy | più giorni, indici, oro e petrolio | 367 | 24 | +0,159 | +0,084 | +0,084 | +3,0 | +2,1 (dal 2018) | 21 | 0,50 | 12,02 € |

Gruppo: idee con guadagni mensili simili (correlazione oltre 0,5); ogni idea di un gruppo di n rischia 1/n. Le idee delle ore sui mercati che prima del 2019 hanno una sola barra al giorno (oro, Nikkei) hanno operazioni dal 2019. Rischio del lotto minimo: euro persi allo stop con il lotto minimo (a metà dei casi).

## 2. Tre versioni del conto, 2007-2026 (rischio fisso)

**Come negli studi (punto F)**

| Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,25% | 267.213 € | 17% | +39% | +6% | 0 su 20 | 721 € | 250 € | 0 su 16 | 72.202 € | più di 15 (il 22% dei percorsi) |
| 0,5% | 343,8 milioni € | 31% | +88% | +8% | 0 su 20 | 4.276 € | 562 € | 0 su 16 | 37.154 € | 8 (il 100% dei percorsi) |
| 1% | più di 1.000 miliardi € | 53% | +218% | +4% | 0 su 20 | 91.625 € | 2.127 € | 0 su 16 | 19.748 € | 4 (il 100% dei percorsi) |
| 1,5% | più di 1.000 miliardi € | 68% | +394% | -9% | 1 su 20 | 1,3 milioni € | 5.610 € | 0 su 16 | 14.056 € | 3 (il 100% dei percorsi) |
| 2% | più di 1.000 miliardi € | 79% | +607% | -28% | 1 su 20 | 11,0 milioni € | 10.595 € | 0 su 16 | 11.299 € | 3 (il 100% dei percorsi) |
| 3% | più di 1.000 miliardi € | 93% | +1.084% | -66% | 1 su 20 | 266,2 milioni € | 14.955 € | 0 su 16 | 8.745 € | 2 (il 100% dei percorsi) |

**Con i costi doppi (punto G5)**

| Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,25% | 30.250 € | 21% | +27% | -5% | 1 su 20 | 406 € | 170 € | 0 su 16 | 99.033 € | più di 15 (meno dell'1% dei percorsi) |
| 0,5% | 4,6 milioni € | 38% | +58% | -12% | 2 su 20 | 1.424 € | 261 € | 0 su 16 | 51.807 € | 12 (l'88% dei percorsi) |
| 1% | 15,9 miliardi € | 64% | +126% | -31% | 3 su 20 | 11.747 € | 466 € | 0 su 16 | 28.451 € | 6 (il 100% dei percorsi) |
| 1,5% | più di 1.000 miliardi € | 81% | +199% | -51% | 3 su 20 | 58.277 € | 441 € | 0 su 16 | 20.921 € | 5 (il 100% dei percorsi) |
| 2% | più di 1.000 miliardi € | 91% | +270% | -68% | 4 su 20 | 184.367 € | 249 € | 0 su 16 | 17.377 € | 4 (il 100% dei percorsi) |
| 3% | più di 1.000 miliardi € | 99% | +299% | -90% | 5 su 20 | 540.351 € | 20,23 € | 0 su 16 | 16.354 € | 4 (il 99% dei percorsi) |

**Prudente: da pessimisti e con i costi doppi (punto G)**

| Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,25% | 5.800 € | 26% | +22% | -10% | 5 su 20 | 251 € | 109 € | 0 su 16 | 122.209 € | più di 15 |
| 0,5% | 176.130 € | 47% | +43% | -21% | 5 su 20 | 528 € | 109 € | 0 su 16 | 65.972 € | più di 15 (il 32% dei percorsi) |
| 1% | 27,4 milioni € | 74% | +86% | -46% | 5 su 20 | 1.504 € | 82,93 € | 0 su 16 | 37.801 € | 10 (il 90% dei percorsi) |
| 1,5% | 493,1 milioni € | 88% | +108% | -67% | 7 su 20 | 2.865 € | 45,68 € | 0 su 16 | 31.737 € | 8 (il 93% dei percorsi) |
| 2% | 1,2 miliardi € | 97% | +109% | -82% | 8 su 20 | 3.610 € | 16,97 € | 0 su 16 | 31.506 € | 7 (il 92% dei percorsi) |
| 3% | 0 € (conto azzerato) | 100% | -100% | -100% | 19 su 20 | 1.842 € | 0 € (conto azzerato) | 4 su 16 | - | - |

Partenze: 100 € messi il 1° gennaio di ogni anno; il conto 5 anni dopo. Anni per arrivare al conto che rende 2.000 € al mese: percorsi di 15 anni fatti con gli anni veri estratti a caso (a metà dei percorsi; tra parentesi quanti ci arrivano). Oltre qualche centinaio di migliaia di euro i numeri non vogliono dire niente: i lotti diventano troppo grandi per questi mercati.

## 3. Solo gli anni di verifica (dal 2018; per le idee di Nikkei e oro delle ore dal 2023), rischio fisso

**Come negli studi (punto F)**

| Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,25% | 7.315 € | 15% | +68% | +13% | 0 su 9 | 1.411 € | 777 € | 0 su 5 | 45.435 € | 13 (il 95% dei percorsi) |
| 0,5% | 377.269 € | 27% | +167% | +25% | 0 su 9 | 16.197 € | 5.056 € | 0 su 5 | 23.440 € | 6 (il 100% dei percorsi) |
| 1% | 388,9 milioni € | 47% | +493% | +43% | 0 su 9 | 1,2 milioni € | 132.539 € | 0 su 5 | 12.513 € | 3 (il 100% dei percorsi) |
| 1,5% | 128,9 miliardi € | 62% | +1.026% | +51% | 0 su 9 | 45,7 milioni € | 2,0 milioni € | 0 su 5 | 8.945 € | 2 (il 100% dei percorsi) |
| 2% | più di 1.000 miliardi € | 73% | +1.773% | +49% | 0 su 9 | 926,7 milioni € | 18,0 milioni € | 0 su 5 | 7.232 € | 2 (il 100% dei percorsi) |
| 3% | più di 1.000 miliardi € | 86% | +3.620% | +19% | 0 su 9 | 71,3 miliardi € | 406,0 milioni € | 0 su 5 | 5.687 € | 2 (il 100% dei percorsi) |

**Con i costi doppi (punto G5)**

| Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,25% | 2.791 € | 18% | +48% | -1% | 1 su 9 | 848 € | 446 € | 0 su 5 | 60.555 € | più di 15 (l'11% dei percorsi) |
| 0,5% | 56.067 € | 33% | +108% | -4% | 1 su 9 | 5.903 € | 1.682 € | 0 su 5 | 31.813 € | 9 (il 100% dei percorsi) |
| 1% | 9,2 milioni € | 57% | +264% | -14% | 1 su 9 | 166.385 € | 15.320 € | 0 su 5 | 17.593 € | 5 (il 100% dei percorsi) |
| 1,5% | 511,6 milioni € | 74% | +489% | -29% | 1 su 9 | 2,4 milioni € | 82.089 € | 0 su 5 | 12.560 € | 3 (il 100% dei percorsi) |
| 2% | 10,7 miliardi € | 85% | +759% | -45% | 1 su 9 | 19,3 milioni € | 274.459 € | 0 su 5 | 10.189 € | 3 (il 100% dei percorsi) |
| 3% | 330,4 miliardi € | 96% | +1.257% | -73% | 1 su 9 | 235,7 milioni € | 879.098 € | 0 su 5 | 8.240 € | 2 (il 100% dei percorsi) |

**Prudente: da pessimisti e con i costi doppi (punto G)**

| Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,25% | 1.531 € | 22% | +43% | -11% | 1 su 9 | 584 € | 334 € | 0 su 5 | 66.637 € | più di 15 (meno dell'1% dei percorsi) |
| 0,5% | 17.181 € | 40% | +94% | -22% | 1 su 9 | 2.832 € | 953 € | 0 su 5 | 35.253 € | 10 (il 97% dei percorsi) |
| 1% | 923.413 € | 67% | +216% | -43% | 1 su 9 | 40.026 € | 5.029 € | 0 su 5 | 19.861 € | 6 (il 100% dei percorsi) |
| 1,5% | 17,7 milioni € | 83% | +351% | -61% | 1 su 9 | 302.830 € | 15.919 € | 0 su 5 | 14.961 € | 4 (il 100% dei percorsi) |
| 2% | 133,4 milioni € | 92% | +506% | -75% | 1 su 9 | 1,3 milioni € | 31.973 € | 0 su 5 | 12.348 € | 3 (il 100% dei percorsi) |
| 3% | 599,2 milioni € | 99% | +719% | -91% | 1 su 9 | 4,8 milioni € | 36.373 € | 0 su 5 | 10.444 € | 3 (il 98% dei percorsi) |

## 4. Con i costi doppi: le tre gestioni

Tutti gli anni, 2007-2026:

| Gestione | Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rischio fisso | 0,25% | 30.250 € | 21% | +27% | -5% | 1 su 20 | 406 € | 170 € | 0 su 16 | 99.033 € | più di 15 (meno dell'1% dei percorsi) |
| rischio fisso | 0,5% | 4,6 milioni € | 38% | +58% | -12% | 2 su 20 | 1.424 € | 261 € | 0 su 16 | 51.807 € | 12 (l'88% dei percorsi) |
| rischio fisso | 1% | 15,9 miliardi € | 64% | +126% | -31% | 3 su 20 | 11.747 € | 466 € | 0 su 16 | 28.451 € | 6 (il 100% dei percorsi) |
| rischio fisso | 1,5% | più di 1.000 miliardi € | 81% | +199% | -51% | 3 su 20 | 58.277 € | 441 € | 0 su 16 | 20.921 € | 5 (il 100% dei percorsi) |
| rischio fisso | 2% | più di 1.000 miliardi € | 91% | +270% | -68% | 4 su 20 | 184.367 € | 249 € | 0 su 16 | 17.377 € | 4 (il 100% dei percorsi) |
| rischio fisso | 3% | più di 1.000 miliardi € | 99% | +299% | -90% | 5 su 20 | 540.351 € | 20,23 € | 0 su 16 | 16.354 € | 4 (il 99% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 0,25% | 397 € | 12% | +5% | -3% | 2 su 20 | 145 € | 123 € | 0 su 16 | 462.103 € | più di 15 |
| tetto al rischio aperto (3 operazioni) | 0,5% | 1.447 € | 23% | +11% | -6% | 2 su 20 | 207 € | 148 € | 0 su 16 | 237.888 € | più di 15 |
| tetto al rischio aperto (3 operazioni) | 1% | 15.082 € | 40% | +21% | -14% | 3 su 20 | 394 € | 204 € | 0 su 16 | 126.487 € | più di 15 (meno dell'1% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 1,5% | 114.796 € | 54% | +30% | -22% | 3 su 20 | 692 € | 260 € | 0 su 16 | 90.166 € | più di 15 (il 13% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 2% | 650.414 € | 65% | +39% | -30% | 3 su 20 | 1.128 € | 309 € | 0 su 16 | 72.341 € | 15 (il 51% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 3% | 8,2 milioni € | 79% | +52% | -45% | 4 su 20 | 2.391 € | 356 € | 0 su 16 | 56.343 € | 11 (l'81% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 0,25% | 30.250 € | 21% | +27% | -5% | 1 su 20 | 406 € | 170 € | 0 su 16 | 99.033 € | più di 15 (meno dell'1% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 0,5% | 829.751 € | 31% | +34% | -14% | 3 su 20 | 889 € | 148 € | 0 su 16 | 80.078 € | 15 (il 54% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 1% | 253,6 milioni € | 47% | +73% | -20% | 3 su 20 | 4.429 € | 270 € | 0 su 16 | 42.877 € | 9 (il 98% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 1,5% | 4,8 miliardi € | 60% | +94% | -28% | 3 su 20 | 18.485 € | 324 € | 0 su 16 | 35.181 € | 7 (il 99% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 2% | 89,7 miliardi € | 71% | +111% | -31% | 3 su 20 | 35.331 € | 475 € | 0 su 16 | 31.180 € | 6 (il 99% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 3% | più di 1.000 miliardi € | 85% | +177% | -51% | 3 su 20 | 102.897 € | 313 € | 0 su 16 | 22.554 € | 5 (il 100% dei percorsi) |

Solo gli anni di verifica:

| Gestione | Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rischio fisso | 0,25% | 2.791 € | 18% | +48% | -1% | 1 su 9 | 848 € | 446 € | 0 su 5 | 60.555 € | più di 15 (l'11% dei percorsi) |
| rischio fisso | 0,5% | 56.067 € | 33% | +108% | -4% | 1 su 9 | 5.903 € | 1.682 € | 0 su 5 | 31.813 € | 9 (il 100% dei percorsi) |
| rischio fisso | 1% | 9,2 milioni € | 57% | +264% | -14% | 1 su 9 | 166.385 € | 15.320 € | 0 su 5 | 17.593 € | 5 (il 100% dei percorsi) |
| rischio fisso | 1,5% | 511,6 milioni € | 74% | +489% | -29% | 1 su 9 | 2,4 milioni € | 82.089 € | 0 su 5 | 12.560 € | 3 (il 100% dei percorsi) |
| rischio fisso | 2% | 10,7 miliardi € | 85% | +759% | -45% | 1 su 9 | 19,3 milioni € | 274.459 € | 0 su 5 | 10.189 € | 3 (il 100% dei percorsi) |
| rischio fisso | 3% | 330,4 miliardi € | 96% | +1.257% | -73% | 1 su 9 | 235,7 milioni € | 879.098 € | 0 su 5 | 8.240 € | 2 (il 100% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 0,25% | 194 € | 10% | +8% | -3% | 1 su 9 | 145 € | 126 € | 0 su 5 | 317.243 € | più di 15 |
| tetto al rischio aperto (3 operazioni) | 0,5% | 361 € | 20% | +15% | -6% | 1 su 9 | 206 € | 155 € | 0 su 5 | 166.967 € | più di 15 |
| tetto al rischio aperto (3 operazioni) | 1% | 1.117 € | 37% | +29% | -12% | 1 su 9 | 390 € | 218 € | 0 su 5 | 92.872 € | più di 15 |
| tetto al rischio aperto (3 operazioni) | 1,5% | 2.989 € | 52% | +41% | -20% | 1 su 9 | 678 € | 281 € | 0 su 5 | 69.329 € | più di 15 (il 24% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 2% | 6.986 € | 65% | +50% | -28% | 1 su 9 | 1.089 € | 336 € | 0 su 5 | 58.626 € | 14 (il 71% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 3% | 25.285 € | 82% | +73% | -44% | 1 su 9 | 2.254 € | 385 € | 0 su 5 | 42.749 € | 10 (il 94% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 0,25% | 2.791 € | 18% | +48% | -1% | 1 su 9 | 848 € | 446 € | 0 su 5 | 60.555 € | più di 15 (l'11% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 0,5% | 43.026 € | 29% | +102% | -9% | 1 su 9 | 5.903 € | 1.290 € | 0 su 5 | 33.147 € | 9 (il 100% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 1% | 1,7 milioni € | 43% | +229% | -3% | 1 su 9 | 56.770 € | 8.616 € | 0 su 5 | 19.151 € | 5 (il 100% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 1,5% | 7,3 milioni € | 55% | +251% | -8% | 1 su 9 | 73.551 € | 19.896 € | 0 su 5 | 18.123 € | 5 (il 100% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 2% | 8,3 milioni € | 66% | +217% | -14% | 1 su 9 | 93.689 € | 12.986 € | 0 su 5 | 19.808 € | 5 (il 100% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 3% | 558,6 milioni € | 79% | +513% | -29% | 1 su 9 | 2,3 milioni € | 151.653 € | 0 su 5 | 12.261 € | 3 (il 100% dei percorsi) |

## 5. Se metà del guadagno fosse fortuna (costi doppi)

Delle idee che passano una verifica, alcune passano per fortuna. Qui ogni operazione perde in più metà del guadagno medio della sua idea (con i costi doppi).

Tutti gli anni:

| Gestione | Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rischio fisso | 0,25% | 1.495 € | 35% | +13% | -17% | 4 su 20 | 217 € | 88,30 € | 0 su 16 | 191.915 € | più di 15 |
| rischio fisso | 0,5% | 11.802 € | 63% | +24% | -33% | 6 su 20 | 403 € | 67,05 € | 0 su 16 | 111.937 € | più di 15 (meno dell'1% dei percorsi) |
| rischio fisso | 1% | 125.159 € | 91% | +33% | -61% | 7 su 20 | 837 € | 25,35 € | 0 su 16 | 82.502 € | più di 15 (il 36% dei percorsi) |
| rischio fisso | 1,5% | 150.178 € | 99% | +27% | -79% | 7 su 20 | 981 € | 5,67 € | 0 su 16 | 99.992 € | più di 15 (il 43% dei percorsi) |
| rischio fisso | 2% | 23.949 € | 100% | +8% | -91% | 9 su 20 | 525 € | 0 € (conto azzerato) | 3 su 16 | 325.814 € | più di 15 (il 30% dei percorsi) |
| rischio fisso | 3% | 0 € (conto azzerato) | 100% | -100% | -100% | 19 su 20 | 15,81 € | 0 € (conto azzerato) | 7 su 16 | - | - |
| tetto al rischio aperto (3 operazioni) | 0,25% | 153 € | 16% | -0% | -7% | 10 su 20 | 112 € | 100 € | 0 su 16 | - | - |
| tetto al rischio aperto (3 operazioni) | 0,5% | 217 € | 30% | -1% | -14% | 10 su 20 | 124 € | 99,02 € | 0 su 16 | - | - |
| tetto al rischio aperto (3 operazioni) | 1% | 343 € | 53% | -3% | -26% | 11 su 20 | 142 € | 89,39 € | 0 su 16 | - | - |
| tetto al rischio aperto (3 operazioni) | 1,5% | 398 € | 70% | -6% | -38% | 11 su 20 | 151 € | 71,71 € | 0 su 16 | - | - |
| tetto al rischio aperto (3 operazioni) | 2% | 346 € | 81% | -9% | -49% | 11 su 20 | 151 € | 52,14 € | 0 su 16 | - | - |
| tetto al rischio aperto (3 operazioni) | 3% | 106 € | 94% | -19% | -66% | 11 su 20 | 122 € | 20,63 € | 0 su 16 | - | - |
| freno (metà rischio sotto il 25% dal massimo) | 0,25% | 1.154 € | 30% | +9% | -19% | 4 su 20 | 185 € | 90,19 € | 0 su 16 | 267.246 € | più di 15 |
| freno (metà rischio sotto il 25% dal massimo) | 0,5% | 6.203 € | 39% | +14% | -18% | 6 su 20 | 282 € | 81,97 € | 0 su 16 | 185.392 € | più di 15 |
| freno (metà rischio sotto il 25% dal massimo) | 1% | 23.639 € | 67% | +16% | -33% | 8 su 20 | 580 € | 78,98 € | 0 su 16 | 163.264 € | più di 15 (il 5% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 1,5% | 70.774 € | 83% | +19% | -48% | 8 su 20 | 730 € | 42,71 € | 0 su 16 | 136.168 € | più di 15 (il 23% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 2% | 57.730 € | 92% | +17% | -61% | 8 su 20 | 811 € | 22,04 € | 0 su 16 | 148.062 € | più di 15 (il 25% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 3% | 23.586 € | 99% | +5% | -79% | 8 su 20 | 684 € | 4,83 € | 0 su 16 | 540.307 € | più di 15 (il 16% dei percorsi) |

Solo gli anni di verifica:

| Gestione | Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rischio fisso | 0,25% | 640 € | 27% | +27% | -13% | 1 su 9 | 360 € | 221 € | 0 su 5 | 97.856 € | più di 15 |
| rischio fisso | 0,5% | 3.038 € | 48% | +55% | -27% | 1 su 9 | 1.078 € | 420 € | 0 su 5 | 53.402 € | più di 15 (il 36% dei percorsi) |
| rischio fisso | 1% | 29.803 € | 74% | +105% | -50% | 1 su 9 | 5.824 € | 1.010 € | 0 su 5 | 32.370 € | 9 (il 95% dei percorsi) |
| rischio fisso | 1,5% | 105.659 € | 88% | +136% | -68% | 2 su 9 | 16.760 € | 1.484 € | 0 su 5 | 26.995 € | 7 (il 97% dei percorsi) |
| rischio fisso | 2% | 146.885 € | 96% | +139% | -81% | 2 su 9 | 26.876 € | 1.397 € | 0 su 5 | 26.530 € | 7 (il 95% dei percorsi) |
| rischio fisso | 3% | 21.234 € | 100% | +77% | -94% | 3 su 9 | 13.415 € | 369 € | 0 su 5 | 40.870 € | 9 (il 76% dei percorsi) |
| tetto al rischio aperto (3 operazioni) | 0,25% | 125 € | 17% | +3% | -7% | 2 su 9 | 114 € | 101 € | 0 su 5 | 832.480 € | più di 15 |
| tetto al rischio aperto (3 operazioni) | 0,5% | 150 € | 32% | +5% | -14% | 3 su 9 | 127 € | 98,91 € | 0 su 5 | 481.260 € | più di 15 |
| tetto al rischio aperto (3 operazioni) | 1% | 194 € | 55% | +7% | -27% | 3 su 9 | 148 € | 89,19 € | 0 su 5 | 342.403 € | più di 15 |
| tetto al rischio aperto (3 operazioni) | 1,5% | 218 € | 71% | +7% | -39% | 3 su 9 | 159 € | 73,91 € | 0 su 5 | 379.967 € | più di 15 |
| tetto al rischio aperto (3 operazioni) | 2% | 214 € | 82% | +6% | -49% | 3 su 9 | 159 € | 56,75 € | 0 su 5 | 380.365 € | più di 15 |
| tetto al rischio aperto (3 operazioni) | 3% | 140 € | 93% | +6% | -67% | 4 su 9 | 127 € | 26,88 € | 0 su 5 | 393.596 € | più di 15 |
| freno (metà rischio sotto il 25% dal massimo) | 0,25% | 491 € | 26% | +16% | -15% | 1 su 9 | 360 € | 169 € | 0 su 5 | 164.041 € | più di 15 |
| freno (metà rischio sotto il 25% dal massimo) | 0,5% | 2.300 € | 38% | +35% | -19% | 1 su 9 | 1.078 € | 318 € | 0 su 5 | 78.126 € | più di 15 (il 12% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 1% | 4.505 € | 51% | +41% | -27% | 1 su 9 | 1.160 € | 592 € | 0 su 5 | 68.214 € | più di 15 (il 48% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 1,5% | 8.487 € | 67% | +36% | -39% | 1 su 9 | 1.955 € | 427 € | 0 su 5 | 76.142 € | 14 (il 67% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 2% | 11.765 € | 76% | +40% | -50% | 1 su 9 | 1.966 € | 843 € | 0 su 5 | 70.126 € | 13 (il 73% dei percorsi) |
| freno (metà rischio sotto il 25% dal massimo) | 3% | 15.452 € | 89% | +24% | -68% | 2 su 9 | 3.254 € | 846 € | 0 su 5 | 111.187 € | 12 (il 70% dei percorsi) |

## 6. Le barre da 1 minuto (2021-2026)

Dentro una barra da 1 ora non si sa se il prezzo tocca prima lo stop o il target. Lo studio segue un giro fisso (apertura, minimo, massimo, chiusura nelle barre in salita); la prova da pessimisti mette sempre prima lo stop. Dove ci sono le barre da 1 minuto (gli stessi prezzi) si vede cosa è successo davvero. Media degli R a operazione, stessi costi.

| Idea | Operazioni (1 minuto) | Barre da 1 minuto | Barre da 1 ora, come nello studio | Barre da 1 ora, da pessimisti |
|---|---:|---:|---:|---:|
| USDJPY: rottura: Europa 10-12, solo buy | 923 | +0,147 (t +3,4) | +0,168 (t +3,9) | +0,059 (t +1,6) |
| Nikkei 225: rottura: giorno prima, solo buy | 749 | +0,113 (t +3,2) | +0,124 (t +3,5) | +0,092 (t +2,6) |
| USDJPY: alle 09:00 a favore del movimento dall'apertura di oggi | 1.521 | +0,093 (t +2,8) | +0,097 (t +3,0) | +0,097 (t +3,0) |
| Oro: alle 08:00 a favore del movimento degli ultimi 240 minuti | 1.513 | +0,076 (t +2,8) | +0,077 (t +2,9) | +0,077 (t +2,9) |
| USDJPY: rottura: Tokyo 02-05, solo buy | 762 | +0,073 (t +2,8) | +0,073 (t +3,1) | +0,050 (t +2,1) |
| Nikkei 225: alle 04:00 sempre buy | 1.515 | +0,115 (t +2,3) | +0,109 (t +2,2) | +0,109 (t +2,2) |
| USDJPY: rottura: Tokyo 02-05 | 1.313 | +0,057 (t +2,8) | +0,050 (t +2,7) | +0,050 (t +2,7) |
| Nikkei 225: alle 07:00 sempre buy | 1.515 | +0,065 (t +2,7) | +0,063 (t +2,7) | +0,063 (t +2,7) |
| USDJPY: alle 11:00 a favore del movimento dall'apertura di oggi | 1.516 | +0,080 (t +2,5) | +0,084 (t +2,6) | +0,084 (t +2,6) |
| Oro: rottura: giorno prima | 1.277 | +0,074 (t +2,1) | +0,078 (t +2,3) | +0,026 (t +0,8) |
| Oro: rottura: Tokyo 02-05, solo buy | 846 | +0,037 (t +1,9) | +0,039 (t +2,0) | +0,039 (t +2,0) |
| USDJPY: alle 13:00 a favore del movimento dall'apertura di oggi | 1.520 | +0,043 (t +2,3) | +0,043 (t +2,3) | +0,043 (t +2,3) |
| Nikkei 225: alle 05:00 sempre buy | 1.515 | +0,077 (t +2,4) | +0,076 (t +2,3) | +0,076 (t +2,3) |
| USDJPY: alle 09:00 a favore del movimento dalla chiusura di ieri | 1.522 | +0,067 (t +2,1) | +0,072 (t +2,2) | +0,072 (t +2,2) |
| Oro: alle 11:00 a favore del movimento dalla chiusura di ieri | 1.512 | +0,137 (t +2,6) | +0,132 (t +2,5) | +0,132 (t +2,5) |

## 7. Il paniere di prima con gli stessi rischi (come negli studi)

**Le 11 idee di prima, tutti gli anni, 2007-2026**

| Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,25% | 614 € | 10% | +10% | -4% | 2 su 20 | 164 € | 121 € | 0 su 16 | 243.669 € | più di 15 |
| 0,5% | 3.511 € | 19% | +21% | -8% | 2 su 20 | 265 € | 143 € | 0 su 16 | 123.813 € | più di 15 |
| 1% | 92.699 € | 35% | +45% | -16% | 2 su 20 | 660 € | 190 € | 0 su 16 | 63.986 € | più di 15 (il 12% dei percorsi) |
| 1,5% | 1,9 milioni € | 49% | +70% | -26% | 2 su 20 | 1.548 € | 236 € | 0 su 16 | 44.142 € | 13 (il 78% dei percorsi) |
| 2% | 28,3 milioni € | 60% | +97% | -35% | 3 su 20 | 3.371 € | 274 € | 0 su 16 | 34.302 € | 10 (il 95% dei percorsi) |
| 3% | 2,9 miliardi € | 77% | +155% | -53% | 3 su 20 | 13.086 € | 299 € | 0 su 16 | 24.654 € | 7 (il 99% dei percorsi) |

**Le 11 idee di prima, solo gli anni di verifica, dal 2018**

| Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,25% | 247 € | 6% | +11% | +2% | 0 su 9 | 167 € | 160 € | 0 su 5 | 222.216 € | più di 15 |
| 0,5% | 590 € | 11% | +23% | +5% | 0 su 9 | 274 € | 252 € | 0 su 5 | 113.382 € | più di 15 |
| 1% | 3.103 € | 21% | +49% | +9% | 0 su 9 | 704 € | 600 € | 0 su 5 | 59.079 € | più di 15 (il 21% dei percorsi) |
| 1,5% | 14.588 € | 30% | +77% | +12% | 0 su 9 | 1.701 € | 1.350 € | 0 su 5 | 41.094 € | 11 (il 98% dei percorsi) |
| 2% | 61.588 € | 38% | +106% | +14% | 0 su 9 | 3.875 € | 2.878 € | 0 su 5 | 32.204 € | 9 (il 100% dei percorsi) |
| 3% | 805.836 € | 53% | +166% | +15% | 0 su 9 | 16.956 € | 11.169 € | 0 su 5 | 23.568 € | 6 (il 100% dei percorsi) |

## 8. Il lotto minimo con 100 € (come negli studi)

Con 100 € il rischio voluto è di pochi centesimi, ma il lotto minimo di un conto standard rischia di più. Qui si apre il lotto minimo quando serve (il rischio vero sale), rischio fisso.

**Conto standard (lotto minimo 0,01)**

| Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,25% | 2,5 milioni € | 65% | +59% | -5% | 1 su 20 | 4.001 € | 0 € (conto azzerato) | 7 su 16 |
| 0,5% | 2,5 miliardi € | 65% | +142% | -1% | 1 su 20 | 6.008 € | 0 € (conto azzerato) | 7 su 16 |
| 1% | più di 1.000 miliardi € | 69% | +347% | +3% | 0 su 20 | 14.968 € | 0 € (conto azzerato) | 7 su 16 |
| 1,5% | più di 1.000 miliardi € | 81% | +499% | -9% | 1 su 20 | 36.024 € | 0 € (conto azzerato) | 7 su 16 |
| 2% | più di 1.000 miliardi € | 90% | +612% | -28% | 1 su 20 | 20.934 € | 0 € (conto azzerato) | 8 su 16 |
| 3% | 0 € (conto azzerato) | 100% | -100% | -100% | 20 su 20 | 0 € (conto azzerato) | 0 € (conto azzerato) | 10 su 16 |

Rischio vero dell'operazione tipica nel primo anno: 0,25% voluto → 0,8%, 0,5% voluto → 0,8%, 1% voluto → 0,9%, 1,5% voluto → 1,1%, 2% voluto → 1,3%, 3% voluto → 1,7%.

**Conto cent (lotti 100 volte più piccoli)**

| Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita | 100 € messi a inizio anno: dopo 5 anni (a metà dei casi) | ... nel caso peggiore | Partenze azzerate |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,25% | 235.224 € | 17% | +38% | +6% | 0 su 20 | 664 € | 232 € | 0 su 16 |
| 0,5% | 318,7 milioni € | 31% | +85% | +8% | 0 su 20 | 4.053 € | 525 € | 0 su 16 |
| 1% | più di 1.000 miliardi € | 53% | +215% | +4% | 0 su 20 | 89.083 € | 2.015 € | 0 su 16 |
| 1,5% | più di 1.000 miliardi € | 68% | +390% | -9% | 1 su 20 | 1,2 milioni € | 5.470 € | 0 su 16 |
| 2% | più di 1.000 miliardi € | 79% | +492% | -28% | 1 su 20 | 10,9 milioni € | 10.229 € | 0 su 16 |
| 3% | più di 1.000 miliardi € | 93% | +376% | -66% | 1 su 20 | 266,7 milioni € | 14.888 € | 0 su 16 |

Rischio vero dell'operazione tipica nel primo anno: 0,25% voluto → 0,1%, 0,5% voluto → 0,2%, 1% voluto → 0,5%, 1,5% voluto → 0,7%, 2% voluto → 1,0%, 3% voluto → 1,5%.

## 9. Da dove viene il guadagno (costi doppi)

Somma degli R di tutte le operazioni, ognuno per il peso della sua idea, mercato per mercato. Salito o sceso: il prezzo dalla prima apertura all'ultima chiusura dell'anno.

| Mercato | Idee | Parte del guadagno | R | Negli anni in cui è salito | Negli anni in cui è sceso | Anni in perdita |
|---|---:|---:|---:|---:|---:|---:|
| USDJPY | 12 | 34% | +828 | +786 (10 anni) | +43 (10 anni) | 4 su 20 |
| Oro | 5 | 15% | +356 | +246 (13 anni) | +110 (7 anni) | 6 su 20 |
| Brent | 3 | 14% | +342 | +281 (9 anni) | +61 (8 anni) | 3 su 17 |
| WTI | 2 | 12% | +296 | +183 (9 anni) | +113 (8 anni) | 4 su 17 |
| GBPJPY | 1 | 7% | +163 | +136 (11 anni) | +27 (9 anni) | 6 su 20 |
| Nikkei 225 | 4 | 5% | +127 | +116 (7 anni) | +11 (1 anno) | 0 su 8 |
| USDSEK | 1 | 3% | +77 | +71 (10 anni) | +6 (8 anni) | 4 su 18 |
| USDCHF | 1 | 3% | +72 | +49 (9 anni) | +23 (11 anni) | 6 su 20 |
| EURGBP | 1 | 2% | +60 | -4 (9 anni) | +65 (11 anni) | 7 su 20 |
| USDZAR | 1 | 2% | +42 | +43 (13 anni) | -1 (6 anni) | 5 su 19 |
| IBEX 35 | 1 | 1% | +20 | +11 (9 anni) | +9 (7 anni) | 5 su 16 |
| GBPUSD | 1 | 1% | +18 | +14 (9 anni) | +4 (8 anni) | 3 su 17 |
| Euro Stoxx 50 | 1 | 1% | +15 | +18 (11 anni) | -3 (5 anni) | 6 su 16 |
| USDCAD | 1 | 1% | +12 | +7 (9 anni) | +5 (11 anni) | 7 su 20 |

## 10. Cosa vuol dire

- È la cosa più forte trovata finora, e regge negli anni di verifica anche con i costi doppi. Ma non è un colpo grosso al giorno: sono circa 17 operazioni piccole per ogni giorno di borsa, su 14 mercati, e il conto cresce con l'interesse composto.
- Il vantaggio di ogni operazione è piccolo: uno spread in più a ogni operazione toglie il 29% del guadagno medio. L'EA deve entrare e uscire esattamente come nella prova, con un broker dagli spread bassi.
- I cali sono grandi: con l'1% a operazione il conto può perdere più della metà prima di risalire. Lo 0,5% è più tranquillo e cresce comunque molto negli anni buoni.
- Il rischio più grande è USDJPY: il 34% del guadagno, quasi tutto negli anni in cui è salito. Se per anni scendesse, il paniere crescerebbe molto meno; per questo conviene guardare ogni anno come vanno le idee su quel mercato.
- I numeri del passato sono un massimo: alcune idee possono essere fortuna (punto 5) e i mercati cambiano. Prima si prova in demo, poi con pochi soldi su un conto cent.
