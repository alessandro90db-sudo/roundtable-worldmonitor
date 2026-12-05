# La copertura doppia sul target piccolo

L'idea: quando un'operazione va in perdita, aprire un'operazione nella direzione opposta, cioè a favore del movimento che la fa perdere, con il doppio del lotto. Così un movimento più piccolo dovrebbe assorbire la perdita e riportare l'operazione in pareggio.

Regole fissate prima di guardare i risultati:

- **metodo di base:** un'operazione da 0,01 lotti all'inizio di ogni ora, target 12 pip, nessuno stop (quello dello studio del blocco, `results/blocco.md`);
- **direzione:** casuale come l'EA (media di 20 sequenze casuali fisse) oppure solo a favore del trend (segnale dell'EA TrendPortfolio);
- **soglia D** = 100, 250, 500, 1000 pip di perdita (10, 25, 50, 100 $ a 0,01 lotti);
- **A, copertura doppia:** quando l'operazione perde D pip si apre un'operazione opposta da 0,02 lotti; il target si sospende e le due si chiudono insieme quando tornano in pareggio, costi compresi. Nient'altro;
- **B, copertura doppia con stop:** come A, ma la copertura ha uno stop: se il prezzo torna indietro di metà della soglia, la copertura si chiude in perdita e l'operazione riprende il suo target; se torna a perdere D pip si riapre la copertura;
- **per confronto:** nessuna copertura; stop a D pip (si chiude l'operazione in perdita e basta);
- per ogni direzione si sceglie la copertura migliore sul 2021-2023 e la si verifica sul 2024-2026 e su XAUUSDT (dal 15/12/2025, i dati più realistici). Funziona solo se guadagna in tutti e tre i periodi.

Oro, costo 0,20 $ per 0,01 lotti (la copertura costa 0,40 $). Codice: `research/copertura.py`.

## Prima i conti: cosa fa davvero la copertura doppia

Esempio, prima dei costi: buy da 0,01 lotti a 4.000 $. Il prezzo scende a 3.990 $ (100 pip): il buy perde 10 $. Si apre un sell da 0,02 lotti a 3.990 $.

| Prezzo | Buy 0,01 (da 4.000) | Sell 0,02 (da 3.990) | Insieme |
|---|---:|---:|---:|
| 3.990 (si apre la copertura) | -10 $ | 0 $ | -10 $ |
| 3.985 | -15 $ | +10 $ | -5 $ |
| 3.980 | -20 $ | +20 $ | **0 $ (pareggio)** |
| 3.995 | -5 $ | -10 $ | -15 $ |
| 4.000 (il prezzo torna dove si era entrati) | 0 $ | -20 $ | **-20 $** |
| 4.001,20 (il target del buy) | +1,20 $ | -22,40 $ | -21,20 $ |

- **Insieme si muovono come un solo sell da 0,01 lotti:** ogni dollaro di discesa vale +1 $, ogni dollaro di salita -1 $. Buy 0,01 + sell 0,02 = sell 0,01.
- **Per tornare in pareggio il prezzo deve fare altri 100 pip** nella stessa direzione: lo stesso movimento che ha creato la perdita, non uno più piccolo.
- **Se il prezzo torna indietro la perdita raddoppia.** Ed è il caso più comune: nel 2021-2023, di 100 operazioni arrivate a -100 pip, 98 sono poi tornate al target (`results/blocco.md`).
- È come chiudere il buy in perdita e aprire un sell da 0,01 lotti, ma con più costi: spread e commissioni su 0,02 lotti invece di 0,01, swap su 0,03 lotti invece di 0,01.
- Con un lotto ancora più grande (per esempio il triplo) il pareggio arriva a metà strada, ma se il prezzo torna indietro la perdita cresce il doppio più in fretta. La scommessa è più grande, non più sicura.

## In breve

- **Nessuna delle 16 coperture guadagna in tutti e tre i periodi.**
- **A, si aspetta il pareggio: nessuna operazione chiusa in perdita, ma il conto crolla.** Le coppie che non tornano in pareggio restano aperte, come prima le operazioni mai chiuse. Solo a favore del trend, copertura a 100 pip: fino a 367 posizioni aperte insieme (5,50 lotti) e il conto scende fino a -448.584 $. Alla fine dei dati restano aperte 137 coppie, che valgono -142.651 $. Senza copertura il conto scendeva fino a -156.991 $.
- **La scelta sul 2021-2023 inganna.** Solo a favore del trend, la copertura migliore nel 2021-2023 era copertura doppia a 100 pip: -1.631 $, quasi in pari. Nel 2024-2026: -116.432 $.
- **Perché.** La copertura gira l'operazione dall'altra parte. Nel 2022-2023 il trend era in parte al ribasso e poi l'oro è risalito: senza copertura quei sell restavano bloccati, con la copertura diventavano buy e la salita li chiudeva in pareggio. Nel 2024-2025 il segnale era quasi sempre agli acquisti: i buy scesi di 100 pip diventavano sell, e l'oro è salito da 2.020 $ (inizio 2024) a 5.625 $ (gennaio 2026). Quelle coppie sono rimaste aperte in perdita: delle 137 coppie aperte alla fine, 131 sono nate da un buy. Il trend dava ragione ai buy; la copertura li ha girati contro il trend.
- **B, con lo stop sulla copertura: perde meno, ma perde sempre.** La migliore nel 2021-2023 è direzione casuale, copertura doppia con stop a 500 pip: -1.011 $ nel 2021-2023, -1.220 $ nel 2024-2026, -2.602 $ su XAUUSDT. Rispetto a uno stop semplice alla stessa soglia fa meglio in tutti e tre i periodi in 1 caso su 8 e peggio in tutti e tre in 3. Ogni volta che il prezzo torna indietro la copertura si chiude in perdita, e si riapre se il prezzo riscende: con la soglia a 100 pip e la direzione casuale si aprono in media 1.289 coperture l'anno.

![Le curve](copertura.png)

## Tutte le regole

Risultati in $. Le operazioni sono contate nel periodo in cui si aprono, con le loro coperture; quelle ancora aperte alla fine dei dati sono valutate all'ultimo prezzo. Vincenti, in pareggio, media perdenti, coperture e calo massimo: 2024-2026. Conto più basso: il punto più basso del conto in tutto il periodo (direzione casuale: la sequenza peggiore). Lotti con 0,01 lotti per operazione.

| Regola | 2021-2023 | 2024-2026 | XAUUSDT | Vincenti | In pareggio | Media perdenti | Coperture l'anno | Calo massimo del conto | Conto più basso | Posizioni aperte insieme (max) | Lotti aperti insieme (max) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Direzione casuale, nessuna copertura | -42.246 | -55.470 | -8.249 | 100% | 0% | -906,59 | 0 | -322.201 | -360.662 | 127 | 1,27 |
| Direzione casuale, stop a 100 pip | -2.286 | -4.604 | -1.967 | 89% | 0% | -10,29 | 0 | -5.072 | -7.808 | 14 | 0,14 |
| Direzione casuale, stop a 250 pip | -1.951 | -5.198 | -2.433 | 95% | 0% | -25,44 | 0 | -6.273 | -7.970 | 23 | 0,23 |
| Direzione casuale, stop a 500 pip | -1.599 | -7.091 | -3.322 | 97% | 0% | -50,64 | 0 | -8.554 | -10.523 | 28 | 0,28 |
| Direzione casuale, stop a 1000 pip | -2.337 | -12.510 | -4.101 | 98% | 0% | -101,39 | 0 | -13.814 | -18.635 | 41 | 0,41 |
| Direzione casuale, copertura doppia a 100 pip | -54.391 | -67.228 | -6.239 | 89% | 11% | -968,46 | 682 | -362.635 | -418.577 | 274 | 4,10 |
| Direzione casuale, copertura doppia a 250 pip | -63.225 | -32.006 | -7.108 | 95% | 5% | -896,50 | 300 | -269.463 | -307.750 | 217 | 3,23 |
| Direzione casuale, copertura doppia a 500 pip | -78.863 | -25.771 | -7.232 | 97% | 2% | -850,39 | 167 | -275.333 | -313.203 | 219 | 3,27 |
| Direzione casuale, copertura doppia a 1000 pip | -106.959 | -14.502 | -4.320 | 98% | 1% | -873,03 | 102 | -287.825 | -347.296 | 227 | 3,38 |
| Direzione casuale, copertura doppia con stop a 100 pip | -11.115 | -11.560 | -2.223 | 89% | 3% | -19,67 | 1.289 | -11.613 | -24.925 | 26 | 0,36 |
| Direzione casuale, copertura doppia con stop a 250 pip | -3.342 | -6.545 | -2.119 | 95% | 2% | -42,08 | 490 | -6.802 | -11.788 | 38 | 0,52 |
| Direzione casuale, copertura doppia con stop a 500 pip | -1.011 | -1.220 | -2.602 | 97% | 1% | -71,68 | 233 | -3.798 | -5.254 | 55 | 0,75 |
| Direzione casuale, copertura doppia con stop a 1000 pip | -5.122 | -10.135 | -4.171 | 98% | 1% | -146,76 | 153 | -12.010 | -20.805 | 90 | 1,19 |
| Solo a favore del trend, nessuna copertura | -76.336 | +256 | -11.635 | 100% | 0% | -1.125,39 | 0 | -160.366 | -156.991 | 116 | 1,16 |
| Solo a favore del trend, stop a 100 pip | -2.068 | -2.480 | -1.421 | 89% | 0% | -10,29 | 0 | -3.714 | -4.613 | 16 | 0,16 |
| Solo a favore del trend, stop a 250 pip | -2.425 | -445 | -1.483 | 96% | 0% | -25,53 | 0 | -3.314 | -2.906 | 22 | 0,22 |
| Solo a favore del trend, stop a 500 pip | -3.258 | +1.218 | -1.021 | 98% | 0% | -50,37 | 0 | -2.405 | -3.672 | 36 | 0,36 |
| Solo a favore del trend, stop a 1000 pip | -5.573 | +2.416 | -852 | 99% | 0% | -100,41 | 0 | -2.186 | -6.980 | 47 | 0,47 |
| Solo a favore del trend, copertura doppia a 100 pip | -1.631 | -116.432 | +2.319 | 90% | 9% | -1.005,94 | 550 | -459.262 | -448.584 | 367 | 5,50 |
| Solo a favore del trend, copertura doppia a 250 pip | -16.837 | -53.266 | +1.290 | 96% | 4% | -925,99 | 211 | -295.729 | -285.363 | 246 | 3,69 |
| Solo a favore del trend, copertura doppia a 500 pip | -47.112 | -48.932 | -277 | 98% | 1% | -828,64 | 98 | -328.398 | -320.329 | 253 | 3,79 |
| Solo a favore del trend, copertura doppia a 1000 pip | -108.451 | -30.732 | +3.207 | 99% | 1% | -817,60 | 46 | -381.275 | -384.163 | 272 | 4,06 |
| Solo a favore del trend, copertura doppia con stop a 100 pip | -10.009 | -8.178 | -1.634 | 90% | 3% | -19,33 | 1.017 | -8.306 | -18.259 | 29 | 0,42 |
| Solo a favore del trend, copertura doppia con stop a 250 pip | -2.381 | -2.827 | -1.705 | 96% | 1% | -41,30 | 345 | -3.898 | -5.279 | 55 | 0,74 |
| Solo a favore del trend, copertura doppia con stop a 500 pip | -3.331 | +487 | -1.898 | 98% | 1% | -78,68 | 150 | -2.966 | -3.311 | 74 | 1,04 |
| Solo a favore del trend, copertura doppia con stop a 1000 pip | -8.142 | -536 | -450 | 99% | 0% | -151,92 | 71 | -5.126 | -12.434 | 145 | 2,02 |

## Scelta sul 2021-2023 e verifica

- **Direzione casuale:** la copertura migliore nel 2021-2023 è copertura doppia con stop a 500 pip (-1.011 $, comunque in perdita). Verifica: -1.220 $ nel 2024-2026 e -2.602 $ su XAUUSDT. **Non funziona.**
- **Solo a favore del trend:** la copertura migliore nel 2021-2023 è copertura doppia a 100 pip (-1.631 $, comunque in perdita). Verifica: -116.432 $ nel 2024-2026 e +2.319 $ su XAUUSDT. **Non funziona.**

## Anno per anno

| Regola | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|
| Direzione casuale, nessuna copertura | +2.308 | -4.658 | -39.896 | -36.890 | -10.031 | -8.548 |
| Direzione casuale, stop a 100 pip | +649 | -1.610 | -1.326 | -83 | -2.573 | -1.947 |
| Direzione casuale, stop a 250 pip | +1.080 | -1.546 | -1.485 | +489 | -3.280 | -2.408 |
| Direzione casuale, stop a 500 pip | +1.366 | -1.245 | -1.720 | +207 | -4.055 | -3.242 |
| Direzione casuale, stop a 1000 pip | +1.397 | -1.998 | -1.736 | -1.094 | -7.370 | -4.046 |
| Direzione casuale, copertura doppia a 100 pip | +2.157 | -25.339 | -31.209 | -44.107 | -16.612 | -6.509 |
| Direzione casuale, copertura doppia a 250 pip | +2.261 | -35.541 | -29.944 | -21.169 | -3.442 | -7.395 |
| Direzione casuale, copertura doppia a 500 pip | +2.294 | -37.966 | -43.191 | -15.952 | -2.295 | -7.524 |
| Direzione casuale, copertura doppia a 1000 pip | +2.299 | -44.645 | -64.613 | -7.450 | -2.437 | -4.615 |
| Direzione casuale, copertura doppia con stop a 100 pip | -1.391 | -4.531 | -5.193 | -6.112 | -3.690 | -1.758 |
| Direzione casuale, copertura doppia con stop a 250 pip | +641 | -2.270 | -1.712 | -1.520 | -3.008 | -2.017 |
| Direzione casuale, copertura doppia con stop a 500 pip | +882 | -281 | -1.613 | +1.708 | -437 | -2.491 |
| Direzione casuale, copertura doppia con stop a 1000 pip | +1.013 | -2.912 | -3.223 | -1.018 | -5.061 | -4.056 |
| Solo a favore del trend, nessuna copertura | +1.562 | -18.935 | -58.963 | +5.829 | +6.361 | -11.934 |
| Solo a favore del trend, stop a 100 pip | +235 | -912 | -1.391 | +771 | -1.789 | -1.462 |
| Solo a favore del trend, stop a 250 pip | +383 | -567 | -2.241 | +2.122 | -1.022 | -1.546 |
| Solo a favore del trend, stop a 500 pip | +231 | +536 | -4.025 | +2.270 | +12 | -1.064 |
| Solo a favore del trend, stop a 1000 pip | +44 | +587 | -6.203 | +2.882 | +483 | -949 |
| Solo a favore del trend, copertura doppia a 100 pip | +1.444 | +4.406 | -7.481 | -85.787 | -32.687 | +2.043 |
| Solo a favore del trend, copertura doppia a 250 pip | +1.517 | +4.725 | -23.079 | -41.704 | -12.562 | +1.000 |
| Solo a favore del trend, copertura doppia a 500 pip | +1.536 | +4.853 | -53.500 | -38.195 | -10.167 | -571 |
| Solo a favore del trend, copertura doppia a 1000 pip | +1.547 | +4.896 | -114.894 | -21.241 | -12.401 | +2.910 |
| Solo a favore del trend, copertura doppia con stop a 100 pip | -1.639 | -3.514 | -4.856 | -3.391 | -3.570 | -1.217 |
| Solo a favore del trend, copertura doppia con stop a 250 pip | +37 | -951 | -1.468 | +454 | -1.460 | -1.821 |
| Solo a favore del trend, copertura doppia con stop a 500 pip | -570 | +965 | -3.726 | +1.806 | +624 | -1.943 |
| Solo a favore del trend, copertura doppia con stop a 1000 pip | -756 | +1.494 | -8.880 | +1.806 | -1.896 | -446 |

## Cosa significa

- **Un'operazione in perdita non si ripara aprendone altre.** Ogni operazione nuova è una scommessa nuova sulla direzione del prezzo. La copertura doppia scommette che il prezzo continui a scendere (o a salire) proprio quando, nella maggior parte dei casi, torna indietro.
- **Sposta il problema, non lo toglie.** Senza copertura restano bloccate le operazioni contro il movimento grande; con la copertura restano bloccate le coppie girate contro il movimento grande. Solo a favore del trend, senza copertura: -58.963 $ nel 2023 e +5.829 $ nel 2024; con la copertura a 100 pip: -7.481 $ nel 2023 e -85.787 $ nel 2024. La perdita si è spostata di un anno ed è cresciuta.
- **Con la copertura il conto vero salterebbe prima.** Le posizioni aperte arrivano fino a 367 e i lotti fino a 5,50 con 0,01 lotti per operazione: servirebbe molto margine, e lo swap (qui non contato) si paga su tre volte i lotti.
- **Le coperture a lotti sempre più grandi** (zone recovery) sono già state provate: guadagnano solo quando il prezzo corre e chiedono molto capitale (`results/recovery.md`).
- **Quello che resta:** la perdita si può solo limitare (stop, blocco giornaliero, poche operazioni aperte) e il guadagno deve venire dalla direzione giusta. Il prossimo passo resta la prova sui 16 simboli con i dati e i costi veri del broker.

## Dettagli

- Periodo: dal 15/08/2021 (serve un anno di storia per il segnale del trend) al 30/11/2026. 2021-2023 = 2,4 anni, 2024-2026 = 2,9 anni, XAUUSDT = 1,0 anni. L'oro è passato da 1.772 a 3.637 $, con un massimo di oltre 5.500 $ a gennaio 2026.
- Un'operazione da 0,01 lotti all'inizio di ogni ora di mercato, target 12 pip (1,20 $), costo 0,20 $: la vincita netta è 1,00 $. La copertura è da 0,02 lotti e costa 0,40 $.
- Pareggio della coppia: la somma delle due posizioni aperte, costi compresi, torna a zero. Nella versione B le coperture chiuse prima in perdita non contano per il pareggio: sono già perse.
- Target, soglie, stop e pareggi eseguiti al loro livello; nei salti di prezzo al primo prezzo disponibile.
- Trend: media dei segni dei rendimenti a 20, 60, 120 e 250 giorni, con le chiusure fino al giorno prima. Con il segnale a zero non si entra.
- Direzione casuale: le stesse 20 sequenze dello studio del blocco (seme 11). Senza copertura i risultati sono identici a quelli del blocco senza blocco.
- Swap esclusi: con la copertura aperta si pagherebbe su 0,03 lotti invece di 0,01. Prima del 15/12/2025 il prezzo è quello di PAXG (vedi `results/ingressi.md`).
