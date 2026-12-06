# Prelievi ogni mese: i soldi presi restano, ma il metodo non diventa buono

L'idea: nel grafico dello studio precedente (`results/combinata.png`) la linea nera guadagna tantissimo e poi perde tutto. Ma chi preleva i guadagni man mano non perde tutto: perde solo i soldi rimasti nel conto. Qui si rifanno le stesse prove con i prelievi.

Regole fissate prima di guardare i risultati:

- le stesse 38 prove e gli stessi tre periodi dello studio precedente: conto nuovo da 10.000 $ all'inizio di ogni periodo (2021-2023 per scegliere, 2024-2026 e XAUUSDT dal 15/12/2025 per verificare), leva 1:100, il broker chiude tutto sotto il 50% del margine;
- il primo di ogni mese si preleva, con due regole:
  - **preleva tutto il guadagno:** tutto quello che il conto ha sopra i 10.000 $ versati;
  - **preleva metà del guadagno:** metà di quello che il conto ha guadagnato dall'ultimo prelievo; l'altra metà resta nel conto (e fa crescere i lotti, se crescono con il conto);
- mai più del margine libero; per prelevare il guadagno del trend lo si incassa chiudendo e riaprendo la posizione (costo 0,20 $ per 0,01 lotti);
- se il conto salta la prova finisce: i soldi prelevati restano, non si versano altri soldi;
- **totale = soldi prelevati + soldi rimasti nel conto**, da confrontare con i 10.000 $ versati;
- per ogni direzione delle piccole si sceglie la combinazione e la regola di prelievo con il totale più alto nel 2021-2023 e la si verifica negli altri due periodi. **Funziona solo se il totale supera i 10.000 $ in tutti e tre i periodi** (con la direzione casuale in tutte le 20 sequenze).

Codice: `research/prelievi.py`; i prelievi sono nella simulazione del conto di `research/combinata.py`.

## Le due linee del grafico

Totale alla fine di ogni periodo: soldi prelevati + soldi rimasti nel conto. Si parte ogni volta da 10.000 $. Linea nera: piccole senza stop solo a favore del trend + trend x10, lotti che crescono con il conto. Linea verde: piccole senza stop con direzione casuale + trend x10, lotti fissi (media di 20 sequenze).

| Prova | 2021-2023 | 2024-2026 | Dal 15/12/2025 |
|---|---:|---:|---:|
| Linea nera, senza prelievi | 9.155 $ | 1.239 $ (saltato il 23/03/2026) | 243 $ (saltato il 02/09/2026) |
| Linea nera, preleva tutto il guadagno | 9.155 $ | 38.819 $ (saltato il 19/03/2026) | 6.140 $ (saltato il 19/03/2026) |
| Linea nera, preleva metà del guadagno | 9.155 $ | 30.978 $ (saltato il 28/09/2026) | 3.033 $ (saltato il 23/03/2026) |
| Linea verde, senza prelievi | 17.021 $ | 343 $ (20 su 20 saltati) | 7.717 $ (1 su 20 saltati) |
| Linea verde, preleva tutto il guadagno | 17.021 $ | 4.137 $ (20 su 20 saltati) | 9.032 $ (18 su 20 saltati) |
| Linea verde, preleva metà del guadagno | 17.021 $ | 2.251 $ (20 su 20 saltati) | 7.650 $ (5 su 20 saltati) |

- **Linea nera: nel 2024-2026 l'idea funziona.** Prelevando tutto il guadagno ogni mese si portano a casa 38.484 $ prima che il conto salti, il 19/03/2026: totale 38.819 $ invece di 1.239 $. Prelevando metà: 30.978 $.
- **Ma negli altri due periodi la linea nera perde.** Nel 2021-2023 il totale è 9.155 $ con o senza prelievi: il conto non salta e i lotti non crescono, quindi prelevare sposta solo i soldi dal conto alla tasca. Dal 15/12/2025 il conto arriva a 24.724 $ il 29/01/2026, ma al prelievo successivo (01/02/2026) è già sceso a 8.553 $: non c'è niente da prelevare. Poi salta a marzo: 6.140 $ (saltato il 19/03/2026) prelevando tutto, 3.033 $ (saltato il 23/03/2026) prelevando metà.
- **Linea verde: nel 2024-2026 saltano tutti i conti anche con i prelievi.** Metà dei conti è già saltata il 02/02/2025, quando il guadagno da prelevare era ancora poco: in media si portano a casa 3.636 $ e il totale è 4.137 $ (prelevando tutto), 2.251 $ (prelevando metà), contro 343 $ senza prelievi. In nessuna delle 20 sequenze si torna a 10.000 $.
- Nel 2021-2023 la linea verde guadagna con o senza prelievi (17.021 $): lì non salta mai.

## Tutte le prove

| Prova | 2021-2023 | 2024-2026 | Dal 15/12/2025 |
|---|---:|---:|---:|
| Trend x10, lotti fissi, senza prelievi | 8.571 $ | 36.761 $ | 15.972 $ |
| Trend x10, lotti fissi, preleva tutto il guadagno | 8.571 $ | 31.535 $ (saltato il 24/03/2026) | 10.748 $ (saltato il 24/03/2026) |
| Trend x10, lotti fissi, preleva metà del guadagno | 8.571 $ | 36.761 $ | 15.972 $ |
| Trend x10, lotti che crescono con il conto, senza prelievi | 8.571 $ | 33.897 $ | 10.212 $ |
| Trend x10, lotti che crescono con il conto, preleva tutto il guadagno | 8.571 $ | 25.777 $ (saltato il 24/03/2026) | 4.990 $ (saltato il 24/03/2026) |
| Trend x10, lotti che crescono con il conto, preleva metà del guadagno | 8.571 $ | 36.712 $ | 10.212 $ |
| Piccole senza stop (direzione casuale) + trend x2, lotti fissi, preleva tutto il guadagno **(scelta sul 2021-2023)** | 18.164 $ | 2.090 $ (20 su 20 saltati) | 2.588 $ (17 su 20 saltati) |
| Piccole senza stop (direzione casuale) + trend x2, lotti fissi, preleva metà del guadagno **(scelta sul 2021-2023)** | 18.164 $ | 1.244 $ (20 su 20 saltati) | 1.909 $ (17 su 20 saltati) |
| Piccole senza stop (solo a favore del trend) + trend x2, lotti fissi, preleva tutto il guadagno **(scelta sul 2021-2023)** | 10.298 $ | 19.512 $ (saltato il 22/10/2026) | 3.464 $ (saltato il 22/10/2026) |
| Piccole senza stop (solo a favore del trend) + trend x2, lotti fissi, preleva metà del guadagno **(scelta sul 2021-2023)** | 10.298 $ | 15.608 $ | 1.823 $ (saltato il 16/11/2026) |

- **Direzione casuale.** La scelta sul 2021-2023 è «piccole senza stop + trend x2»: 18.164 $ nel 2021-2023, uguale con le due regole di prelievo e con lotti fissi o che crescono. Verifica con i lotti fissi: preleva tutto il guadagno 2.090 $ (20 su 20 saltati) nel 2024-2026 e 2.588 $ (17 su 20 saltati) dal 15/12/2025; preleva metà del guadagno 1.244 $ (20 su 20 saltati) nel 2024-2026 e 1.909 $ (17 su 20 saltati) dal 15/12/2025. Con i lotti che crescono i totali sono uguali o più bassi.
- **Solo a favore del trend.** La scelta sul 2021-2023 è «piccole senza stop + trend x2»: 10.298 $ nel 2021-2023, uguale con le due regole di prelievo e con lotti fissi o che crescono. Verifica con i lotti fissi: preleva tutto il guadagno 19.512 $ (saltato il 22/10/2026) nel 2024-2026 e 3.464 $ (saltato il 22/10/2026) dal 15/12/2025; preleva metà del guadagno 15.608 $ nel 2024-2026 e 1.823 $ (saltato il 16/11/2026) dal 15/12/2025. Con i lotti che crescono i totali sono uguali o più bassi.
- **Nessuna delle 48 prove** (le 24 combinazioni di piccole e trend, con le due regole di prelievo) ha il totale sopra i 10.000 $ in tutti e tre i periodi.

## Perché i prelievi cambiano poco

- **Con i lotti fissi un prelievo non cambia le operazioni:** sposta i soldi dal conto alla tasca. Il totale cambia solo se il conto salta: la perdita si ferma ai soldi che sono nel conto.
- **Ma con meno soldi nel conto si salta prima.** Il trend x10 da solo, a lotti fissi, senza prelievi non salta mai e finisce il 2024-2026 a 36.761 $. Prelevando tutto il guadagno ogni mese nel conto restano sempre 10.000 $: con la discesa dell'oro di marzo 2026 il conto salta il 24/03/2026 e il totale scende a 31.535 $.
- **Con i lotti che crescono, prelevare frena la crescita dei lotti:** guadagni e perdite più piccoli. Trend x10 con lotti che crescono, 2024-2026: 33.897 $ senza prelievi, 36.712 $ prelevando metà, 25.777 $ (saltato il 24/03/2026) prelevando tutto.
- **I prelievi decidono quanti soldi restano a rischio, non se il metodo guadagna.** Un periodo che perde senza far saltare il conto (come il 2021-2023 per la linea nera e per il trend da solo) perde uguale anche con i prelievi. E prelevare il primo del mese prende quello che c'è quel giorno: il massimo di fine gennaio 2026, per esempio, era già passato.

## In breve

È vero che con i prelievi non si perde tutto: si perde solo quello che è rimasto nel conto. Ma questo non rende buona l'operatività. La linea nera, che nel 2024-2026 con i prelievi finisce in guadagno, perde nel 2021-2023 e dal 15/12/2025; la linea verde nel 2024-2026 salta prima di aver guadagnato abbastanza. Nessuna combinazione regge in tutti e tre i periodi, come senza prelievi. I prelievi sono una buona abitudine per proteggere i soldi già guadagnati, ma servono su un metodo che guadagna da solo.

![prelievi](prelievi.png)
