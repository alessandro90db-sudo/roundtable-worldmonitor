# Logica dell'EA TrendPortfolio: verifica in Python

Stessa logica dell'EA MT5 (segnali 20/60/120/250, volatilita' obiettivo con covarianza a 60 giorni, tetti di peso e di leva, soglia di ribilanciamento 25%, un giorno di ritardo). Dati: 13 cripto + PAXG, 2020-2026. Sui CFD diversificati il rendimento atteso e' piu' basso: la letteratura sul trend following multi-asset indica Sharpe ~0,5-0,8 al netto dei costi.

![ea](trend_portfolio_ea_logic.png)

| Variante | CAGR | Vol | Sharpe | Max DD | Anno peggiore | Mesi positivi | Leva lorda media | DSR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Long/short, vol 8% | 10.9% | 9.2% | 1.17 | -10.2% | -0.4% | 57.3% | 0.25 | 98.7% |
| Long/flat, vol 8% | 11.5% | 8.9% | 1.28 | -14.8% | -8.9% | 59.8% | 0.19 | 99.3% |
| Long/short, vol 12% | 16.1% | 13.7% | 1.15 | -15.3% | -0.7% | 54.9% | 0.37 | 98.6% |