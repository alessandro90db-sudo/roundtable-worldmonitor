"""Il target piccolo con una fascia oraria di pausa: in quelle ore non apre niente e, appena entra nella fascia,
chiude tutto quello che è aperto.

Metodo di base (quello che vince più spesso): un'operazione da 0,01 lotti all'inizio di ogni ora, target 12 pip,
nessuno stop. Vince quasi sempre, ma le operazioni che vanno contro restano aperte e una sola può mangiare tutto.

Regole fissate PRIMA di guardare i risultati:
  - ore italiane (Europe/Rome);
  - fascia: inizio a ogni ora (da 0 a 23), lunghezza 1, 2, 3, 4, 6 o 8 ore: 144 fasce. Nella fascia non si apre
    niente; al primo prezzo dentro la fascia si chiudono tutte le operazioni aperte, al prezzo del momento;
  - direzione: casuale (media di 20 sequenze casuali fisse, le stesse degli studi del blocco e della copertura)
    oppure solo a favore del trend (segnale dell'EA TrendPortfolio, con il segnale a zero non si entra);
  - per ogni direzione si sceglie la fascia con il risultato migliore nel 2021-2023 e la si verifica sul 2024-2026 e
    sul periodo XAUUSDT (dal 15/12/2025, i dati più realistici). Funziona solo se guadagna in tutti e tre i periodi;
  - dove nascono le perdite (solo 2021-2023): per ogni ora di apertura, la quota di operazioni che non arrivano al
    target entro un giorno di mercato (24 ore di mercato).

    python -m research.fasce
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from research.allerta import max_drop, sessions, trend_signal
from research.blocco import DEV_END, N_SEQ, SEED, T_PIP, _n, _pari, _tre
from research.ingressi import hours
from research.recovery import COST, PIP, SPLICE, load_gold

RESULTS = Path(__file__).resolve().parents[1] / "results"
LUNGHEZZE = (1, 2, 3, 4, 6, 8)
FASCE = tuple((s, L) for L in LUNGHEZZE for s in range(24))
ORE_GIORNO = 24                           # un giorno di mercato, in ore di mercato
DIREZIONI = {"casuale": "Direzione casuale", "trend": "Solo a favore del trend"}
BLU, ARANCIO, ACQUA, INK, INK2, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e6e6e6"


# ----------------------------------------------------------------------------- simulazione

@njit(cache=True)
def band_sim(px, gap, sess, inband, H, dirs, T, cost):
    """Un'operazione a ogni ora H[k] in direzione dirs[k] (0 = nessuna), target T, nessuno stop, più la fascia di pausa:
    ai prezzi con inband vero non si apre niente e, se ci sono operazioni aperte, si chiudono tutte al prezzo del
    momento. Target eseguito al suo prezzo, nei gap al primo prezzo.
    Restituisce per ogni ora: indice di uscita (-2 nessuna operazione, -1 ancora aperta alla fine), prezzo di uscita,
    motivo (0 target, 1 fascia, 2 aperta alla fine), conto a ogni inizio ora; poi il conto alla fine di ogni giorno
    (indice = codice del giorno) e il massimo di operazioni aperte insieme.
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
    cur = sess[H[0]]
    fine = np.full(sess[px.size - 1] + 1, np.nan)
    max_open = 0
    lo_buy = np.inf             # target più basso dei buy aperti
    hi_sell = -np.inf           # target più alto dei sell aperti
    k = 0
    for j in range(H[0], px.size):
        P = px[j]
        g = gap[j]
        if sess[j] != cur:
            fine[cur] = realized + D * px[j - 1] - S - cost * n
            cur = sess[j]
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
        # 2) fascia di pausa: chiude tutto al prezzo del momento
        if inband[j] and n > 0:
            for q in range(n):
                kk = op[q]
                realized += dirs[kk] * (P - px[H[kk]]) - cost
                xi[kk] = j
                xp[kk] = P
                why[kk] = 1
            n = 0
            D = 0.0
            S = 0.0
            lo_buy = np.inf
            hi_sell = -np.inf
        # 3) ingresso e conto a inizio ora
        if k < m and H[k] == j:
            d = dirs[k]
            if (not inband[j]) and d != 0:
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
    return xi, xp, why, eq, fine, max_open


@njit(cache=True)
def target_entro(px, H, T, n_ore):
    """Per ogni ora H[k] e lato (0 buy, 1 sell): True se il target arriva entro le n_ore ore di mercato successive."""
    m = H.size
    out = np.zeros((m, 2), np.bool_)
    for k in range(m):
        e = px[H[k]]
        end = H[min(k + n_ore, m - 1)]
        for s in range(2):
            d = 1.0 if s == 0 else -1.0
            tp = e + d * T
            for j in range(H[k] + 1, end + 1):
                P = px[j]
                if (d > 0 and P >= tp) or (d < 0 and P <= tp):
                    out[k, s] = True
                    break
    return out


# ----------------------------------------------------------------------------- analisi

def ore_italiane(t_ms: np.ndarray) -> np.ndarray:
    """L'ora italiana (0-23) di ogni prezzo."""
    hr = t_ms // 3_600_000
    uh, inv = np.unique(hr, return_inverse=True)
    h = pd.to_datetime(uh * 3_600_000, unit="ms", utc=True).tz_convert("Europe/Rome").hour.to_numpy()
    return h[inv].astype(np.int64)


def in_fascia(ora: np.ndarray, s: int, L: int) -> np.ndarray:
    if L == 0:
        return np.zeros(ora.size, dtype=np.bool_)
    return ((ora - s) % 24) < L


def nome_fascia(s: int, L: int) -> str:
    if L == 0:
        return "nessuna pausa"
    return f"pausa dalle {s} alle {_alle(s, L)}"


def _alle(s: int, L: int) -> int:
    """Ora di fine della fascia: 24 invece di 0."""
    return (s + L - 1) % 24 + 1


def nome_regola(direzione: str, s: int, L: int) -> str:
    return f"{DIREZIONI[direzione]}, {nome_fascia(s, L)}"


def one_run(g: dict, ctx: dict, dirs: np.ndarray, inband: np.ndarray) -> dict:
    """Una simulazione: risultati per periodo (operazioni contate nell'ora in cui si aprono)."""
    px, H, per = g["px"], ctx["H"], ctx["per"]
    xi, xp, why, eq, fine, max_open = band_sim(px, g["gap"], ctx["sess"], inband, H, dirs, T_PIP * PIP, COST)
    taken = xi != -2
    res = np.where(taken, dirs * (xp - px[H]) - COST, 0.0)
    day = ctx["sess"][H]
    first = np.r_[0, np.flatnonzero(np.diff(day)) + 1]                 # prima ora di ogni giorno
    dpnl = np.diff(np.r_[0.0, fine[day[first]]])                       # risultato di ogni giorno, da 17 a 17
    out = {"max_aperte": max_open, "eq": eq, "aperte_fine": int((why == 2).sum())}
    for k, m in per.items():
        x = res[taken & m]
        w = why[taken & m]
        out[f"tot_{k}"] = float(res[m].sum())
        out[f"n_{k}"] = int(x.size)
        out[f"vinte_{k}"] = float((x > 0).mean())
        out[f"media_vinte_{k}"] = float(x[x > 0].mean()) if (x > 0).any() else np.nan
        out[f"media_perse_{k}"] = float(x[x < 0].mean()) if (x < 0).any() else np.nan
        out[f"chiuse_fascia_{k}"] = float((w == 1).mean())
        out[f"giorno_{k}"] = float(dpnl[m[first]].min())
        out[f"calo_{k}"] = max_drop(eq[m])
    out["anni"] = pd.Series(res).groupby(ctx["anno"]).sum()
    return out


def runs_of(g: dict, ctx: dict, direzione: str, inband: np.ndarray) -> list[dict]:
    if direzione == "casuale":
        return [one_run(g, ctx, d, inband) for d in ctx["dirs_casuali"]]
    return [one_run(g, ctx, ctx["dirs_trend"], inband)]


def summarise(runs: list[dict]) -> dict:
    row = {}
    for key in runs[0]:
        if key in ("eq", "anni"):
            continue
        vals = np.array([r[key] for r in runs], dtype=float)
        row[key] = float(np.nanmean(vals))
        if key.startswith("tot_"):
            row[key.replace("tot_", "min_")] = float(vals.min())
            row[key.replace("tot_", "max_")] = float(vals.max())
    row["conto_min"] = float(min(r["eq"].min() for r in runs))
    return row


def incastrate(g: dict, ctx: dict) -> pd.DataFrame:
    """2021-2023, metodo di base: quota di operazioni che non arrivano al target entro un giorno di mercato, per ora
    italiana di apertura."""
    H = ctx["H"]
    ok = target_entro(g["px"], H, T_PIP * PIP, ORE_GIORNO)
    dev = ctx["per"]["dev"]
    ora = ctx["ora"][H]
    dt = ctx["dirs_trend"]
    casuale = 1.0 - ok.mean(axis=1)                                    # media esatta di buy e sell
    trend = np.where(dt > 0, ~ok[:, 0], ~ok[:, 1]).astype(float)
    df = pd.DataFrame({"ora": ora, "casuale": casuale, "trend": trend, "con_trend": dt != 0})[dev]
    out = pd.DataFrame({"casuale": df.groupby("ora")["casuale"].mean(),
                        "trend": df[df["con_trend"]].groupby("ora")["trend"].mean(),
                        "n": df.groupby("ora").size()})
    return out.reindex(range(24))


def scelta(tab: pd.DataFrame) -> dict:
    """Per ogni direzione la fascia con il risultato migliore nel 2021-2023."""
    f = tab[tab["L"] > 0]
    return {d: f[f["direzione"] == d]["tot_dev"].idxmax() for d in DIREZIONI}


def analyse(g: dict, n_seq: int = N_SEQ) -> dict:
    px = g["px"]
    sess, _ = sessions(g["t"])
    st_raw = trend_signal(px, sess)
    st = np.nan_to_num(st_raw, nan=0.0)
    H = hours(g)
    H = H[~np.isnan(st_raw[H])]
    t = pd.to_datetime(g["t"][H], unit="ms", utc=True)
    anno = t.year.to_numpy()
    per = {"dev": anno <= DEV_END, "test": anno > DEV_END, "xau": np.asarray(t >= pd.Timestamp(SPLICE, tz="UTC"))}
    span = {k: float((t[m].max() - t[m].min()).total_seconds() / (365.25 * 86400)) for k, m in per.items()}
    coins = np.random.default_rng(SEED).random((n_seq, H.size)) < 0.5   # le stesse sequenze degli studi precedenti
    ctx = {"H": H, "sess": sess, "per": per, "span": span, "anno": anno, "ora": ore_italiane(g["t"]),
           "dirs_trend": np.sign(st[H]).astype(np.float64), "dirs_casuali": [np.where(c, 1.0, -1.0) for c in coins]}
    rows, curves, yearly = [], {}, {}
    for direzione in DIREZIONI:
        for s, L in ((0, 0),) + FASCE:
            runs = runs_of(g, ctx, direzione, in_fascia(ctx["ora"], s, L))
            name = nome_regola(direzione, s, L)
            rows.append({"regola": name, "direzione": direzione, "s": s, "L": L, **summarise(runs)})
            if L == 0:
                curves[name] = np.mean([r["eq"] for r in runs], axis=0)
                yearly[name] = pd.concat([r["anni"] for r in runs], axis=1).mean(axis=1)
    tab = pd.DataFrame(rows).set_index("regola")
    sc = scelta(tab)
    for d, name in sc.items():                       # curve e anni delle fasce scelte
        r = tab.loc[name]
        runs = runs_of(g, ctx, d, in_fascia(ctx["ora"], int(r.s), int(r.L)))
        curves[name] = np.mean([x["eq"] for x in runs], axis=0)
        yearly[name] = pd.concat([x["anni"] for x in runs], axis=1).mean(axis=1)
    return {"tab": tab, "curves": curves, "t": t, "per": per, "span": span, "yearly": pd.DataFrame(yearly).T,
            "incastrate": incastrate(g, ctx), "start": t.min(), "last": t.max(), "n_seq": n_seq, "scelta": sc,
            "prezzi": (float(px[H[0]]), float(px[H[-1]]))}


# ----------------------------------------------------------------------------- resoconto

def fascia_peggiore(inc: pd.DataFrame, L: int = 3, min_n: int = 100) -> tuple[int, int]:
    """Le L ore di fila (solo ore con abbastanza dati) con più operazioni incastrate, direzione casuale, 2021-2023."""
    q = inc["casuale"].where(inc["n"] >= min_n)
    best, s_best = -np.inf, 0
    for s in range(24):
        v = q.reindex([(s + i) % 24 for i in range(L)])
        if v.notna().all() and v.mean() > best:
            best, s_best = float(v.mean()), s
    return s_best, L


def _p1(x: float) -> str:
    return f"{100 * x:.1f}%".replace(".", ",")


def plot(res: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, PercentFormatter

    inc = res["incastrate"]
    inc = inc[inc["n"] >= 100]
    tab, span = res["tab"], res["span"]
    fig, axes = plt.subplots(2, 1, figsize=(10, 8.6), gridspec_kw={"height_ratios": [1, 1.25]})
    ax = axes[0]
    x = inc.index.to_numpy()
    for off, col, key, lab in ((-0.2, BLU, "casuale", "Direzione casuale"),
                               (0.2, ARANCIO, "trend", "Solo a favore del trend")):
        ax.bar(x + off, 100 * inc[key], width=0.38, color=col, label=lab, zorder=2)
    ax.set_xticks(x)
    ax.set_xticklabels([str(h) for h in x])
    ax.set_xlim(x.min() - 0.7, x.max() + 0.7)
    ax.yaxis.set_major_formatter(PercentFormatter(decimals=0))
    ax.set_xlabel("Ora italiana di apertura", color=INK2, fontsize=9)
    ax.set_title("A che ora nascono le operazioni che restano incastrate (2021-2023)", loc="left", fontsize=11,
                 color=INK, pad=6)
    ax.set_ylim(0, 1.32 * 100 * inc[["casuale", "trend"]].to_numpy().max())
    ax.legend(loc="upper left", frameon=False, fontsize=9, ncol=2)
    ax = axes[1]
    f = tab[tab["L"] > 0]
    rng = np.random.default_rng(0)
    periodi = (("dev", "2021-2023\n(scelta)"), ("test", "2024-2026\n(verifica)"), ("xau", "XAUUSDT\n(verifica)"))
    for i, (p, _) in enumerate(periodi):
        for off, col, d in ((-0.17, BLU, "casuale"), (0.17, ARANCIO, "trend")):
            y = f[f["direzione"] == d][f"tot_{p}"] / span[p]
            xs = i + off + rng.uniform(-0.1, 0.1, y.size)
            ax.scatter(xs, y, s=14, color=col, alpha=0.55, linewidths=0, zorder=2,
                       label=(DIREZIONI[d] if i == 0 else None))
            yc = tab.loc[res["scelta"][d], f"tot_{p}"] / span[p]
            ax.scatter([i + off], [yc], s=70, color=col, edgecolors=INK, linewidths=1.2, zorder=3)
    ax.scatter([], [], s=70, facecolors="white", edgecolors=INK, linewidths=1.2, label="Fascia scelta sul 2021-2023")
    ax.axhline(0, color=INK2, lw=1)
    ax.set_xticks(range(3))
    ax.set_xticklabels([lab for _, lab in periodi])
    ax.set_xlim(-0.6, 2.6)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _n(v, sign=v < 0) if v else "0"))
    ax.set_ylabel("\\$ all'anno (0,01 lotti)", color=INK2, fontsize=9)
    ax.set_title("Le 144 fasce provate: ogni punto è una fascia. Sopra lo zero guadagna, sotto perde", loc="left",
                 fontsize=11, color=INK, pad=6)
    ax.legend(loc="lower left", frameon=False, fontsize=9)
    for a in axes:
        a.grid(axis="y", color=GRID, lw=0.8)
        a.set_axisbelow(True)
        a.spines[["top", "right", "left"]].set_visible(False)
        a.tick_params(colors=INK2, labelsize=9, length=0)
    fig.suptitle("Una pausa oraria non salva il target piccolo", color=INK, fontsize=13, x=0.02, ha="left")
    fig.text(0.02, 0.935, "Oro, un'operazione da 0,01 lotti ogni ora, target 12 pip, nessuno stop, costo 0,20 \\$. "
                          "Sopra: quota delle operazioni che non arrivano al target\nentro un giorno di mercato "
                          "(alle 23 il mercato è quasi sempre chiuso). Sotto: nella fascia non apre e chiude tutto. "
                          f"Direzione casuale: media di {res['n_seq']} sequenze.", color=INK2, fontsize=9, ha="left",
             va="top")
    fig.subplots_adjust(left=0.1, right=0.97, top=0.86, bottom=0.07, hspace=0.42)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def report(res: dict) -> str:
    tab, inc = res["tab"], res["incastrate"]
    cols = ["tot_dev", "tot_test", "tot_xau"]
    f = tab[tab["L"] > 0]
    sc = res["scelta"]
    ch = {d: tab.loc[sc[d]] for d in DIREZIONI}
    base = {d: tab.loc[nome_regola(d, 0, 0)] for d in DIREZIONI}
    ok = {d: int((f[f["direzione"] == d][cols] > 0).all(axis=1).sum()) for d in DIREZIONI}
    pos = {(d, k): int((f[f["direzione"] == d][k] > 0).sum()) for d in DIREZIONI for k in cols}
    sp, Lp = fascia_peggiore(inc)
    lett = {d: tab.loc[nome_regola(d, sp, Lp)] for d in DIREZIONI}
    q = inc[inc["n"] >= 100]["casuale"]
    lo_h, hi_h = int(q.idxmin()), int(q.idxmax())
    rc, rt = ch["casuale"], ch["trend"]

    def riga(name: str, r: pd.Series) -> str:
        return (f"| {name} | {_n(r['tot_dev'])} | {_n(r['tot_test'])} | {_n(r['tot_xau'])} | {_p1(r['vinte_test'])} | "
                f"{_n(r['media_perse_test'], 2)} | {_n(r['giorno_test'])} |")

    lines = [
        "# La pausa oraria sul target piccolo",
        "",
        "L'idea: guardare a che ora nascono le operazioni che vanno in perdita e togliere quella fascia oraria. Nella "
        "fascia il sistema non apre niente e chiude tutto quello che ha già aperto.",
        "",
        "Regole fissate prima di guardare i risultati:",
        "",
        "- **metodo di base:** un'operazione da 0,01 lotti all'inizio di ogni ora, target 12 pip, nessuno stop "
        "(quello degli studi del blocco e della copertura);",
        "- **fascia di pausa,** in ora italiana: inizio a ogni ora (da 0 a 23), lunga 1, 2, 3, 4, 6 o 8 ore. In "
        "tutto 144 fasce. Nella fascia non si apre niente; appena si entra nella fascia si chiude tutto al prezzo del "
        "momento;",
        f"- **direzione:** casuale come l'EA (media di {res['n_seq']} sequenze casuali fisse) oppure solo a favore "
        "del trend (segnale dell'EA TrendPortfolio);",
        "- per ogni direzione si sceglie la fascia migliore sul 2021-2023 e la si verifica sul 2024-2026 e su "
        "XAUUSDT (dal 15/12/2025, i dati più realistici). Funziona solo se guadagna in tutti e tre i periodi.",
        "",
        "Oro, costo 0,20 $ per 0,01 lotti, risultati in $ con 0,01 lotti per operazione. Codice: "
        "`research/fasce.py`.",
        "",
        "## A che ora nascono le operazioni che restano incastrate",
        "",
        "2021-2023, metodo di base: per ogni ora di apertura, quante operazioni non arrivano al target entro un "
        "giorno di mercato.",
        "",
        "| Ora italiana | Direzione casuale | Solo trend |",
        "|---:|---:|---:|",
    ]
    for h, r in inc[inc["n"] >= 100].iterrows():
        lines.append(f"| {h} | {_p1(r['casuale'])} | {_p1(r['trend'])} |")
    lines += [
        "",
        f"- **Restano incastrate a tutte le ore.** Anche nell'ora migliore (le {lo_h}) circa 1 operazione su "
        f"{round(1 / q.min())}; nell'ora peggiore (le {hi_h}) circa 1 su {round(1 / q.max())}.",
        f"- Le ore peggiori sono dalle {sp} alle {_alle(sp, Lp)}: notizie e apertura della borsa americana. Ma "
        "sono peggiori di poco: non esiste una fascia dove nascono tutte le perdite.",
        "- Alle 23 il mercato è quasi sempre chiuso (pausa giornaliera del CFD), quindi l'ora manca dalla tabella.",
        "",
        "## Risultati",
        "",
        "Risultato in $ con 0,01 lotti; vinte, perdita media e giorno peggiore sono del 2024-2026.",
        "",
        "| Regola | 2021-2023 | 2024-2026 | XAUUSDT | Vinte | Perdita media | Giorno peggiore |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for d in DIREZIONI:
        lines.append(riga(base[d].name, base[d]))
        lines.append(riga(f"**{ch[d].name}** (la migliore sul 2021-2023)", ch[d]))
        lines.append(riga(f"{lett[d].name} (le ore peggiori)", lett[d]))
    lines += [
        "",
        ("- **Nessuna delle 144 fasce guadagna in tutti e tre i periodi,** né con la direzione casuale né solo a "
         "favore del trend." if ok["casuale"] + ok["trend"] == 0 else
         f"- **Guadagnano in tutti e tre i periodi {ok['casuale']} fasce su 144 con la direzione casuale e "
         f"{ok['trend']} solo a favore del trend.**")
        + f" Le fasce che guadagnano, con la direzione casuale: {pos[('casuale', 'tot_dev')]} nel 2021-2023, "
        f"{pos[('casuale', 'tot_test')]} nel 2024-2026, {pos[('casuale', 'tot_xau')]} su XAUUSDT; solo a favore del "
        f"trend: {pos[('trend', 'tot_dev')]}, {pos[('trend', 'tot_test')]} e {pos[('trend', 'tot_xau')]}.",
        f"- **Direzione casuale:** la fascia migliore sul 2021-2023 è la {nome_fascia(int(rc.s), int(rc.L))}. Ma a "
        "quell'ora il mercato è quasi sempre chiuso: la pausa scatta solo poche settimane all'anno, quando l'ora "
        "legale cambia in date diverse in America e in Europa. È quasi il metodo di base, e il risultato del "
        f"2021-2023 ({_n(rc['tot_dev'])} $) è fortuna: dopo, {_n(rc['tot_test'])} $ nel 2024-2026 e "
        f"{_n(rc['tot_xau'])} $ su XAUUSDT.",
        f"- **Solo a favore del trend:** la migliore è la {nome_fascia(int(rt.s), int(rt.L))}, e perde in tutti e "
        f"tre i periodi ({_tre(rt)}).",
        f"- **Togliere le ore peggiori** (dalle {sp} alle {_alle(sp, Lp)}) non basta: {_tre(lett['casuale'])} con "
        f"la direzione casuale; {_tre(lett['trend'])} solo a favore del trend.",
        "",
        "## Cosa fa davvero la pausa",
        "",
        f"- **Toglie il disastro.** Solo a favore del trend, senza pausa, il giorno peggiore del 2024-2026 perde "
        f"{_n(base['trend']['giorno_test'])} $ e il conto scende fino a {_n(base['trend']['conto_min'])} $. Con la "
        f"{nome_fascia(int(rt.s), int(rt.L))} il giorno peggiore perde {_n(rt['giorno_test'])} $ e il conto non "
        f"scende sotto {_n(rt['conto_min'])} $: le operazioni non restano mai aperte più di un giorno.",
        f"- **Ma il conto scende lo stesso, piano.** Le operazioni chiuse in perdita dalla pausa perdono in media "
        f"{_n(rt['media_perse_test'], 2)} $, quelle vinte guadagnano {_n(rt['media_vinte_test'], 2)} $. Si vince "
        f"il {_p1(rt['vinte_test'])} delle volte, ma per stare in pari servirebbe il {_p1(_pari(rt))}.",
        "- È la stessa storia del blocco giornaliero e dello stop: chiudere prima le operazioni che vanno contro "
        "cambia quando si perde, non quanto. Le perdite non stanno in un'ora precisa: arrivano quando il prezzo fa "
        "un movimento lungo in una direzione, a qualsiasi ora.",
        "",
        "## In breve",
        "",
        "Una pausa oraria evita le perdite enormi, perché chiude tutto ogni giorno, ma non rende il target piccolo "
        "un metodo che guadagna: nessuna delle 144 fasce funziona in tutti e tre i periodi.",
        "",
        "![pausa oraria](fasce.png)",
    ]
    return "\n".join(lines) + "\n"


def main(g: dict | None = None) -> dict:
    if g is None:
        g = load_gold()
    res = analyse(g)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "fasce.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "fasce.png")
    cols = ["tot_dev", "tot_test", "tot_xau", "vinte_test", "media_perse_test", "giorno_test", "calo_test",
            "conto_min", "max_aperte"]
    tab = res["tab"]
    show = tab.loc[[nome_regola(d, 0, 0) for d in DIREZIONI] + list(res["scelta"].values())]
    with pd.option_context("display.width", 220, "display.max_columns", 20, "display.max_colwidth", 70):
        print(show[cols].round(2))
    return res


if __name__ == "__main__":
    main()
