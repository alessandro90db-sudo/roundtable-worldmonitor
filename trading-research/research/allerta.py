"""Il trend del TrendPortfolio come allarme per il target piccolo: chiudere le perdenti contro il trend.

Idea da provare: il metodo del target piccolo (un'operazione all'inizio di ogni ora, target
12 pip, chiusura sul rimbalzo dopo 100 pip contro al 50% di recupero) vince 9 volte su 10, ma
le perdenti costano care. Il segnale di trend dell'EA TrendPortfolio (media dei segni dei
rendimenti a 20, 60, 120 e 250 giorni) potrebbe fare da allarme: quando il trend è contro
un'operazione in perdita, la si chiude subito invece di aspettare.

Varianti fissate PRIMA di guardare i risultati (8 in tutto):
  - allarme: nessuno (EA attuale), oppure chiude appena l'operazione perde più di 0, 50 o
    100 pip con il trend contro (se il trend gira contro quando è già in perdita, chiude al
    prezzo del momento);
  - ingresso: direzione casuale (come l'EA attuale) oppure solo a favore del trend.
Il segnale di un giorno usa solo le chiusure dei giorni precedenti (giorno di borsa dalle 17
alle 17 di New York, come le candele giornaliere dei broker). Periodi: 2021-2023 (prima serve
un anno di storia per la media a 250 giorni), 2024-2026 e il periodo XAUUSDT (dal 15/12/2025),
l'unico con dati realistici al minuto.

    python -m research.allerta
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from research.ingressi import hours
from research.recovery import COST, PIP, SPLICE, load_gold
from research.trend_portfolio import Params, signals

RESULTS = Path(__file__).resolve().parents[1] / "results"
T_PIP, A_PIP, R_FR = 12, 100, 0.5
ALLARMI = (None, 0, 50, 100)          # pip di perdita oltre i quali scatta l'allarme (None = nessun allarme)
INGRESSI = ("casuale", "trend")
DEV_END = 2023
SEED = 11
BLU, ARANCIO, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"


# ----------------------------------------------------------------------------- segnale di trend

def sessions(t_ms: np.ndarray) -> tuple[np.ndarray, pd.DatetimeIndex]:
    """Giorno di borsa di ogni tick: dalle 17 alle 17 di New York (candele D1 dei broker a UTC+2/+3)."""
    hr = t_ms // 3_600_000
    uh, inv = np.unique(hr, return_inverse=True)
    ny = pd.to_datetime(uh * 3_600_000, unit="ms", utc=True).tz_convert("America/New_York")
    day = (ny + pd.Timedelta(hours=7)).tz_localize(None).normalize()
    codes, uniq = pd.factorize(day)
    return codes[inv].astype(np.int64), pd.DatetimeIndex(uniq)


def trend_signal(px: np.ndarray, sess: np.ndarray) -> np.ndarray:
    """Segnale del TrendPortfolio per ogni tick, calcolato con le chiusure fino al giorno prima (NaN all'inizio)."""
    last = np.r_[np.flatnonzero(np.diff(sess)), sess.size - 1]
    close = pd.DataFrame({"oro": px[last]})
    sig = signals(close, Params())["oro"].to_numpy()
    known = np.r_[np.nan, sig[:-1]]
    return known[sess]


# ----------------------------------------------------------------------------- operazioni

@njit(cache=True)
def trade_alert(px, gap, st, i, d, T, A, R, X):
    """Come research.ingressi.one_trade, più l'allarme: con il trend contro (st * d < 0) e una perdita
    oltre X chiude subito (X < 0: nessun allarme). Livelli eseguiti al loro prezzo, nei gap al tick."""
    e = px[i]
    tp = e + d * T
    act = False
    pw = e
    prev_loss = 0.0
    prev_against = st[i] * d < 0.0
    for j in range(i + 1, px.size):
        P = px[j]
        g = gap[j]
        if (d > 0 and P >= tp) or (d < 0 and P <= tp):
            return j, (P if g else tp)
        loss = d * (e - P)
        against = st[j] * d < 0.0
        if X >= 0.0 and against and loss > X:
            if prev_against and prev_loss <= X and not g:
                return j, e - d * X                    # la perdita ha superato la soglia: chiude al livello
            return j, P                                # il trend è appena girato contro: chiude al prezzo
        prev_loss = loss
        prev_against = against
        if d > 0:
            if not act:
                if P <= e - A:
                    if R <= 0.0:
                        return j, (P if g else e - A)
                    act = True
                    pw = P
            else:
                if P < pw:
                    pw = P
                thr = pw + R * (e - pw)
                if P >= thr:
                    return j, (P if g else thr)
        else:
            if not act:
                if P >= e + A:
                    if R <= 0.0:
                        return j, (P if g else e + A)
                    act = True
                    pw = P
            else:
                if P > pw:
                    pw = P
                thr = pw - R * (pw - e)
                if P <= thr:
                    return j, (P if g else thr)
    return -1, px[px.size - 1]


@njit(cache=True)
def universe_alert(px, gap, st, H, T, A, R, X):
    """Buy e sell aperti a ogni indice di H: indici e prezzi di uscita (matrici ore x 2)."""
    m = H.size
    xi = np.empty((m, 2), np.int64)
    xp = np.empty((m, 2))
    for k in range(m):
        for s in range(2):
            a, b = trade_alert(px, gap, st, H[k], 1.0 if s == 0 else -1.0, T, A, R, X)
            xi[k, s] = a
            xp[k, s] = b
    return xi, xp


def equity(px: np.ndarray, H: np.ndarray, xi: np.ndarray, net: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Valore del conto a ogni inizio ora: chiuse + aperte al prezzo del momento (costo compreso).

    w[k, s] = lotti (in unità da 0,01) del buy (s = 0) e del sell (s = 1) aperti all'ora k.
    """
    P = px[H]
    out = np.zeros(H.size)
    for s, d in ((0, 1.0), (1, -1.0)):
        ws = w[:, s]
        x = np.where(xi[:, s] < 0, np.iinfo(np.int64).max, xi[:, s])
        o = np.argsort(x, kind="stable")
        xs = x[o]
        ce_wd = np.r_[0.0, np.cumsum(ws * d)]
        ce_wdp = np.r_[0.0, np.cumsum(ws * d * P)]
        ce_w = np.r_[0.0, np.cumsum(ws)]
        cx_wd = np.r_[0.0, np.cumsum((ws * d)[o])]
        cx_wdp = np.r_[0.0, np.cumsum((ws * d * P)[o])]
        cx_w = np.r_[0.0, np.cumsum(ws[o])]
        cx_net = np.r_[0.0, np.cumsum((ws * net[:, s])[o])]
        ne = np.searchsorted(H, H, side="right")       # operazioni aperte fino a quell'ora compresa
        nx = np.searchsorted(xs, H, side="right")      # operazioni già chiuse
        open_wd = ce_wd[ne] - cx_wd[nx]
        open_wdp = ce_wdp[ne] - cx_wdp[nx]
        open_w = ce_w[ne] - cx_w[nx]
        out += cx_net[nx] + P * open_wd - open_wdp - COST * open_w
    return out


def max_drop(eq: np.ndarray) -> float:
    return float((eq - np.maximum.accumulate(eq)).min()) if eq.size else float("nan")


# ----------------------------------------------------------------------------- analisi

STIMA = "Direzione casuale, allarme appena in perdita: stima con lo spread vero"


def nome(allarme, ingresso: str) -> str:
    base = "Direzione casuale" if ingresso == "casuale" else "Solo a favore del trend"
    if allarme is None:
        return base + ", nessun allarme" + (" (EA attuale)" if ingresso == "casuale" else "")
    return base + (", allarme appena in perdita" if allarme == 0 else f", allarme a {allarme} pip di perdita")


def analyse(g: dict) -> dict:
    px, gap = g["px"], g["gap"]
    sess, _ = sessions(g["t"])
    st_raw = trend_signal(px, sess)
    st = np.nan_to_num(st_raw, nan=0.0)
    H = hours(g)
    H = H[~np.isnan(st_raw[H])]                         # serve un anno di storia per la media a 250 giorni
    P = px[H]
    t = pd.to_datetime(g["t"][H], unit="ms", utc=True)
    anno = t.year.to_numpy()
    per = {"dev": anno <= DEV_END, "test": anno > DEV_END, "xau": np.asarray(t >= pd.Timestamp(SPLICE, tz="UTC"))}
    sgn = np.sign(st[H]).astype(int)
    con = np.column_stack([sgn > 0, sgn < 0])           # buy / sell a favore del trend
    contro = np.column_stack([sgn < 0, sgn > 0])        # buy / sell contro il trend
    tutte = np.ones((H.size, 2), bool)
    coin = np.random.default_rng(SEED).random(H.size) < 0.5
    w_coin = np.column_stack([coin, ~coin]).astype(float)   # una sequenza casuale fissa di buy e sell
    rows, curves, yearly, extra = [], {}, {}, {}

    def add(name, X, ing, stima, xi, net):
        if ing == "casuale":
            r = net.mean(axis=1)                        # media esatta di buy e sell: quello che rende una moneta
            taken, w = tutte, w_coin
        else:
            r = np.where(sgn > 0, net[:, 0], np.where(sgn < 0, net[:, 1], np.nan))
            taken, w = con, con.astype(float)
        eq = equity(px, H, xi, net, w)
        row = {"regola": name, "allarme": X, "ingresso": ing, "stima": stima}
        for k, m in per.items():
            x = net[taken & m[:, None]]
            row[f"tot_{k}"] = float(np.nansum(r[m]))
            row[f"n_{k}"] = int(m.sum()) if ing == "casuale" else int(x.size)
            row[f"per_op_{k}"] = float(x.mean())
            row[f"vinte_{k}"] = float((x > 0).mean())
            row[f"perdenti_{k}"] = float(x[x < 0].mean())
            row[f"peggiore_{k}"] = float(x.min())
            row[f"calo_{k}"] = max_drop(eq[m])
        rows.append(row)
        curves[name] = eq
        yearly[name] = pd.Series(r).groupby(anno).sum()

    for X in ALLARMI:
        xi, xp = universe_alert(px, gap, st, H, T_PIP * PIP, A_PIP * PIP, R_FR, -1.0 if X is None else X * PIP)
        net = np.column_stack([xp[:, 0] - P, P - xp[:, 1]]) - COST
        if X is None:
            base = (xi, xp, net)
            extra["contro"] = {k: float(net[contro & m[:, None]].mean()) for k, m in per.items()}
        elif X == 50:
            # operazioni chiuse dall'allarme che senza allarme sarebbero arrivate al target
            cambiate = (xi != base[0]) | (xp != base[1])
            extra["tornate_50"] = {k: float((base[2][cambiate & m[:, None]] > 0).mean()) for k, m in per.items()}
        for ing in INGRESSI:
            add(nome(X, ing), X, ing, False, xi, net)
            if X == 0 and ing == "casuale":
                # Con lo spread vero un'operazione è in perdita appena aperta: l'allarme chiude subito tutte quelle
                # contro il trend pagando il costo. Nella simulazione (4 prezzi al minuto) alcune arrivano prima
                # al target: è un effetto dei dati, non qualcosa che si può ottenere con un broker.
                extra["tp_contro"] = {k: float((net[contro & m[:, None]] > 0).mean()) for k, m in per.items()}
                add(STIMA, 0, "casuale", True, np.where(contro, H[:, None] + 1, xi), np.where(contro, -COST, net))
    tab = pd.DataFrame(rows).set_index("regola")
    span = {k: float((t[m].max() - t[m].min()).total_seconds() / (365.25 * 86400)) for k, m in per.items()}
    return {"tab": tab, "curves": curves, "t": t, "per": per, "span": span, "yearly": pd.DataFrame(yearly).T,
            "start": t.min(), "last": t.max(), **extra}


# ----------------------------------------------------------------------------- testo e grafico

def _n(x: float, dec: int = 0, sign: bool = True) -> str:
    s = f"{x:+,.{dec}f}" if sign else f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _p(x: float) -> str:
    return f"{100 * x:.0f}%"


def _il(x: float) -> str:
    s = _p(x)
    return ("l'" if s.startswith(("8", "11")) else "il ") + s


def _anni(x: float) -> str:
    return _n(x, 1, sign=False)


TRE = ((nome(None, "casuale"), BLU, "EA attuale: direzione casuale, nessun allarme"),
       (STIMA, ARANCIO, "Allarme: chiude appena in perdita se il trend è contro (stima con lo spread vero)"),
       (nome(None, "trend"), "#00b894", "Solo operazioni a favore del trend"))


def plot(res: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    t = res["t"].tz_convert(None)
    fig, ax = plt.subplots(figsize=(10, 5.8))
    for name, col, lab in TRE:
        ax.plot(t, res["curves"][name], color=col, lw=2, label=lab)
    ends = sorted(res["curves"][n][-1] for n, _, _ in TRE)
    lo = min(np.min(res["curves"][n]) for n, _, _ in TRE)
    hi = max(np.max(res["curves"][n]) for n, _, _ in TRE)
    ys = list(ends)
    for i in range(1, len(ys)):                       # allontana le etichette troppo vicine
        ys[i] = max(ys[i], ys[i - 1] + 0.05 * (hi - lo))
    for v, yl in zip(ends, ys):
        ax.text(1.008, yl, f"{_n(v)} \\$", transform=ax.get_yaxis_transform(), va="center", fontsize=9, color=INK)
    ax.axhline(0, color=INK2, lw=1)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _n(v, sign=v < 0) if v else "0"))
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(colors=INK2, labelsize=9, length=0)
    ax.set_ylabel("Conto (\\$, 0,01 lotti)", color=INK2, fontsize=9)
    h, lab = ax.get_legend_handles_labels()
    fig.legend(h, lab, loc="upper left", bbox_to_anchor=(0.085, 0.885), ncol=1, frameon=False, fontsize=9,
               handletextpad=0.5)
    finali = [res["curves"][n][-1] for n, _, _ in TRE]
    titolo = ("Con il trend si perde meno, ma il conto scende lo stesso" if max(finali) < 0 and finali[2] > finali[0]
              else "Il conto con e senza il trend")
    fig.suptitle(titolo, color=INK, fontsize=13, x=0.02, ha="left")
    fig.text(0.02, 0.915, "Oro, un'operazione ogni ora, target 12 pip, chiusura sul rimbalzo 100 pip / 50%, costo "
                          "0,20 \\$. Conto con le operazioni aperte al prezzo del momento.", color=INK2, fontsize=9,
             ha="left")
    fig.subplots_adjust(left=0.085, right=0.89, top=0.75, bottom=0.07)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def report(res: dict) -> str:
    tab, span = res["tab"], res["span"]
    b = tab.loc[nome(None, "casuale")]
    tr = tab.loc[nome(None, "trend")]
    stima = tab.loc[STIMA]
    pre = tab[~tab["stima"].astype(bool)]               # le varianti fissate prima dei test
    alarms = pre[pre["allarme"].notna()]
    scelta = alarms["tot_dev"].idxmax()                 # scelta sul 2021-2023, verificata dopo
    s = tab.loc[scelta]
    cols = ["tot_dev", "tot_test", "tot_xau"]
    pos = pre[(pre[cols] > 0).any(axis=1)]
    lines = [
        "# Il trend come allarme per il target piccolo",
        "",
        "Idea da provare: usare il segnale dell'EA TrendPortfolio (trend a 20, 60, 120 e 250 giorni) non per "
        "operare, ma come allarme che chiude le operazioni in perdita quando il trend va contro di loro. Metodo "
        "di base: un'operazione da 0,01 lotti sull'oro all'inizio di ogni ora, target 12 pip, chiusura sul "
        "rimbalzo dopo 100 pip contro al 50% di recupero, costo 0,20 $ per operazione. Codice: "
        "`research/allerta.py`.",
        "",
        "## In breve",
        "",
    ]
    if pos.empty:
        lines.append(f"- **Nessuna versione guadagna.** Le {len(pre)} varianti fissate prima dei test perdono tutte, in "
                     "tutti i periodi: 2021-2023, 2024-2026 e XAUUSDT (dal 15/12/2025, i dati più realistici).")
    else:
        lines.append("- **Guadagnano in almeno un periodo:** " + "; ".join(
            f"{n} ({', '.join(_n(r[c]) + ' $' for c in cols)})" for n, r in pos.iterrows()) + ".")
    if tr.peggiore_test > b.peggiore_test:
        lines.append(f"- **Le perdite grandi si riducono.** Operando solo a favore del trend, nel 2024-2026 la "
                     f"peggiore operazione passa da {_n(b.peggiore_test)} $ a {_n(tr.peggiore_test)} $ e il calo "
                     f"massimo del conto da {_n(b.calo_test)} $ a {_n(tr.calo_test)} $.")
    lines += [
        f"- **Ma si perde lo stesso.** Sul periodo XAUUSDT ({_anni(span['xau'])} anni): {_n(tr.tot_xau)} $ solo a "
        f"favore del trend, {_n(stima.tot_xau)} $ con l'allarme, {_n(b.tot_xau)} $ con l'EA attuale.",
        f"- **Perché:** anche a favore del trend vince {_il(tr.vinte_xau)} delle operazioni, ma le perdenti "
        f"costano in media {_n(tr.perdenti_xau, 2)} $ contro circa +1 $ delle vincenti. In media "
        f"{_n(tr.per_op_xau, 2)} $ per operazione.",
        f"- **L'allarme che chiude appena l'operazione va in perdita sembra il migliore, ma non è realistico.** È la "
        f"variante scelta sul 2021-2023 ({_n(s.tot_dev)} $; poi {_n(s.tot_test)} $ nel 2024-2026 e "
        f"{_n(s.tot_xau)} $ su XAUUSDT). Nella simulazione i prezzi sono 4 al minuto e il "
        f"{_p(res['tp_contro']['xau'])} delle operazioni contro il trend arriva al target prima che scatti "
        "l'allarme. Con un broker vero lo spread mette ogni operazione in perdita appena aperta, quindi l'allarme "
        f"chiuderebbe subito tutte quelle contro il trend pagando il costo: stima {_n(stima.tot_test)} $ nel "
        f"2024-2026 e {_n(stima.tot_xau)} $ su XAUUSDT.",
        "",
        "![Conto con e senza il trend](allerta.png)",
        "",
        "## Tutte le varianti",
        "",
        "Risultati in $ per 0,01 lotti. Le ultime quattro colonne sono del 2024-2026. La riga \"stima con lo "
        "spread vero\" non è una variante in più: è la regola \"allarme appena in perdita\" con il costo che "
        "avrebbe con un broker vero.",
        "",
        "| Regola | 2021-2023 | 2024-2026 | XAUUSDT | $ per operazione | Vincenti | Peggiore operazione | "
        "Calo massimo del conto |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, r in tab.iterrows():
        lines.append(f"| {name} | {_n(r.tot_dev)} | {_n(r.tot_test)} | {_n(r.tot_xau)} | {_n(r.per_op_test, 2)} | "
                     f"{_p(r.vinte_test)} | {_n(r.peggiore_test)} | {_n(r.calo_test)} |")
    yr = res["yearly"]
    anni = [int(c) for c in yr.columns]
    lines += [
        "",
        "## Anno per anno",
        "",
        "| Regola | " + " | ".join(str(c) for c in anni) + " |",
        "|---|" + "---:|" * len(anni),
    ]
    for name, r in yr.iterrows():
        lines.append(f"| {name} | " + " | ".join(_n(v) for v in r.to_numpy()) + " |")
    c = res["contro"]
    lines += [
        "",
        "## Perché il trend non basta",
        "",
        f"- **Il trend aiuta solo quando il mercato ha una direzione chiara.** Nel 2024-2026 (oro in forte "
        f"salita), senza allarme, un'operazione contro il trend rende in media {_n(c['test'], 2)} $, una a favore "
        f"{_n(tr.per_op_test, 2)} $ (su XAUUSDT {_n(c['xau'], 2)} $ e {_n(tr.per_op_xau, 2)} $). Nel 2021-2023, "
        f"con l'oro senza una direzione chiara, è andata al contrario: {_n(c['dev'], 2)} $ contro il trend, "
        f"{_n(tr.per_op_dev, 2)} $ a favore.",
        "- **Ma anche a favore del trend si perde.** Il target porta +1 $ al netto dei costi; quando il prezzo va "
        "contro di 100 pip si esce in perdita di molti dollari. Con un'operazione ogni ora i costi da soli sono "
        "circa 1.200 $ l'anno per 0,01 lotti.",
        "- **Nel TrendPortfolio il trend funziona** perché la posizione resta aperta per settimane o mesi e "
        "guadagna sui grandi movimenti. Con un target di 12 pip quei movimenti non si prendono: si prendono solo "
        "le perdite quando il prezzo va contro.",
        "- Le soglie di 50 e 100 pip funzionano come uno stop che scatta solo con il trend contro. Tagliano le "
        f"perdite più grandi, ma con 50 pip {_il(res['tornate_50']['test'])} delle operazioni chiuse "
        "dall'allarme nel 2024-2026 sarebbe arrivato al target.",
        "- L'allarme può anche peggiorare una singola operazione: se il trend gira contro quando l'operazione è "
        "già molto in perdita, chiude subito invece di aspettare il rimbalzo. Nel 2021-2023 la peggiore "
        f"operazione è {_n(tab.loc[nome(0, 'casuale')].peggiore_dev)} $ con l'allarme, "
        f"{_n(b.peggiore_dev)} $ senza.",
        "",
        "## Dettagli",
        "",
        f"- Periodo: dal {res['start']:%d/%m/%Y} (serve un anno di storia per la media a 250 giorni) al "
        f"{res['last']:%d/%m/%Y}. 2021-2023 = {_anni(span['dev'])} anni, 2024-2026 = {_anni(span['test'])} "
        f"anni, XAUUSDT = {_anni(span['xau'])} anni.",
        "- Segnale: media dei segni dei rendimenti a 20, 60, 120 e 250 giorni (come l'EA TrendPortfolio), con le "
        "chiusure fino al giorno prima (giorno di borsa dalle 17 alle 17 di New York). Trend contro un buy = "
        "segnale negativo; contro un sell = positivo. Con il segnale a zero non c'è trend: \"solo a favore del "
        "trend\" non entra e l'allarme non scatta.",
        "- Allarme: con il trend contro, se la perdita supera la soglia chiude al livello della soglia (nei gap al "
        "prezzo del momento); se il trend gira contro quando l'operazione è già oltre la soglia, chiude al prezzo "
        "del momento. Altrimenti valgono il target e la chiusura sul rimbalzo.",
        "- Direzione casuale: nella tabella il risultato è la media esatta di buy e sell di ogni ora. Nel grafico "
        "e nel calo massimo è una sequenza casuale fissa di buy e sell (la stessa per tutte le varianti), quindi "
        "i numeri finali del grafico sono un po' diversi.",
        "- Prima del 15/12/2025 il prezzo è quello di PAXG, i cui minuti spesso fermi rendono ottimisti i "
        "risultati con target piccolo (vedi `results/ingressi.md`).",
    ]
    return "\n".join(lines) + "\n"


def main(g: dict | None = None) -> dict:
    if g is None:
        g = load_gold()
    res = analyse(g)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "allerta.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "allerta.png")
    cols = ["tot_dev", "tot_test", "tot_xau", "per_op_test", "vinte_test", "peggiore_test", "calo_test"]
    with pd.option_context("display.width", 220, "display.max_columns", 20, "display.max_colwidth", 60):
        print(res["tab"][cols].round(2))
        print(res["yearly"].round(0))
    return res


if __name__ == "__main__":
    main()
