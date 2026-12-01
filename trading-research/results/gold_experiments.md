# Oro: ingressi casuali, regimi e progressione dei lotti

Uscite fisse TP 4 USD / SL 16 USD per oncia, costo 0.30 USD per round trip, chiusura forzata dopo 5 giorni, 300 semi casuali per riga. Nessuna analisi di mercato: gli ingressi sono estratti a caso. Dati: perpetual XAUUSDT a 1 minuto (massimi/minimi), liquido.

## Regimi dell'oro nel periodo

| Periodo | Inizio | Fine | Rendimento |
|---|---:|---:|---:|
| Laterale 09/2020 -> 12/2023 (PAXG) | 1981.2 | 2028.0 | 2% |
| Rialzo 01/2024 -> 12/2025 (PAXG) | 2029.0 | 4337.0 | 114% |
| Rialzo finale 11/12/2025 -> 28/01/2026 (XAU perp) | 4271.2 | 5520.0 | 29% |
| Ribasso 28/01/2026 -> 31/10/2026 (XAU perp) | 5520.0 | 3889.2 | -30% |

## Ingressi casuali

![random](gold_random_entries.png)

| Periodo | Direzione | Lotti | Trade | Win rate (mediana) | PF (mediana) | P(PF > 1,5) | P(netto > 0) | Netto mediano $/oz | DD mediano $/oz |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Rialzo XAU 11/12/2025 -> 28/01/2026 | direzione casuale | lotto fisso | 80 | 82% | 1.03 | 9% | 53% | 6 | 72 |
| Rialzo XAU 11/12/2025 -> 28/01/2026 | direzione casuale | progressione dopo perdite | 80 | 82% | 1.03 | 12% | 54% | 8 | 87 |
| Rialzo XAU 11/12/2025 -> 28/01/2026 | lato EMA200 | lotto fisso | 80 | 83% | 1.15 | 18% | 70% | 31 | 62 |
| Rialzo XAU 11/12/2025 -> 28/01/2026 | lato EMA200 | progressione dopo perdite | 80 | 83% | 1.16 | 19% | 70% | 40 | 69 |
| Rialzo XAU 11/12/2025 -> 28/01/2026 | solo long | lotto fisso | 80 | 86% | 1.36 | 36% | 88% | 67 | 52 |
| Rialzo XAU 11/12/2025 -> 28/01/2026 | solo long | progressione dopo perdite | 80 | 86% | 1.36 | 36% | 85% | 77 | 58 |
| Ribasso XAU 28/01/2026 -> 31/10/2026 | direzione casuale | lotto fisso | 432 | 79% | 0.86 | 0% | 13% | -199 | 293 |
| Ribasso XAU 28/01/2026 -> 31/10/2026 | direzione casuale | progressione dopo perdite | 432 | 79% | 0.88 | 0% | 15% | -221 | 361 |
| Ribasso XAU 28/01/2026 -> 31/10/2026 | lato EMA200 | lotto fisso | 432 | 81% | 0.96 | 0% | 37% | -54 | 215 |
| Ribasso XAU 28/01/2026 -> 31/10/2026 | lato EMA200 | progressione dopo perdite | 432 | 81% | 0.96 | 0% | 42% | -59 | 269 |
| Ribasso XAU 28/01/2026 -> 31/10/2026 | solo long | lotto fisso | 432 | 78% | 0.80 | 0% | 3% | -310 | 368 |
| Ribasso XAU 28/01/2026 -> 31/10/2026 | solo long | progressione dopo perdite | 432 | 78% | 0.80 | 0% | 5% | -396 | 479 |
| Tutto XAU 11/12/2025 -> 31/10/2026 | direzione casuale | lotto fisso | 510 | 80% | 0.90 | 0% | 17% | -161 | 308 |
| Tutto XAU 11/12/2025 -> 31/10/2026 | direzione casuale | progressione dopo perdite | 510 | 80% | 0.90 | 0% | 20% | -202 | 395 |
| Tutto XAU 11/12/2025 -> 31/10/2026 | lato EMA200 | lotto fisso | 510 | 81% | 0.96 | 0% | 37% | -57 | 246 |
| Tutto XAU 11/12/2025 -> 31/10/2026 | lato EMA200 | progressione dopo perdite | 510 | 81% | 0.97 | 0% | 40% | -47 | 303 |
| Tutto XAU 11/12/2025 -> 31/10/2026 | solo long | lotto fisso | 511 | 79% | 0.86 | 0% | 7% | -247 | 376 |
| Tutto XAU 11/12/2025 -> 31/10/2026 | solo long | progressione dopo perdite | 511 | 79% | 0.85 | 0% | 9% | -332 | 502 |

## Progressione dei lotti dopo le perdite: probabilita' di una serie fatale

Con lotto = 1, 2, 3, ... volte il base dopo ogni perdita, una serie di k perdite costa 1+2+...+k = k(k+1)/2 perdite 'base'. Probabilita' che la serie accada almeno una volta:

| P(perdita) | Perdite di fila | Costo in perdite base | in 250 trade | in 1000 trade | in 2500 trade |
|---:|---:|---:|---:|---:|---:|
| 15% | 3.0 | 6.0 | 51% | 94% | 100% |
| 15% | 4.0 | 10.0 | 10% | 35% | 66% |
| 15% | 5.0 | 15.0 | 2% | 6% | 15% |
| 15% | 6.0 | 21.0 | 0% | 1% | 2% |
| 20% | 3.0 | 6.0 | 80% | 100% | 100% |
| 20% | 4.0 | 10.0 | 27% | 72% | 96% |
| 20% | 5.0 | 15.0 | 6% | 23% | 47% |
| 20% | 6.0 | 21.0 | 1% | 5% | 12% |
| 25% | 3.0 | 6.0 | 95% | 100% | 100% |
| 25% | 4.0 | 10.0 | 52% | 95% | 100% |
| 25% | 5.0 | 15.0 | 17% | 52% | 84% |
| 25% | 6.0 | 21.0 | 4% | 17% | 37% |