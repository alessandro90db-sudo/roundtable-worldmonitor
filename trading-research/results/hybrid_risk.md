# Idea ibrida: piu' rischio dove il carry o il guadagno sono piu' alti

8 cripto con perpetual + PAXG, giugno 2020 -> ottobre 2026, trend following long/short, costi 0,06%, funding incluso nel P&L. 'Meta' alta' = sopra la mediana del giorno. Prop: 2-step 100k simulata con i rendimenti di ogni variante al suo livello di rischio. DSR con 9 varianti provate.

## Con le regole della prop (2-step 100k: perdita max 10%, giornaliera 5%; l'EA chiude a -8% e -4%)

| Variante | Passa entrambe le fasi | Bocciato per drawdown | Non finisce in 3 anni | Mesi tipici per passare | Netto per tentativo |
|---|---:|---:|---:|---:|---:|
| Base: rischio 8% su tutti | 73.5% | 25.6% | 1.0% | 11.7 | 11.342 $ |
| Rischio +2 punti su TUTTI (10%) | 65.1% | 34.7% | 0.1% | 8.3 | 10.449 $ |
| Rischio +5 punti su TUTTI (13%) | 56.6% | 43.4% | 0.0% | 5.4 | 8.727 $ |
| A carry alto: +2 punti solo su di loro | 70.6% | 29.0% | 0.4% | 9.9 | 11.491 $ |
| A carry alto: +5 punti solo su di loro | 64.9% | 35.1% | 0.0% | 7.8 | 10.805 $ |
| A carry alto: rischio spostato su di loro (totale invariato) | 75.1% | 24.1% | 0.7% | 11.6 | 11.946 $ |
| B guadagno recente alto: +2 punti solo su di loro | 71.0% | 28.5% | 0.4% | 9.9 | 11.574 $ |
| B guadagno recente alto: +5 punti solo su di loro | 64.7% | 35.3% | 0.1% | 7.6 | 10.781 $ |
| B guadagno recente alto: rischio spostato su di loro (totale invariato) | 75.4% | 23.6% | 1.0% | 12.0 | 11.841 $ |

## Verifica sulla sequenza REALE: una challenge iniziata in ogni giorno dello storico

Nessuna simulazione: per ogni giorno di partenza si applicano le regole della prop ai rendimenti veri che sono seguiti (massimo 1 anno per fase).

| Variante | Partenze | Passa | Bocciato per drawdown | Non finisce | Giorni tipici per passare |
|---|---:|---:|---:|---:|---:|
| Base: rischio 8% su tutti | 1614 | 31.1% | 31.7% | 37.2% | 160 |
| Rischio +2 punti su TUTTI (10%) | 1614 | 32.9% | 43.0% | 24.1% | 133 |
| Rischio +5 punti su TUTTI (13%) | 1614 | 35.5% | 50.7% | 13.8% | 82 |
| A carry alto: +2 punti solo su di loro | 1614 | 33.6% | 37.7% | 28.7% | 146 |
| A carry alto: +5 punti solo su di loro | 1614 | 31.5% | 46.7% | 21.8% | 116 |
| A carry alto: rischio spostato su di loro (totale invariato) | 1614 | 34.7% | 28.4% | 36.9% | 168 |
| B guadagno recente alto: +2 punti solo su di loro | 1614 | 33.6% | 37.4% | 29.1% | 147 |
| B guadagno recente alto: +5 punti solo su di loro | 1614 | 33.3% | 41.1% | 25.5% | 116 |
| B guadagno recente alto: rischio spostato su di loro (totale invariato) | 1614 | 32.8% | 32.0% | 35.2% | 164 |

## La strategia da sola, su tutto lo storico (SENZA regole prop)

Il calo massimo qui e' il peggiore in 6 anni: in una challenge conta solo se capita nel periodo della challenge, ed e' gia' incluso nella tabella sopra.

| Variante | Rendimento annuo | Volatilita' | Sharpe | Peggior calo in 6 anni | Mesi positivi | DSR |
|---|---:|---:|---:|---:|---:|---:|
| Base: rischio 8% su tutti | 9.8% | 9.2% | 1.06 | -12.5% | 51.9% | 88.1% |
| Rischio +2 punti su TUTTI (10%) | 12.3% | 11.5% | 1.07 | -15.2% | 51.9% | 88.3% |
| Rischio +5 punti su TUTTI (13%) | 15.6% | 14.9% | 1.05 | -20.2% | 50.6% | 87.3% |
| A carry alto: +2 punti solo su di loro | 11.4% | 10.3% | 1.09 | -13.4% | 53.2% | 89.7% |
| A carry alto: +5 punti solo su di loro | 13.2% | 12.1% | 1.09 | -16.8% | 54.5% | 89.8% |
| A carry alto: rischio spostato su di loro (totale invariato) | 10.3% | 9.3% | 1.10 | -13.0% | 53.2% | 89.9% |
| B guadagno recente alto: +2 punti solo su di loro | 11.3% | 10.2% | 1.10 | -13.0% | 51.9% | 89.9% |
| B guadagno recente alto: +5 punti solo su di loro | 13.5% | 12.0% | 1.11 | -15.5% | 54.5% | 90.6% |
| B guadagno recente alto: rischio spostato su di loro (totale invariato) | 10.0% | 9.1% | 1.09 | -11.8% | 54.5% | 89.3% |