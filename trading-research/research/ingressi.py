"""Ingressi: scegliendo meglio quando e in che direzione entrare si evitano le operazioni in perdita? (oro)

Metodo (quello dell'EA mt5/TargetPiccolo_Ritracciamento.mq5): un'operazione da 0,01 lotti all'inizio di ogni
ora negli orari del CFD, target 12 pip, nessuno stop; se va contro di 100 pip si chiude quando il prezzo
recupera il 50% della perdita massima. Costo 0,20 $/oncia andata e ritorno. Dati, orari e regole di
esecuzione sono quelli di research/recovery.py (i test controllano che i risultati coincidano).

Per ogni ora si simulano sia il buy sia il sell: con un conto senza limiti le operazioni non si influenzano,
quindi una regola di ingresso equivale a scegliere, ora per ora, il buy, il sell o niente, guardando solo i
prezzi noti in quel momento. "Casuale" è la media esatta di buy e sell (testa o croce, senza la fortuna dei
singoli lanci).

Regole fissate prima di guardare i risultati (18):
  - direzione: casuale, solo buy, solo sell; trend (buy sopra la media delle ultime 24, 120 o 480 ore, sell
    sotto); momentum (nella direzione del movimento delle ultime 1, 4 o 24 ore); contrarian (contro quel
    movimento); sessione (buy dalle 18 alle 3 di New York, sell dalle 8 alle 13, nelle altre ore niente);
  - filtri sulla direzione casuale: niente ingressi dalle 8 alle 11 di New York (dati USA); solo dalle 18
    alle 8; solo con volatilità bassa o solo con volatilità alta (escursione media delle ultime 24 ore
    sotto o sopra la mediana dei 20 giorni prima); niente venerdì.
Si sceglie sul 2020-2023 e si verifica sul 2024-2026, mai usato per scegliere; poi walk-forward (ogni anno la
regola migliore dei due anni prima). In più: un modello statistico (regressione logistica) che usa tutte le
informazioni insieme per riconoscere le perdenti, e le stesse regole con target 30 e 100 pip.

Attenzione ai dati: fino al 14/12/2025 il prezzo è quello di PAXG, che fino al 2024 scambiava poco: il prezzo
restava fermo per la maggior parte dei minuti e rimbalzava avanti e indietro. Sul CFD questi rimbalzi non
esistono e favoriscono i target piccoli. Dal 15/12/2025 il prezzo è XAUUSDT, liquido e senza rimbalzi: è il
pezzo di storia più realistico.

    python -m research.ingressi
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from research.recovery import COST, PIP, SPLICE, load_gold

RESULTS = Path(__file__).resolve().parents[1] / "results"
T_PIP, A_PIP, R_FR = 12, 100, 0.5        # il metodo dell'EA
TP_ALTRI = (30, 100)                      # le stesse regole con target più grandi
DEV_END = 2023                            # 2020-2023 per scegliere, 2024-2026 per verificare
CASUALE = 2                               # codice della direzione casuale (media esatta di buy e sell)
BLU, ARANCIO, GRIGIO = "#257de0", "#f47230", "#8a8a8a"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"


# ----------------------------------------------------------------------------- simulazione

@njit(cache=True)
def one_trade(px, gap, i, d, T, A, R):
    """Operazione aperta al prezzo px[i] in direzione d (+1 buy, -1 sell), gestita come in recovery.engine.

    Target a T; se va contro di A si segue il prezzo peggiore pw e si chiude quando torna a
    pw + R (entrata - pw) (R = 0: stop ad A). Livelli eseguiti al loro prezzo, nei gap al primo prezzo.
    Restituisce (indice di uscita, prezzo di uscita, massima perdita in $); indice -1 se ancora aperta.
    """
    e = px[i]
    tp = e + d * T
    act = False
    pw = e
    mae = 0.0
    for j in range(i + 1, px.size):
        P = px[j]
        g = gap[j]
        if d * (e - P) > mae:
            mae = d * (e - P)
        if d > 0:
            if P >= tp:
                return j, (P if g else tp), mae
            if not act:
                if P <= e - A:
                    if R <= 0.0:
                        return j, (P if g else e - A), mae
                    act = True
                    pw = P
            else:
                if P < pw:
                    pw = P
                thr = pw + R * (e - pw)
                if P >= thr:
                    return j, (P if g else thr), mae
        else:
            if P <= tp:
                return j, (P if g else tp), mae
            if not act:
                if P >= e + A:
                    if R <= 0.0:
                        return j, (P if g else e + A), mae
                    act = True
                    pw = P
            else:
                if P > pw:
                    pw = P
                thr = pw - R * (pw - e)
                if P <= thr:
                    return j, (P if g else thr), mae
    return -1, px[px.size - 1], mae


@njit(cache=True)
def universe(px, gap, H, T, A, R):
    """Buy e sell aperti a ogni indice di H: indici e prezzi di uscita, massima perdita (matrici ore x 2)."""
    m = H.size
    xi = np.empty((m, 2), np.int64)
    xp = np.empty((m, 2))
    mae = np.empty((m, 2))
    for k in range(m):
        for s in range(2):
            a, b, c = one_trade(px, gap, H[k], 1.0 if s == 0 else -1.0, T, A, R)
            xi[k, s] = a
            xp[k, s] = b
            mae[k, s] = c
    return xi, xp, mae


def hours(g: dict) -> np.ndarray:
    return np.flatnonzero(g["hstart"]).astype(np.int64)


def build_full(g: dict, T_pip: float = T_PIP, A_pip: float = A_PIP, R: float = R_FR):
    """Come build, più indici di uscita e massima perdita in $ di ogni operazione (matrici ore x 2) e le ore."""
    H = hours(g)
    xi, xp, mae = universe(g["px"], g["gap"], H, T_pip * PIP, A_pip * PIP, R)
    P = g["px"][H]
    return np.column_stack([xp[:, 0] - P, P - xp[:, 1]]) - COST, xi, mae, H


def build(g: dict, T_pip: float = T_PIP, A_pip: float = A_PIP, R: float = R_FR) -> np.ndarray:
    """Risultato netto in $ (0,01 lotti = 1 oncia) del buy e del sell aperti a ogni ora: matrice ore x 2."""
    return build_full(g, T_pip, A_pip, R)[0]


# ----------------------------------------------------------------------------- regole

def calendar(g: dict, H: np.ndarray) -> pd.DataFrame:
    t = pd.to_datetime(g["t"][H], unit="ms", utc=True)
    ny = t.tz_convert("America/New_York")
    return pd.DataFrame({"t": t, "anno": t.year, "mese": t.year * 12 + t.month - 1, "ora": ny.hour,
                         "giorno": ny.dayofweek, "xau": t >= pd.Timestamp(SPLICE, tz="UTC")})


def _lag(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full(x.size, np.nan)
    out[n:] = x[:-n]
    return out


def _sma(x: np.ndarray, n: int) -> np.ndarray:
    """Media degli ultimi n valori, quello corrente compreso."""
    c = np.cumsum(np.r_[0.0, x])
    out = np.full(x.size, np.nan)
    out[n - 1:] = (c[n:] - c[:-n]) / n
    return out


def _sign(x: np.ndarray) -> np.ndarray:
    return np.where(np.isnan(x), 0, np.sign(x)).astype(int)


def features(g: dict, H: np.ndarray) -> dict[str, np.ndarray]:
    """Prezzo all'ingresso e volatilità recente, solo con dati noti prima dell'ingresso."""
    px = g["px"]
    P = px[H]
    rng = np.maximum.reduceat(px, H) - np.minimum.reduceat(px, H)   # escursione dell'ora che inizia in H
    prev = _lag(rng, 1)                                                # ...nota solo all'ora dopo
    vol = pd.Series(prev).rolling(24).mean().to_numpy()
    ref = pd.Series(vol).shift(1).rolling(480, min_periods=240).median().to_numpy()
    return {"P": P, "prev": prev, "vol": vol, "ref": ref}


def _ore(n: int) -> str:
    return "1 ora" if n == 1 else f"{n} ore"


def rules(f: dict, cal: pd.DataFrame) -> dict[str, np.ndarray]:
    """Direzione ora per ora: +1 buy, -1 sell, 0 nessuna operazione, 2 casuale."""
    P = f["P"]
    m = P.size
    ora = cal["ora"].to_numpy()
    out = {"Casuale": np.full(m, CASUALE), "Solo buy": np.ones(m, int), "Solo sell": -np.ones(m, int)}
    for n in (24, 120, 480):
        out[f"Trend, media di {_ore(n)}"] = _sign(P - _sma(P, n))
    for n in (1, 4, 24):
        out[f"Momentum {_ore(n)}"] = _sign(P - _lag(P, n))
    for n in (1, 4, 24):
        out[f"Contrarian {_ore(n)}"] = -_sign(P - _lag(P, n))
    ses = np.zeros(m, int)
    ses[(ora >= 18) | (ora <= 2)] = 1
    ses[(ora >= 8) & (ora <= 12)] = -1
    out["Sessione: buy 18-3, sell 8-13"] = ses
    filtri = {
        "Casuale, niente 8-11 (dati USA)": ~((ora >= 8) & (ora <= 10)),
        "Casuale, solo 18-8": (ora >= 18) | (ora <= 7),
        "Casuale, solo volatilità bassa": f["vol"] < f["ref"],
        "Casuale, solo volatilità alta": f["vol"] >= f["ref"],
        "Casuale, niente venerdì": cal["giorno"].to_numpy() != 4,
    }
    for k, v in filtri.items():
        out[k] = np.where(v, CASUALE, 0)
    return out


def pnl(net: np.ndarray, d: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Risultato e quota di vincenti ora per ora (NaN dove non si entra)."""
    r = np.full(d.size, np.nan)
    w = np.full(d.size, np.nan)
    for code, col in ((1, 0), (-1, 1)):
        k = d == code
        r[k] = net[k, col]
        w[k] = net[k, col] > 0
    k = d == CASUALE
    r[k] = net[k].mean(axis=1)
    w[k] = (net[k] > 0).mean(axis=1)
    return r, w


# ----------------------------------------------------------------------------- modello statistico

def model_inputs(f: dict, cal: pd.DataFrame) -> np.ndarray:
    P, vol = f["P"], f["vol"]
    ora = cal["ora"].to_numpy()
    cols = [(P - _lag(P, n)) / vol for n in (1, 4, 24)] + [(P - _sma(P, n)) / vol for n in (24, 120, 480)]
    cols += [np.log(vol / f["ref"]), np.log((f["prev"] + 1e-6) / vol),
             np.sin(2 * np.pi * ora / 24), np.cos(2 * np.pi * ora / 24)]
    cols += [(cal["giorno"].to_numpy() == d).astype(float) for d in range(5)]
    return np.clip(np.column_stack(cols), -10, 10)


def fit_logit(X: np.ndarray, y: np.ndarray, l2: float = 1e-3, iters: int = 30) -> np.ndarray:
    """Regressione logistica (Newton) con una piccola penalità L2; restituisce i coefficienti, costante prima."""
    Xb = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(Xb.shape[1])
    pen = l2 * np.eye(Xb.shape[1])
    pen[0, 0] = 0.0
    for _ in range(iters):
        p = 1.0 / (1.0 + np.exp(-(Xb @ w)))
        grad = Xb.T @ (p - y) + pen @ w
        hess = (Xb * (p * (1 - p))[:, None]).T @ Xb + pen
        step = np.linalg.solve(hess, grad)
        w -= step
        if np.abs(step).max() < 1e-8:
            break
    return w


def predict(w: np.ndarray, X: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-(np.column_stack([np.ones(len(X)), X]) @ w)))


def auc(score: np.ndarray, y: np.ndarray) -> float:
    """Area sotto la curva ROC: 0,5 = come tirare una moneta, 1 = previsione perfetta."""
    r = pd.Series(score).rank().to_numpy()
    n1 = float(y.sum())
    n0 = float(len(y) - n1)
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def model_rule(net: np.ndarray, f: dict, cal: pd.DataFrame) -> tuple[np.ndarray, dict]:
    """Addestrato sul 2020-2023: entra dal lato con la probabilità di perdita più bassa."""
    X = model_inputs(f, cal)
    ok = np.isfinite(X).all(axis=1)
    dev = ok & (cal["anno"].to_numpy() <= DEV_END)
    mu, sd = X[dev].mean(axis=0), X[dev].std(axis=0) + 1e-12
    Z = np.where(ok[:, None], (X - mu) / sd, 0.0)
    probs, aucs = [], {}
    for s in (0, 1):
        y = (net[:, s] < 0).astype(float)
        p = predict(fit_logit(Z[dev], y[dev]), Z)
        probs.append(p)
        for name, mask in periods(cal).items():
            mm = mask & ok
            aucs[(s, name)] = auc(p[mm], y[mm])
    d = np.where(probs[0] <= probs[1], 1, -1)
    return np.where(ok, d, 0), aucs


# ----------------------------------------------------------------------------- valutazione

def periods(cal: pd.DataFrame) -> dict[str, np.ndarray]:
    a = cal["anno"].to_numpy()
    return {"dev": a <= DEV_END, "test": a > DEV_END, "xau": cal["xau"].to_numpy()}


def stats(r: np.ndarray, w: np.ndarray, cal: pd.DataFrame, mask: np.ndarray) -> dict:
    ok = mask & ~np.isnan(r)
    x = r[ok]
    mon = pd.Series(x).groupby(cal["mese"].to_numpy()[ok]).sum()
    sd = mon.std(ddof=1) if mon.size > 2 else np.nan
    t = float(mon.mean() / sd * np.sqrt(mon.size)) if sd and np.isfinite(sd) and sd > 0 else np.nan
    return {"n": int(ok.sum()), "tot": float(x.sum()), "vinte": float(np.mean(w[ok])) if x.size else np.nan,
            "per_op": float(x.mean()) if x.size else np.nan, "t": t}


def evaluate(net: np.ndarray, dirs: dict[str, np.ndarray], cal: pd.DataFrame) -> pd.DataFrame:
    per = periods(cal)
    anni = sorted(cal["anno"].unique())
    a = cal["anno"].to_numpy()
    rows = []
    for name, d in dirs.items():
        r, w = pnl(net, d)
        rec = {"regola": name}
        for p, mask in per.items():
            for k, v in stats(r, w, cal, mask).items():
                rec[f"{k}_{p}"] = v
        for y in anni:
            rec[int(y)] = float(np.nansum(r[a == y]))
        rows.append(rec)
    return pd.DataFrame(rows).set_index("regola")


def span_years(cal: pd.DataFrame, mask: np.ndarray) -> float:
    t = cal["t"][mask]
    return float((t.max() - t.min()) / pd.Timedelta(days=365.25))


def walk_forward(tab: pd.DataFrame, years: list[int]) -> list[dict]:
    """Ogni anno la regola con il risultato migliore nei due anni prima, usata nell'anno dopo."""
    out = []
    for y in years:
        score = tab[y - 2] + tab[y - 1]
        best = score.idxmax()
        out.append({"anno": y, "regola": best, "passato": float(score[best]), "risultato": float(tab.loc[best, y])})
    return out


def autocorr(g: dict, H: np.ndarray) -> pd.DataFrame:
    """Rimbalzi nei dati: autocorrelazione dei movimenti a 1 minuto e a 1 ora, minuti con prezzo fermo."""
    px = g["px"]
    c = px[3::4]
    yb = pd.to_datetime(g["t"][3::4], unit="ms", utc=True).year.to_numpy()
    dc = np.diff(c)
    cont = ~g["gap"][0::4][1:]                       # movimenti tra due minuti consecutivi
    P = px[H]
    yh = pd.to_datetime(g["t"][H], unit="ms", utc=True).year.to_numpy()
    rows = []
    for y in np.unique(yb):
        x = dc[(yb[1:] == y) & cont]
        dh = np.diff(P[yh == y])
        rows.append({"anno": int(y), "fermi": float(np.mean(x == 0)), "ac_min": float(np.corrcoef(x[:-1], x[1:])[0, 1]),
                     "ac_ora": float(np.corrcoef(dh[:-1], dh[1:])[0, 1])})
    return pd.DataFrame(rows).set_index("anno")


# ----------------------------------------------------------------------------- testo e grafico

def _n(x: float, dec: int = 0, sign: bool = True) -> str:
    s = f"{x:+,.{dec}f}" if sign else f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _p(x: float, dec: int = 1) -> str:
    return _n(100 * x, dec, sign=False) + "%"


def _il(x: float, dec: int = 1) -> str:
    """Percentuale con l'articolo: "l'89,4%", "il 90,5%"."""
    s = _p(x, dec)
    return ("l'" if re.match(r"^(8|11|1(?!\d))", s) else "il ") + s


def plot(tab: pd.DataFrame, yrs: dict[str, float], path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    a = tab["tot_dev"] / yrs["dev"]
    b = tab["tot_test"] / yrs["test"]
    order = a.sort_values().index
    y = np.arange(len(order))
    fig, ax = plt.subplots(figsize=(10, 7.2))
    for yy, name in zip(y, order):
        ax.plot([a[name], b[name]], [yy, yy], color="#cfcfcf", lw=2, zorder=1, solid_capstyle="round")
    ax.scatter(a[order], y, s=70, color=BLU, edgecolor="white", linewidth=2, zorder=3,
               label="2020-2023: periodo usato per scegliere")
    ax.scatter(b[order], y, s=70, color=ARANCIO, edgecolor="white", linewidth=2, zorder=3,
               label="2024-2026: verifica (mai usato per scegliere)")
    top = order[-1]
    ax.annotate(f"{_n(a[top])} \\$", xy=(a[top], y[-1]), xytext=(9, 0), textcoords="offset points", va="center",
                fontsize=9, color=INK)
    ax.annotate(f"{_n(b[top])} \\$", xy=(b[top], y[-1]), xytext=(-9, 0), textcoords="offset points", va="center",
                ha="right", fontsize=9, color=INK)
    ax.axvline(0, color=INK2, lw=1, zorder=2)
    ax.set_yticks(y, order)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: _n(v, sign=v < 0) if v else "0"))
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(colors=INK2, labelsize=9, length=0)
    ax.set_xlabel("Risultato medio per anno (\\$, 0,01 lotti)", color=INK2, fontsize=9)
    h, lab = ax.get_legend_handles_labels()
    fig.legend(h, lab, loc="upper left", bbox_to_anchor=(0.012, 0.915), ncol=2, frameon=False, fontsize=9,
               handletextpad=0.3, columnspacing=1.6)
    fig.suptitle("Nessuna regola di ingresso regge: nel 2024-2026 perdono tutte", color=INK, fontsize=13, x=0.02,
                 ha="left")
    fig.text(0.02, 0.928, f"Oro, un'operazione all'inizio di ogni ora, target {T_PIP} pip, uscita sul ritracciamento "
                          f"{A_PIP} pip / {R_FR * 100:.0f}%, costo 0,20 \\$. Regole fissate prima dei test.",
             color=INK2, fontsize=9, ha="left")
    fig.subplots_adjust(left=0.215, right=0.965, top=0.865, bottom=0.075)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _row(name: str, r: pd.Series) -> str:
    return (f"| {name} | {_n(r.tot_dev)} | {_n(r.tot_test)} | {_n(r.tot_xau)} | {_p(r.vinte_test)} | "
            f"{_n(r.per_op_test, 2)} |")


def report(res: dict) -> str:
    tab, yrs, wf, aucs, tp, ac, be = (res[k] for k in ("tab", "yrs", "wf", "aucs", "tp", "ac", "be"))
    pg = res["peggiore"]
    fine = f"{res['last']:%d/%m/%Y}"
    rules_only = tab.drop(index="Modello statistico")
    n = len(rules_only)
    best = rules_only["tot_dev"].idxmax()
    rb = rules_only.loc[best]
    mod = tab.loc["Modello statistico"]
    n_pos_test = int((rules_only["tot_test"] > 0).sum())
    n_pos_xau = int((rules_only["tot_xau"] > 0).sum())
    least = rules_only["tot_test"].idxmax()
    cas = tab.loc["Casuale"]
    lordo = res["lordo"]
    l_test = cas.tot_test / yrs["test"]
    l_xau = cas.tot_xau / yrs["xau"]
    big = TP_ALTRI[-1]
    t_big = tp[big]
    trend = [k for k in t_big.index if k.startswith("Trend")]
    tr_best = t_big.loc[trend, "tot_xau"].idxmax()
    rel = {p: t_big.loc[tr_best, f"tot_{p}"] - t_big.loc["Casuale", f"tot_{p}"] for p in ("dev", "test", "xau")}
    n_comb = sum(len(t) for t in tp.values()) + len(rules_only)
    wfa = res["wf_tutti"]
    L = [
        "# Ingressi: si possono evitare le operazioni in perdita?",
        "",
        f"Metodo: un'operazione da 0,01 lotti all'inizio di ogni ora sull'oro, target {T_PIP} pip, nessuno stop; se "
        f"va contro di {A_PIP} pip si chiude quando il prezzo recupera il {R_FR * 100:.0f}% della perdita massima "
        "(l'uscita dell'EA `mt5/TargetPiccolo_Ritracciamento.mq5`). Costo 0,20 $ per operazione. Risultati in "
        "dollari per 0,01 lotti. Codice: `research/ingressi.py`.",
        "",
        "## In breve",
        "",
        f"- **Nessuna regola di ingresso rende il metodo profittevole.** Ne ho provate {n}, fissate prima di "
        f"guardare i risultati, più un modello statistico. Nel 2024-2026 guadagnano {n_pos_test} su {n}; sui dati "
        f"più realistici (XAUUSDT, dal 15/12/2025) {n_pos_xau} su {n}.",
        f"- La migliore del 2020-2023 era \"{best}\": {_n(rb.tot_dev)} $. Nel 2024-2026: {_n(rb.tot_test)} $. Il "
        "suo vantaggio veniva dai dati, non dal mercato (vedi sotto).",
        f"- **Quante operazioni vincono non lo decide l'ingresso, lo decidono target e soglia.** Con {T_PIP} pip di "
        f"target e {A_PIP} pip di soglia vince circa {_il(be['atteso'], 0)} delle operazioni comunque si entri. "
        f"Nei dati vince {_il(be['vinte'])}; per coprire i costi servirebbe {_il(be['pareggio'])}.",
        f"- Il motivo della perdita sono i costi: circa {_n(6000 * COST, sign=False)} $ l'anno per 0,01 lotti "
        f"(6.000 operazioni da 0,20 $). Prima dei costi non c'è un vantaggio stabile: {_n(lordo['dev'], 2)} $ "
        f"per operazione nel 2020-2023 (i rimbalzi dei dati), {_n(lordo['xau'], 2)} $ sul periodo XAUUSDT.",
        "- Nemmeno un modello statistico che usa tutte le informazioni insieme riconosce in anticipo le "
        f"perdenti: sul periodo XAUUSDT indovina come una moneta (AUC {_n(aucs[(0, 'xau')], 2, sign=False)} sui "
        f"buy, {_n(aucs[(1, 'xau')], 2, sign=False)} sui sell; 0,50 = moneta). Nel 2020-2023 sembrava funzionare "
        f"({_n(mod.tot_dev)} $), nel 2024-2026 ha fatto {_n(mod.tot_test)} $.",
        f"- Con un target di {big} pip seguire il trend fa meglio della direzione casuale, ma sul periodo realistico "
        f"il risultato è circa zero ({_n(t_big.loc[tr_best, 'tot_xau'])} $) e si vince solo "
        f"{_il(t_big.loc[tr_best, 'vinte_xau'], 0)} delle operazioni: è un altro metodo, non una garanzia.",
        "",
        "![Regole di ingresso prima e dopo](ingressi.png)",
        "",
        "## Le regole provate",
        "",
        "Scelta sul 2020-2023, verifica sul 2024-2026. Ultima colonna: risultato medio per operazione nel "
        "2024-2026.",
        "",
        f"| Regola | 2020-2023 | 2024-2026 | XAUUSDT (15/12/2025-{fine}) | Vincenti 2024-2026 | $ per operazione |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    L += [_row(k, r) for k, r in tab.iterrows()]
    L += [
        "",
        "- Trend: buy se il prezzo è sopra la media delle ultime N ore, sell se è sotto. Momentum: nella "
        "direzione del movimento delle ultime N ore. Contrarian: contro quel movimento.",
        "- Sessione: buy dalle 18 alle 3 di New York (Asia), sell dalle 8 alle 13 (mattina americana), nelle altre "
        "ore niente. In passato l'oro è salito di notte ed è sceso durante la giornata americana.",
        "- Filtri sulla direzione casuale: niente ingressi nelle ore dei dati USA, solo di notte, solo con "
        "volatilità bassa o solo con volatilità alta (escursione delle ultime 24 ore rispetto ai 20 giorni "
        "prima), niente venerdì.",
        "- Modello statistico: regressione logistica addestrata sul 2020-2023 con i movimenti delle ultime 1, 4 e "
        "24 ore, la distanza dalle medie, la volatilità, l'ora e il giorno; entra dal lato con la probabilità di "
        "perdita più bassa.",
        f"- Meno peggio nel 2024-2026: \"{least}\" ({_n(rules_only.loc[least, 'tot_test'])} $; sul periodo "
        f"XAUUSDT {_n(rules_only.loc[least, 'tot_xau'])} $).",
        "",
        "## Perché la regola migliore del passato smette di funzionare",
        "",
        "Fino al 14/12/2025 il prezzo usato è quello di PAXG, un token coperto da oro fisico. Fino al 2024 "
        "scambiava poco: il prezzo restava fermo per la maggior parte dei minuti e poi rimbalzava avanti e "
        "indietro (autocorrelazione negativa: dopo una discesa tende a risalire subito). Questi rimbalzi regalano "
        "vincite ai target piccoli e alle regole contrarian, ma sul CFD dell'oro non esistono. Dal 15/12/2025 il "
        "prezzo è XAUUSDT, molto più liquido: i rimbalzi spariscono e con loro il vantaggio.",
        "",
        "| Anno | Dati | Minuti con prezzo fermo | Autocorrelazione 1 minuto | Autocorrelazione 1 ora |",
        "|---|---|---:|---:|---:|",
    ]
    for y, r in ac.iterrows():
        dati = "XAUUSDT" if y >= 2026 else ("PAXG, XAUUSDT da metà dicembre" if y == 2025 else "PAXG")
        L.append(f"| {y} | {dati} | {_p(r.fermi, 0)} | {_n(r.ac_min, 2)} | {_n(r.ac_ora, 2)} |")
    L += [
        "",
        "Vuol dire anche che i risultati con i target piccoli sugli anni di PAXG, qui e negli studi precedenti, "
        "sono ottimisti: sul conto vero sarebbero peggiori.",
        "",
        "## La matematica: chi decide quante operazioni vincono",
        "",
        f"Se la direzione non si può prevedere, un'operazione arriva prima a +{T_PIP} pip che a -{A_PIP} pip con "
        f"probabilità {A_PIP}/({A_PIP}+{T_PIP}) = {_p(be['atteso'])}, comunque si scelga l'ingresso. Le vincenti "
        f"portano in media {_n(be['vincita'], 2)} $ (target meno costi), le perdenti {_n(be['perdita'], 2)} $: per "
        f"pareggiare servirebbe {_il(be['pareggio'])} di vincenti. Nei dati è {_il(be['vinte'])}.",
        "",
        "Per guadagnare l'ingresso dovrebbe prevedere la direzione dei minuti successivi abbastanza da pagare "
        "0,20 $ ogni volta. Nessuna delle regole ci riesce.",
        "",
        "## Walk-forward: ogni anno la regola migliore dei due anni prima",
        "",
        "| Anno | Regola scelta | Risultato nei due anni prima | Risultato nell'anno |",
        "|---|---|---:|---:|",
    ]
    L += [f"| {r['anno']} | {r['regola']} | {_n(r['passato'])} | {_n(r['risultato'])} |" for r in wf]
    L += [
        "",
        f"Totale: {_n(sum(r['risultato'] for r in wf))} $, di cui "
        f"{_n(sum(r['risultato'] for r in wf if r['anno'] > DEV_END))} $ nel 2024-2026.",
        "",
        f"## Target più grandi ({' e '.join(str(x) for x in TP_ALTRI)} pip, stessa uscita sul ritracciamento)",
        "",
        "Con un target più grande l'operazione resta aperta più a lungo e la direzione conta di più. In cambio si "
        f"vince molto meno spesso: con {big} pip circa metà delle operazioni finisce in perdita.",
        "",
        "| Regola | " + " | ".join(f"{x} pip: 2020-2023 | {x} pip: 2024-2026 | {x} pip: XAUUSDT | {x} pip: vincenti"
                                   for x in TP_ALTRI) + " |",
        "|---|" + "---:|" * (4 * len(TP_ALTRI)),
    ]
    for name in tp[TP_ALTRI[0]].index:
        cells = []
        for x in TP_ALTRI:
            r = tp[x].loc[name]
            cells += [_n(r.tot_dev), _n(r.tot_test), _n(r.tot_xau), _p(r.vinte_test, 0)]
        L.append(f"| {name} | " + " | ".join(cells) + " |")
    pos_xau = [k for k in t_big.index if t_big.loc[k, "tot_xau"] > 0]
    L += [
        "",
        f"- Negli anni di PAXG guadagna quasi tutto, perfino la direzione casuale ({_n(t_big.loc['Casuale', 'tot_dev'])} "
        f"$ con {big} pip nel 2020-2023): sono i rimbalzi dei dati, non un vantaggio vero.",
        f"- Sul periodo XAUUSDT, l'unico realistico, con {big} pip chiude in positivo "
        + (f"solo \"{pos_xau[0]}\": {_n(t_big.loc[pos_xau[0], 'tot_xau'])} $, cioè circa zero."
           if len(pos_xau) == 1 else f"{len(pos_xau)} regole su {len(t_big)}.")
        + f" Con {TP_ALTRI[0]} pip perdono tutte.",
        f"- L'unico segnale coerente: con {big} pip, \"{tr_best}\" ha fatto meglio della direzione casuale in tutti "
        f"e tre i periodi ({_n(rel['dev'])}, {_n(rel['test'])} e {_n(rel['xau'])} $). È quello che sappiamo del "
        "trend following, l'unica strategia con prove solide nei nostri test (quella dell'EA TrendPortfolio). Ma è "
        f"una combinazione su {n_comb} provate e sui dati realistici il risultato è circa zero.",
        f"- Walk-forward su tutte le {n_comb} combinazioni (ogni anno la migliore dei due anni prima): "
        + ", ".join(f"{r['anno']} {_n(r['risultato'])} $" for r in wfa)
        + f". Gli anni positivi sono quelli di PAXG; il {wfa[-1]['anno']}, con dati realistici, è negativo.",
        "",
        "## Cosa significa per l'EA",
        "",
        "- L'uscita sul ritracciamento resta utile: toglie le operazioni mai chiuse e riduce di molto il capitale "
        "che serve (vedi `results/recovery.md`). Da sola però non rende il metodo profittevole.",
        "- Le regole di ingresso provate non bastano. Nell'EA restano disponibili (casuale, solo buy, solo sell, "
        "buy e sell, trend) per provarle in demo. Ma i dati dicono di aspettarsi una perdita: con la direzione "
        f"casuale {_n(cas.per_op_test, 2)} $ per operazione nel 2024-2026 (circa {_n(round(l_test, -2))} $ l'anno per "
        f"0,01 lotti) e {_n(cas.per_op_xau, 2)} $ sul periodo XAUUSDT (circa {_n(round(l_xau, -2))} $ l'anno).",
        "- Il saldo che sale ogni giorno non è un guadagno: si chiudono solo le vincenti, le perdenti restano "
        "aperte finché non rimbalzano e il loro costo si vede nell'equity.",
        f"- L'uscita sul rimbalzo non è uno stop: se il prezzo continua ad andare contro, la perdita continua a "
        f"crescere. La peggiore operazione: un {pg['lato']} aperto il {pg['t']:%d/%m/%Y}, andato contro di "
        f"{_n(pg['pip'], sign=False)} pip, " + (f"chiuso dopo {pg['giorni']:.0f} giorni a {_n(pg['risultato'])} $."
                                                 if pg["giorni"] is not None else
                                                 f"ancora aperto alla fine dei dati a {_n(pg['risultato'])} $."),
        "- L'EA `mt5/TargetPiccolo_Ritracciamento.mq5` applica esattamente queste regole: "
        "`mt5/tools/ea_ritracciamento_test.py` lo esegue tick per tick sul periodo XAUUSDT, ogni operazione coincide "
        "con una versione Python e, chiudendo sul rimbalzo al livello esatto, il risultato è identico a quello di "
        "questo studio.",
        "",
        "## Dettagli",
        "",
        "- Per ogni ora si simulano sia il buy sia il sell con le regole di esecuzione di `research/recovery.py` "
        "(4 prezzi per candela da 1 minuto, livelli eseguiti al loro prezzo, nei gap al primo prezzo). Con un "
        "conto senza limiti le operazioni non si influenzano, quindi ogni regola si valuta sommando le operazioni "
        "che sceglie. I test controllano che i totali coincidano con il simulatore di `recovery.py`.",
        "- \"Casuale\" è la media esatta di buy e sell di ogni ora: quello che rende in media una moneta.",
        f"- Le regole usano solo prezzi noti all'ingresso. Periodi: 2020-2023 = {_n(yrs['dev'], 1, sign=False)} "
        f"anni, 2024-2026 = {_n(yrs['test'], 1, sign=False)} anni, XAUUSDT = {_n(yrs['xau'], 1, sign=False)} anni.",
        "- AUC del modello statistico (0,50 = moneta): "
        + "; ".join(f"{lato} {_n(aucs[(s, 'dev')], 2, sign=False)} nel 2020-2023, {_n(aucs[(s, 'test')], 2, sign=False)} "
                    f"nel 2024-2026, {_n(aucs[(s, 'xau')], 2, sign=False)} su XAUUSDT"
                    for s, lato in ((0, "buy"), (1, "sell"))) + ".",
        "",
        "Risultato per anno ($, 0,01 lotti):",
        "",
    ]
    anni = [c for c in tab.columns if isinstance(c, (int, np.integer))]
    L += ["| Regola | " + " | ".join(str(a) for a in anni) + " |", "|---|" + "---:|" * len(anni)]
    L += [f"| {k} | " + " | ".join(_n(r[a]) for a in anni) + " |" for k, r in tab.iterrows()]
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------- main

def breakeven(net: np.ndarray) -> dict:
    w = net[net > 0].mean()
    lo = net[net < 0].mean()
    return {"vincita": float(w), "perdita": float(lo), "pareggio": float(-lo / (w - lo)),
            "vinte": float(np.mean(net > 0)), "atteso": A_PIP / (A_PIP + T_PIP)}


def analyse(g: dict) -> dict:
    H = hours(g)
    cal = calendar(g, H)
    f = features(g, H)
    net, xi, mae, _ = build_full(g)
    k, s = np.unravel_index(int(np.argmin(net)), net.shape)
    peggiore = {"t": cal["t"].iloc[k], "lato": "buy" if s == 0 else "sell", "pip": float(mae[k, s] / PIP),
                "risultato": float(net[k, s]),
                "giorni": float((g["t"][xi[k, s]] - g["t"][H[k]]) / 86_400_000) if xi[k, s] >= 0 else None}
    dirs = rules(f, cal)
    md, aucs = model_rule(net, f, cal)
    tab = evaluate(net, {**dirs, "Modello statistico": md}, cal)
    per = periods(cal)
    yrs = {k: span_years(cal, v) for k, v in per.items()}
    years = [int(y) for y in sorted(cal["anno"].unique())]
    rules_only = tab.drop(index="Modello statistico")
    wf = walk_forward(rules_only, years[2:])
    direction_only = {k: v for k, v in dirs.items() if not k.startswith("Casuale,")}
    tp = {x: evaluate(build(g, x), direction_only, cal) for x in TP_ALTRI}
    every = pd.concat([rules_only.rename(index=lambda k: f"{k}, target {T_PIP} pip")]
                      + [t.rename(index=lambda k, x=x: f"{k}, target {x} pip") for x, t in tp.items()])
    r_cas, _ = pnl(net, dirs["Casuale"])
    lordo = {k: float(np.nanmean(r_cas[m]) + COST) for k, m in per.items()}
    return {"tab": tab, "yrs": yrs, "wf": wf, "wf_tutti": walk_forward(every, years[2:]), "aucs": aucs, "tp": tp,
            "ac": autocorr(g, H), "be": breakeven(net), "lordo": lordo, "last": cal["t"].max(), "net": net,
            "cal": cal, "dirs": {**dirs, "Modello statistico": md}, "peggiore": peggiore}


def main(g: dict | None = None) -> dict:
    g = load_gold() if g is None else g
    res = analyse(g)
    RESULTS.mkdir(exist_ok=True)
    plot(res["tab"], res["yrs"], RESULTS / "ingressi.png")
    (RESULTS / "ingressi.md").write_text(report(res), encoding="utf-8")
    cols = ["n_dev", "tot_dev", "vinte_dev", "n_test", "tot_test", "vinte_test", "n_xau", "tot_xau", "vinte_xau"]
    print(res["tab"][cols].round(3).to_string())
    print("walk-forward:", [(r["anno"], r["regola"], round(r["risultato"])) for r in res["wf"]])
    print("walk-forward su tutti i target:", [(r["anno"], r["regola"], round(r["risultato"])) for r in res["wf_tutti"]])
    print("scritti results/ingressi.md e results/ingressi.png")
    return res


if __name__ == "__main__":
    main()
