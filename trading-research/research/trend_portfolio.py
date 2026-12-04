"""Implementazione di riferimento (Python) della logica dell'EA TrendPortfolio per MT5.

Stessa logica, stessi parametri dell'EA in `mt5/TrendPortfolio_PropGuard.mq5`:
  1. segnale per strumento = media dei segni dei rendimenti a 20/60/120/250 giorni
     (long/short, oppure long/flat);
  2. peso grezzo = segnale / volatilita' (60 giorni) dello strumento;
  3. scala unica perche' la volatilita' STIMATA del portafoglio (matrice di covarianza a
     60 giorni) sia pari all'obiettivo (es. 8% annuo);
  4. tetti: peso massimo per strumento e leva lorda massima;
  5. ribilanciamento giornaliero solo se la posizione si discosta piu' di una soglia.

Serve per (a) controllare che l'EA calcoli gli stessi pesi e (b) stimare il comportamento
atteso. Qui lo si prova sulle cripto + oro (gli unici dati multi-strumento disponibili
nell'archivio pubblico); l'EA e' pensato per CFD diversificati (indici, materie prime, valute).

    python -m research.trend_portfolio
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from validation.stats import deflated_sharpe, moments, probabilistic_sharpe, sharpe

RESULTS = Path(__file__).resolve().parents[1] / "results"


@dataclass(frozen=True)
class Params:
    lookbacks: tuple[int, ...] = (20, 60, 120, 250)
    allow_short: bool = True
    vol_days: int = 60
    target_vol: float = 0.08          # volatilita' annua obiettivo del portafoglio
    max_gross: float = 3.0            # esposizione lorda massima (somma |pesi|)
    max_weight: float = 0.5           # |peso| massimo per strumento
    rebalance_threshold: float = 0.25  # ribilancia se |obiettivo - attuale| > 25% dell'obiettivo
    annualization: int = 252
    carry_weight: float = 0.0          # peso del carry nel segnale (EA: InpCarryWeight)
    carry_scale: float = 3.0           # segnale carry = carry annuo / volatilita' x scala, limitato a +-1


def signals(closes: pd.DataFrame, p: Params) -> pd.DataFrame:
    sig = []
    for lb in p.lookbacks:
        mom = closes / closes.shift(lb) - 1.0
        s = np.sign(mom) if p.allow_short else (mom > 0).astype(float)
        sig.append(s)
    out = sum(sig) / len(sig)
    return out.where(closes.shift(max(p.lookbacks)).notna())


def target_weights_row(sig: np.ndarray, rets_window: np.ndarray, p: Params,
                       carry: np.ndarray | None = None,
                       carry_eligible: np.ndarray | None = None) -> np.ndarray:
    """Pesi obiettivo per un giorno. rets_window: (vol_days x N) rendimenti log giornalieri.

    carry: carry annuo stimato per strumento (frazione del nozionale, a favore dei long).
    carry_eligible: strumenti su cui usare il carry (gli altri restano a trend pieno), come
    InpCarryForexOnly nell'EA. None = tutti.
    """
    n = sig.size
    w = np.zeros(n)
    ok = ~np.isnan(sig) & (np.isfinite(rets_window).sum(axis=0) >= p.vol_days * 0.8)
    if not ok.any():
        return w
    r = np.where(np.isfinite(rets_window[:, ok]), rets_window[:, ok], 0.0)
    vol = r.std(axis=0, ddof=1) * math.sqrt(p.annualization)
    vol = np.where(vol > 1e-9, vol, np.nan)
    s = sig[ok]
    if carry is not None and p.carry_weight > 0:
        cs = np.clip(np.nan_to_num(np.asarray(carry, dtype=float)[ok]) / vol * p.carry_scale, -1.0, 1.0)
        combined = (1.0 - p.carry_weight) * s + p.carry_weight * cs
        elig = np.ones(n, dtype=bool) if carry_eligible is None else np.asarray(carry_eligible, dtype=bool)
        s = np.where(elig[ok], combined, s)
        if not p.allow_short:
            s = np.maximum(s, 0.0)
    raw = np.nan_to_num(s / vol)
    if not np.any(raw):
        return w
    cov = np.cov(r, rowvar=False, ddof=1) * p.annualization
    cov = np.atleast_2d(cov)
    port_vol = math.sqrt(max(float(raw @ cov @ raw), 1e-18))
    ww = raw * (p.target_vol / port_vol)
    ww = np.clip(ww, -p.max_weight, p.max_weight)
    gross = np.abs(ww).sum()
    if gross > p.max_gross:
        ww *= p.max_gross / gross
    w[ok] = ww
    return w


def _apply_caps(w: np.ndarray, p: Params) -> np.ndarray:
    w = np.clip(w, -p.max_weight, p.max_weight)
    gross = np.abs(w).sum()
    return w * (p.max_gross / gross) if gross > p.max_gross else w


def _ex_ante_vol(w: np.ndarray, rets_window: np.ndarray, p: Params) -> float:
    r = np.where(np.isfinite(rets_window), rets_window, 0.0)
    cov = np.atleast_2d(np.cov(r, rowvar=False, ddof=1)) * p.annualization
    return float(np.sqrt(max(w @ cov @ w, 0.0)))


def backtest(closes: pd.DataFrame, p: Params, cost: float = 0.0005, carry: pd.DataFrame | None = None,
             income: pd.DataFrame | None = None, risk_mult: pd.DataFrame | None = None,
             mult_mode: str = "extra") -> tuple[pd.Series, pd.DataFrame]:
    """Rendimenti giornalieri del portafoglio con un giorno di ritardo e soglia di ribilanciamento.

    cost: costo per unita' di nozionale scambiato (0,05% ~ spread+commissioni CFD su indici/oro).
    carry: carry annuo stimato per strumento e giorno (noto a fine giornata), per il segnale.
    income: incasso/costo giornaliero per unita' di peso long (swap, funding), sommato al P&L.
    risk_mult: moltiplicatore di rischio per strumento e giorno (es. 1,25 = +25% di rischio).
    mult_mode: "extra" = il rischio in piu' si aggiunge (la volatilita' totale sale);
               "realloc" = si sposta rischio verso quegli strumenti a volatilita' totale invariata.
    """
    logr = np.log(closes / closes.shift(1))
    sig = signals(closes, p)
    simple = closes.pct_change(fill_method=None).fillna(0.0).to_numpy()
    lr = logr.to_numpy()
    sg = sig.to_numpy()
    t_n, n = closes.shape
    held = np.zeros(n)
    port = np.zeros(t_n)
    weights = np.zeros((t_n, n))
    start = max(p.lookbacks) + p.vol_days + 2
    cr = carry.reindex(closes.index).to_numpy() if carry is not None else None
    inc = income.reindex(closes.index).fillna(0.0).to_numpy() if income is not None else None
    rm = risk_mult.reindex(closes.index).fillna(1.0)[closes.columns].to_numpy() if risk_mult is not None else None
    for t in range(start, t_n):
        # rendimento di oggi con i pesi decisi ieri (piu' swap/funding incassati o pagati)
        port[t] = float(held @ simple[t])
        if inc is not None:
            port[t] += float(held @ inc[t])
        # decisione a fine giornata (eseguita il giorno dopo)
        window = lr[t - p.vol_days + 1: t + 1]
        tgt = target_weights_row(sg[t], window, p, carry=cr[t] if cr is not None else None)
        if rm is not None and np.any(tgt):
            tilted = tgt * rm[t]
            if mult_mode == "realloc":
                v0, v1 = _ex_ante_vol(tgt, window, p), _ex_ante_vol(tilted, window, p)
                tilted = tilted * (v0 / v1) if v1 > 0 else tilted
            tgt = _apply_caps(tilted, p)
        change = np.abs(tgt - held) > p.rebalance_threshold * np.maximum(np.abs(tgt), 1e-12)
        change |= (tgt == 0) & (held != 0)
        new = np.where(change, tgt, held)
        port[t] -= cost * np.abs(new - held).sum()
        held = new
        weights[t] = held
    idx = closes.index
    return pd.Series(port, index=idx).iloc[start:], pd.DataFrame(weights, index=idx, columns=closes.columns).iloc[start:]


def metrics(r: pd.Series, n_trials: int = 1, periods: int = 365) -> dict:
    eq = (1 + r).cumprod()
    years = len(r) / periods
    sr_d = sharpe(r)
    sk, ku = moments(r)
    yearly = (1 + r).resample("YE").prod() - 1
    monthly = (1 + r).resample("ME").prod() - 1
    return {
        "CAGR": eq.iloc[-1] ** (1 / years) - 1,
        "Vol": r.std() * math.sqrt(periods),
        "Sharpe": sr_d * math.sqrt(periods),
        "MaxDD": (eq / eq.cummax() - 1).min(),
        "Anno peggiore": yearly.min(),
        "Mesi positivi": (monthly > 0).mean(),
        "PSR": probabilistic_sharpe(sr_d, r.size, sk, ku),
        "DSR": deflated_sharpe(sr_d, r.size, n_trials, sk, ku)[0],
    }


def carry_experiment() -> str:
    """Trend con e senza carry sulle cripto, usando il funding dei perpetual come carry.

    Per chi e' long un perpetual il carry e' -funding: il segnale usa la media degli ultimi 30
    giorni (solo dati passati) e il P&L include il funding pagato o incassato ogni giorno.
    """
    from data.binance import load_funding, load_klines

    coins = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "LTCUSDT", "ADAUSDT", "DOGEUSDT"]
    closes = pd.DataFrame({s: load_klines("spot", s, "1d")["close"] for s in coins + ["PAXGUSDT"]}).sort_index()
    closes.index = closes.index.normalize()
    fund = pd.DataFrame({s: load_funding(s) for s in coins})
    daily_f = fund.groupby(fund.index.floor("D")).sum().reindex(closes.index)
    daily_f["PAXGUSDT"] = 0.0
    daily_f = daily_f[closes.columns]
    income = -daily_f.fillna(0.0)                           # long paga il funding positivo
    carry = -(daily_f.rolling(30, min_periods=20).mean() * 365)
    rows = []
    for name, w in (("Solo trend", 0.0), ("Trend 70% + carry 30%", 0.3)):
        p = Params(allow_short=True, target_vol=0.08, annualization=365, carry_weight=w)
        r, _ = backtest(closes, p, cost=0.0006, carry=carry, income=income)
        r = r[r.index >= pd.Timestamp("2020-06-01", tz="UTC")]
        rows.append((name, metrics(r, n_trials=2), (1 + r).resample("YE").prod() - 1))

    def pct(x):
        return f"{100 * x:.1f}%"

    md = ["# Trend con e senza carry (cripto, funding dei perpetual come carry)", "",
          "8 cripto con perpetual + PAXG (carry zero), giugno 2020 -> ottobre 2026, long/short, volatilita' "
          "obiettivo 8%, costi 0,06% per nozionale scambiato. Il P&L include il funding pagato/incassato. "
          "Nell'EA il carry viene invece dagli swap del broker.", "",
          "| Variante | CAGR | Vol | Sharpe | Max DD | Anno peggiore | Mesi positivi | DSR (2 prove) |",
          "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name, m, _ in rows:
        md.append(f"| {name} | {pct(m['CAGR'])} | {pct(m['Vol'])} | {m['Sharpe']:.2f} | {pct(m['MaxDD'])} | "
                  f"{pct(m['Anno peggiore'])} | {pct(m['Mesi positivi'])} | {pct(m['DSR'])} |")
    yearly = pd.DataFrame({name: y for name, _, y in rows})
    yearly.index = yearly.index.year
    md += ["", "| Anno | " + " | ".join(yearly.columns) + " |", "|---|" + "---:|" * len(yearly.columns)]
    for y, row in yearly.iterrows():
        md.append(f"| {y} | " + " | ".join(pct(v) for v in row.values) + " |")
    text = "\n".join(md)
    (RESULTS / "trend_carry.md").write_text(text, encoding="utf-8")
    return text


def hybrid_experiment() -> str:
    """Idea "ibrida": piu' rischio dove il carry o il guadagno recente sono piu' alti.

    Universo: 8 cripto con perpetual + PAXG (stessi dati di carry_experiment). Varianti:
      - base al 8% di volatilita' e base con rischio uniforme a 10% / 13%;
      - A: meta' con carry piu' alto x1,25 (+2 punti) o x1,625 (+5 punti), oppure stesso
        rischio totale ma spostato su di loro ("realloc");
      - B: come A ma scegliendo la meta' con il guadagno del trend piu' alto negli ultimi 365
        giorni (solo dati passati).
    """
    from data.binance import load_funding, load_klines
    from propsim.portfolio import historical_starts, simulate
    from propsim.rules import CFD_2STEP_100K

    coins = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "LTCUSDT", "ADAUSDT", "DOGEUSDT"]
    closes = pd.DataFrame({s: load_klines("spot", s, "1d")["close"] for s in coins + ["PAXGUSDT"]}).sort_index()
    closes.index = closes.index.normalize()
    fund = pd.DataFrame({s: load_funding(s) for s in coins})
    daily_f = fund.groupby(fund.index.floor("D")).sum().reindex(closes.index)
    daily_f["PAXGUSDT"] = 0.0
    daily_f = daily_f[closes.columns]
    income = -daily_f.fillna(0.0)
    carry = -(daily_f.rolling(30, min_periods=20).mean() * 365)

    def top_half(score: pd.DataFrame, mult: float) -> pd.DataFrame:
        med = score.median(axis=1)
        return pd.DataFrame(np.where(score.gt(med, axis=0), mult, 1.0), index=score.index, columns=score.columns)

    base_p = Params(allow_short=True, target_vol=0.08, annualization=365)
    base_r, base_w = backtest(closes, base_p, cost=0.0006, income=income)
    simple = closes.pct_change(fill_method=None).fillna(0.0).reindex(base_w.index)
    contrib = base_w.shift(1).fillna(0.0) * (simple + income.reindex(base_w.index).fillna(0.0))
    perf = contrib.rolling(365, min_periods=200).sum().reindex(closes.index)

    variants = {"Base: rischio 8% su tutti": dict(p=base_p)}
    for vol, lab in ((0.10, "+2"), (0.13, "+5")):
        variants[f"Rischio {lab} punti su TUTTI ({int(vol * 100)}%)"] = dict(
            p=Params(allow_short=True, target_vol=vol, annualization=365))
    for key, score in (("A carry alto", carry), ("B guadagno recente alto", perf)):
        variants[f"{key}: +2 punti solo su di loro"] = dict(p=base_p, rm=top_half(score, 1.25), mode="extra")
        variants[f"{key}: +5 punti solo su di loro"] = dict(p=base_p, rm=top_half(score, 1.625), mode="extra")
        variants[f"{key}: rischio spostato su di loro (totale invariato)"] = dict(
            p=base_p, rm=top_half(score, 1.625), mode="realloc")

    rows = []
    for name, cfg in variants.items():
        if name.startswith("Base"):
            r = base_r
        else:
            r, _ = backtest(closes, cfg["p"], cost=0.0006, income=income, risk_mult=cfg.get("rm"),
                            mult_mode=cfg.get("mode", "extra"))
        r = r[r.index >= pd.Timestamp("2020-06-01", tz="UTC")]
        m = metrics(r, n_trials=len(variants))
        vol = r.std() * math.sqrt(365)
        prop = simulate(r.to_numpy(), CFD_2STEP_100K, target_vol=vol, n=6000)
        prop["storico"] = historical_starts(r.to_numpy(), CFD_2STEP_100K)
        rows.append((name, m, prop))
        print(name, round(m["Sharpe"], 2), round(m["MaxDD"], 3), round(prop["p_finanziato"], 3))

    def pct(x):
        return f"{100 * x:.1f}%"

    md = ["# Idea ibrida: piu' rischio dove il carry o il guadagno sono piu' alti", "",
          "8 cripto con perpetual + PAXG, giugno 2020 -> ottobre 2026, trend following long/short, costi 0,06%, "
          "funding incluso nel P&L. 'Meta' alta' = sopra la mediana del giorno. Prop: 2-step 100k simulata con i "
          f"rendimenti di ogni variante al suo livello di rischio. DSR con {len(variants)} varianti provate.", "",
          "## Con le regole della prop (2-step 100k: perdita max 10%, giornaliera 5%; l'EA chiude a -8% e -4%)", "",
          "| Variante | Passa entrambe le fasi | Bocciato per drawdown | Non finisce in 3 anni | Mesi tipici "
          "per passare | Netto per tentativo |",
          "|---|---:|---:|---:|---:|---:|"]
    for name, m, prop in rows:
        md.append(f"| {name} | {pct(prop['p_finanziato'])} | {pct(prop['p_bocciato_drawdown'])} | "
                  f"{pct(prop['p_tempo_scaduto'])} | {prop['mesi_mediani_al_finanziato']:.1f} | "
                  f"{prop['netto_medio']:,.0f} $ |".replace(",", "."))
    md += ["", "## Verifica sulla sequenza REALE: una challenge iniziata in ogni giorno dello storico", "",
           "Nessuna simulazione: per ogni giorno di partenza si applicano le regole della prop ai rendimenti "
           "veri che sono seguiti (massimo 1 anno per fase).", "",
           "| Variante | Partenze | Passa | Bocciato per drawdown | Non finisce | Giorni tipici per passare |",
           "|---|---:|---:|---:|---:|---:|"]
    for name, m, prop in rows:
        h = prop["storico"]
        md.append(f"| {name} | {h['partenze']} | {pct(h['p_passa'])} | {pct(h['p_bocciato_drawdown'])} | "
                  f"{pct(h['p_tempo_scaduto'])} | {h['giorni_mediani']:.0f} |")
    md += ["", "## La strategia da sola, su tutto lo storico (SENZA regole prop)", "",
           "Il calo massimo qui e' il peggiore in 6 anni: in una challenge conta solo se capita nel periodo "
           "della challenge, ed e' gia' incluso nella tabella sopra.", "",
           "| Variante | Rendimento annuo | Volatilita' | Sharpe | Peggior calo in 6 anni | Mesi positivi | DSR |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    for name, m, prop in rows:
        md.append(f"| {name} | {pct(m['CAGR'])} | {pct(m['Vol'])} | {m['Sharpe']:.2f} | {pct(m['MaxDD'])} | "
                  f"{pct(m['Mesi positivi'])} | {pct(m['DSR'])} |")
    text = "\n".join(md)
    (RESULTS / "hybrid_risk.md").write_text(text, encoding="utf-8")
    return text


def main() -> None:
    from research.trend_following import load_closes

    closes = load_closes()
    rows = []
    variants = {
        "Long/short, vol 8%": Params(allow_short=True, target_vol=0.08, annualization=365),
        "Long/flat, vol 8%": Params(allow_short=False, target_vol=0.08, annualization=365),
        "Long/short, vol 12%": Params(allow_short=True, target_vol=0.12, annualization=365),
    }
    curves = {}
    for name, p in variants.items():
        r, w = backtest(closes, p)
        r = r[r.index >= pd.Timestamp("2020-01-01", tz="UTC")]
        curves[name] = (1 + r).cumprod()
        m = metrics(r, n_trials=len(variants))
        m["Leva lorda media"] = w.abs().sum(axis=1).mean()
        rows.append({"Variante": name, **m})
    df = pd.DataFrame(rows)

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 5), dpi=130)
    for name, eq in curves.items():
        ax.plot(eq, lw=1.6, label=name)
    ax.set_yscale("log")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8)
    ax.set_title("Logica dell'EA TrendPortfolio su cripto + oro (costi 0,05% per nozionale, scala log)")
    fig.tight_layout()
    fig.savefig(RESULTS / "trend_portfolio_ea_logic.png")
    plt.close(fig)

    def pct(x):
        return f"{100 * x:.1f}%"

    md = ["# Logica dell'EA TrendPortfolio: verifica in Python", "",
          "Stessa logica dell'EA MT5 (segnali 20/60/120/250, volatilita' obiettivo con covarianza a 60 "
          "giorni, tetti di peso e di leva, soglia di ribilanciamento 25%, un giorno di ritardo). Dati: "
          "13 cripto + PAXG, 2020-2026. Sui CFD diversificati il rendimento atteso e' piu' basso: "
          "la letteratura sul trend following multi-asset indica Sharpe ~0,5-0,8 al netto dei costi.", "",
          "![ea](trend_portfolio_ea_logic.png)", "",
          "| Variante | CAGR | Vol | Sharpe | Max DD | Anno peggiore | Mesi positivi | Leva lorda media | DSR |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in df.iterrows():
        md.append(f"| {r['Variante']} | {pct(r['CAGR'])} | {pct(r['Vol'])} | {r['Sharpe']:.2f} | "
                  f"{pct(r['MaxDD'])} | {pct(r['Anno peggiore'])} | {pct(r['Mesi positivi'])} | "
                  f"{r['Leva lorda media']:.2f} | {pct(r['DSR'])} |")
    (RESULTS / "trend_portfolio_ea_logic.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print(carry_experiment())
    print(hybrid_experiment())


if __name__ == "__main__":
    main()
