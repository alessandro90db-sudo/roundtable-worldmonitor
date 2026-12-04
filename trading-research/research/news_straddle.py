"""Straddle sulle notizie: buy stop sopra e sell stop sotto il prezzo prima del dato NFP (oro).

Regole fissate prima del test:
  - evento: dato NFP USA, primo venerdi' del mese alle 08:30 di New York (approssimazione:
    alcuni mesi il dato esce il secondo venerdi' o slitta, per esempio con lo shutdown di fine
    2025; in quei mesi il test vede un venerdi' normale);
  - alle 08:29 si legge il prezzo P0 e si piazzano buy stop a P0 + D e sell stop a P0 - D;
  - il primo ordine eseguito cancella l'altro (OCO); stop loss a P0 (cioe' D dietro
    l'ingresso), take profit a 2 x D, uscita forzata alle 10:00 di New York;
  - ordini validi dalle 08:30 alle 08:45; dentro la stessa candela da 1 minuto, se toccati sia
    lo stop sia il target, conta lo stop (scelta prudente);
  - costi per operazione andata e ritorno: 0,3 USD/oz (normale), 1, 2 e 3 USD/oz (spread che si
    allarga e slittamento degli stop durante la notizia, tipico dei CFD retail).

Dati: PAXGUSDT 2021-01 -> 2025-11 e XAUUSDT perpetual 2025-12 -> 2026-10, candele da 1 minuto.
Sui dati di un exchange cripto lo spread durante la notizia non si vede: per questo i costi
sono un parametro.

    python -m research.news_straddle
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from data.binance import load_klines
from validation.stats import t_stat_mean

RESULTS = Path(__file__).resolve().parents[1] / "results"
TZ = "America/New_York"
DISTANCES = (3.0, 5.0, 8.0)
COSTS = (0.3, 1.0, 2.0, 3.0)


def first_fridays(start: str, end: str) -> list[pd.Timestamp]:
    out = []
    for m in pd.period_range(start, end, freq="M"):
        d = pd.Timestamp(m.start_time)
        offset = (4 - d.dayofweek) % 7
        out.append(d + pd.Timedelta(days=offset))
    return out


def load_gold() -> pd.DataFrame:
    a = load_klines("spot", "PAXGUSDT", "1m", "2021-01-01", "2025-12-01")
    b = load_klines("um", "XAUUSDT", "1m", "2025-12-01", "2026-11-01")
    df = pd.concat([a, b]).sort_index()
    df = df[~df.index.duplicated(keep="last")]
    return df.tz_convert(TZ)


def straddle(df: pd.DataFrame, day: pd.Timestamp, dist: float) -> dict | None:
    t0 = pd.Timestamp(day.date(), tz=TZ) + pd.Timedelta(hours=8, minutes=29)
    pre = df.loc[t0 - pd.Timedelta(minutes=5): t0]
    if pre.empty:
        return None
    p0 = float(pre["close"].iloc[-1])
    window = df.loc[t0 + pd.Timedelta(minutes=1): t0 + pd.Timedelta(minutes=91)]   # 08:30 -> 10:00
    if len(window) < 60:
        return None
    buy, sell = p0 + dist, p0 - dist
    entry_dir, entry_i = 0, None
    for i, (ts, row) in enumerate(window.iterrows()):
        if ts > t0 + pd.Timedelta(minutes=16):        # ordini validi fino alle 08:45
            break
        up, dn = row["high"] >= buy, row["low"] <= sell
        if up and dn:                                  # entrambi nella stessa candela: caso peggiore
            return {"giorno": day, "esito": "entrambi nella stessa candela", "pnl_lordo": -dist}
        if up or dn:
            entry_dir, entry_i = (1 if up else -1), i
            break
    if entry_dir == 0:
        return {"giorno": day, "esito": "nessun ingresso", "pnl_lordo": 0.0}
    entry = buy if entry_dir > 0 else sell
    stop, target = p0, entry + entry_dir * 2 * dist
    rest = window.iloc[entry_i:]
    for k, (_, row) in enumerate(rest.iterrows()):
        hit_stop = row["low"] <= stop if entry_dir > 0 else row["high"] >= stop
        hit_tgt = row["high"] >= target if entry_dir > 0 else row["low"] <= target
        if k == 0:
            # nella candela d'ingresso non sappiamo l'ordine: consideriamo solo lo stop
            hit_tgt = False
        if hit_stop:
            return {"giorno": day, "esito": "stop", "pnl_lordo": -dist}
        if hit_tgt:
            return {"giorno": day, "esito": "target", "pnl_lordo": 2 * dist}
    last = float(rest["close"].iloc[-1])
    return {"giorno": day, "esito": "uscita alle 10:00", "pnl_lordo": entry_dir * (last - entry)}


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    df = load_gold()
    days = [d for d in first_fridays("2021-01", "2026-10")]
    rows = []
    for dist in DISTANCES:
        trades = [r for d in days if (r := straddle(df, d, dist)) is not None]
        t = pd.DataFrame(trades)
        traded = t[t["esito"] != "nessun ingresso"]
        for c in COSTS:
            pnl = traded["pnl_lordo"] - c
            rows.append({"distanza": dist, "costo": c, "eventi": len(t), "operazioni": len(traded),
                         "vincenti": float((pnl > 0).mean()) if len(pnl) else np.nan,
                         "medio": float(pnl.mean()) if len(pnl) else np.nan,
                         "totale": float(pnl.sum()), "t": t_stat_mean(pnl.to_numpy()) if len(pnl) > 2 else np.nan})
        print(dist, t["esito"].value_counts().to_dict())
    res = pd.DataFrame(rows)
    md = ["# Straddle sull'NFP (oro): buy stop e sell stop prima del dato", "",
          "Regole e limiti nel docstring di `research/news_straddle.py`. Risultati in USD per oncia per operazione.",
          "", "| Distanza ordini | Costo per operazione | Eventi | Operazioni | Vincenti | Medio | Totale | t |",
          "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in res.iterrows():
        md.append(f"| {r['distanza']:.0f} $ | {r['costo']:.1f} $ | {r['eventi']} | {r['operazioni']} | "
                  f"{100 * r['vincenti']:.0f}% | {r['medio']:+.2f} | {r['totale']:+.0f} | {r['t']:+.2f} |")
    (RESULTS / "news_straddle.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
