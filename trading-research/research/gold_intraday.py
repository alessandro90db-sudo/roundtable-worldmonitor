"""Oro intraday: tre ipotesi FISSATE IN ANTICIPO, testate dentro e fuori campione.

Regole (decise prima di guardare i risultati, nessuna ottimizzazione):
  H1  "Asia sale, New York scende": long dalle 18:00 alle 03:00 di New York (sessione asiatica)
      e short dalle 08:20 alle 13:30 (sessione COMEX). Due operazioni al giorno.
  H2  Breakout del range di apertura COMEX: range delle chiusure 08:20-08:50 NY; alla prima
      chiusura fuori dal range si entra nella direzione della rottura, stop al lato opposto del
      range, uscita alle 13:30 NY. Al massimo un'operazione al giorno.
  H3  Momentum intraday: direzione del movimento dalle 18:00 (giorno prima) alle 10:00 NY;
      si segue quella direzione dalle 10:00 alle 13:30 NY.

Costo: 0,30 USD per oncia per ogni operazione andata e ritorno (spread + commissioni CFD).
Dentro il campione: PAXG 2021-01 -> 2025-11 (chiusure a 1 minuto: i massimi/minimi di PAXG
contengono il rimbalzo bid/ask, vedi gold_experiments.py). Fuori campione: XAUUSDT perpetual,
11/12/2025 -> 31/10/2026. Solo giorni dal lunedi' al venerdi'. Deflated Sharpe con 3 ipotesi.

    python -m research.gold_intraday
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

from data.binance import load_klines
from validation.stats import deflated_sharpe, moments, probabilistic_sharpe, sharpe, t_stat_mean

RESULTS = Path(__file__).resolve().parents[1] / "results"
COST = 0.30
TZ = "America/New_York"
SAMPLES = {
    "Dentro il campione: PAXG 2021-01 -> 2025-11": ("spot", "PAXGUSDT", "2021-01-01", "2025-12-01"),
    "FUORI campione: XAUUSDT 12/2025 -> 10/2026": ("um", "XAUUSDT", "2025-12-11", "2026-11-01"),
}


def load_ny(market: str, symbol: str, start: str, end: str) -> pd.Series:
    c = load_klines(market, symbol, "1m", start, end)["close"]
    return c.tz_convert(TZ)


def price_at(c: pd.Series, when: pd.DatetimeIndex) -> np.ndarray:
    """Ultima chiusura a 1 minuto disponibile all'istante (o prima), NaN se piu' vecchia di 10 minuti."""
    idx = c.index.searchsorted(when, side="right") - 1
    ok = idx >= 0
    out = np.full(len(when), np.nan)
    pos = np.where(ok, idx, 0)
    stale = (when - c.index[pos]) > pd.Timedelta(minutes=10)
    vals = c.to_numpy()[pos]
    out[ok & ~stale] = vals[ok & ~stale]
    return out


def ny_days(c: pd.Series) -> pd.DatetimeIndex:
    days = pd.DatetimeIndex(sorted(set(c.index.normalize())))
    return days[days.dayofweek < 5]


def at(days: pd.DatetimeIndex, hh: int, mm: int, prev: bool = False) -> pd.DatetimeIndex:
    base = days - pd.Timedelta(days=1) if prev else days
    # lunedi': la sessione asiatica parte domenica sera
    return base + pd.Timedelta(hours=hh, minutes=mm)


def h1_asia_long_ny_short(c: pd.Series, days: pd.DatetimeIndex) -> pd.Series:
    p18 = price_at(c, at(days, 18, 0, prev=True))
    p03 = price_at(c, at(days, 3, 0))
    p0820 = price_at(c, at(days, 8, 20))
    p1330 = price_at(c, at(days, 13, 30))
    pnl = (p03 - p18) - (p1330 - p0820) - 2 * COST
    return pd.Series(pnl, index=days).dropna()


def h2_comex_orb(c: pd.Series, days: pd.DatetimeIndex) -> pd.Series:
    out = {}
    vals = c.to_numpy()
    for d in days:
        s0, s1, s2 = c.index.searchsorted([d + pd.Timedelta(hours=8, minutes=20),
                                           d + pd.Timedelta(hours=8, minutes=50),
                                           d + pd.Timedelta(hours=13, minutes=30)])
        if s1 - s0 < 20 or s2 - s1 < 60:
            continue
        hi, lo = vals[s0:s1].max(), vals[s0:s1].min()
        seg = vals[s1:s2]
        up = np.flatnonzero(seg > hi)
        dn = np.flatnonzero(seg < lo)
        first_up = up[0] if up.size else None
        first_dn = dn[0] if dn.size else None
        if first_up is None and first_dn is None:
            out[d] = 0.0
            continue
        if first_dn is None or (first_up is not None and first_up < first_dn):
            entry, direction, stop, start = seg[first_up], 1.0, lo, first_up
        else:
            entry, direction, stop, start = seg[first_dn], -1.0, hi, first_dn
        rest = seg[start + 1:]
        hit = np.flatnonzero(rest <= stop) if direction > 0 else np.flatnonzero(rest >= stop)
        exit_price = rest[hit[0]] if hit.size else seg[-1]
        out[d] = direction * (exit_price - entry) - COST
    return pd.Series(out, dtype=float)


def h3_intraday_momentum(c: pd.Series, days: pd.DatetimeIndex) -> pd.Series:
    p18 = price_at(c, at(days, 18, 0, prev=True))
    p10 = price_at(c, at(days, 10, 0))
    p1330 = price_at(c, at(days, 13, 30))
    direction = np.sign(p10 - p18)
    pnl = direction * (p1330 - p10) - np.where(direction != 0, COST, 0.0)
    return pd.Series(pnl, index=days).dropna()


HYPOTHESES = {
    "H1 Asia long / New York short": h1_asia_long_ny_short,
    "H2 Breakout range apertura COMEX": h2_comex_orb,
    "H3 Momentum intraday 10:00 -> 13:30": h3_intraday_momentum,
}


def summarize(pnl: pd.Series, n_trials: int) -> dict:
    x = pnl.to_numpy(dtype=float)
    traded = x[x != 0.0]
    sr = sharpe(x)
    sk, ku = moments(x)
    dsr, _ = deflated_sharpe(sr, x.size, n_trials, sk, ku)
    return {"giorni": x.size, "operazioni": traded.size, "medio_giorno": x.mean(), "totale": x.sum(),
            "vincenti": (traded > 0).mean() if traded.size else float("nan"),
            "sharpe_annuo": sr * math.sqrt(252), "t": t_stat_mean(x),
            "psr": probabilistic_sharpe(sr, x.size, sk, ku), "dsr": dsr}


def session_table(c: pd.Series, days: pd.DatetimeIndex) -> dict:
    p18 = price_at(c, at(days, 18, 0, prev=True))
    p03 = price_at(c, at(days, 3, 0))
    p0820 = price_at(c, at(days, 8, 20))
    p1330 = price_at(c, at(days, 13, 30))
    p17 = price_at(c, at(days, 17, 0))
    return {
        "Asia 18:00-03:00": np.nanmean(p03 - p18),
        "Londra 03:00-08:20": np.nanmean(p0820 - p03),
        "COMEX 08:20-13:30": np.nanmean(p1330 - p0820),
        "Pomeriggio 13:30-17:00": np.nanmean(p17 - p1330),
    }


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    rows, sess = [], {}
    for sample, (market, symbol, start, end) in SAMPLES.items():
        c = load_ny(market, symbol, start, end)
        days = ny_days(c)
        sess[sample] = session_table(c, days)
        for name, fn in HYPOTHESES.items():
            pnl = fn(c, days)
            rows.append({"campione": sample, "ipotesi": name, **summarize(pnl, len(HYPOTHESES))})
            print(rows[-1])
    df = pd.DataFrame(rows)

    def pct(x):
        return f"{100 * x:.0f}%"

    md = ["# Oro intraday: tre ipotesi fissate in anticipo", "",
          "Regole, orari (New York) e costi sono descritti in `research/gold_intraday.py` e sono stati "
          "fissati prima di guardare i risultati. P&L in USD per oncia, costo 0,30 USD per operazione. "
          "DSR calcolato con 3 ipotesi.", "",
          "| Campione | Ipotesi | Giorni | Operazioni | Medio/giorno | Totale | Vincenti | Sharpe annuo | t | PSR | DSR |",
          "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in df.iterrows():
        md.append(f"| {r['campione']} | {r['ipotesi']} | {r['giorni']} | {r['operazioni']} | "
                  f"{r['medio_giorno']:+.2f} | {r['totale']:+.0f} | {pct(r['vincenti'])} | "
                  f"{r['sharpe_annuo']:+.2f} | {r['t']:+.2f} | {pct(r['psr'])} | {pct(r['dsr'])} |")
    md += ["", "## Movimento medio dell'oro per sessione (USD per oncia al giorno, prima dei costi)", "",
           "| Campione | " + " | ".join(next(iter(sess.values())).keys()) + " |",
           "|---|" + "---:|" * len(next(iter(sess.values())))]
    for sample, d in sess.items():
        md.append(f"| {sample} | " + " | ".join(f"{v:+.2f}" for v in d.values()) + " |")
    (RESULTS / "gold_intraday.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
