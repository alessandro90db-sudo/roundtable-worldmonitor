"""Verdetto statistico su una lista di trade (CSV) — "il mio backtest prova qualcosa?".

Esempi:
    python -m validation.analyze --csv trades.csv --trials 200
    python -m validation.analyze --csv deals_mt5.csv --trials 50 --cost-per-trade 0.3 --out verdetto.md

Il CSV deve avere almeno una colonna di profitto per trade (pnl/profit/profitto/netto) e,
possibilmente, una colonna data/ora di chiusura (time/date/data/close_time). Per gli export
"Deals/Affari" di MT5 vengono sommati profitto + commissione + swap delle uscite.

--trials: quante varianti/parametri/modelli sono stati PROVATI prima di scegliere questo
(anche quelli scartati!). E' il numero che quasi tutti dimenticano e che decide il verdetto.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .stats import (block_bootstrap_mean_ci, deflated_sharpe, max_drawdown, min_track_record_length,
                    moments, monte_carlo_drawdown, probabilistic_sharpe, sharpe, t_stat_mean)

PNL_CANDIDATES = ["pnl", "profit", "profitto", "netto", "net", "result", "risultato", "p&l"]
TIME_CANDIDATES = ["close_time", "time", "date", "data", "datetime", "ora", "data/ora", "exit_time"]


def _find(cols, candidates):
    low = {c.lower().strip(): c for c in cols}
    for cand in candidates:
        if cand in low:
            return low[cand]
    return None


def load_trades(path: str, pnl_col: str | None = None, time_col: str | None = None,
                sep: str | None = None) -> pd.DataFrame:
    df = pd.read_csv(path, sep=sep, engine="python")
    cols = list(df.columns)
    # Export "Deals" di MT5 (inglese o italiano): somma profitto+commissione+swap sulle uscite
    direction = _find(cols, ["direction", "direzione"])
    if direction is not None and pnl_col is None:
        prof = _find(cols, ["profit", "profitto"])
        comm = _find(cols, ["commission", "commissione"])
        swap = _find(cols, ["swap"])
        out = df[df[direction].astype(str).str.lower().str.contains("out|uscita|in/out")].copy()
        pnl = pd.to_numeric(out[prof], errors="coerce").fillna(0)
        if comm is not None:
            pnl += pd.to_numeric(out[comm], errors="coerce").fillna(0)
        if swap is not None:
            pnl += pd.to_numeric(out[swap], errors="coerce").fillna(0)
        out["pnl"] = pnl
        df, pnl_col = out, "pnl"
    pnl_col = pnl_col or _find(cols, PNL_CANDIDATES)
    if pnl_col is None:
        raise SystemExit(f"colonna profitto non trovata tra: {cols}. Usa --pnl-col.")
    time_col = time_col or _find(df.columns, TIME_CANDIDATES)
    res = pd.DataFrame({"pnl": pd.to_numeric(df[pnl_col], errors="coerce")})
    if time_col is not None:
        res["time"] = pd.to_datetime(df[time_col], errors="coerce", utc=True)
    res = res.dropna(subset=["pnl"])
    return res.reset_index(drop=True)


def daily_pnl(trades: pd.DataFrame) -> pd.Series | None:
    if "time" not in trades or trades["time"].isna().all():
        return None
    s = trades.dropna(subset=["time"]).set_index("time")["pnl"]
    return s.groupby(s.index.floor("D")).sum()


def verdict(trades: pd.DataFrame, n_trials: int = 1, cost_per_trade: float = 0.0,
            periods_per_year: int = 252) -> str:
    x = trades["pnl"].to_numpy(dtype=float) - cost_per_trade
    n = x.size
    wins, losses = x[x > 0], x[x <= 0]
    pf = wins.sum() / -losses.sum() if losses.sum() < 0 else float("inf")
    lines = ["# Verdetto statistico del backtest", ""]
    lines += [
        "## Trade",
        f"- Trade: **{n}**, profitto totale **{x.sum():.2f}**, medio per trade **{x.mean():.4f}**",
        f"- Win rate {100 * wins.size / n:.1f}% | vincita media {wins.mean() if wins.size else 0:.3f} | "
        f"perdita media {losses.mean() if losses.size else 0:.3f} | profit factor {pf:.2f}",
        f"- Costo extra per trade applicato: {cost_per_trade}. Il vantaggio sparisce con un costo "
        f"extra di **{x.mean():.4f}** per trade (= profitto medio per trade).",
        f"- t-stat del profitto medio per trade: {t_stat_mean(x):.2f} "
        "(sotto ~2 il risultato e' indistinguibile dal caso, PRIMA di contare i tentativi)",
        f"- Drawdown massimo storico: {max_drawdown(x):.2f}",
    ]
    mc = monte_carlo_drawdown(x, n_sims=4000)
    lines.append(f"- Drawdown massimo con trade rimescolati (Monte Carlo): mediana {np.median(mc):.2f}, "
                 f"95° percentile {np.quantile(mc, 0.95):.2f}, 99° {np.quantile(mc, 0.99):.2f}")

    d = daily_pnl(trades.assign(pnl=x))
    unit = "trade"
    series = x
    if d is not None and d.size >= 10:
        series = d.to_numpy()
        unit = "giorno"
    sr = sharpe(series)
    sk, ku = moments(series)
    nobs = series.size
    psr = probabilistic_sharpe(sr, nobs, sk, ku)
    dsr, sr0 = deflated_sharpe(sr, nobs, max(n_trials, 1), sk, ku)
    mintrl = min_track_record_length(sr, sk, ku)
    lo, hi = block_bootstrap_mean_ci(series, block=5)
    ann = sr * math.sqrt(periods_per_year) if unit == "giorno" else float("nan")
    lines += [
        "",
        f"## Rendimento per {unit} ({nobs} osservazioni)",
        f"- Sharpe per {unit}: **{sr:.3f}**" + (f" (annualizzato ~{ann:.2f})" if unit == "giorno" else ""),
        f"- Asimmetria {sk:.2f}, curtosi {ku:.2f} (normale = 0 e 3; asimmetria negativa = rischio coda)",
        f"- Intervallo di confidenza 95% della media per {unit} (bootstrap a blocchi): [{lo:.3f}, {hi:.3f}]",
        f"- **PSR** (prob. che lo Sharpe vero sia > 0, ignorando i tentativi): **{100 * psr:.1f}%**",
        f"- Sharpe che il solo caso produce come MIGLIORE su {n_trials} tentativi: {sr0:.3f} per {unit}",
        f"- **DSR** (PSR corretto per {n_trials} tentativi): **{100 * dsr:.1f}%**",
        f"- Track record minimo per confermare Sharpe > 0 al 95% (se lo Sharpe vero fosse quello osservato): "
        f"**{mintrl:.0f} {unit}**",
        "",
        "## Verdetto",
    ]
    if n < 100 or nobs < 30:
        lines.append("- Campione TROPPO PICCOLO: qualunque conclusione e' prematura.")
    if psr < 0.95:
        lines.append("- Non significativo nemmeno senza correggere per i tentativi: puo' essere fortuna.")
    elif dsr < 0.95:
        lines.append(f"- Significativo da solo, ma NON dopo aver contato {n_trials} tentativi: compatibile "
                     "con data mining. Serve un test fuori campione sigillato.")
    else:
        lines.append("- Supera anche la correzione per i tentativi dichiarati. Prossimo passo: conferma "
                     "fuori campione/live con costi reali, senza toccare parametri.")
    if mintrl != float("inf") and mintrl > nobs:
        lines.append(f"- Servono almeno ~{mintrl - nobs:.0f} {unit} in piu' di dati NUOVI (mai visti) per una "
                     "conferma, e di piu' se lo Sharpe vero e' piu' basso di quello osservato (lo e' quasi sempre "
                     "dopo una selezione).")
    if sk < -1:
        lines.append("- Asimmetria molto negativa: tipico di martingala/griglia/medie di carico. Il backtest "
                     "sottostima il rischio di rovina.")
    return "\n".join(lines)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--pnl-col")
    ap.add_argument("--time-col")
    ap.add_argument("--sep")
    ap.add_argument("--trials", type=int, default=1, help="varianti provate in totale (anche scartate)")
    ap.add_argument("--cost-per-trade", type=float, default=0.0)
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    trades = load_trades(args.csv, args.pnl_col, args.time_col, args.sep)
    if trades.empty:
        sys.exit("nessun trade letto")
    text = verdict(trades, args.trials, args.cost_per_trade)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
