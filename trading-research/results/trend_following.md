# Trend following giornaliero: un vantaggio documentato, testato onestamente

Periodo di test 2020-01-01 -> 2026-10-31. 13 cripto (EOS delistata inclusa) + PAXG. Long/flat, volatilita' target per asset 40%, nessuna leva, 1 giorno di ritardo, costi 0,10% per turnover. DSR calcolato con 5 varianti provate (4 lookback + ensemble).

![trend](trend_following.png)

| Strategia | CAGR | Volatilita' | Sharpe | Max DD | Anno peggiore | Mesi positivi | PSR | DSR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Buy & hold equipesato (cripto+oro) | 60.4% | 71.3% | 1.03 | -73.8% | -60.6% | 52.4% | 99.6% | 99.6% |
| Buy & hold BTC | 41.6% | 59.9% | 0.89 | -76.6% | -64.2% | 56.1% | 98.9% | 98.9% |
| TSMOM ensemble 20/60/120/250 (nessuna selezione) | 26.3% | 19.4% | 1.30 | -24.9% | -13.8% | 54.9% | 100.0% | 98.6% |
| TSMOM 20 giorni | 27.3% | 20.6% | 1.28 | -32.5% | -22.9% | 48.8% | 100.0% | 98.4% |
| TSMOM 60 giorni | 23.2% | 22.5% | 1.04 | -29.9% | -17.7% | 53.7% | 99.6% | 93.2% |
| TSMOM 120 giorni | 28.5% | 21.0% | 1.30 | -24.4% | -9.6% | 63.4% | 100.0% | 98.6% |
| TSMOM 250 giorni | 23.7% | 20.0% | 1.16 | -25.6% | -10.3% | 51.2% | 99.9% | 96.8% |
| TSMOM walk-forward (lookback scelto ogni anno col passato) | 21.2% | 22.6% | 0.96 | -35.6% | -22.9% | 59.8% | 99.3% | 90.2% |
| Solo oro (PAXG): TSMOM ensemble | 8.5% | 15.5% | 0.61 | -28.3% | -9.8% | 46.3% | 94.1% | 65.2% |
| Solo oro (PAXG): buy & hold | 11.6% | 18.6% | 0.68 | -29.6% | -10.1% | 52.0% | 95.3% | 95.3% |

Lookback scelto dal walk-forward: 2020: 60g, 2021: 120g, 2022: 20g, 2023: 120g, 2024: 120g, 2025: 120g, 2026: 120g

## Rendimenti per anno

| Anno | Buy & hold equipesato (cripto+oro) | Buy & hold BTC | TSMOM ensemble 20/60/120/250 (nessuna selezione) | TSMOM walk-forward (lookback scelto ogni anno col passato) |
|---|---:|---:|---:|---:|
| 2020 | 189.8% | 302.0% | 59.5% | 27.3% |
| 2021 | 670.5% | 59.8% | 70.9% | 64.7% |
| 2022 | -60.6% | -64.2% | -13.8% | -22.9% |
| 2023 | 102.7% | 155.6% | 33.7% | 40.9% |
| 2024 | 109.6% | 121.3% | 46.7% | 57.7% |
| 2025 | -17.2% | -6.3% | 10.5% | 7.3% |
| 2026 | -18.6% | -11.5% | -3.1% | -3.6% |