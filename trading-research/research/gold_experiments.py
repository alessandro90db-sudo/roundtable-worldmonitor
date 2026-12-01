"""Esperimenti sull'oro: quanto di un "bel backtest" e' trend dell'oro e money management?

Dati: PAXGUSDT spot (2020-08 -> 2026-10) come proxy di XAUUSD e XAUUSDT perpetual
(2025-12 -> 2026-10). Scaricali prima con data/binance.py (vedi README).

E1  Regimi di mercato: rendimento buy & hold dell'oro per periodo.
E2  Ingressi CASUALI (nessuna analisi) con uscite "ad alta win rate" (TP piccolo, SL largo),
    tre modalita' di direzione (casuale / lato della EMA200 / solo long) e due di
    dimensionamento (lotto fisso / lotto che cresce dopo ogni perdita). 300 semi per caso.
E3  Rischio di rovina di una progressione dei lotti dopo le perdite (catena di Markov esatta).

    python -m research.gold_experiments
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from numba import njit

from data.binance import load_klines

RESULTS = Path(__file__).resolve().parents[1] / "results"

# Ingressi casuali: solo sul perpetual XAUUSDT, liquido (autocorrelazione 1m ~ -0.06).
# PAXG spot a 1 minuto prima di dic-2025 ha autocorrelazione -0.25/-0.35 (rimbalzo bid/ask):
# un TP piccolo verrebbe toccato dal rumore di microstruttura e i risultati sarebbero falsi.
# Lezione generale: dati sporchi o "solo prezzi di apertura" creano edge che non esistono.
REGIMES = {
    "Rialzo XAU 11/12/2025 -> 28/01/2026": ("um", "XAUUSDT", "2025-12-11", "2026-01-29"),
    "Ribasso XAU 28/01/2026 -> 31/10/2026": ("um", "XAUUSDT", "2026-01-28", "2026-11-01"),
    "Tutto XAU 11/12/2025 -> 31/10/2026": ("um", "XAUUSDT", "2025-12-11", "2026-11-01"),
}

# Regimi di lungo periodo (chiusure giornaliere: il rumore intraday qui e' irrilevante)
LONG_REGIMES = {
    "Laterale 09/2020 -> 12/2023 (PAXG)": ("spot", "PAXGUSDT", "2020-09-01", "2024-01-01"),
    "Rialzo 01/2024 -> 12/2025 (PAXG)": ("spot", "PAXGUSDT", "2024-01-01", "2026-01-01"),
    "Rialzo finale 11/12/2025 -> 28/01/2026 (XAU perp)": ("um", "XAUUSDT", "2025-12-11", "2026-01-29"),
    "Ribasso 28/01/2026 -> 31/10/2026 (XAU perp)": ("um", "XAUUSDT", "2026-01-28", "2026-11-01"),
}

USE_HIGH_LOW = True   # dati liquidi: i livelli si controllano su massimi/minimi a 1 minuto

# Uscite tipiche "ad alta win rate": TP piccolo e SL largo (USD per oncia)
SL_USD = 16.0
TP_USD = 4.0
COST_USD = 0.30          # spread + commissioni + slippage per round trip, per oncia
MAX_HOLD_MIN = 5 * 1440  # chiusura forzata dopo 5 giorni
SEEDS = 300


@njit(cache=True)
def _simulate(m15_close, m15_ema, m15_last_min, min_to_m15, hi, lo, cl, u_entry, u_dir,
              q, mode, progression, sl, tp, cost, max_hold, max_units):
    n15 = m15_close.size
    nmin = cl.size
    pnl = np.empty(n15)
    units_out = np.empty(n15)
    k = 0
    i = 0
    consec = 0
    while i < n15:
        if u_entry[i] >= q:
            i += 1
            continue
        price = m15_close[i]
        if mode == 0:
            d = 1.0 if u_dir[i] < 0.5 else -1.0
        elif mode == 1:
            d = 1.0 if price > m15_ema[i] else -1.0
        else:
            d = 1.0
        units = 1.0
        if progression:
            units = min(1.0 + consec, max_units)
        sl_lvl = price - d * sl
        tp_lvl = price + d * tp
        j = m15_last_min[i] + 1
        jmax = min(j + max_hold, nmin - 1)
        res = 0.0
        exit_j = jmax
        hit = False
        while j <= jmax:
            if d > 0:
                if lo[j] <= sl_lvl:
                    res = -sl
                    hit = True
                elif hi[j] >= tp_lvl:
                    res = tp
                    hit = True
            else:
                if hi[j] >= sl_lvl:
                    res = -sl
                    hit = True
                elif lo[j] <= tp_lvl:
                    res = tp
                    hit = True
            if hit:
                exit_j = j
                break
            j += 1
        if not hit:
            res = d * (cl[jmax] - price)
        p = (res - cost) * units
        pnl[k] = p
        units_out[k] = units
        k += 1
        if p < 0:
            consec += 1
        else:
            consec = 0
        i = min_to_m15[exit_j] + 1
    return pnl[:k], units_out[:k]


def _prepare(market, symbol, start, end):
    m1 = load_klines(market, symbol, "1m", start, end)
    m15 = m1["close"].resample("15min").last().dropna()
    ema = m15.ewm(span=200, adjust=False).mean()
    pos = m1.index.searchsorted(m15.index + pd.Timedelta(minutes=15)) - 1
    min_to_m15 = np.searchsorted(m15.index.values, m1.index.values, side="right") - 1
    return dict(m1=m1, m15=m15, ema=ema, last_min=pos.astype(np.int64), min_to_m15=min_to_m15.astype(np.int64))


def _stats(pnl: np.ndarray) -> dict:
    wins = pnl[pnl > 0]
    losses = pnl[pnl <= 0]
    eq = np.cumsum(pnl)
    dd = np.max(np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:] - eq) if pnl.size else 0.0
    return dict(n=pnl.size, win_rate=wins.size / max(pnl.size, 1),
                pf=wins.sum() / -losses.sum() if losses.sum() < 0 else np.inf,
                net=pnl.sum(), max_dd=dd)


def experiment_random_entries() -> tuple[pd.DataFrame, dict]:
    rows = []
    curves = {}
    for regime, (market, symbol, start, end) in REGIMES.items():
        d = _prepare(market, symbol, start, end)
        m1, m15 = d["m1"], d["m15"]
        cl = m1["close"].to_numpy(np.float64)
        if USE_HIGH_LOW:
            hi, lo = m1["high"].to_numpy(np.float64), m1["low"].to_numpy(np.float64)
        else:
            hi, lo = cl, cl
        bh = m15.iloc[-1] / m15.iloc[0] - 1
        n15 = m15.size
        for mode, mode_name in ((0, "direzione casuale"), (1, "lato EMA200"), (2, "solo long")):
            for prog in (False, True):
                stats = []
                rng = np.random.default_rng(1234)
                q = 0.02  # probabilita' di ingresso per candela M15 quando flat
                for s in range(SEEDS):
                    u_e = rng.random(n15)
                    u_d = rng.random(n15)
                    pnl, units = _simulate(m15.to_numpy(np.float64), d["ema"].to_numpy(np.float64),
                                           d["last_min"], d["min_to_m15"], hi, lo, cl, u_e, u_d, q, mode,
                                           prog, SL_USD, TP_USD, COST_USD, MAX_HOLD_MIN, 10.0)
                    st = _stats(pnl)
                    stats.append(st)
                    if s == 0:
                        curves[(regime, mode_name, prog)] = np.cumsum(pnl)
                df = pd.DataFrame(stats)
                rows.append({
                    "regime": regime, "buy&hold": bh, "direzione": mode_name,
                    "lotti": "progressione dopo perdite" if prog else "lotto fisso",
                    "trade_medi": df.n.mean(), "win_rate_mediana": df.win_rate.median(),
                    "pf_mediano": df.pf.median(), "p_pf_sopra_1.5": (df.pf > 1.5).mean(),
                    "p_netto_positivo": (df.net > 0).mean(),
                    "netto_mediano_usd_oncia": df.net.median(),
                    "dd_mediano_usd_oncia": df.max_dd.median(),
                })
                print(rows[-1])
    return pd.DataFrame(rows), curves


def ruin_probability(p_loss: float, n_trades: int, streak: int) -> float:
    """P(almeno una serie di `streak` perdite consecutive in n_trades) — catena di Markov esatta."""
    state = np.zeros(streak)
    state[0] = 1.0
    ruined = 0.0
    for _ in range(n_trades):
        new = np.zeros(streak)
        new[0] = state.sum() * (1 - p_loss)
        new[1:] = state[:-1] * p_loss
        ruined += state[-1] * p_loss
        state = new
    return float(ruined)


def experiment_progression_ruin() -> pd.DataFrame:
    rows = []
    for p_loss in (0.15, 0.20, 0.25):
        for streak in (3, 4, 5, 6):
            mult = streak * (streak + 1) // 2
            rows.append({
                "prob_perdita_per_trade": p_loss,
                "perdite_consecutive": streak,
                "perdita_cumulata_in_lotti_base": mult,
                **{f"P(in {n} trade)": ruin_probability(p_loss, n, streak) for n in (250, 1000, 2500)},
            })
    return pd.DataFrame(rows)


def regime_table() -> pd.DataFrame:
    rows = []
    for regime, (market, symbol, start, end) in LONG_REGIMES.items():
        c = load_klines(market, symbol, "1m", start, end)["close"].resample("1D").last().dropna()
        rows.append({"regime": regime, "inizio": round(c.iloc[0], 1), "fine": round(c.iloc[-1], 1),
                     "rendimento": c.iloc[-1] / c.iloc[0] - 1})
    return pd.DataFrame(rows)


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    reg = regime_table()
    res, curves = experiment_random_entries()
    ruin = experiment_progression_ruin()

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), dpi=130, sharey=False)
    for ax, regime in zip(axes, REGIMES):
        for (rg, mode_name, prog), eq in curves.items():
            if rg != regime or mode_name == "direzione casuale":
                continue
            ax.plot(eq, lw=1.4, label=f"{mode_name}, {'progressione' if prog else 'lotto fisso'}")
        ax.set_title(regime, fontsize=10)
        ax.set_xlabel("trade")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("P&L cumulato (USD per oncia di lotto base)")
    axes[0].legend(fontsize=8)
    fig.suptitle("Ingressi CASUALI con TP 4 USD / SL 16 USD sull'oro: stessa 'strategia', regimi diversi (seme 0)")
    fig.tight_layout()
    fig.savefig(RESULTS / "gold_random_entries.png")
    plt.close(fig)

    def pct(x):
        return f"{100 * x:.0f}%"

    md = ["# Oro: ingressi casuali, regimi e progressione dei lotti", "",
          f"Uscite fisse TP {TP_USD:.0f} USD / SL {SL_USD:.0f} USD per oncia, costo {COST_USD:.2f} USD per round trip, "
          f"chiusura forzata dopo 5 giorni, {SEEDS} semi casuali per riga. Nessuna analisi di mercato: gli "
          "ingressi sono estratti a caso. Dati: perpetual XAUUSDT a 1 minuto (massimi/minimi), liquido.", "",
          "## Regimi dell'oro nel periodo", "", "| Periodo | Inizio | Fine | Rendimento |", "|---|---:|---:|---:|"]
    for _, r in reg.iterrows():
        md.append(f"| {r['regime']} | {r['inizio']} | {r['fine']} | {pct(r['rendimento'])} |")
    md += ["", "## Ingressi casuali", "", "![random](gold_random_entries.png)", "",
           "| Periodo | Direzione | Lotti | Trade | Win rate (mediana) | PF (mediana) | P(PF > 1,5) | "
           "P(netto > 0) | Netto mediano $/oz | DD mediano $/oz |", "|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in res.iterrows():
        md.append(f"| {r['regime']} | {r['direzione']} | {r['lotti']} | {r['trade_medi']:.0f} | "
                  f"{pct(r['win_rate_mediana'])} | {r['pf_mediano']:.2f} | {pct(r['p_pf_sopra_1.5'])} | "
                  f"{pct(r['p_netto_positivo'])} | {r['netto_mediano_usd_oncia']:.0f} | {r['dd_mediano_usd_oncia']:.0f} |")
    md += ["", "## Progressione dei lotti dopo le perdite: probabilita' di una serie fatale", "",
           "Con lotto = 1, 2, 3, ... volte il base dopo ogni perdita, una serie di k perdite costa "
           "1+2+...+k = k(k+1)/2 perdite 'base'. Probabilita' che la serie accada almeno una volta:", "",
           "| P(perdita) | Perdite di fila | Costo in perdite base | in 250 trade | in 1000 trade | in 2500 trade |",
           "|---:|---:|---:|---:|---:|---:|"]
    for _, r in ruin.iterrows():
        md.append(f"| {pct(r['prob_perdita_per_trade'])} | {r['perdite_consecutive']} | "
                  f"{r['perdita_cumulata_in_lotti_base']} | {pct(r['P(in 250 trade)'])} | "
                  f"{pct(r['P(in 1000 trade)'])} | {pct(r['P(in 2500 trade)'])} |")
    (RESULTS / "gold_experiments.md").write_text("\n".join(md), encoding="utf-8")
    res.to_csv(RESULTS / "gold_random_entries.csv", index=False)
    print("\n".join(md))


if __name__ == "__main__":
    main()
