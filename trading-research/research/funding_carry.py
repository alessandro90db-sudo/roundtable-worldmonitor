"""Funding carry sulle cripto: long spot + short perpetual (neutrale rispetto al prezzo).

Chi e' short sul perpetual incassa il funding quando e' positivo (lo pagano i long a leva) e
lo paga quando e' negativo. Tenendo una quantita' uguale di spot comprato, il prezzo si
compensa e resta (quasi) solo il funding. E' un premio documentato del mercato cripto.

Ipotesi del modello:
  - capitale = spot pagato per intero + margine del 50% sul perpetual (leva 2 sul lato short)
    -> rendimento sul capitale = funding / 1.5;
  - costi: 0,15% del nozionale a ogni apertura e a ogni chiusura (spot + perpetual, taker);
  - ignorati: variazioni del basis spot-perpetual, interessi sul margine, rischio di
    controparte dell'exchange (vedi FTX nel 2022), liquidazioni in caso di picchi violenti.

Varianti (fissate prima del test):
  A. sempre attivo su 8 monete a pesi uguali;
  B. attivo su ogni moneta solo se il funding medio degli ultimi 3 giorni e' positivo.

    python -m research.funding_carry
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from data.binance import load_funding
from validation.stats import moments, probabilistic_sharpe, sharpe

RESULTS = Path(__file__).resolve().parents[1] / "results"
SYMBOLS = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "LTCUSDT", "ADAUSDT", "DOGEUSDT"]
CAPITAL_PER_NOTIONAL = 1.5
COST_PER_SIDE = 0.0015


def daily_funding() -> pd.DataFrame:
    cols = {}
    for s in SYMBOLS:
        f = load_funding(s)
        cols[s] = f.groupby(f.index.floor("D")).sum()
    df = pd.DataFrame(cols).sort_index()
    return df[(df.index >= pd.Timestamp("2020-01-01", tz="UTC")) & (df.index < pd.Timestamp("2026-11-01", tz="UTC"))]


def strategy_always(fund: pd.DataFrame) -> pd.Series:
    avail = fund.notna()
    w = avail.div(avail.sum(axis=1).clip(lower=1), axis=0)
    return (w * fund.fillna(0.0)).sum(axis=1) / CAPITAL_PER_NOTIONAL


def strategy_switch(fund: pd.DataFrame, window: int = 3) -> tuple[pd.Series, pd.DataFrame]:
    signal = fund.rolling(window, min_periods=window).mean().shift(1)   # solo dati passati
    on = (signal > 0).astype(float).where(fund.notna(), 0.0)
    avail = fund.notna()
    n = avail.sum(axis=1).clip(lower=1)
    w = on.div(n, axis=0)                                  # ogni moneta pesa 1/N del capitale
    gross = (w * fund.fillna(0.0)).sum(axis=1)
    turnover = w.diff().abs().sum(axis=1).fillna(w.iloc[0].abs().sum())
    return (gross - COST_PER_SIDE * turnover) / CAPITAL_PER_NOTIONAL, on


def metrics(r: pd.Series) -> dict:
    eq = (1 + r).cumprod()
    years = len(r) / 365.0
    m = (1 + r).resample("ME").prod() - 1
    sr = sharpe(r)
    sk, ku = moments(r)
    return {"CAGR": eq.iloc[-1] ** (1 / years) - 1, "Vol": r.std() * math.sqrt(365),
            "Sharpe": sr * math.sqrt(365), "MaxDD": (eq / eq.cummax() - 1).min(),
            "Mesi positivi": (m > 0).mean(), "Mese peggiore": m.min(),
            "PSR": probabilistic_sharpe(sr, r.size, sk, ku)}


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    fund = daily_funding()
    a = strategy_always(fund)
    b, on = strategy_switch(fund)
    series = {"A. Sempre attivo (8 monete)": a, "B. Solo con funding recente positivo": b}

    def pct(x):
        return f"{100 * x:.1f}%"

    md = ["# Funding carry sulle cripto (long spot + short perpetual)", "",
          "Dati: funding rate dei perpetual USDT-M di Binance, gennaio 2020 -> ottobre 2026, "
          f"{len(SYMBOLS)} monete. Capitale = spot + 50% di margine sul perpetual; costi 0,15% per "
          "apertura/chiusura. Ignorati basis, interessi e rischio exchange (vedi docstring).", "",
          "| Variante | Rendimento annuo | Volatilita' | Sharpe | Max DD | Mesi positivi | Mese peggiore |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for name, r in series.items():
        m = metrics(r)
        md.append(f"| {name} | {pct(m['CAGR'])} | {pct(m['Vol'])} | {m['Sharpe']:.1f} | {pct(m['MaxDD'])} | "
                  f"{pct(m['Mesi positivi'])} | {pct(m['Mese peggiore'])} |")
    yearly = pd.DataFrame({k: (1 + v).resample("YE").prod() - 1 for k, v in series.items()})
    yearly.index = yearly.index.year
    md += ["", "## Per anno", "", "| Anno | " + " | ".join(yearly.columns) + " |",
           "|---|" + "---:|" * len(yearly.columns)]
    for y, row in yearly.iterrows():
        md.append(f"| {y} | " + " | ".join(pct(v) for v in row.values) + " |")
    ann = fund.mean() * 365
    md += ["", "## Funding medio annualizzato per moneta (lordo, sul nozionale)", "",
           "| " + " | ".join(ann.index) + " |", "|" + "---:|" * len(ann),
           "| " + " | ".join(pct(v) for v in ann.values) + " |", "",
           f"Quota di giorni con la variante B attiva (media sulle monete): {pct(on.mean().mean())}", "",
           "![funding](funding_carry.png)"]

    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=130)
    for name, r in series.items():
        ax.plot((1 + r).cumprod(), lw=1.8, label=name)
    ax.set_title("Funding carry cripto: crescita del capitale (neutrale rispetto al prezzo)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(RESULTS / "funding_carry.png")
    plt.close(fig)
    (RESULTS / "funding_carry.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
