# Oro intraday: tre ipotesi fissate in anticipo

Regole, orari (New York) e costi sono descritti in `research/gold_intraday.py` e sono stati fissati prima di guardare i risultati. P&L in USD per oncia, costo 0,30 USD per operazione. DSR calcolato con 3 ipotesi.

| Campione | Ipotesi | Giorni | Operazioni | Medio/giorno | Totale | Vincenti | Sharpe annuo | t | PSR | DSR |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Dentro il campione: PAXG 2021-01 -> 2025-11 | H1 Asia long / New York short | 1280 | 1280 | +0.62 | +798 | 51% | +0.49 | +1.10 | 87% | 60% |
| Dentro il campione: PAXG 2021-01 -> 2025-11 | H2 Breakout range apertura COMEX | 1281 | 1268 | -1.06 | -1363 | 33% | -1.62 | -3.65 | 0% | 0% |
| Dentro il campione: PAXG 2021-01 -> 2025-11 | H3 Momentum intraday 10:00 -> 13:30 | 1280 | 1249 | +0.16 | +205 | 47% | +0.24 | +0.53 | 70% | 37% |
| FUORI campione: XAUUSDT 12/2025 -> 10/2026 | H1 Asia long / New York short | 231 | 231 | +6.12 | +1413 | 52% | +1.58 | +1.51 | 94% | 75% |
| FUORI campione: XAUUSDT 12/2025 -> 10/2026 | H2 Breakout range apertura COMEX | 232 | 231 | -5.17 | -1200 | 30% | -2.91 | -2.79 | 0% | 0% |
| FUORI campione: XAUUSDT 12/2025 -> 10/2026 | H3 Momentum intraday 10:00 -> 13:30 | 231 | 231 | +0.46 | +106 | 50% | +0.22 | +0.22 | 59% | 26% |

## Movimento medio dell'oro per sessione (USD per oncia al giorno, prima dei costi)

| Campione | Asia 18:00-03:00 | Londra 03:00-08:20 | COMEX 08:20-13:30 | Pomeriggio 13:30-17:00 |
|---|---:|---:|---:|---:|
| Dentro il campione: PAXG 2021-01 -> 2025-11 | +0.87 | +0.29 | -0.35 | +0.19 |
| FUORI campione: XAUUSDT 12/2025 -> 10/2026 | +1.98 | -0.31 | -4.59 | +0.22 |