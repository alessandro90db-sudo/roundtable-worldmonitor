# Simulazioni challenge prop (Monte Carlo, 20.000 tentativi per riga)

Valori in USD per tentativo (fee + eventuali abbonamenti/attivazione), payout entro 250 giorni
di trading dal finanziamento. Le regole sono approssimazioni di regolamenti tipici: vedi
`propsim/rules.py`. 'Aspettativa' = guadagno medio per trade in multipli del rischio, al
netto dei costi. Una strategia 'moneta' ha aspettativa lorda zero: nessun vantaggio.

## 1. Stili di trading a confronto

### CFD 2-step 100k (stile FTMO)

_Target 10%/5%, perdita max 10% statica, giornaliera 5%, split 80%, fee rimborsata al 1o payout._

| Strategia | Aspettativa/trade | P(finanziato) | Giorni mediani | P(>=1 payout) | Payout medio se finanziato | Costo medio | **Netto medio per tentativo** | P(netto > 0) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A. Moneta prudente: 0,5% x 2 trade/g, costi 0,05R | -0.05R | 4.0% | 189 | 3.0% | 2.600 $ | 540 $ | **-419 $** | 3.0% |
| B. Moneta aggressiva: 2% x 1 trade/g, costi 0,02R | -0.02R | 28.8% | 32 | 19.2% | 6.807 $ | 540 $ | **1.524 $** | 19.2% |
| C. All-in stile 'Outlier': tutto lo spazio, RR 3, costi 0,01R | -0.01R | 33.1% | 8 | 22.2% | 7.974 $ | 540 $ | **2.219 $** | 22.2% |
| D. Scalper: 0,5% x 5 trade/g, stop stretti (costi 0,15R) | -0.15R | 0.0% | 36 | 0.0% | 0 $ | 540 $ | **-540 $** | 0.0% |
| E. Retail tipico: aspettativa -0,10R, 1% x 3 trade/g | -0.10R | 4.0% | 33 | 1.8% | 1.847 $ | 540 $ | **-458 $** | 1.8% |
| F. Edge reale piccolo: +0,05R, 0,5% x 3 trade/g | +0.05R | 80.2% | 126 | 76.8% | 16.038 $ | 540 $ | **12.731 $** | 76.8% |
| G. Edge reale buono: +0,15R, 0,5% x 3 trade/g | +0.15R | 99.5% | 60 | 99.4% | 44.222 $ | 540 $ | **44.016 $** | 99.4% |

### CFD 1-step 100k (trailing EOD, best day 50%)

_Target 10%, perdita max 10% trailing a fine giornata, giornaliera 3%, best day <= 50%._

| Strategia | Aspettativa/trade | P(finanziato) | Giorni mediani | P(>=1 payout) | Payout medio se finanziato | Costo medio | **Netto medio per tentativo** | P(netto > 0) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A. Moneta prudente: 0,5% x 2 trade/g, costi 0,05R | -0.05R | 10.2% | 104 | 5.6% | 2.343 $ | 499 $ | **-233 $** | 5.6% |
| B. Moneta aggressiva: 2% x 1 trade/g, costi 0,02R | -0.02R | 35.9% | 17 | 17.8% | 3.532 $ | 499 $ | **857 $** | 17.8% |
| C. All-in stile 'Outlier': tutto lo spazio, RR 3, costi 0,01R | -0.01R | 27.0% | 6 | 0.0% | 0 $ | 499 $ | **-499 $** | 0.0% |
| D. Scalper: 0,5% x 5 trade/g, stop stretti (costi 0,15R) | -0.15R | 0.2% | 27 | 0.0% | 457 $ | 499 $ | **-498 $** | 0.0% |
| E. Retail tipico: aspettativa -0,10R, 1% x 3 trade/g | -0.10R | 10.4% | 18 | 2.2% | 1.259 $ | 499 $ | **-357 $** | 2.2% |
| F. Edge reale piccolo: +0,05R, 0,5% x 3 trade/g | +0.05R | 76.1% | 69 | 69.2% | 11.280 $ | 499 $ | **8.431 $** | 69.2% |
| G. Edge reale buono: +0,15R, 0,5% x 3 trade/g | +0.15R | 98.8% | 38 | 98.4% | 28.756 $ | 499 $ | **28.408 $** | 98.4% |

### Futures 50k trailing (stile Topstep)

_Target $3k, MLL $2k trailing EOD (si blocca al saldo iniziale), consistency 50%, abbonamento mensile; payout: 5 giorni vincenti >= $150, max 50% del profitto._

| Strategia | Aspettativa/trade | P(finanziato) | Giorni mediani | P(>=1 payout) | Payout medio se finanziato | Costo medio | **Netto medio per tentativo** | P(netto > 0) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A. Moneta prudente: 0,5% x 2 trade/g, costi 0,05R | -0.05R | 13.5% | 33 | 6.8% | 459 $ | 106 $ | **-45 $** | 5.4% |
| B. Moneta aggressiva: 2% x 1 trade/g, costi 0,02R | -0.02R | 28.0% | 6 | 7.8% | 714 $ | 91 $ | **109 $** | 7.7% |
| C. All-in stile 'Outlier': tutto lo spazio, RR 3, costi 0,01R | -0.01R | 15.5% | 4 | 0.0% | 0 $ | 72 $ | **-72 $** | 0.0% |
| D. Scalper: 0,5% x 5 trade/g, stop stretti (costi 0,15R) | -0.15R | 2.1% | 12 | 0.2% | 67 $ | 53 $ | **-52 $** | 0.2% |
| E. Retail tipico: aspettativa -0,10R, 1% x 3 trade/g | -0.10R | 15.3% | 6 | 3.1% | 281 $ | 72 $ | **-29 $** | 3.1% |
| F. Edge reale piccolo: +0,05R, 0,5% x 3 trade/g | +0.05R | 45.8% | 22 | 35.1% | 1.490 $ | 142 $ | **541 $** | 32.2% |
| G. Edge reale buono: +0,15R, 0,5% x 3 trade/g | +0.15R | 78.7% | 18 | 71.8% | 4.732 $ | 185 $ | **3.537 $** | 70.2% |

### Futures 50k trailing INTRADAY (stile Apex)

_Target $3k, soglia trailing $2.5k intraday (segue anche i profitti non realizzati)._

| Strategia | Aspettativa/trade | P(finanziato) | Giorni mediani | P(>=1 payout) | Payout medio se finanziato | Costo medio | **Netto medio per tentativo** | P(netto > 0) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A. Moneta prudente: 0,5% x 2 trade/g, costi 0,05R | -0.05R | 15.1% | 35 | 5.0% | 642 $ | 191 $ | **-94 $** | 5.0% |
| B. Moneta aggressiva: 2% x 1 trade/g, costi 0,02R | -0.02R | 28.4% | 6 | 5.9% | 630 $ | 210 $ | **-31 $** | 5.9% |
| C. All-in stile 'Outlier': tutto lo spazio, RR 3, costi 0,01R | -0.01R | 35.1% | 1 | 0.0% | 0 $ | 219 $ | **-219 $** | 0.0% |
| D. Scalper: 0,5% x 5 trade/g, stop stretti (costi 0,15R) | -0.15R | 2.2% | 12 | 0.0% | 20 $ | 173 $ | **-173 $** | 0.0% |
| E. Retail tipico: aspettativa -0,10R, 1% x 3 trade/g | -0.10R | 14.6% | 6 | 0.7% | 95 $ | 191 $ | **-177 $** | 0.7% |
| F. Edge reale piccolo: +0,05R, 0,5% x 3 trade/g | +0.05R | 51.1% | 23 | 28.2% | 1.735 $ | 242 $ | **645 $** | 28.2% |
| G. Edge reale buono: +0,15R, 0,5% x 3 trade/g | +0.15R | 83.7% | 18 | 71.6% | 7.823 $ | 287 $ | **6.261 $** | 71.6% |

## 2. Probabilita' di superare la 2-step in funzione dell'edge e del dimensionamento

![pass vs edge](propsim_pass_vs_edge.png)

| Dimensionamento | -0.20R | -0.15R | -0.10R | -0.05R | -0.00R | +0.05R | +0.10R | +0.15R | +0.20R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,25% x 4 trade/g | 0.0% | 0.0% | 0.0% | 0.2% | 33.4% | 96.6% | 99.9% | 100.0% | 100.0% |
| 0,5% x 2 trade/g | 0.0% | 0.0% | 0.2% | 4.0% | 33.3% | 80.1% | 96.7% | 99.5% | 99.9% |
| 1% x 1 trade/g | 0.2% | 1.0% | 4.0% | 13.4% | 33.2% | 59.5% | 80.3% | 92.1% | 96.7% |
| 2% x 1 trade/g | 3.9% | 7.6% | 13.3% | 22.2% | 33.2% | 46.9% | 59.8% | 71.3% | 81.0% |
| All-in (tutto lo spazio) | 16.4% | 20.1% | 24.1% | 28.8% | 33.6% | 38.7% | 44.1% | 49.3% | 55.0% |

## 3. Perche' 'passano una prop dopo l'altra': probabilita' di almeno un payout su k conti

(2-step 100k, tentativi indipendenti: nessun hedging tra conti, che e' vietato)

| Strategia | 1 conti | 3 conti | 5 conti | 10 conti | 20 conti |
|---|---:|---:|---:|---:|---:|
| A. Moneta prudente: 0,5% x 2 trade/g, costi 0,05R | 3.0% | 8.8% | 14.3% | 26.5% | 46.0% |
| B. Moneta aggressiva: 2% x 1 trade/g, costi 0,02R | 19.2% | 47.2% | 65.5% | 88.1% | 98.6% |
| C. All-in stile 'Outlier': tutto lo spazio, RR 3, costi 0,01R | 22.2% | 53.0% | 71.6% | 91.9% | 99.3% |
| D. Scalper: 0,5% x 5 trade/g, stop stretti (costi 0,15R) | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| E. Retail tipico: aspettativa -0,10R, 1% x 3 trade/g | 1.7% | 5.2% | 8.4% | 16.2% | 29.7% |
| F. Edge reale piccolo: +0,05R, 0,5% x 3 trade/g | 76.8% | 98.8% | 99.9% | 100.0% | 100.0% |
| G. Edge reale buono: +0,15R, 0,5% x 3 trade/g | 99.4% | 100.0% | 100.0% | 100.0% | 100.0% |
