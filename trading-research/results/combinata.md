# Piccole senza stop insieme al trend, con lotti che crescono

L'idea: togliere completamente lo stop alle operazioni piccole (target 12 pip) e unirle all'operatività che funziona, cioè tenere la posizione nella direzione del trend. Il trend ha un lotto più grande delle piccole, e in tutte e due i lotti crescono quando cresce il conto.

Regole fissate prima di guardare i risultati:

- **conto nuovo da 10.000 $** all'inizio di ogni periodo: 2021-2023 (per scegliere), 2024-2026 e XAUUSDT (dal 15/12/2025, i dati più realistici) per verificare. Leva 1:100; sotto il 100% del margine non si apre niente di nuovo; sotto il 50% il broker chiude tutto: il conto è **saltato** e la prova finisce;
- **piccole:** un'operazione all'inizio di ogni ora, target 12 pip, nessuno stop; direzione casuale come l'EA (20 sequenze casuali fisse) oppure solo a favore del trend; in più, le stesse con la pausa oraria scelta nello studio delle fasce (`results/fasce.md`): dalle 23 alle 24 con la direzione casuale, dalle 9 alle 17 solo a favore del trend;
- **trend:** posizione nella direzione del segnale dell'EA TrendPortfolio, aggiornata a ogni inizio giornata, con un lotto **2, 5 o 10 volte** quello delle piccole (x2, x5, x10);
- **lotti fissi** (piccole 0,01, trend x2 = 0,02 e così via) oppure **lotti che crescono con il conto:** 0,01 ogni 10.000 $ di conto (con 25.000 $ le piccole vanno a 0,02 e il trend x10 a 0,20);
- costo 0,20 $ per 0,01 lotti a ogni apertura; gli swap restano fuori (stima a parte con 0,30 $ per 0,01 lotti a notte);
- per ogni direzione delle piccole si sceglie la combinazione con il conto finale più alto nel 2021-2023 e la si verifica negli altri due periodi. **Funziona solo se il conto finisce sopra i 10.000 $ in tutti e tre i periodi, senza conti saltati.**

Codice: `research/combinata.py`.

## Risultati: il conto alla fine di ogni periodo

Si parte ogni volta da 10.000 $. Con la direzione casuale è la media delle 20 sequenze.

| Prova | 2021-2023 | 2024-2026 | XAUUSDT |
|---|---:|---:|---:|
| Trend x2, lotti fissi | 9.714 $ | 15.352 $ | 11.194 $ |
| Trend x2, lotti che crescono con il conto | 9.714 $ | 15.352 $ | 11.194 $ |
| Trend x5, lotti fissi | 9.286 $ | 23.380 $ | 12.986 $ |
| Trend x5, lotti che crescono con il conto | 9.286 $ | 19.456 $ | 12.986 $ |
| Trend x10, lotti fissi | 8.571 $ | 36.761 $ | 15.972 $ |
| Trend x10, lotti che crescono con il conto | 8.571 $ | 33.897 $ | 10.212 $ |
| Piccole senza stop (direzione casuale) + trend x2, lotti che crescono con il conto **(scelta sul 2021-2023)** | 18.193 $ | 391 $ (20 su 20 saltati) | 1.978 $ (13 su 20 saltati) |
| Piccole senza stop (solo a favore del trend) + trend x2, lotti fissi **(scelta sul 2021-2023)** | 10.298 $ | 15.608 $ | 190 $ (saltato il 19/11/2026) |
| Piccole senza stop (direzione casuale), lotti fissi | 18.450 $ | 495 $ (20 su 20 saltati) | 622 $ (19 su 20 saltati) |
| Piccole con la pausa oraria (direzione casuale), lotti fissi | 10.635 $ | 319 $ (20 su 20 saltati) | 4.705 $ (3 su 20 saltati) |
| Piccole senza stop (solo a favore del trend), lotti fissi | 10.584 $ | 10.256 $ | 219 $ (saltato il 18/11/2026) |
| Piccole con la pausa oraria (solo a favore del trend), lotti fissi | 9.719 $ | 9.748 $ | 8.922 $ |
| Piccole senza stop (solo a favore del trend) + trend x10, lotti fissi | 9.155 $ | 37.016 $ | 4.337 $ |
| Piccole senza stop (solo a favore del trend) + trend x10, lotti che crescono con il conto | 9.155 $ | 1.239 $ (saltato il 23/03/2026) | 243 $ (saltato il 02/09/2026) |
| Piccole con la pausa oraria (solo a favore del trend) + trend x10, lotti fissi | 8.290 $ | 36.508 $ | 14.894 $ |
| Piccole senza stop (direzione casuale) + trend x10, lotti fissi | 17.021 $ | 343 $ (20 su 20 saltati) | 7.717 $ (1 su 20 saltati) |

Quando il conto non arriva a 20.000 $ i lotti che crescono restano uguali a quelli fissi (per esempio con x2).

- **Le combinazioni scelte sul 2021-2023 non reggono.** Con la direzione casuale la scelta è «piccole senza stop + trend x2, lotti che crescono con il conto»: 18.193 $ nel 2021-2023, poi 391 $ (20 su 20 saltati) nel 2024-2026 e 1.978 $ (13 su 20 saltati) su XAUUSDT. Solo a favore del trend è «piccole senza stop + trend x2, lotti fissi»: 10.298 $, 15.608 $ e 190 $ (saltato il 19/11/2026).
- **Nessuna delle 24 combinazioni** finisce sopra i 10.000 $ in tutti e tre i periodi senza conti saltati.
- **Le piccole senza stop fanno saltare il conto quando l'oro corre.** Da sole, con la direzione casuale, nel 2021-2023 sembravano ottime (+85%): l'oro è rimasto tra 1.602 e 2.088 $ e le operazioni contro tornavano indietro. Nel 2024-2026 l'oro è salito da 2.020 fino a 5.625 $: 495 $ (20 su 20 saltati). Solo a favore del trend reggono nel 2024-2026 (10.256 $), ma su XAUUSDT il conto salta il 18/11/2026: l'oro scende dal massimo e i buy restano aperti in alto.
- **Il trend da solo guadagna nel 2024-2026, ma sull'oro da solo perde nel 2021-2023:** con x10 a lotti fissi -14% nel 2021-2023, +268% nel 2024-2026 e +60% su XAUUSDT.
- **Aggiungere le piccole al trend non aiuta.** Trend x10 a lotti fissi, su XAUUSDT: da solo 15.972 $, con le piccole senza stop (solo trend) 4.337 $, con le piccole e la pausa oraria 14.894 $. Nel 2024-2026 le piccole senza stop aggiungono +256 $ in quasi tre anni.

## I lotti che crescono con il conto

- **Ingrandiscono anche le discese.** Solo trend x10 con lotti che crescono, 2024-2026: il conto passa da 10.000 $ a 130.492 $ il 29/01/2026, quando l'oro tocca il massimo, poi scende fino a 22.389 $ e finisce a 33.897 $. Con i lotti fissi finisce a 36.761 $: meglio. I lotti erano al massimo proprio quando l'oro ha cominciato a scendere.
- **Con le piccole senza stop è peggio.** Piccole (solo trend) + trend x10 con lotti che crescono, 2024-2026: il conto arriva a 324.046 $ il 29/01/2026 e poi salta il 23/03/2026. Con i lotti fissi finisce a 37.016 $.
- Far crescere i lotti con il conto non crea un vantaggio: moltiplica quello che c'è già, guadagni e perdite. L'EA TrendPortfolio calcola i lotti in un altro modo: li riduce quando il mercato si muove di più e divide il rischio su molti mercati.

## Swap

Non sono nel risultato. Con una stima di 0,30 $ per 0,01 lotti a notte costerebbero: solo trend x10 a lotti fissi 2.364 $ nel 2024-2026; piccole senza stop con la direzione casuale 6.542 $ nel 2021-2023, cioè gran parte del guadagno di quel periodo (+8.450 $), perché le operazioni contro restano aperte per mesi.

## In breve

Unire le piccole senza stop al trend non funziona: le piccole non aggiungono guadagno e, quando l'oro fa un movimento lungo, fanno saltare il conto. I lotti che crescono con il conto qui hanno fatto peggio dei lotti fissi: il conto sale molto di più, ma poi scende molto di più. Quello che guadagna è solo la parte del trend, e sull'oro da solo non basta: nel 2021-2023 perdeva.

![combinazione](combinata.png)
