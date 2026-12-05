# Il blocco giornaliero sul target piccolo

L'idea: prendere il metodo che vince più spesso (un'operazione ogni ora, target 12 pip, nessuno stop) e aggiungere un blocco. Quando le operazioni insieme perdono X, si chiude tutto subito e si riparte il giorno dopo. Il blocco va costruito studiando le operazioni che hanno portato alla perdita.

Regole fissate prima di guardare i risultati:

- **direzione:** casuale come l'EA (media di 20 sequenze casuali fisse) oppure solo a favore del trend (segnale dell'EA TrendPortfolio);
- **blocco A, perdita aperta:** la somma delle operazioni aperte arriva a -X;
- **blocco B, perdita del giorno:** le chiuse di oggi più le aperte (rispetto all'inizio del giorno) arrivano a -X;
- **X** = 10, 25, 50, 100 $ (0,01 lotti per operazione);
- quando il blocco scatta si chiude tutto e non si apre più niente fino al giorno dopo (giorno di borsa dalle 17 alle 17 di New York);
- per ogni direzione si sceglie il blocco migliore sul 2021-2023 e lo si verifica sul 2024-2026 e su XAUUSDT (dal 15/12/2025, i dati più realistici). Funziona solo se guadagna in tutti e tre i periodi.

Oro, 0,01 lotti, costo 0,20 $ per operazione. Codice: `research/blocco.py`.

## In breve

- **Il blocco evita il disastro.** Senza blocco le operazioni che vanno contro restano aperte: con la direzione casuale si arriva fino a 127 operazioni aperte insieme e il conto scende fino a -311.459 $ (solo trend: -156.991 $). Un conto vero sarebbe saltato molto prima. Con il blocco scelto il conto non scende mai sotto -3.618 $ (direzione casuale) e -2.843 $ (solo trend).
- **Ma perde sempre.** Nessuna delle 18 regole guadagna in tutti e tre i periodi. Il blocco migliore sul 2021-2023 perde anche nella verifica: direzione casuale, blocco a -10 $ (perdita aperta): -1.454 $ nel 2021-2023, -2.162 $ nel 2024-2026, -751 $ su XAUUSDT; solo trend, blocco a -10 $ (perdita aperta): -1.167 $ nel 2021-2023, -1.663 $ nel 2024-2026, -614 $ su XAUUSDT. Con la direzione casuale nessuna delle 20 sequenze guadagna, in nessun periodo, con nessun blocco.
- **Perché.** All'inizio le operazioni che finiranno male sono uguali a quelle che tornano. Nel 2021-2023, di 100 operazioni arrivate a -10 $, 98 sono poi tornate al target (la metà entro 1,9 giorni). Il blocco chiude anche quelle, in perdita.
- **I conti non tornano.** Con il blocco scelto per la direzione casuale si vince 84 volte su 100 e ogni vincita porta in media 1,00 $; ogni perdita costa in media 7,52 $. Per stare in pari servirebbe vincere almeno 88 volte su 100 (2024-2026). Con blocchi più larghi si vince più spesso, ma ogni perdita è più grande: con la direzione casuale manca sempre qualcosa (tabella sotto).

## Lo studio delle operazioni in perdita (2021-2023)

Metodo senza blocco. Per ogni operazione: la perdita più grande toccata prima di chiudersi, e cosa succede dopo. Direzione casuale: il buy e il sell di ogni ora (28.516 operazioni); solo trend: le operazioni a favore del trend (10.946).

| Perdita toccata | Direzione | Operazioni che ci arrivano | Di queste, tornano al target | Giorni per tornare (metà delle volte) |
|---|---|---:|---:|---:|
| -10 $ (100 pip) | casuale | 10,5% | 98% | 1,9 |
| -25 $ (250 pip) | casuale | 4,4% | 95% | 10,0 |
| -50 $ (500 pip) | casuale | 2,2% | 90% | 31,6 |
| -100 $ (1000 pip) | casuale | 1,2% | 81% | 76,0 |
| -10 $ (100 pip) | trend | 10,6% | 96% | 1,8 |
| -25 $ (250 pip) | trend | 4,7% | 91% | 10,9 |
| -50 $ (500 pip) | trend | 2,6% | 83% | 35,8 |
| -100 $ (1000 pip) | trend | 1,5% | 71% | 147,5 |

- Non tornano mai 65 operazioni su 28.516 con la direzione casuale e 48 su 10.946 solo trend: circa 2 e 4 su 1.000. Ma ognuna perde in media 1.800 $ (direzione casuale; 1.825 $ solo trend) al prezzo di fine dati. Sono loro che mangiano tutto.
- **Cosa dice per il blocco: non c'è una soglia che separi le operazioni buone da quelle cattive.** Con una soglia stretta (-10 $ per operazione) si chiuderebbero in perdita circa 10 operazioni su 100, e 98 su 100 di queste sarebbero tornate. Con una soglia larga (-100 $) se ne chiuderebbero meno, ma ognuna costa di più, e 81 su 100 sarebbero tornate lo stesso.

## Tutte le regole

Risultati in $. Le operazioni sono contate nel periodo in cui si aprono. Vincenti, medie, blocchi, giorno peggiore e calo massimo: 2024-2026. "Per stare in pari" = quota di vincenti che servirebbe con la vincita e la perdita medie della regola.

| Regola | 2021-2023 | 2024-2026 | XAUUSDT | Vincenti | Per stare in pari | Media vincenti | Media perdenti | Blocchi l'anno | Giorno peggiore | Calo massimo del conto | Aperte insieme (max) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Direzione casuale, nessun blocco | -42.246 | -55.470 | -8.249 | 100% | 100% | +1,04 | -906,59 | 0 | -31.682 | -322.201 | 127 |
| Direzione casuale, blocco a -10 $ (perdita aperta) | -1.454 | -2.162 | -751 | 84% | 88% | +1,00 | -7,52 | 246 | -17 | -2.207 | 9 |
| Direzione casuale, blocco a -25 $ (perdita aperta) | -1.600 | -3.123 | -1.384 | 91% | 93% | +1,02 | -14,13 | 178 | -41 | -3.629 | 11 |
| Direzione casuale, blocco a -50 $ (perdita aperta) | -1.681 | -4.440 | -2.134 | 94% | 96% | +1,03 | -22,63 | 118 | -61 | -5.170 | 14 |
| Direzione casuale, blocco a -100 $ (perdita aperta) | -1.506 | -5.342 | -2.933 | 96% | 97% | +1,03 | -35,72 | 69 | -108 | -6.414 | 17 |
| Direzione casuale, blocco a -10 $ (perdita del giorno) | -1.499 | -2.395 | -992 | 89% | 91% | +1,02 | -10,65 | 198 | -35 | -2.687 | 11 |
| Direzione casuale, blocco a -25 $ (perdita del giorno) | -1.650 | -3.556 | -1.622 | 94% | 95% | +1,03 | -19,25 | 134 | -62 | -4.306 | 15 |
| Direzione casuale, blocco a -50 $ (perdita del giorno) | -1.663 | -4.467 | -2.239 | 96% | 97% | +1,03 | -31,00 | 83 | -82 | -5.578 | 17 |
| Direzione casuale, blocco a -100 $ (perdita del giorno) | -1.939 | -6.640 | -3.541 | 97% | 98% | +1,03 | -50,01 | 47 | -121 | -7.757 | 21 |
| Solo a favore del trend, nessun blocco | -76.336 | +256 | -11.635 | 100% | 100% | +1,06 | -1.125,39 | 0 | -12.586 | -160.366 | 116 |
| Solo a favore del trend, blocco a -10 $ (perdita aperta) | -1.167 | -1.663 | -614 | 83% | 87% | +1,01 | -6,85 | 212 | -102 | -1.844 | 8 |
| Solo a favore del trend, blocco a -25 $ (perdita aperta) | -1.247 | -1.809 | -1.094 | 91% | 92% | +1,01 | -11,99 | 146 | -102 | -2.661 | 11 |
| Solo a favore del trend, blocco a -50 $ (perdita aperta) | -2.112 | -1.349 | -719 | 94% | 95% | +1,04 | -18,41 | 90 | -102 | -2.872 | 13 |
| Solo a favore del trend, blocco a -100 $ (perdita aperta) | -2.258 | -1.030 | -1.068 | 96% | 97% | +1,05 | -29,95 | 50 | -128 | -2.814 | 18 |
| Solo a favore del trend, blocco a -10 $ (perdita del giorno) | -1.283 | -1.401 | -713 | 88% | 90% | +1,01 | -9,05 | 167 | -102 | -2.064 | 11 |
| Solo a favore del trend, blocco a -25 $ (perdita del giorno) | -1.421 | -999 | -785 | 93% | 93% | +1,05 | -14,80 | 110 | -102 | -2.144 | 13 |
| Solo a favore del trend, blocco a -50 $ (perdita del giorno) | -2.033 | -568 | -823 | 95% | 96% | +1,04 | -22,80 | 68 | -128 | -2.930 | 15 |
| Solo a favore del trend, blocco a -100 $ (perdita del giorno) | -1.674 | +897 | -867 | 97% | 97% | +1,04 | -35,92 | 35 | -128 | -2.445 | 27 |

## Scelta sul 2021-2023 e verifica

- **Direzione casuale:** il blocco migliore nel 2021-2023 è il blocco a -10 $ (perdita aperta) (-1.454 $, comunque in perdita). Verifica: -2.162 $ nel 2024-2026 e -751 $ su XAUUSDT. **Non funziona.**
- **Solo a favore del trend:** il blocco migliore nel 2021-2023 è il blocco a -10 $ (perdita aperta) (-1.167 $, comunque in perdita). Verifica: -1.663 $ nel 2024-2026 e -614 $ su XAUUSDT. **Non funziona.**
- Con la direzione casuale tutte le 20 sequenze perdono, in tutti e tre i periodi, con ogni blocco.

## Anno per anno

| Regola | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|
| Direzione casuale, nessun blocco | +2.308 | -4.658 | -39.896 | -36.890 | -10.031 | -8.548 |
| Direzione casuale, blocco a -10 $ (perdita aperta) | +15 | -711 | -758 | -424 | -1.001 | -737 |
| Direzione casuale, blocco a -25 $ (perdita aperta) | +501 | -1.172 | -929 | +102 | -1.869 | -1.356 |
| Direzione casuale, blocco a -50 $ (perdita aperta) | +768 | -1.545 | -905 | +299 | -2.640 | -2.099 |
| Direzione casuale, blocco a -100 $ (perdita aperta) | +1.024 | -1.697 | -833 | +475 | -2.904 | -2.914 |
| Direzione casuale, blocco a -10 $ (perdita del giorno) | +309 | -953 | -856 | -120 | -1.297 | -978 |
| Direzione casuale, blocco a -25 $ (perdita del giorno) | +656 | -1.401 | -905 | +302 | -2.270 | -1.588 |
| Direzione casuale, blocco a -50 $ (perdita del giorno) | +1.019 | -1.775 | -906 | +737 | -3.002 | -2.202 |
| Direzione casuale, blocco a -100 $ (perdita del giorno) | +1.383 | -1.752 | -1.571 | +528 | -3.697 | -3.471 |
| Solo a favore del trend, nessun blocco | +1.562 | -18.935 | -58.963 | +5.829 | +6.361 | -11.934 |
| Solo a favore del trend, blocco a -10 $ (perdita aperta) | -58 | -493 | -616 | -141 | -941 | -581 |
| Solo a favore del trend, blocco a -25 $ (perdita aperta) | +112 | -643 | -717 | +635 | -1.349 | -1.095 |
| Solo a favore del trend, blocco a -50 $ (perdita aperta) | +281 | -1.119 | -1.274 | +874 | -1.453 | -771 |
| Solo a favore del trend, blocco a -100 $ (perdita aperta) | +219 | -1.207 | -1.269 | +1.172 | -943 | -1.258 |
| Solo a favore del trend, blocco a -10 $ (perdita del giorno) | -22 | -588 | -673 | +371 | -1.090 | -682 |
| Solo a favore del trend, blocco a -25 $ (perdita del giorno) | +204 | -592 | -1.033 | +650 | -877 | -773 |
| Solo a favore del trend, blocco a -50 $ (perdita del giorno) | +305 | -1.233 | -1.105 | +1.490 | -1.105 | -953 |
| Solo a favore del trend, blocco a -100 $ (perdita del giorno) | +447 | -1.333 | -788 | +2.259 | -319 | -1.043 |

## Cosa significa

- **Il blocco fa il suo lavoro: protegge il conto.** Direzione casuale, 2024-2026: il giorno peggiore è di -17 $ con il blocco scelto, di -31.682 $ senza blocco.
- **Scatta spesso.** Con il blocco scelto per la direzione casuale scatta in media 246 giorni l'anno su circa 261 giorni di borsa: quasi tutti i giorni il metodo lavora solo qualche ora.
- **L'unico blocco che guadagna nel 2024-2026** è solo a favore del trend, blocco a -100 $ (perdita del giorno) (+897 $), negli anni del grande trend dell'oro, ma perde nel 2021-2023 (-1.674 $) e su XAUUSDT (-867 $). Prima dei costi avrebbe guadagnato +3.705 $ nel 2024-2026: i costi (14.036 operazioni per 0,20 $ = 2.807 $) se ne mangiano il 76%.
- **Nei salti di prezzo il blocco non protegge del tutto.** Quando il prezzo salta (per esempio alla riapertura dopo il fine settimana) il blocco chiude al primo prezzo disponibile, quindi la perdita può superare la soglia. Esempio: domenica 08/10/2023, alle 18:00 di New York, l'oro ha riaperto a 1.859 $, 25 $ più su della chiusura; solo a favore del trend, blocco a -100 $ (perdita del giorno): quel giorno -249 $.
- **In pratica:** il blocco giornaliero è una buona regola di sicurezza (anche le prop firm come FTMO hanno una perdita massima giornaliera), ma non trasforma un metodo che perde in uno che guadagna. Nei nostri dati il metodo che ha funzionato meglio resta seguire il trend tenendo la posizione: l'EA TrendPortfolio (`results/correzioni.md`).

## Dettagli

- Periodo: dal 15/08/2021 (serve un anno di storia per il segnale del trend) al 30/11/2026. 2021-2023 = 2,4 anni, 2024-2026 = 2,9 anni, XAUUSDT = 1,0 anni. L'oro è passato da 1.772 a 3.637 $.
- Un'operazione da 0,01 lotti all'inizio di ogni ora di mercato, target 12 pip (1,20 $), costo 0,20 $: la vincita netta è 1,00 $.
- Perdita aperta: somma dei risultati delle operazioni aperte, costi compresi. Perdita del giorno: chiuse dall'inizio del giorno + aperte ora - aperte a inizio giorno (valutate all'ultimo prezzo del giorno prima: il salto alla riapertura conta nel giorno nuovo).
- Target e blocco eseguiti al loro livello; nei salti di prezzo al primo prezzo disponibile.
- Trend: media dei segni dei rendimenti a 20, 60, 120 e 250 giorni, con le chiusure fino al giorno prima. Con il segnale a zero non si entra.
- Le operazioni ancora aperte alla fine dei dati sono valutate all'ultimo prezzo. Giorno peggiore (dalle 17 alle 17 di New York) e calo massimo: conto con le operazioni aperte al prezzo del momento.
- Direzione casuale: media di 20 sequenze casuali fisse di buy e sell (seme 11).
- Swap esclusi. Prima del 15/12/2025 il prezzo è quello di PAXG (vedi `results/ingressi.md`).
- Correzione fatta durante lo studio: nella prima versione il giorno partiva dal primo prezzo dopo la riapertura, quindi il salto della riapertura non contava nella perdita del giorno. L'ho corretta perché il conto di inizio giorno si misura alle 17, a mercato chiuso. Cambiano solo le regole sulla perdita del giorno: per il trend la scelta sul 2021-2023 è passata dal blocco a -10 $ (perdita del giorno) a quello a -10 $ (perdita aperta). Le regole scelte perdono in tutte e due le versioni.
