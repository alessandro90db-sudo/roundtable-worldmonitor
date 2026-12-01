"""Trend following giornaliero (time-series momentum) — com'e' fatto un vantaggio documentato.

Il momentum "di serie storica" e' uno dei pochi effetti con evidenza lunga e su molti mercati
(Moskowitz, Ooi, Pedersen 2012; Hurst, Ooi, Pedersen 2017). Qui lo testiamo onestamente su
13 cripto (inclusa una delistata, per ridurre il survivorship bias) + PAXG (oro), solo long/flat
(realistico su spot), con:
  - volatilita' target per asset, nessuna leva (somma pesi <= 1);
  - un giorno di ritardo tra segnale ed esecuzione;
  - costi 0,10% per unita' di turnover;
  - selezione walk-forward del lookback (si sceglie solo col passato) e versione "ensemble"
    senza alcuna selezione;
  - Deflated Sharpe con il numero di varianti provate.

    python -m research.trend_following
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from data.binance import load_klines
from validation.stats import deflated_sharpe, moments, probabilistic_sharpe, sharpe

RESULTS = Path(__file__).resolve().parents[1] / "results"
SYMBOLS = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "XRPUSDT", "LTCUSDT", "ADAUSDT", "SOLUSDT", "DOGEUSDT",
           "LINKUSDT", "TRXUSDT", "XLMUSDT", "EOSUSDT", "ETCUSDT", "PAXGUSDT"]
LOOKBACKS = [20, 60, 120, 250]
COST = 0.001
ASSET_VOL_TARGET = 0.40
START_TEST = "2020-01-01"


def load_closes() -> pd.DataFrame:
    closes = {s: load_klines("spot", s, "1d")["close"] for s in SYMBOLS}
    df = pd.DataFrame(closes).sort_index()
    df.index = df.index.normalize()
    return df


def backtest(closes: pd.DataFrame, signal: pd.DataFrame, cost: float = COST) -> pd.Series:
    rets = closes.pct_change(fill_method=None)
    vol = rets.ewm(span=60, min_periods=40).std() * math.sqrt(365)
    raw = signal * (ASSET_VOL_TARGET / vol)
    n_avail = closes.notna().sum(axis=1).clip(lower=1)
    w = raw.div(n_avail, axis=0)
    gross = w.abs().sum(axis=1)
    w = w.div(gross.clip(lower=1.0), axis=0)          # niente leva
    w = w.shift(2).fillna(0.0)                         # segnale a t-1, esecuzione con 1 giorno di ritardo
    turnover = w.diff().abs().sum(axis=1).fillna(0.0)
    port = (w * rets.fillna(0.0)).sum(axis=1) - cost * turnover
    return port


def tsmom_signal(closes: pd.DataFrame, lb: int) -> pd.DataFrame:
    mom = closes / closes.shift(lb) - 1.0
    return (mom > 0).astype(float).where(closes.notna())


def ensemble_signal(closes: pd.DataFrame) -> pd.DataFrame:
    sigs = [tsmom_signal(closes, lb) for lb in LOOKBACKS]
    return sum(sigs) / len(sigs)


def buy_hold(closes: pd.DataFrame) -> pd.Series:
    rets = closes.pct_change(fill_method=None)
    avail = closes.notna().astype(float)
    w = avail.div(avail.sum(axis=1).clip(lower=1), axis=0).shift(1).fillna(0.0)
    return (w * rets.fillna(0.0)).sum(axis=1)


def walk_forward(closes: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    strat = {lb: backtest(closes, tsmom_signal(closes, lb)) for lb in LOOKBACKS}
    years = range(pd.Timestamp(START_TEST).year, closes.index[-1].year + 1)
    out, chosen = [], {}
    for y in years:
        train_end = pd.Timestamp(f"{y}-01-01", tz="UTC")
        best = max(LOOKBACKS, key=lambda lb: sharpe(strat[lb][strat[lb].index < train_end].iloc[300:]))
        chosen[y] = best
        seg = strat[best][(strat[best].index >= train_end) & (strat[best].index < pd.Timestamp(f"{y + 1}-01-01", tz="UTC"))]
        out.append(seg)
    return pd.concat(out), pd.Series(chosen)


def metrics(r: pd.Series, n_trials: int = 1) -> dict:
    r = r.dropna()
    eq = (1 + r).cumprod()
    years = (r.index[-1] - r.index[0]).days / 365.25
    cagr = eq.iloc[-1] ** (1 / years) - 1
    vol = r.std() * math.sqrt(365)
    dd = (eq / eq.cummax() - 1).min()
    sr_d = sharpe(r)
    sk, ku = moments(r)
    dsr, _ = deflated_sharpe(sr_d, r.size, n_trials, sk, ku)
    monthly = (1 + r).resample("ME").prod() - 1
    yearly = (1 + r).resample("YE").prod() - 1
    return {"CAGR": cagr, "Volatilita": vol, "Sharpe (ann.)": sr_d * math.sqrt(365), "Max DD": dd,
            "Anno peggiore": yearly.min(), "Mesi positivi": (monthly > 0).mean(),
            "PSR": probabilistic_sharpe(sr_d, r.size, sk, ku), "DSR": dsr}


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    closes = load_closes()
    test_start = pd.Timestamp(START_TEST, tz="UTC")
    n_trials = len(LOOKBACKS) + 1

    series = {
        "Buy & hold equipesato (cripto+oro)": buy_hold(closes),
        "Buy & hold BTC": closes["BTCUSDT"].pct_change(fill_method=None),
        "TSMOM ensemble 20/60/120/250 (nessuna selezione)": backtest(closes, ensemble_signal(closes)),
    }
    for lb in LOOKBACKS:
        series[f"TSMOM {lb} giorni"] = backtest(closes, tsmom_signal(closes, lb))
    wf, chosen = walk_forward(closes)
    series["TSMOM walk-forward (lookback scelto ogni anno col passato)"] = wf
    gold = closes[["PAXGUSDT"]]
    series["Solo oro (PAXG): TSMOM ensemble"] = backtest(gold, ensemble_signal(gold))
    series["Solo oro (PAXG): buy & hold"] = gold["PAXGUSDT"].pct_change(fill_method=None)

    rows = []
    for name, r in series.items():
        r = r[r.index >= test_start]
        m = metrics(r, n_trials if "TSMOM" in name else 1)
        rows.append({"Strategia": name, **m})
    table = pd.DataFrame(rows)

    yearly = pd.DataFrame({name: ((1 + r[r.index >= test_start]).resample("YE").prod() - 1)
                           for name, r in series.items() if name in (
                               "Buy & hold equipesato (cripto+oro)", "Buy & hold BTC",
                               "TSMOM ensemble 20/60/120/250 (nessuna selezione)",
                               "TSMOM walk-forward (lookback scelto ogni anno col passato)")})
    yearly.index = yearly.index.year

    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=130)
    for name in ["Buy & hold equipesato (cripto+oro)", "Buy & hold BTC",
                 "TSMOM ensemble 20/60/120/250 (nessuna selezione)",
                 "TSMOM walk-forward (lookback scelto ogni anno col passato)"]:
        r = series[name]
        r = r[r.index >= test_start].fillna(0)
        ax.plot((1 + r).cumprod(), lw=1.6, label=name)
    ax.set_yscale("log")
    ax.set_title("Trend following giornaliero, solo long/flat, costi inclusi (scala logaritmica)")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(RESULTS / "trend_following.png")
    plt.close(fig)

    def pct(x):
        return f"{100 * x:.1f}%"

    md = ["# Trend following giornaliero: un vantaggio documentato, testato onestamente", "",
          f"Periodo di test {START_TEST} -> {closes.index[-1].date()}. 13 cripto (EOS delistata inclusa) + PAXG. "
          "Long/flat, volatilita' target per asset 40%, nessuna leva, 1 giorno di ritardo, costi 0,10% per "
          f"turnover. DSR calcolato con {n_trials} varianti provate (4 lookback + ensemble).", "",
          "![trend](trend_following.png)", "",
          "| Strategia | CAGR | Volatilita' | Sharpe | Max DD | Anno peggiore | Mesi positivi | PSR | DSR |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in table.iterrows():
        md.append(f"| {r['Strategia']} | {pct(r['CAGR'])} | {pct(r['Volatilita'])} | {r['Sharpe (ann.)']:.2f} | "
                  f"{pct(r['Max DD'])} | {pct(r['Anno peggiore'])} | {pct(r['Mesi positivi'])} | "
                  f"{pct(r['PSR'])} | {pct(r['DSR'])} |")
    md += ["", "Lookback scelto dal walk-forward: " + ", ".join(f"{y}: {lb}g" for y, lb in chosen.items()), "",
           "## Rendimenti per anno", "", "| Anno | " + " | ".join(yearly.columns) + " |",
           "|---|" + "---:|" * len(yearly.columns)]
    for y, row in yearly.iterrows():
        md.append(f"| {y} | " + " | ".join(pct(v) for v in row.values) + " |")
    (RESULTS / "trend_following.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
