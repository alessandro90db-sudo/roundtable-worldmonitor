"""Il target piccolo che vince più spesso, con un blocco giornaliero: se le operazioni vanno in perdita di X, si chiude
tutto e si riparte il giorno dopo.

Metodo di base (quello che vince più spesso): un'operazione da 0,01 lotti all'inizio di ogni ora, target 12 pip,
nessuno stop. Vince quasi sempre, ma le operazioni che vanno contro restano aperte e una sola può mangiare tutto.

Varianti fissate PRIMA di guardare i risultati:
  - direzione: casuale (come l'EA; media di 20 sequenze casuali fisse) oppure solo a favore del trend (segnale
    dell'EA TrendPortfolio, con il segnale a zero non si entra);
  - blocco: nessuno; A = la perdita aperta di tutte le operazioni insieme arriva a X; B = il risultato del giorno
    (chiuse di oggi + aperte) arriva a -X. Con X = 10, 25, 50, 100 $. Quando scatta si chiude tutto subito e non si
    apre più niente fino all'inizio del giorno dopo (giorno di borsa dalle 17 alle 17 di New York).
Per ogni direzione si sceglie il blocco migliore sul 2021-2023 e lo si verifica sul 2024-2026 e sul periodo
XAUUSDT (dal 15/12/2025, i dati più realistici). Funziona solo se guadagna in tutti e tre i periodi.
Lo studio delle operazioni in perdita usa solo il 2021-2023.

    python -m research.blocco
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from research.allerta import max_drop, sessions, trend_signal
from research.ingressi import hours, universe
from research.recovery import COST, PIP, SPLICE, load_gold

RESULTS = Path(__file__).resolve().parents[1] / "results"
T_PIP = 12
SOGLIE = (10, 25, 50, 100)                # $ per conti da 0,01 lotti per operazione
TIPI = {1: "perdita aperta", 2: "perdita del giorno"}
N_SEQ = 20
SEED = 11
DEV_END = 2023
BLU, ARANCIO, ACQUA, INK, INK2, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e6e6e6"


# ----------------------------------------------------------------------------- simulazione

@njit(cache=True)
def block_sim(px, gap, sess, H, dirs, T, X, kind, cost):
    """Un'operazione a ogni ora H[k] in direzione dirs[k] (0 = nessuna), target T, nessuno stop.

    kind 0: nessun blocco. kind 1: chiude tutto quando la perdita aperta (somma delle aperte, costi compresi)
    arriva a -X. kind 2: chiude tutto quando il risultato del giorno (chiuse dall'inizio del giorno + aperte, meno
    il valore delle aperte a inizio giorno, cioè all'ultimo prezzo del giorno prima: il salto della riapertura
    conta nel giorno nuovo) arriva a -X. Dopo il blocco non apre fino al giorno dopo.
    Livelli (target e blocco) eseguiti al loro prezzo, nei gap al primo prezzo.
    Restituisce per ogni ora: indice di uscita (-2 nessuna operazione, -1 ancora aperta), prezzo di uscita,
    motivo (0 target, 1 blocco, 2 aperta), conto a ogni inizio ora; poi il conto alla fine di ogni giorno (indice =
    codice del giorno), il numero di blocchi e il massimo di aperte.
    """
    m = H.size
    xi = np.full(m, -2, np.int64)
    xp = np.zeros(m)
    why = np.full(m, -1, np.int64)
    eq = np.zeros(m)
    op = np.empty(m, np.int64)
    n = 0
    D = 0.0                     # somma delle direzioni aperte
    S = 0.0                     # somma di direzione x prezzo di entrata
    realized = 0.0
    paused = False
    cur = sess[H[0]]
    day0 = 0.0
    fine = np.full(sess[px.size - 1] + 1, np.nan)
    blocks = 0
    max_open = 0
    lo_buy = np.inf             # target più basso dei buy aperti
    hi_sell = -np.inf           # target più alto dei sell aperti
    k = 0
    for j in range(H[0], px.size):
        P = px[j]
        g = gap[j]
        if sess[j] != cur:
            day0 = realized + D * px[j - 1] - S - cost * n     # conto alla fine del giorno prima
            fine[cur] = day0
            cur = sess[j]
            paused = False
        # 1) target
        if P >= lo_buy or P <= hi_sell:
            q = 0
            while q < n:
                kk = op[q]
                d = dirs[kk]
                e = px[H[kk]]
                tp = e + d * T
                if (d > 0 and P >= tp) or (d < 0 and P <= tp):
                    fill = P if g else tp
                    realized += d * (fill - e) - cost
                    xi[kk] = j
                    xp[kk] = fill
                    why[kk] = 0
                    D -= d
                    S -= d * e
                    op[q] = op[n - 1]
                    n -= 1
                else:
                    q += 1
            lo_buy = np.inf
            hi_sell = -np.inf
            for q in range(n):
                kk = op[q]
                tp = px[H[kk]] + dirs[kk] * T
                if dirs[kk] > 0:
                    lo_buy = min(lo_buy, tp)
                else:
                    hi_sell = max(hi_sell, tp)
        # 2) blocco
        if kind > 0 and n > 0:
            F = D * P - S - cost * n
            thr = -X if kind == 1 else day0 - realized - X
            if F <= thr:
                F0 = D * px[j - 1] - S - cost * n
                Pf = P
                if (not g) and F0 > thr:
                    Pf = px[j - 1] + (F0 - thr) / (F0 - F) * (P - px[j - 1])   # prezzo a cui la perdita è X
                for q in range(n):
                    kk = op[q]
                    realized += dirs[kk] * (Pf - px[H[kk]]) - cost
                    xi[kk] = j
                    xp[kk] = Pf
                    why[kk] = 1
                n = 0
                D = 0.0
                S = 0.0
                lo_buy = np.inf
                hi_sell = -np.inf
                paused = True
                blocks += 1
        # 3) ingresso e conto a inizio ora
        if k < m and H[k] == j:
            d = dirs[k]
            if (not paused) and d != 0:
                op[n] = k
                n += 1
                D += d
                S += d * P
                if d > 0:
                    lo_buy = min(lo_buy, P + T)
                else:
                    hi_sell = max(hi_sell, P - T)
                if n > max_open:
                    max_open = n
            eq[k] = realized + D * P - S - cost * n
            k += 1
    fine[cur] = realized + D * px[px.size - 1] - S - cost * n
    for q in range(n):
        kk = op[q]
        xi[kk] = -1
        xp[kk] = px[px.size - 1]
        why[kk] = 2
    return xi, xp, why, eq, fine, blocks, max_open


# ----------------------------------------------------------------------------- analisi

DIREZIONI = {"casuale": "Direzione casuale", "trend": "Solo a favore del trend"}


def nome_blocco(kind: int, X: int) -> str:
    return "nessun blocco" if kind == 0 else f"blocco a -{X} $ ({TIPI[kind]})"


def nome_regola(direzione: str, kind: int, X: int) -> str:
    return f"{DIREZIONI[direzione]}, {nome_blocco(kind, X)}"


def scelta(tab: pd.DataFrame) -> dict:
    """Per ogni direzione il blocco con il risultato migliore nel 2021-2023."""
    b = tab[tab["kind"] > 0]
    return {d: b[b["direzione"] == d]["tot_dev"].idxmax() for d in DIREZIONI}


VARIANTI = ((0, 0),) + tuple((kind, X) for kind in (1, 2) for X in SOGLIE)


def one_run(g: dict, ctx: dict, dirs: np.ndarray, kind: int, X: float) -> dict:
    """Una simulazione: risultati per periodo (operazioni contate nell'ora in cui si aprono)."""
    px, H, per = g["px"], ctx["H"], ctx["per"]
    xi, xp, why, eq, fine, blocks, max_open = block_sim(px, g["gap"], ctx["sess"], H, dirs, T_PIP * PIP, float(X),
                                                        kind, COST)
    taken = xi != -2
    res = np.where(taken, dirs * (xp - px[H]) - COST, 0.0)
    day = ctx["sess"][H]
    first = np.r_[0, np.flatnonzero(np.diff(day)) + 1]                 # prima ora di ogni giorno
    dpnl = np.diff(np.r_[0.0, fine[day[first]]])                       # risultato di ogni giorno, da 17 a 17
    bl = np.zeros(H.size, bool)
    ex = np.unique(xi[why == 1])
    bl[np.searchsorted(H, ex, side="right") - 1] = True               # ora in cui è scattato ogni blocco
    out = {"max_aperte": max_open, "eq": eq}
    for k, m in per.items():
        x = res[taken & m]
        out[f"tot_{k}"] = float(res[m].sum())
        out[f"n_{k}"] = int(x.size)
        out[f"vinte_{k}"] = float((x > 0).mean())
        out[f"media_vinte_{k}"] = float(x[x > 0].mean()) if (x > 0).any() else np.nan
        out[f"media_perse_{k}"] = float(x[x < 0].mean()) if (x < 0).any() else np.nan
        out[f"blocchi_anno_{k}"] = float(bl[m].sum() / ctx["span"][k])
        out[f"giorno_{k}"] = float(dpnl[m[first]].min())
        out[f"calo_{k}"] = max_drop(eq[m])
    out["anni"] = pd.Series(res).groupby(ctx["anno"]).sum()
    return out


def loser_study(g: dict, ctx: dict) -> pd.DataFrame:
    """2021-2023, target 12 pip senza stop né blocco: cosa succede alle operazioni che arrivano a -X."""
    px, H = g["px"], ctx["H"]
    xi, xp, mae = universe(px, g["gap"], H, T_PIP * PIP, 1e9, 0.5)
    t_ms = g["t"]
    m = ctx["per"]["dev"]
    rows = []
    for nome, mask in (("casuale", np.column_stack([m, m])),
                       ("trend", np.column_stack([m & (ctx["dirs_trend"] > 0), m & (ctx["dirs_trend"] < 0)]))):
        k, s = np.nonzero(mask)
        d = np.where(s == 0, 1.0, -1.0)
        ok = xi[k, s] >= 0
        giorni = np.where(ok, (t_ms[np.maximum(xi[k, s], 0)] - t_ms[H[k]]) / 86_400_000, np.nan)
        fine = d * (xp[k, s] - px[H[k]]) - COST                        # aperte: al prezzo di fine dati
        for X in SOGLIE:
            hit = mae[k, s] >= X
            rows.append({"direzione": nome, "X": X, "n": int(hit.size), "quota": float(hit.mean()),
                         "tornano": float(ok[hit].mean()) if hit.any() else np.nan,
                         "giorni": float(np.nanmedian(giorni[hit & ok])) if (hit & ok).any() else np.nan,
                         "aperte_fine": float(fine[hit & ~ok].mean()) if (hit & ~ok).any() else np.nan,
                         "n_aperte": int((hit & ~ok).sum())})
    return pd.DataFrame(rows)


def salto(g: dict, ctx: dict, kind: int, X: float, days: pd.DatetimeIndex) -> dict:
    """Solo trend: il giorno peggiore della regola e il salto di prezzo che lo ha causato."""
    px, gap, sess, H = g["px"], g["gap"], ctx["sess"], ctx["H"]
    dirs = ctx["dirs_trend"]
    xi, xp, why, eq, fine, blocks, _ = block_sim(px, gap, sess, H, dirs, T_PIP * PIP, float(X), kind, COST)
    codes = np.arange(sess[H[0]], sess[-1] + 1)
    dres = np.diff(np.r_[0.0, fine[codes]])
    c = codes[np.argmin(dres)]
    tick = np.flatnonzero(sess == c)
    blk = (why == 1) & (xi >= tick[0]) & (xi <= tick[-1])
    out = {"giorno": float(dres.min()), "data": days[c], "blocco": bool(blk.any())}
    if blk.any():
        j = int(xi[blk][0])
        out.update({"gap": bool(gap[j]), "da": float(px[j - 1]), "a": float(px[j]), "aperte": int(blk.sum()),
                    "quando": pd.Timestamp(g["t"][j], unit="ms", tz="UTC").tz_convert("America/New_York")})
    return out


def analyse(g: dict, n_seq: int = N_SEQ) -> dict:
    px = g["px"]
    sess, days = sessions(g["t"])
    st_raw = trend_signal(px, sess)
    st = np.nan_to_num(st_raw, nan=0.0)
    H = hours(g)
    H = H[~np.isnan(st_raw[H])]
    t = pd.to_datetime(g["t"][H], unit="ms", utc=True)
    anno = t.year.to_numpy()
    per = {"dev": anno <= DEV_END, "test": anno > DEV_END, "xau": np.asarray(t >= pd.Timestamp(SPLICE, tz="UTC"))}
    span = {k: float((t[m].max() - t[m].min()).total_seconds() / (365.25 * 86400)) for k, m in per.items()}
    ctx = {"H": H, "sess": sess, "per": per, "span": span, "anno": anno,
           "dirs_trend": np.sign(st[H]).astype(np.float64)}
    coins = np.random.default_rng(SEED).random((n_seq, H.size)) < 0.5
    rows, curves, yearly = [], {}, {}
    for direzione in ("casuale", "trend"):
        for kind, X in VARIANTI:
            if direzione == "casuale":
                runs = [one_run(g, ctx, np.where(c, 1.0, -1.0), kind, X) for c in coins]
            else:
                runs = [one_run(g, ctx, ctx["dirs_trend"], kind, X)]
            name = nome_regola(direzione, kind, X)
            row = {"regola": name, "direzione": direzione, "kind": kind, "X": X}
            for key in runs[0]:
                if key in ("eq", "anni"):
                    continue
                vals = np.array([r[key] for r in runs], dtype=float)
                row[key] = float(np.nanmean(vals))
                if key.startswith("tot_"):
                    row[key.replace("tot_", "min_")] = float(vals.min())
                    row[key.replace("tot_", "max_")] = float(vals.max())
            rows.append(row)
            curves[name] = np.mean([r["eq"] for r in runs], axis=0)
            yearly[name] = pd.concat([r["anni"] for r in runs], axis=1).mean(axis=1)
    tab = pd.DataFrame(rows).set_index("regola")
    tb = tab[(tab["kind"] > 0) & (tab["direzione"] == "trend")]
    peggio = tb[["giorno_dev", "giorno_test", "giorno_xau"]].min(axis=1) + tb["X"]
    w = tb.loc[peggio.idxmin()]
    test = per["test"]
    return {"tab": tab, "curves": curves, "t": t, "per": per, "span": span, "yearly": pd.DataFrame(yearly).T,
            "studio": loser_study(g, ctx), "start": t.min(), "last": t.max(), "n_seq": n_seq,
            "scelta": scelta(tab), "prezzi": (float(px[H[0]]), float(px[H[-1]])),
            "salto": {"regola": w.name, **salto(g, ctx, int(w.kind), float(w.X), days)},
            "giorni_anno": float(np.unique(sess[H[test]]).size / span["test"])}


# ----------------------------------------------------------------------------- resoconto

GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")


def _n(x: float, dec: int = 0, sign: bool = True) -> str:
    s = f"{x:+,.{dec}f}" if sign else f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _p(x: float) -> str:
    return f"{100 * x:.0f}%"


def _tre(r: pd.Series) -> str:
    return f"{_n(r.tot_dev)} $ nel 2021-2023, {_n(r.tot_test)} $ nel 2024-2026, {_n(r.tot_xau)} $ su XAUUSDT"


def _pari(r: pd.Series, k: str = "test") -> float:
    """Quota di vincenti che servirebbe per stare in pari con la vincita e la perdita medie."""
    w, perdita = r[f"media_vinte_{k}"], r[f"media_perse_{k}"]
    return float(-perdita / (w - perdita))


def plot(res: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    t = res["t"].tz_convert(None)
    sc = res["scelta"]
    fig, axes = plt.subplots(2, 1, figsize=(10, 8.4), sharex=True)
    pannelli = ((axes[0], {d: nome_regola(d, 0, 0) for d in DIREZIONI}, "Senza blocco"),
                (axes[1], sc, "Con il blocco scelto sul 2021-2023"))
    for ax, names, titolo in pannelli:
        ys = [res["curves"][names[d]] for d in DIREZIONI]
        lo, hi = min(y.min() for y in ys), max(max(y.max() for y in ys), 0.0)
        for (d, name), y, col in zip(names.items(), ys, (BLU, ARANCIO)):
            lab = DIREZIONI[d] + ("" if name.endswith("nessun blocco") else ", " + name.split(", ", 1)[1])
            ax.plot(t, y, color=col, lw=2, label=lab)
        ends = sorted(y[-1] for y in ys)
        pos = list(ends)
        for i in range(1, len(pos)):                  # allontana le etichette troppo vicine
            pos[i] = max(pos[i], pos[i - 1] + 0.06 * (hi - lo))
        for v, yl in zip(ends, pos):
            ax.text(1.008, yl, f"{_n(v)} \\$", transform=ax.get_yaxis_transform(), va="center", fontsize=9,
                    color=INK)
        ax.set_ylim(lo - 0.05 * (hi - lo), hi + 0.16 * (hi - lo))
        ax.axhline(0, color=INK2, lw=1)
        for x, ls in ((pd.Timestamp("2024-01-01"), "--"), (pd.Timestamp(SPLICE), ":")):
            ax.axvline(x, color=INK2, lw=0.8, ls=ls, alpha=0.6)
        ax.set_title(titolo, loc="left", fontsize=11, color=INK, pad=6)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _n(v, sign=v < 0) if v else "0"))
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(colors=INK2, labelsize=9, length=0)
        ax.set_ylabel("Conto (\\$, 0,01 lotti)", color=INK2, fontsize=9)
        ax.legend(loc="lower left", frameon=False, fontsize=9, handletextpad=0.5)
        tr = ax.get_xaxis_transform()
        ax.text(pd.Timestamp("2022-10-15"), 0.97, "2021-2023: scelta del blocco", transform=tr, ha="center",
                va="top", fontsize=9, color=INK2)
        ax.text(pd.Timestamp("2024-12-20"), 0.97, "2024-2026: verifica", transform=tr, ha="center", va="top",
                fontsize=9, color=INK2)
        ax.text(pd.Timestamp(SPLICE) + pd.Timedelta(days=25), 0.97, "XAUUSDT", transform=tr, ha="left", va="top",
                fontsize=9, color=INK2)
    fig.suptitle("Il blocco evita il disastro, ma il metodo continua a perdere", color=INK, fontsize=13, x=0.02,
                 ha="left")
    fig.text(0.02, 0.935, "Oro, un'operazione da 0,01 lotti ogni ora, target 12 pip, nessuno stop, costo 0,20 \\$ per "
                          "operazione. Conto con le operazioni aperte al prezzo del momento.\nDirezione casuale: media "
                          f"di {res['n_seq']} sequenze casuali. Attenzione: le due scale sono molto diverse.",
             color=INK2, fontsize=9, ha="left", va="top")
    fig.subplots_adjust(left=0.1, right=0.885, top=0.86, bottom=0.05, hspace=0.22)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def report(res: dict) -> str:
    tab, span, st, yr, cv = res["tab"], res["span"], res["studio"], res["yearly"], res["curves"]
    cols = ["tot_dev", "tot_test", "tot_xau"]
    sc = res["scelta"]
    nb = {d: nome_regola(d, 0, 0) for d in DIREZIONI}
    ch = {d: tab.loc[sc[d]] for d in DIREZIONI}
    bl = tab[tab["kind"] > 0]
    ok = tab[(tab[cols] > 0).all(axis=1)]
    cas = tab[tab["direzione"] == "casuale"]
    seq_neg = bool((cas[["max_dev", "max_test", "max_xau"]] < 0).all().all())
    sempre_sotto = bool(all(r.vinte_test < _pari(r) for _, r in bl[bl["direzione"] == "casuale"].iterrows()))
    s1 = st[(st.direzione == "casuale") & (st.X == SOGLIE[0])].iloc[0]
    s4 = st[(st.direzione == "casuale") & (st.X == SOGLIE[-1])].iloc[0]
    rc = ch["casuale"]
    lines = [
        "# Il blocco giornaliero sul target piccolo",
        "",
        "L'idea: prendere il metodo che vince più spesso (un'operazione ogni ora, target 12 pip, nessuno stop) e "
        "aggiungere un blocco. Quando le operazioni insieme perdono X, si chiude tutto subito e si riparte il giorno "
        "dopo. Il blocco va costruito studiando le operazioni che hanno portato alla perdita.",
        "",
        "Regole fissate prima di guardare i risultati:",
        "",
        "- **direzione:** casuale come l'EA (media di "
        f"{res['n_seq']} sequenze casuali fisse) oppure solo a favore del trend (segnale dell'EA TrendPortfolio);",
        "- **blocco A, perdita aperta:** la somma delle operazioni aperte arriva a -X;",
        "- **blocco B, perdita del giorno:** le chiuse di oggi più le aperte (rispetto all'inizio del giorno) arrivano "
        "a -X;",
        "- **X** = " + ", ".join(str(x) for x in SOGLIE) + " $ (0,01 lotti per operazione);",
        "- quando il blocco scatta si chiude tutto e non si apre più niente fino al giorno dopo (giorno di borsa dalle "
        "17 alle 17 di New York);",
        "- per ogni direzione si sceglie il blocco migliore sul 2021-2023 e lo si verifica sul 2024-2026 e su XAUUSDT "
        "(dal 15/12/2025, i dati più realistici). Funziona solo se guadagna in tutti e tre i periodi.",
        "",
        "Oro, 0,01 lotti, costo 0,20 $ per operazione. Codice: `research/blocco.py`.",
        "",
        "## In breve",
        "",
        f"- **Il blocco evita il disastro.** Senza blocco le operazioni che vanno contro restano aperte: con la "
        f"direzione casuale si arriva fino a {tab.loc[nb['casuale'], 'max_aperte']:.0f} operazioni aperte insieme e "
        f"il conto scende fino a {_n(cv[nb['casuale']].min())} $ (solo trend: {_n(cv[nb['trend']].min())} $). Un "
        f"conto vero sarebbe saltato molto prima. Con il blocco scelto il conto non scende mai sotto "
        f"{_n(cv[sc['casuale']].min())} $ (direzione casuale) e {_n(cv[sc['trend']].min())} $ (solo trend).",
    ]
    if ok.empty:
        lines.append(
            f"- **Ma perde sempre.** Nessuna delle {len(tab)} regole guadagna in tutti e tre i periodi. Il blocco "
            f"migliore sul 2021-2023 perde anche nella verifica: direzione casuale, {nome_blocco(rc.kind, rc.X)}: "
            f"{_tre(rc)}; solo trend, {nome_blocco(ch['trend'].kind, ch['trend'].X)}: {_tre(ch['trend'])}."
            + (f" Con la direzione casuale nessuna delle {res['n_seq']} sequenze guadagna, in nessun periodo, con "
               "nessun blocco." if seq_neg else ""))
    else:
        lines.append("- **Guadagnano in tutti e tre i periodi:** " + "; ".join(
            f"{n} ({_tre(r)})" for n, r in ok.iterrows()) + ".")
    lines += [
        f"- **Perché.** All'inizio le operazioni che finiranno male sono uguali a quelle che tornano. Nel 2021-2023, "
        f"di 100 operazioni arrivate a -{SOGLIE[0]} $, {100 * s1.tornano:.0f} sono poi tornate al target (la metà "
        f"entro {_n(s1.giorni, 1, sign=False)} giorni). Il blocco chiude anche quelle, in perdita.",
        f"- **I conti non tornano.** Con il blocco scelto per la direzione casuale si vince {100 * rc.vinte_test:.0f} "
        f"volte su 100 e ogni vincita porta in media {_n(rc.media_vinte_test, 2, sign=False)} $; ogni perdita costa in "
        f"media {_n(-rc.media_perse_test, 2, sign=False)} $. Per stare in pari servirebbe vincere almeno "
        f"{100 * _pari(rc):.0f} volte su 100 (2024-2026)."
        + (" Con blocchi più larghi si vince più spesso, ma ogni perdita è più grande: con la direzione casuale manca "
           "sempre qualcosa (tabella sotto)." if sempre_sotto else ""),
        "",
        "## Lo studio delle operazioni in perdita (2021-2023)",
        "",
        "Metodo senza blocco. Per ogni operazione: la perdita più grande toccata prima di chiudersi, e cosa succede "
        f"dopo. Direzione casuale: il buy e il sell di ogni ora ({_n(s1.n, sign=False)} operazioni); solo trend: le "
        f"operazioni a favore del trend ({_n(st[st.direzione == 'trend'].n.iloc[0], sign=False)}).",
        "",
        "| Perdita toccata | Direzione | Operazioni che ci arrivano | Di queste, tornano al target | Giorni per tornare "
        "(metà delle volte) |",
        "|---|---|---:|---:|---:|",
    ]
    for _, r in st.iterrows():
        lines.append(f"| -{r.X} $ ({10 * r.X} pip) | {r.direzione} | {_n(100 * r.quota, 1, sign=False)}% | "
                     f"{_p(r.tornano)} | {_n(r.giorni, 1, sign=False)} |")
    stt = st[st.direzione == "trend"].iloc[0]
    lines += [
        "",
        f"- Non tornano mai {s1.n_aperte} operazioni su {_n(s1.n, sign=False)} con la direzione casuale e "
        f"{stt.n_aperte} su {_n(stt.n, sign=False)} solo trend: circa {1000 * s1.n_aperte / s1.n:.0f} e "
        f"{1000 * stt.n_aperte / stt.n:.0f} su 1.000. "
        f"Ma ognuna perde in media {_n(-s1.aperte_fine, sign=False)} $ (direzione casuale; "
        f"{_n(-stt.aperte_fine, sign=False)} $ solo trend) al prezzo di fine dati. Sono loro che mangiano tutto.",
        f"- **Cosa dice per il blocco: non c'è una soglia che separi le operazioni buone da quelle cattive.** Con una "
        f"soglia stretta (-{SOGLIE[0]} $ per operazione) si chiuderebbero in perdita circa {100 * s1.quota:.0f} "
        f"operazioni su 100, e {100 * s1.tornano:.0f} su 100 di queste sarebbero tornate. Con una soglia larga "
        f"(-{SOGLIE[-1]} $) se ne chiuderebbero meno, ma ognuna costa di più, e {100 * s4.tornano:.0f} su 100 sarebbero "
        "tornate lo stesso.",
        "",
        "## Tutte le regole",
        "",
        "Risultati in $. Le operazioni sono contate nel periodo in cui si aprono. Vincenti, medie, blocchi, giorno "
        "peggiore e calo massimo: 2024-2026. \"Per stare in pari\" = quota di vincenti che servirebbe con la vincita "
        "e la perdita medie della regola.",
        "",
        "| Regola | 2021-2023 | 2024-2026 | XAUUSDT | Vincenti | Per stare in pari | Media vincenti | Media perdenti "
        "| Blocchi l'anno | Giorno peggiore | Calo massimo del conto | Aperte insieme (max) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, r in tab.iterrows():
        lines.append(f"| {name} | {_n(r.tot_dev)} | {_n(r.tot_test)} | {_n(r.tot_xau)} | {_p(r.vinte_test)} | "
                     f"{_p(_pari(r))} | {_n(r.media_vinte_test, 2)} | {_n(r.media_perse_test, 2)} | "
                     f"{_n(r.blocchi_anno_test, sign=False)} | {_n(r.giorno_test)} | {_n(r.calo_test)} | "
                     f"{r.max_aperte:.0f} |")
    lines += ["", "## Scelta sul 2021-2023 e verifica", ""]
    for d in DIREZIONI:
        r = ch[d]
        passa = r.tot_test > 0 and r.tot_xau > 0
        lines.append(f"- **{DIREZIONI[d]}:** il blocco migliore nel 2021-2023 è il {nome_blocco(r.kind, r.X)} "
                     f"({_n(r.tot_dev)} $" + (", comunque in perdita" if r.tot_dev < 0 else "") + "). Verifica: "
                     f"{_n(r.tot_test)} $ nel 2024-2026 e {_n(r.tot_xau)} $ su XAUUSDT. "
                     + ("**Supera la verifica.**" if passa and r.tot_dev > 0 else "**Non funziona.**"))
    if seq_neg:
        lines.append(f"- Con la direzione casuale tutte le {res['n_seq']} sequenze perdono, in tutti e tre i periodi, "
                     "con ogni blocco.")
    anni = [int(x) for x in yr.columns]
    lines += [
        "",
        "## Anno per anno",
        "",
        "| Regola | " + " | ".join(str(a) for a in anni) + " |",
        "|---|" + "---:|" * len(anni),
    ]
    for name, r in yr.iterrows():
        lines.append(f"| {name} | " + " | ".join(_n(v) for v in r.to_numpy()) + " |")
    rn = tab.loc[nb["casuale"]]
    top = bl.loc[bl["tot_test"].idxmax()]
    costi = COST * top.n_test
    lordo = top.tot_test + costi
    sa = res["salto"]
    lines += [
        "",
        "## Cosa significa",
        "",
        f"- **Il blocco fa il suo lavoro: protegge il conto.** Direzione casuale, 2024-2026: il giorno peggiore è di "
        f"{_n(rc.giorno_test)} $ con il blocco scelto, di {_n(rn.giorno_test)} $ senza blocco.",
        f"- **Scatta spesso.** Con il blocco scelto per la direzione casuale scatta in media "
        f"{_n(rc.blocchi_anno_test, sign=False)} giorni l'anno"
        + (f" su circa {_n(res['giorni_anno'], sign=False)} giorni di borsa: quasi tutti i giorni il metodo lavora "
           "solo qualche ora." if rc.blocchi_anno_test > 0.8 * res["giorni_anno"] else ".")
        ,
    ]
    if top.tot_test > 0 and not (top[cols] > 0).all():
        unico = int((bl["tot_test"] > 0).sum()) == 1
        lines.append(
            f"- **{'L' + chr(39) + 'unico blocco' if unico else 'Il blocco'} che guadagna "
            f"{'' if unico else 'di più '}nel 2024-2026** è {top.name[0].lower() + top.name[1:]} "
            f"({_n(top.tot_test)} $), negli anni del grande trend dell'oro, ma perde nel 2021-2023 "
            f"({_n(top.tot_dev)} $) e su XAUUSDT ({_n(top.tot_xau)} $). Prima dei costi avrebbe guadagnato "
            f"{_n(lordo)} $ nel 2024-2026: i costi ({_n(top.n_test, sign=False)} operazioni per 0,20 $ = "
            f"{_n(costi, sign=False)} $) se ne mangiano il {100 * costi / lordo:.0f}%.")
    if sa.get("gap") and sa["giorno"] < -res["tab"].loc[sa["regola"], "X"]:
        q, dp = sa["quando"], sa["a"] - sa["da"]
        lines.append(
            f"- **Nei salti di prezzo il blocco non protegge del tutto.** Quando il prezzo salta (per esempio alla "
            f"riapertura dopo il fine settimana) il blocco chiude al primo prezzo disponibile, quindi la perdita può "
            f"superare la soglia. Esempio: {GIORNI[q.dayofweek]} {q:%d/%m/%Y}, alle {q:%H:%M} di New York, l'oro ha "
            f"riaperto a {_n(sa['a'], sign=False)} $, {_n(abs(dp), sign=False)} $ "
            f"{'più su' if dp > 0 else 'più giù'} della chiusura; {sa['regola'][0].lower() + sa['regola'][1:]}: "
            f"quel giorno {_n(sa['giorno'])} $.")
    lines += [
        "- **In pratica:** il blocco giornaliero è una buona regola di sicurezza (anche le prop firm come FTMO hanno "
        "una perdita massima giornaliera), ma non trasforma un metodo che perde in uno che guadagna. Nei nostri dati "
        "il metodo che ha funzionato meglio resta seguire il trend tenendo la posizione: l'EA TrendPortfolio "
        "(`results/correzioni.md`).",
        "",
        "## Dettagli",
        "",
        f"- Periodo: dal {res['start']:%d/%m/%Y} (serve un anno di storia per il segnale del trend) al "
        f"{res['last']:%d/%m/%Y}. 2021-2023 = {_n(span['dev'], 1, sign=False)} anni, 2024-2026 = "
        f"{_n(span['test'], 1, sign=False)} anni, XAUUSDT = {_n(span['xau'], 1, sign=False)} anni. L'oro è passato "
        f"da {_n(res['prezzi'][0], sign=False)} a {_n(res['prezzi'][1], sign=False)} $.",
        "- Un'operazione da 0,01 lotti all'inizio di ogni ora di mercato, target 12 pip (1,20 $), costo 0,20 $: la "
        "vincita netta è 1,00 $.",
        "- Perdita aperta: somma dei risultati delle operazioni aperte, costi compresi. Perdita del giorno: chiuse "
        "dall'inizio del giorno + aperte ora - aperte a inizio giorno (valutate all'ultimo prezzo del giorno prima: "
        "il salto alla riapertura conta nel giorno nuovo).",
        "- Target e blocco eseguiti al loro livello; nei salti di prezzo al primo prezzo disponibile.",
        "- Trend: media dei segni dei rendimenti a 20, 60, 120 e 250 giorni, con le chiusure fino al giorno prima. "
        "Con il segnale a zero non si entra.",
        "- Le operazioni ancora aperte alla fine dei dati sono valutate all'ultimo prezzo. Giorno peggiore (dalle 17 "
        "alle 17 di New York) e calo massimo: conto con le operazioni aperte al prezzo del momento.",
        f"- Direzione casuale: media di {res['n_seq']} sequenze casuali fisse di buy e sell (seme {SEED}).",
        "- Swap esclusi. Prima del 15/12/2025 il prezzo è quello di PAXG (vedi `results/ingressi.md`).",
        "- Correzione fatta durante lo studio: nella prima versione il giorno partiva dal primo prezzo dopo la "
        "riapertura, quindi il salto della riapertura non contava nella perdita del giorno. L'ho corretta perché il "
        "conto di inizio giorno si misura alle 17, a mercato chiuso. Cambiano solo le regole sulla perdita del "
        "giorno: per il trend la scelta sul 2021-2023 è passata dal blocco a -10 $ (perdita del giorno) a quello a "
        "-10 $ (perdita aperta). Le regole scelte perdono in tutte e due le versioni.",
    ]
    return "\n".join(lines) + "\n"


def main(g: dict | None = None) -> dict:
    if g is None:
        g = load_gold()
    res = analyse(g)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "blocco.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "blocco.png")
    cols = ["tot_dev", "tot_test", "tot_xau", "vinte_test", "blocchi_anno_test", "giorno_test", "calo_test",
            "max_aperte"]
    with pd.option_context("display.width", 220, "display.max_columns", 20, "display.max_colwidth", 70):
        print(res["tab"][cols].round(2))
    return res


if __name__ == "__main__":
    main()
