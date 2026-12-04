# Ingressi: si possono evitare le operazioni in perdita?

Metodo: un'operazione da 0,01 lotti all'inizio di ogni ora sull'oro, target 12 pip, nessuno stop; se va contro di 100 pip si chiude quando il prezzo recupera il 50% della perdita massima (l'uscita dell'EA `mt5/TargetPiccolo_Ritracciamento.mq5`). Costo 0,20 $ per operazione. Risultati in dollari per 0,01 lotti. Codice: `research/ingressi.py`.

## In breve

- **Nessuna regola di ingresso rende il metodo profittevole.** Ne ho provate 18, fissate prima di guardare i risultati, più un modello statistico. Nel 2024-2026 guadagnano 0 su 18; sui dati più realistici (XAUUSDT, dal 15/12/2025) 0 su 18.
- La migliore del 2020-2023 era "Contrarian 1 ora": +4.517 $. Nel 2024-2026: -2.367 $. Il suo vantaggio veniva dai dati, non dal mercato (vedi sotto).
- **Quante operazioni vincono non lo decide l'ingresso, lo decidono target e soglia.** Con 12 pip di target e 100 pip di soglia vince circa l'89% delle operazioni comunque si entri. Nei dati vince l'89,4%; per coprire i costi servirebbe il 90,5%.
- Il motivo della perdita sono i costi: circa 1.200 $ l'anno per 0,01 lotti (6.000 operazioni da 0,20 $). Prima dei costi non c'è un vantaggio stabile: +0,24 $ per operazione nel 2020-2023 (i rimbalzi dei dati), -0,25 $ sul periodo XAUUSDT.
- Nemmeno un modello statistico che usa tutte le informazioni insieme riconosce in anticipo le perdenti: sul periodo XAUUSDT indovina come una moneta (AUC 0,50 sui buy, 0,49 sui sell; 0,50 = moneta). Nel 2020-2023 sembrava funzionare (+5.031 $), nel 2024-2026 ha fatto -3.264 $.
- Con un target di 100 pip seguire il trend fa meglio della direzione casuale, ma sul periodo realistico il risultato è circa zero (+101 $) e si vince solo il 52% delle operazioni: è un altro metodo, non una garanzia.

![Regole di ingresso prima e dopo](ingressi.png)

## Le regole provate

Scelta sul 2020-2023, verifica sul 2024-2026. Ultima colonna: risultato medio per operazione nel 2024-2026.

| Regola | 2020-2023 | 2024-2026 | XAUUSDT (15/12/2025-30/11/2026) | Vincenti 2024-2026 | $ per operazione |
|---|---:|---:|---:|---:|---:|
| Casuale | +761 | -5.102 | -2.612 | 88,8% | -0,29 |
| Solo buy | -674 | -2.025 | -2.394 | 89,5% | -0,12 |
| Solo sell | +2.196 | -8.179 | -2.831 | 88,1% | -0,47 |
| Trend, media di 24 ore | -491 | -4.513 | -2.441 | 88,6% | -0,26 |
| Trend, media di 120 ore | +1.847 | -3.958 | -2.640 | 88,7% | -0,23 |
| Trend, media di 480 ore | +930 | -3.282 | -1.960 | 88,9% | -0,19 |
| Momentum 1 ora | -2.611 | -8.171 | -2.740 | 87,3% | -0,49 |
| Momentum 4 ore | -1.065 | -4.652 | -2.078 | 88,6% | -0,27 |
| Momentum 24 ore | -204 | -4.105 | -2.790 | 88,8% | -0,24 |
| Contrarian 1 ora | +4.517 | -2.367 | -2.487 | 90,0% | -0,14 |
| Contrarian 4 ore | +2.783 | -5.702 | -3.153 | 88,8% | -0,34 |
| Contrarian 24 ore | +1.665 | -6.154 | -2.435 | 88,7% | -0,35 |
| Sessione: buy 18-3, sell 8-13 | -675 | -1.581 | -978 | 88,9% | -0,15 |
| Casuale, niente 8-11 (dati USA) | +1.496 | -4.370 | -2.220 | 88,8% | -0,29 |
| Casuale, solo 18-8 | +631 | -3.879 | -1.445 | 88,4% | -0,36 |
| Casuale, solo volatilità bassa | -117 | -3.219 | -1.753 | 89,0% | -0,36 |
| Casuale, solo volatilità alta | +951 | -1.883 | -860 | 88,6% | -0,22 |
| Casuale, niente venerdì | +1.029 | -4.742 | -2.129 | 88,6% | -0,32 |
| Modello statistico | +5.031 | -3.264 | -2.319 | 89,6% | -0,19 |

- Trend: buy se il prezzo è sopra la media delle ultime N ore, sell se è sotto. Momentum: nella direzione del movimento delle ultime N ore. Contrarian: contro quel movimento.
- Sessione: buy dalle 18 alle 3 di New York (Asia), sell dalle 8 alle 13 (mattina americana), nelle altre ore niente. In passato l'oro è salito di notte ed è sceso durante la giornata americana.
- Filtri sulla direzione casuale: niente ingressi nelle ore dei dati USA, solo di notte, solo con volatilità bassa o solo con volatilità alta (escursione delle ultime 24 ore rispetto ai 20 giorni prima), niente venerdì.
- Modello statistico: regressione logistica addestrata sul 2020-2023 con i movimenti delle ultime 1, 4 e 24 ore, la distanza dalle medie, la volatilità, l'ora e il giorno; entra dal lato con la probabilità di perdita più bassa.
- Meno peggio nel 2024-2026: "Sessione: buy 18-3, sell 8-13" (-1.581 $; sul periodo XAUUSDT -978 $).

## Perché la regola migliore del passato smette di funzionare

Fino al 14/12/2025 il prezzo usato è quello di PAXG, un token coperto da oro fisico. Fino al 2024 scambiava poco: il prezzo restava fermo per la maggior parte dei minuti e poi rimbalzava avanti e indietro (autocorrelazione negativa: dopo una discesa tende a risalire subito). Questi rimbalzi regalano vincite ai target piccoli e alle regole contrarian, ma sul CFD dell'oro non esistono. Dal 15/12/2025 il prezzo è XAUUSDT, molto più liquido: i rimbalzi spariscono e con loro il vantaggio.

| Anno | Dati | Minuti con prezzo fermo | Autocorrelazione 1 minuto | Autocorrelazione 1 ora |
|---|---|---:|---:|---:|
| 2020 | PAXG | 72% | -0,12 | -0,21 |
| 2021 | PAXG | 40% | -0,21 | -0,17 |
| 2022 | PAXG | 67% | -0,20 | -0,03 |
| 2023 | PAXG | 69% | -0,22 | -0,12 |
| 2024 | PAXG | 56% | -0,23 | -0,13 |
| 2025 | PAXG, XAUUSDT da metà dicembre | 25% | -0,09 | -0,04 |
| 2026 | XAUUSDT | 1% | +0,00 | +0,00 |

Vuol dire anche che i risultati con i target piccoli sugli anni di PAXG, qui e negli studi precedenti, sono ottimisti: sul conto vero sarebbero peggiori.

## La matematica: chi decide quante operazioni vincono

Se la direzione non si può prevedere, un'operazione arriva prima a +12 pip che a -100 pip con probabilità 100/(100+12) = 89,3%, comunque si scelga l'ingresso. Le vincenti portano in media +1,02 $ (target meno costi), le perdenti -9,71 $: per pareggiare servirebbe il 90,5% di vincenti. Nei dati è l'89,4%.

Per guadagnare l'ingresso dovrebbe prevedere la direzione dei minuti successivi abbastanza da pagare 0,20 $ ogni volta. Nessuna delle regole ci riesce.

## Walk-forward: ogni anno la regola migliore dei due anni prima

| Anno | Regola scelta | Risultato nei due anni prima | Risultato nell'anno |
|---|---|---:|---:|
| 2022 | Contrarian 1 ora | +4.119 | +4 |
| 2023 | Contrarian 1 ora | +3.263 | +394 |
| 2024 | Contrarian 1 ora | +398 | +1.999 |
| 2025 | Contrarian 1 ora | +2.394 | -1.776 |
| 2026 | Solo buy | +483 | -2.507 |

Totale: -1.886 $, di cui -2.284 $ nel 2024-2026.

## Target più grandi (30 e 100 pip, stessa uscita sul ritracciamento)

Con un target più grande l'operazione resta aperta più a lungo e la direzione conta di più. In cambio si vince molto meno spesso: con 100 pip circa metà delle operazioni finisce in perdita.

| Regola | 30 pip: 2020-2023 | 30 pip: 2024-2026 | 30 pip: XAUUSDT | 30 pip: vincenti | 100 pip: 2020-2023 | 100 pip: 2024-2026 | 100 pip: XAUUSDT | 100 pip: vincenti |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Casuale | +8.390 | -2.341 | -2.252 | 78% | +8.749 | -5.997 | -3.316 | 50% |
| Solo buy | +7.942 | +4.778 | -1.939 | 79% | +14.154 | +15.715 | -3.686 | 53% |
| Solo sell | +8.838 | -9.460 | -2.565 | 76% | +3.343 | -27.708 | -2.945 | 47% |
| Trend, media di 24 ore | +6.646 | -1.201 | -2.065 | 77% | +9.444 | +1.976 | -3.961 | 51% |
| Trend, media di 120 ore | +10.171 | +1.281 | -2.061 | 78% | +15.519 | +8.381 | -3.637 | 52% |
| Trend, media di 480 ore | +8.270 | +2.125 | -1.172 | 78% | +12.455 | +7.486 | +101 | 52% |
| Momentum 1 ora | +1.450 | -7.030 | -2.948 | 76% | +897 | -8.187 | -2.422 | 50% |
| Momentum 4 ore | +4.996 | -2.452 | -1.827 | 77% | +4.966 | -6.026 | -2.658 | 51% |
| Momentum 24 ore | +7.478 | +803 | -2.307 | 78% | +9.497 | +4.176 | -4.054 | 51% |
| Contrarian 1 ora | +14.679 | +1.254 | -1.566 | 79% | +15.755 | -5.349 | -4.196 | 51% |
| Contrarian 4 ore | +11.677 | -2.733 | -2.693 | 78% | +12.501 | -6.801 | -3.977 | 50% |
| Contrarian 24 ore | +8.957 | -5.735 | -2.197 | 77% | +7.915 | -16.399 | -2.578 | 49% |
| Sessione: buy 18-3, sell 8-13 | +4.571 | +543 | -883 | 79% | +5.037 | +1.445 | -1.732 | 51% |

- Negli anni di PAXG guadagna quasi tutto, perfino la direzione casuale (+8.749 $ con 100 pip nel 2020-2023): sono i rimbalzi dei dati, non un vantaggio vero.
- Sul periodo XAUUSDT, l'unico realistico, con 100 pip chiude in positivo solo "Trend, media di 480 ore": +101 $, cioè circa zero. Con 30 pip perdono tutte.
- L'unico segnale coerente: con 100 pip, "Trend, media di 480 ore" ha fatto meglio della direzione casuale in tutti e tre i periodi (+3.706, +13.483 e +3.417 $). È quello che sappiamo del trend following, l'unica strategia con prove solide nei nostri test (quella dell'EA TrendPortfolio). Ma è una combinazione su 44 provate e sui dati realistici il risultato è circa zero.
- Walk-forward su tutte le 44 combinazioni (ogni anno la migliore dei due anni prima): 2022 +1.163 $, 2023 +744 $, 2024 +8.871 $, 2025 +3.901 $, 2026 -4.355 $. Gli anni positivi sono quelli di PAXG; il 2026, con dati realistici, è negativo.

## Cosa significa per l'EA

- L'uscita sul ritracciamento resta utile: toglie le operazioni mai chiuse e riduce di molto il capitale che serve (vedi `results/recovery.md`). Da sola però non rende il metodo profittevole.
- Le regole di ingresso provate non bastano. Nell'EA restano disponibili (casuale, solo buy, solo sell, buy e sell, trend) per provarle in demo. Ma i dati dicono di aspettarsi una perdita: con la direzione casuale -0,29 $ per operazione nel 2024-2026 (circa -1.700 $ l'anno per 0,01 lotti) e -0,45 $ sul periodo XAUUSDT (circa -2.700 $ l'anno).
- Il saldo che sale ogni giorno non è un guadagno: si chiudono solo le vincenti, le perdenti restano aperte finché non rimbalzano e il loro costo si vede nell'equity.
- L'uscita sul rimbalzo non è uno stop: se il prezzo continua ad andare contro, la perdita continua a crescere. La peggiore operazione: un sell aperto il 28/08/2025, andato contro di 11.444 pip, chiuso dopo 60 giorni a -572 $.
- L'EA `mt5/TargetPiccolo_Ritracciamento.mq5` applica esattamente queste regole: `mt5/tools/ea_ritracciamento_test.py` lo esegue tick per tick sul periodo XAUUSDT, ogni operazione coincide con una versione Python e, chiudendo sul rimbalzo al livello esatto, il risultato è identico a quello di questo studio.

## Dettagli

- Per ogni ora si simulano sia il buy sia il sell con le regole di esecuzione di `research/recovery.py` (4 prezzi per candela da 1 minuto, livelli eseguiti al loro prezzo, nei gap al primo prezzo). Con un conto senza limiti le operazioni non si influenzano, quindi ogni regola si valuta sommando le operazioni che sceglie. I test controllano che i totali coincidano con il simulatore di `recovery.py`.
- "Casuale" è la media esatta di buy e sell di ogni ora: quello che rende in media una moneta.
- Le regole usano solo prezzi noti all'ingresso. Periodi: 2020-2023 = 3,3 anni, 2024-2026 = 2,9 anni, XAUUSDT = 1,0 anni.
- AUC del modello statistico (0,50 = moneta): buy 0,59 nel 2020-2023, 0,52 nel 2024-2026, 0,50 su XAUUSDT; sell 0,58 nel 2020-2023, 0,53 nel 2024-2026, 0,49 su XAUUSDT.

Risultato per anno ($, 0,01 lotti):

| Regola | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Casuale | -98 | +2.404 | -780 | -766 | +1.245 | -3.686 | -2.660 |
| Solo buy | -74 | +2.307 | -1.882 | -1.026 | +1.863 | -1.380 | -2.507 |
| Solo sell | -121 | +2.502 | +322 | -506 | +627 | -5.993 | -2.813 |
| Trend, media di 24 ore | -707 | +1.970 | -945 | -808 | +711 | -2.698 | -2.526 |
| Trend, media di 120 ore | -331 | +2.315 | -613 | +476 | +1.067 | -2.270 | -2.755 |
| Trend, media di 480 ore | -276 | +2.364 | -666 | -491 | +1.198 | -2.406 | -2.074 |
| Momentum 1 ora | -1.055 | +1.218 | -1.333 | -1.441 | +28 | -5.465 | -2.734 |
| Momentum 4 ore | -781 | +1.537 | -651 | -1.170 | +759 | -3.247 | -2.164 |
| Momentum 24 ore | -560 | +2.018 | -988 | -674 | +1.110 | -2.347 | -2.868 |
| Contrarian 1 ora | +859 | +3.259 | +4 | +394 | +1.999 | -1.776 | -2.590 |
| Contrarian 4 ore | +581 | +3.097 | -832 | -63 | +1.525 | -4.066 | -3.161 |
| Contrarian 24 ore | +356 | +2.727 | -562 | -856 | +1.322 | -5.024 | -2.453 |
| Sessione: buy 18-3, sell 8-13 | -164 | +1.195 | -1.305 | -401 | +1.094 | -1.680 | -995 |
| Casuale, niente 8-11 (dati USA) | -11 | +2.228 | -378 | -344 | +1.146 | -3.249 | -2.267 |
| Casuale, solo 18-8 | -113 | +1.447 | -514 | -189 | +597 | -3.002 | -1.473 |
| Casuale, solo volatilità bassa | +12 | +1.230 | -648 | -711 | +850 | -2.300 | -1.770 |
| Casuale, solo volatilità alta | -37 | +1.175 | -132 | -55 | +394 | -1.386 | -891 |
| Casuale, niente venerdì | -97 | +2.055 | -614 | -315 | +966 | -3.542 | -2.166 |
| Modello statistico | +551 | +3.305 | +388 | +788 | +1.776 | -2.632 | -2.408 |
