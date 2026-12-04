# Prop firm con un vantaggio VERO: trend following a portafoglio

> **Attenzione:** le tabelle di simulazione qui sotto sono ottimiste; vedi la verifica sulla sequenza reale in fondo.

Rendimenti giornalieri del trend following (research/trend_following.py, 2020-2026) ricampionati a blocchi di 20 giorni (10.000 percorsi), scalati alla volatilita' annua indicata. L'EA chiude tutto all'80% dei limiti giornaliero/totale (minimo intraday simulato con un ponte browniano). Massimo 3 anni per fase, payout su 2 anni di conto finanziato. Gap di apertura non modellati: nella realta' lo stop puo' scattare peggio.

## 2-step 100k (statica)

| Vantaggio | Volatilita' | P(finanziato) | Mesi mediani | P(>=1 payout) | Payout medio se finanziato | Netto medio per tentativo |
|---|---:|---:|---:|---:|---:|---:|
| Ottimistico (storico, Sharpe 1,3) | 4% | 81% | 28.0 | 80% | 9.375 $ | **7.460 $** |
| Ottimistico (storico, Sharpe 1,3) | 6% | 89% | 19.0 | 88% | 13.813 $ | **12.246 $** |
| Ottimistico (storico, Sharpe 1,3) | 8% | 86% | 13.5 | 85% | 17.325 $ | **14.852 $** |
| Ottimistico (storico, Sharpe 1,3) | 10% | 80% | 9.9 | 77% | 19.242 $ | **15.203 $** |
| Ottimistico (storico, Sharpe 1,3) | 12% | 73% | 7.6 | 70% | 19.771 $ | **14.298 $** |
| Ottimistico (storico, Sharpe 1,3) | 15% | 66% | 5.3 | 61% | 19.016 $ | **12.250 $** |
| Ottimistico (storico, Sharpe 1,3) | 20% | 58% | 3.3 | 51% | 17.152 $ | **9.693 $** |
| Ottimistico (storico, Sharpe 1,3) | 30% | 50% | 1.8 | 41% | 17.096 $ | **8.224 $** |
| Realistico (Sharpe 0,6) | 4% | 38% | 32.9 | 37% | 6.020 $ | **1.959 $** |
| Realistico (Sharpe 0,6) | 6% | 54% | 22.8 | 52% | 8.509 $ | **4.305 $** |
| Realistico (Sharpe 0,6) | 8% | 54% | 15.5 | 51% | 10.165 $ | **5.210 $** |
| Realistico (Sharpe 0,6) | 10% | 49% | 10.5 | 45% | 10.712 $ | **4.998 $** |
| Realistico (Sharpe 0,6) | 12% | 45% | 7.6 | 41% | 10.816 $ | **4.582 $** |
| Realistico (Sharpe 0,6) | 15% | 41% | 4.9 | 36% | 10.840 $ | **4.117 $** |
| Realistico (Sharpe 0,6) | 20% | 38% | 2.9 | 31% | 10.094 $ | **3.466 $** |
| Realistico (Sharpe 0,6) | 30% | 35% | 1.5 | 27% | 11.844 $ | **3.786 $** |
| Nessun vantaggio (Sharpe 0) | 4% | 10% | 33.1 | 10% | 3.837 $ | **-97 $** |
| Nessun vantaggio (Sharpe 0) | 6% | 21% | 22.8 | 19% | 5.156 $ | **654 $** |
| Nessun vantaggio (Sharpe 0) | 8% | 25% | 14.2 | 22% | 6.032 $ | **1.067 $** |
| Nessun vantaggio (Sharpe 0) | 10% | 25% | 9.7 | 22% | 6.329 $ | **1.170 $** |
| Nessun vantaggio (Sharpe 0) | 12% | 25% | 6.8 | 21% | 6.705 $ | **1.248 $** |
| Nessun vantaggio (Sharpe 0) | 15% | 25% | 4.2 | 20% | 6.831 $ | **1.286 $** |
| Nessun vantaggio (Sharpe 0) | 20% | 26% | 2.5 | 20% | 7.338 $ | **1.446 $** |
| Nessun vantaggio (Sharpe 0) | 30% | 26% | 1.2 | 18% | 8.921 $ | **1.887 $** |

## 1-step 100k (trailing, best day 50%)

| Vantaggio | Volatilita' | P(finanziato) | Mesi mediani | P(>=1 payout) | Payout medio se finanziato | Netto medio per tentativo |
|---|---:|---:|---:|---:|---:|---:|
| Ottimistico (storico, Sharpe 1,3) | 4% | 84% | 17.4 | 82% | 9.088 $ | **7.500 $** |
| Ottimistico (storico, Sharpe 1,3) | 6% | 87% | 11.1 | 84% | 11.841 $ | **10.196 $** |
| Ottimistico (storico, Sharpe 1,3) | 8% | 79% | 7.3 | 74% | 10.603 $ | **8.299 $** |
| Ottimistico (storico, Sharpe 1,3) | 10% | 73% | 5.1 | 65% | 8.594 $ | **6.062 $** |
| Ottimistico (storico, Sharpe 1,3) | 12% | 68% | 3.8 | 59% | 7.502 $ | **4.906 $** |
| Ottimistico (storico, Sharpe 1,3) | 15% | 65% | 2.7 | 53% | 6.606 $ | **4.047 $** |
| Ottimistico (storico, Sharpe 1,3) | 20% | 60% | 1.8 | 47% | 6.260 $ | **3.514 $** |
| Ottimistico (storico, Sharpe 1,3) | 30% | 49% | 1.0 | 31% | 6.352 $ | **2.747 $** |
| Realistico (Sharpe 0,6) | 4% | 49% | 19.8 | 44% | 5.564 $ | **2.425 $** |
| Realistico (Sharpe 0,6) | 6% | 56% | 12.3 | 49% | 7.011 $ | **3.694 $** |
| Realistico (Sharpe 0,6) | 8% | 52% | 7.5 | 42% | 6.541 $ | **3.108 $** |
| Realistico (Sharpe 0,6) | 10% | 48% | 5.0 | 37% | 5.613 $ | **2.398 $** |
| Realistico (Sharpe 0,6) | 12% | 47% | 3.6 | 34% | 5.211 $ | **2.124 $** |
| Realistico (Sharpe 0,6) | 15% | 46% | 2.5 | 32% | 4.967 $ | **1.951 $** |
| Realistico (Sharpe 0,6) | 20% | 44% | 1.7 | 30% | 5.170 $ | **1.947 $** |
| Realistico (Sharpe 0,6) | 30% | 37% | 0.9 | 21% | 5.590 $ | **1.684 $** |
| Nessun vantaggio (Sharpe 0) | 4% | 20% | 19.7 | 16% | 3.630 $ | **311 $** |
| Nessun vantaggio (Sharpe 0) | 6% | 29% | 11.3 | 21% | 4.348 $ | **857 $** |
| Nessun vantaggio (Sharpe 0) | 8% | 29% | 6.6 | 20% | 4.291 $ | **856 $** |
| Nessun vantaggio (Sharpe 0) | 10% | 30% | 4.4 | 19% | 4.044 $ | **814 $** |
| Nessun vantaggio (Sharpe 0) | 12% | 32% | 3.1 | 19% | 3.799 $ | **810 $** |
| Nessun vantaggio (Sharpe 0) | 15% | 34% | 2.1 | 20% | 3.879 $ | **903 $** |
| Nessun vantaggio (Sharpe 0) | 20% | 33% | 1.4 | 19% | 4.265 $ | **1.018 $** |
| Nessun vantaggio (Sharpe 0) | 30% | 30% | 0.7 | 15% | 4.832 $ | **1.017 $** |

## Rischio che massimizza il netto atteso

| Prop | Vantaggio | Volatilita' migliore | Netto medio |
|---|---|---:|---:|
| 2-step 100k (statica) | Ottimistico (storico, Sharpe 1,3) | 10% | 15.203 $ |
| 2-step 100k (statica) | Realistico (Sharpe 0,6) | 8% | 5.210 $ |
| 2-step 100k (statica) | Nessun vantaggio (Sharpe 0) | 30% | 1.887 $ |
| 1-step 100k (trailing, best day 50%) | Ottimistico (storico, Sharpe 1,3) | 6% | 10.196 $ |
| 1-step 100k (trailing, best day 50%) | Realistico (Sharpe 0,6) | 6% | 3.694 $ |
| 1-step 100k (trailing, best day 50%) | Nessun vantaggio (Sharpe 0) | 20% | 1.018 $ |

![prop portfolio](prop_portfolio.png)

## Verifica sulla sequenza REALE (piu' affidabile della simulazione)

Il ricampionamento a blocchi di 20 giorni mescola i periodi buoni e cattivi e risulta OTTIMISTA: il trend following guadagna a ondate, con lunghe fasi piatte. Qui invece si fa partire una 2-step in ogni giorno dello storico e si applicano le regole della prop ai rendimenti veri che sono seguiti (massimo 2 anni per fase). Riferimento 'pura fortuna' con stop dell'EA all'80%: circa 27%.

| Vantaggio | Volatilita' | Partenze | Passa | Bocciato per drawdown | Non finisce in 2 anni/fase | Giorni tipici |
|---|---:|---:|---:|---:|---:|---:|
| Ottimistico (storico, Sharpe 1,3) | 6% | 1036 | 62% | 1% | 37% | 290 |
| Ottimistico (storico, Sharpe 1,3) | 8% | 1036 | 64% | 10% | 26% | 239 |
| Ottimistico (storico, Sharpe 1,3) | 10% | 1036 | 70% | 22% | 8% | 196 |
| Ottimistico (storico, Sharpe 1,3) | 13% | 1036 | 60% | 40% | 0% | 125 |
| Ottimistico (storico, Sharpe 1,3) | 20% | 1036 | 57% | 43% | 0% | 58 |
| Realistico (Sharpe 0,6) | 6% | 1036 | 41% | 41% | 18% | 242 |
| Realistico (Sharpe 0,6) | 8% | 1036 | 46% | 54% | 0% | 209 |
| Realistico (Sharpe 0,6) | 10% | 1036 | 39% | 61% | 0% | 164 |
| Realistico (Sharpe 0,6) | 13% | 1036 | 39% | 61% | 0% | 96 |
| Realistico (Sharpe 0,6) | 20% | 1036 | 42% | 58% | 0% | 46 |