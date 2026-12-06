# La pausa oraria sul target piccolo

L'idea: guardare a che ora nascono le operazioni che vanno in perdita e togliere quella fascia oraria. Nella fascia il sistema non apre niente e chiude tutto quello che ha già aperto.

Regole fissate prima di guardare i risultati:

- **metodo di base:** un'operazione da 0,01 lotti all'inizio di ogni ora, target 12 pip, nessuno stop (quello degli studi del blocco e della copertura);
- **fascia di pausa,** in ora italiana: inizio a ogni ora (da 0 a 23), lunga 1, 2, 3, 4, 6 o 8 ore. In tutto 144 fasce. Nella fascia non si apre niente; appena si entra nella fascia si chiude tutto al prezzo del momento;
- **direzione:** casuale come l'EA (media di 20 sequenze casuali fisse) oppure solo a favore del trend (segnale dell'EA TrendPortfolio);
- per ogni direzione si sceglie la fascia migliore sul 2021-2023 e la si verifica sul 2024-2026 e su XAUUSDT (dal 15/12/2025, i dati più realistici). Funziona solo se guadagna in tutti e tre i periodi.

Oro, costo 0,20 $ per 0,01 lotti, risultati in $ con 0,01 lotti per operazione. Codice: `research/fasce.py`.

## A che ora nascono le operazioni che restano incastrate

2021-2023, metodo di base: per ogni ora di apertura, quante operazioni non arrivano al target entro un giorno di mercato.

| Ora italiana | Direzione casuale | Solo trend |
|---:|---:|---:|
| 0 | 5,6% | 5,2% |
| 1 | 6,0% | 6,9% |
| 2 | 7,0% | 7,8% |
| 3 | 6,5% | 6,9% |
| 4 | 5,7% | 6,3% |
| 5 | 5,6% | 6,3% |
| 6 | 5,3% | 5,3% |
| 7 | 6,3% | 6,7% |
| 8 | 7,5% | 7,1% |
| 9 | 6,5% | 7,2% |
| 10 | 5,3% | 5,1% |
| 11 | 6,1% | 6,1% |
| 12 | 6,1% | 5,9% |
| 13 | 5,8% | 5,5% |
| 14 | 7,5% | 6,9% |
| 15 | 8,0% | 8,6% |
| 16 | 8,3% | 7,8% |
| 17 | 5,8% | 4,6% |
| 18 | 5,9% | 4,8% |
| 19 | 5,9% | 5,5% |
| 20 | 5,2% | 5,9% |
| 21 | 4,2% | 5,9% |
| 22 | 4,4% | 5,2% |

- **Restano incastrate a tutte le ore.** Anche nell'ora migliore (le 21) circa 1 operazione su 24; nell'ora peggiore (le 16) circa 1 su 12.
- Le ore peggiori sono dalle 14 alle 17: notizie e apertura della borsa americana. Ma sono peggiori di poco: non esiste una fascia dove nascono tutte le perdite.
- Alle 23 il mercato è quasi sempre chiuso (pausa giornaliera del CFD), quindi l'ora manca dalla tabella.

## Risultati

Risultato in $ con 0,01 lotti; vinte, perdita media e giorno peggiore sono del 2024-2026.

| Regola | 2021-2023 | 2024-2026 | XAUUSDT | Vinte | Perdita media | Giorno peggiore |
|---|---:|---:|---:|---:|---:|---:|
| Direzione casuale, nessuna pausa | -42.246 | -55.470 | -8.249 | 99,5% | -906,59 | -31.682 |
| **Direzione casuale, pausa dalle 23 alle 24** (la migliore sul 2021-2023) | +231 | -34.928 | -4.770 | 98,9% | -264,12 | -4.573 |
| Direzione casuale, pausa dalle 14 alle 17 (le ore peggiori) | -394 | -4.518 | -2.818 | 93,5% | -19,26 | -355 |
| Solo a favore del trend, nessuna pausa | -76.336 | +256 | -11.635 | 99,9% | -1.125,39 | -12.586 |
| **Solo a favore del trend, pausa dalle 9 alle 17** (la migliore sul 2021-2023) | -281 | -252 | -1.078 | 93,1% | -14,83 | -289 |
| Solo a favore del trend, pausa dalle 14 alle 17 (le ore peggiori) | -543 | +502 | -745 | 94,5% | -17,43 | -365 |

- **Nessuna delle 144 fasce guadagna in tutti e tre i periodi,** né con la direzione casuale né solo a favore del trend. Le fasce che guadagnano, con la direzione casuale: 1 nel 2021-2023, 0 nel 2024-2026, 0 su XAUUSDT; solo a favore del trend: 0, 9 e 0.
- **Direzione casuale:** la fascia migliore sul 2021-2023 è la pausa dalle 23 alle 24. Ma a quell'ora il mercato è quasi sempre chiuso: la pausa scatta solo poche settimane all'anno, quando l'ora legale cambia in date diverse in America e in Europa. È quasi il metodo di base, e il risultato del 2021-2023 (+231 $) è fortuna: dopo, -34.928 $ nel 2024-2026 e -4.770 $ su XAUUSDT.
- **Solo a favore del trend:** la migliore è la pausa dalle 9 alle 17, e perde in tutti e tre i periodi (-281 $ nel 2021-2023, -252 $ nel 2024-2026, -1.078 $ su XAUUSDT).
- **Togliere le ore peggiori** (dalle 14 alle 17) non basta: -394 $ nel 2021-2023, -4.518 $ nel 2024-2026, -2.818 $ su XAUUSDT con la direzione casuale; -543 $ nel 2021-2023, +502 $ nel 2024-2026, -745 $ su XAUUSDT solo a favore del trend.

## Cosa fa davvero la pausa

- **Toglie il disastro.** Solo a favore del trend, senza pausa, il giorno peggiore del 2024-2026 perde -12.586 $ e il conto scende fino a -156.991 $. Con la pausa dalle 9 alle 17 il giorno peggiore perde -289 $ e il conto non scende sotto -561 $: le operazioni non restano mai aperte più di un giorno.
- **Ma il conto scende lo stesso, piano.** Le operazioni chiuse in perdita dalla pausa perdono in media -14,83 $, quelle vinte guadagnano +1,07 $. Si vince il 93,1% delle volte, ma per stare in pari servirebbe il 93,3%.
- È la stessa storia del blocco giornaliero e dello stop: chiudere prima le operazioni che vanno contro cambia quando si perde, non quanto. Le perdite non stanno in un'ora precisa: arrivano quando il prezzo fa un movimento lungo in una direzione, a qualsiasi ora.

## In breve

Una pausa oraria evita le perdite enormi, perché chiude tutto ogni giorno, ma non rende il target piccolo un metodo che guadagna: nessuna delle 144 fasce funziona in tutti e tre i periodi.

![pausa oraria](fasce.png)
