# Funding carry sulle cripto (long spot + short perpetual)

Dati: funding rate dei perpetual USDT-M di Binance, gennaio 2020 -> ottobre 2026, 8 monete. Capitale = spot + 50% di margine sul perpetual; costi 0,15% per apertura/chiusura. Ignorati basis, interessi e rischio exchange (vedi docstring).

| Variante | Rendimento annuo | Volatilita' | Sharpe | Max DD | Mesi positivi | Mese peggiore |
|---|---:|---:|---:|---:|---:|---:|
| A. Sempre attivo (8 monete) | 7.2% | 1.1% | 6.2 | -4.0% | 85.4% | -3.1% |
| B. Solo con funding recente positivo | 6.3% | 0.9% | 6.5 | -3.0% | 64.6% | -0.5% |

## Per anno

| Anno | A. Sempre attivo (8 monete) | B. Solo con funding recente positivo |
|---|---:|---:|
| 2020 | 13.5% | 13.5% |
| 2021 | 26.8% | 26.6% |
| 2022 | -3.3% | -1.9% |
| 2023 | 3.7% | 3.1% |
| 2024 | 8.0% | 7.4% |
| 2025 | 2.2% | -0.7% |
| 2026 | 1.1% | -2.0% |

## Funding medio annualizzato per moneta (lordo, sul nozionale)

| BTCUSDT | ETHUSDT | BNBUSDT | SOLUSDT | XRPUSDT | LTCUSDT | ADAUSDT | DOGEUSDT |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 11.6% | 13.7% | -0.0% | 0.3% | 14.4% | 14.7% | 13.3% | 12.3% |

Quota di giorni con la variante B attiva (media sulle monete): 77.2%

![funding](funding_carry.png)