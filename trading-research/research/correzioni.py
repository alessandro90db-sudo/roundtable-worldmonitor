"""Si può correggere il metodo del target piccolo fino a farlo guadagnare? Le correzioni suggerite dagli studi
precedenti, aggiunte una alla volta.

Correzioni fissate PRIMA di guardare i risultati, una sopra l'altra (oro, 0,01 lotti, costo 0,20 $ per operazione):
  0. EA attuale: un'operazione all'inizio di ogni ora, direzione casuale, target 12 pip, chiusura sul rimbalzo
     dopo 100 pip contro al 50% di recupero.
  1. + solo a favore del trend (segnale dell'EA TrendPortfolio): in research/allerta.py le perdite grandi venivano
     dalle operazioni contro il trend.
  2. + lasciare correre i guadagni: niente target, stop a 100 pip che segue il prezzo. Sui dati realistici le
     operazioni che vanno contro tendono a continuare: si prova il contrario del target piccolo (perdita piccola,
     guadagno libero).
  3. + un'operazione alla volta: meno operazioni, meno costi (con un'operazione ogni ora i costi sono circa
     1.200 $ l'anno).
Prova di solidità della correzione 3, con le stesse regole: stop che segue il prezzo a 50, 100 e 200 pip; stop e
target fissi con rapporto 1:3 (50/150, 100/300, 200/600 pip).
Riferimenti: tenere sempre 0,01 lotti nella direzione del trend (come il TrendPortfolio, ma solo oro e lotti fissi)
e tenere sempre 0,01 lotti comprati.
Una correzione "funziona" solo se guadagna in tutti e tre i periodi: 2021-2023, 2024-2026 e XAUUSDT (dal
15/12/2025, i dati più realistici). Nessun valore viene scelto guardando i risultati.

    python -m research.correzioni
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from research.allerta import equity, max_drop, sessions, trend_signal, universe_alert
from research.ingressi import hours, one_trade
from research.recovery import COST, PIP, SPLICE, load_gold

RESULTS = Path(__file__).resolve().parents[1] / "results"
DEV_END = 2023
SEED = 11
TRAIL, BRACKET = 0, 1
SOLIDITA = ((TRAIL, 50, 0), (TRAIL, 100, 0), (TRAIL, 200, 0), (BRACKET, 50, 150), (BRACKET, 100, 300),
            (BRACKET, 200, 600))
BLU, ARANCIO, ACQUA, INK, INK2, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e6e6e6"


# ----------------------------------------------------------------------------- uscite e sequenze

@njit(cache=True)
def exit_trail(px, gap, i, d, S):
    """Stop a distanza S dal prezzo migliore raggiunto (all'inizio dal prezzo di entrata), nessun target.
    Lo stop viene eseguito al suo livello, nei gap al primo prezzo. Indice -1 se ancora aperta."""
    best = px[i]
    for j in range(i + 1, px.size):
        P = px[j]
        if d > 0:
            if P <= best - S:
                return j, (P if gap[j] else best - S)
            if P > best:
                best = P
        else:
            if P >= best + S:
                return j, (P if gap[j] else best + S)
            if P < best:
                best = P
    return -1, px[px.size - 1]


@njit(cache=True)
def exit_any(px, gap, i, d, kind, S, T):
    if kind == 0:
        return exit_trail(px, gap, i, d, S)
    j, p, _ = one_trade(px, gap, i, d, T, S, 0.0)     # con R = 0 la soglia S è uno stop fisso, T il target
    return j, p


@njit(cache=True)
def every_hour(px, gap, H, dirs, kind, S, T):
    """Un'operazione a ogni ora con direzione dirs[k] != 0 (anche se altre sono aperte). Matrici ore x 2
    (buy, sell); -2 dove non c'è operazione."""
    m = H.size
    xi = np.full((m, 2), -2, np.int64)
    xp = np.zeros((m, 2))
    for k in range(m):
        if dirs[k] == 0:
            continue
        s = 0 if dirs[k] > 0 else 1
        j, p = exit_any(px, gap, H[k], float(dirs[k]), kind, S, T)
        xi[k, s] = j
        xp[k, s] = p
    return xi, xp


@njit(cache=True)
def one_at_a_time(px, gap, H, dirs, kind, S, T):
    """Come every_hour, ma apre solo quando non ci sono operazioni aperte (alla prima ora dopo la chiusura)."""
    m = H.size
    xi = np.full((m, 2), -2, np.int64)
    xp = np.zeros((m, 2))
    free_from = -1
    for k in range(m):
        if dirs[k] == 0 or H[k] <= free_from:
            continue
        s = 0 if dirs[k] > 0 else 1
        j, p = exit_any(px, gap, H[k], float(dirs[k]), kind, S, T)
        xi[k, s] = j
        xp[k, s] = p
        if j < 0:
            break
        free_from = j
    return xi, xp


def results(px: np.ndarray, H: np.ndarray, xi: np.ndarray, xp: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Risultato netto in $ (0 dove non c'è operazione) e maschera delle operazioni aperte."""
    P = px[H]
    taken = xi != -2
    net = np.column_stack([xp[:, 0] - P, P - xp[:, 1]]) - COST
    return np.where(taken, net, 0.0), taken


def hold_equity(px: np.ndarray, pos: np.ndarray, H: np.ndarray) -> np.ndarray:
    """Conto a ogni inizio ora tenendo pos[j] once dal tick j (0,20 $ a ogni nuova posizione aperta)."""
    pnl = np.r_[0.0, pos[:-1] * np.diff(px)]
    prev = np.r_[0.0, pos[:-1]]
    cost = np.where((pos != prev) & (pos != 0), COST * np.abs(pos), 0.0)
    return (np.cumsum(pnl) - np.cumsum(cost))[H]


def open_count(H: np.ndarray, xi: np.ndarray, taken: np.ndarray) -> int:
    """Massimo di operazioni aperte insieme (buy e sell), controllato a ogni inizio ora."""
    n_open = np.zeros(H.size, np.int64)
    for s in range(2):
        e = H[taken[:, s]]
        x = xi[taken[:, s], s]
        x = np.where(x < 0, np.iinfo(np.int64).max, x)
        n_open += np.searchsorted(e, H, side="right") - np.searchsorted(np.sort(x), H, side="right")
    return int(n_open.max())


# ----------------------------------------------------------------------------- analisi

def nome_uscita(kind: int, S: int, T: int) -> str:
    return f"stop che segue il prezzo a {S} pip" if kind == TRAIL else f"stop {S} pip e target {T} pip"


PASSI = ("0. EA attuale (direzione casuale, target 12 pip, chiusura sul rimbalzo)",
         "1. + solo a favore del trend",
         "2. + lasciare correre i guadagni (stop che segue il prezzo a 100 pip, niente target)",
         "3. + un'operazione alla volta")
RIF_TREND = "Riferimento: tenere sempre 0,01 lotti nella direzione del trend"
RIF_BH = "Riferimento: tenere sempre 0,01 lotti comprati"


def analyse(g: dict) -> dict:
    px, gap = g["px"], g["gap"]
    sess, _ = sessions(g["t"])
    st_raw = trend_signal(px, sess)
    st = np.nan_to_num(st_raw, nan=0.0)
    H = hours(g)
    H = H[~np.isnan(st_raw[H])]
    P = px[H]
    t = pd.to_datetime(g["t"][H], unit="ms", utc=True)
    anno = t.year.to_numpy()
    per = {"dev": anno <= DEV_END, "test": anno > DEV_END, "xau": np.asarray(t >= pd.Timestamp(SPLICE, tz="UTC"))}
    span = {k: float((t[m].max() - t[m].min()).total_seconds() / (365.25 * 86400)) for k, m in per.items()}
    dirs = np.sign(st[H]).astype(np.int64)
    coin = np.random.default_rng(SEED).random(H.size) < 0.5
    roll = g["roll"].astype(np.int64)                   # notti di swap alla riapertura (3 il mercoledì)
    gi = np.flatnonzero(g["gap"])
    ny = pd.to_datetime(g["t"][gi], unit="ms", utc=True).tz_convert("America/New_York")
    roll = roll.copy()
    roll[gi[(ny.dayofweek == 6) & (ny.hour == 18)]] += 1   # più la notte del venerdì: 7 a settimana
    cr = np.cumsum(roll)
    anni_tot = float((t.max() - t.min()).total_seconds() / (365.25 * 86400))
    rows, curves, yearly = [], {}, {}

    def add_trades(name, gruppo, xi, net, taken, w, r=None):
        """r: risultato per ora (se None, somma delle operazioni dell'ora)."""
        eq = equity(px, H, xi, net, w)
        if r is None:
            r = net.sum(axis=1)
        row = {"regola": name, "gruppo": gruppo, "max_aperte": open_count(H, xi, w > 0)}
        k_, s_ = np.nonzero(w > 0)
        uscita = np.where(xi[k_, s_] < 0, px.size - 1, xi[k_, s_])
        row["notti_anno"] = float((cr[uscita] - cr[H[k_]]).sum() / anni_tot)
        for k, m in per.items():
            x = net[taken & m[:, None]]
            n = int(((w > 0) & m[:, None]).sum())          # operazioni fatte davvero
            row[f"tot_{k}"] = float(r[m].sum())
            row[f"n_{k}"] = n
            row[f"anno_n_{k}"] = n / span[k]
            row[f"vinte_{k}"] = float((x > 0).mean())
            row[f"media_vinte_{k}"] = float(x[x > 0].mean())
            row[f"media_perse_{k}"] = float(x[x < 0].mean())
            row[f"peggiore_{k}"] = float(x.min())
            row[f"calo_{k}"] = max_drop(eq[m])
        rows.append(row)
        curves[name] = eq
        yearly[name] = pd.Series(r).groupby(anno).sum()

    def add_hold(name, pos):
        eq = hold_equity(px, pos, H)
        d = np.diff(np.r_[0.0, eq])                     # variazione del conto da un'ora all'altra
        row = {"regola": name, "gruppo": "riferimento", "max_aperte": 1,
               "notti_anno": float((np.abs(pos[:-1]) * roll[1:]).sum() / anni_tot)}
        for k, m in per.items():
            row[f"tot_{k}"] = float(d[m].sum())
            row[f"calo_{k}"] = max_drop(eq[m])
        rows.append(row)
        curves[name] = eq
        yearly[name] = pd.Series(d).groupby(anno).sum()

    # 0 e 1: l'uscita dell'EA attuale
    xi, xp = universe_alert(px, gap, st, H, 12 * PIP, 100 * PIP, 0.5, -1.0)
    net = np.column_stack([xp[:, 0] - P, P - xp[:, 1]]) - COST
    tutte = np.ones((H.size, 2), bool)
    add_trades(PASSI[0], "passi", xi, net, tutte, np.column_stack([coin, ~coin]).astype(float), r=net.mean(axis=1))
    con = np.column_stack([dirs > 0, dirs < 0])
    add_trades(PASSI[1], "passi", xi, np.where(con, net, 0.0), con, con.astype(float))
    # 2: lasciare correre, un'operazione ogni ora
    xi, xp = every_hour(px, gap, H, dirs, TRAIL, 100 * PIP, 0.0)
    net, taken = results(px, H, xi, xp)
    add_trades(PASSI[2], "passi", xi, net, taken, taken.astype(float))
    # 3 e prova di solidità: un'operazione alla volta
    for kind, S, T in SOLIDITA:
        xi, xp = one_at_a_time(px, gap, H, dirs, kind, S * PIP, T * PIP)
        net, taken = results(px, H, xi, xp)
        name = PASSI[3] if (kind, S) == (TRAIL, 100) else f"Un'operazione alla volta, {nome_uscita(kind, S, T)}"
        add_trades(name, "passi" if name == PASSI[3] else "solidita", xi, net, taken, taken.astype(float))
    # riferimenti: posizione tenuta sempre
    first = H[0]
    pos_t = np.where(np.arange(px.size) >= first, np.sign(st), 0.0)
    add_hold(RIF_TREND, pos_t)
    add_hold(RIF_BH, np.where(np.arange(px.size) >= first, 1.0, 0.0))
    tab = pd.DataFrame(rows).set_index("regola")
    ordine = tab["gruppo"].map({"passi": 0, "solidita": 1, "riferimento": 2}).to_numpy()
    tab = tab.iloc[np.argsort(ordine, kind="stable")]   # i passi, poi la prova di solidità, poi i riferimenti
    return {"tab": tab, "curves": curves, "t": t, "per": per, "span": span,
            "yearly": pd.DataFrame(yearly).T.reindex(tab.index),
            "start": t.min(), "last": t.max(), "prezzi": (float(P[0]), float(P[-1]))}


# ----------------------------------------------------------------------------- testo e grafico

def _n(x: float, dec: int = 0, sign: bool = True) -> str:
    s = f"{x:+,.{dec}f}" if sign else f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _p(x: float) -> str:
    return f"{100 * x:.0f}%"


def _br(S: int) -> str:
    return f"Un'operazione alla volta, {nome_uscita(BRACKET, S, 3 * S)}"


def _tre(r: pd.Series) -> str:
    return f"{_n(r.tot_dev)} $ nel 2021-2023, {_n(r.tot_test)} $ nel 2024-2026, {_n(r.tot_xau)} $ su XAUUSDT"


LINEE = ((PASSI[0], BLU, "EA attuale"),
         (PASSI[3], ARANCIO, "Corretto: solo a favore del trend, stop che segue il prezzo a 100 pip, "
                             "un'operazione alla volta"),
         (RIF_TREND, ACQUA, "Tenere sempre la posizione nella direzione del trend (come il TrendPortfolio)"))


def plot(res: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    t = res["t"].tz_convert(None)
    fig, ax = plt.subplots(figsize=(10, 5.8))
    for name, col, lab in LINEE:
        ax.plot(t, res["curves"][name], color=col, lw=2, label=lab)
    ends = sorted(res["curves"][n][-1] for n, _, _ in LINEE)
    lo = min(np.min(res["curves"][n]) for n, _, _ in LINEE)
    hi = max(np.max(res["curves"][n]) for n, _, _ in LINEE)
    ys = list(ends)
    for i in range(1, len(ys)):                       # allontana le etichette troppo vicine
        ys[i] = max(ys[i], ys[i - 1] + 0.05 * (hi - lo))
    for v, yl in zip(ends, ys):
        ax.text(1.008, yl, f"{_n(v)} \\$", transform=ax.get_yaxis_transform(), va="center", fontsize=9, color=INK)
    ax.set_ylim(lo - 0.04 * (hi - lo), hi + 0.14 * (hi - lo))
    ax.axhline(0, color=INK2, lw=1)
    ax.axvline(pd.Timestamp("2024-01-01"), color=GRID, lw=1, ls="--")
    ax.text(pd.Timestamp("2022-11-01"), 0.97, "2021-2023: oro senza direzione chiara", transform=ax.get_xaxis_transform(),
            ha="center", va="top", fontsize=9, color=INK2)
    ax.text(pd.Timestamp("2025-06-01"), 0.97, "2024-2026: oro con un trend forte", transform=ax.get_xaxis_transform(),
            ha="center", va="top", fontsize=9, color=INK2)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _n(v, sign=v < 0) if v else "0"))
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(colors=INK2, labelsize=9, length=0)
    ax.set_ylabel("Conto (\\$, 0,01 lotti)", color=INK2, fontsize=9)
    h, lab = ax.get_legend_handles_labels()
    fig.legend(h, lab, loc="upper left", bbox_to_anchor=(0.085, 0.885), ncol=1, frameon=False, fontsize=9,
               handletextpad=0.5)
    fig.suptitle("Corretto, il metodo perde molto meno; tenere la posizione nel trend fa meglio", color=INK,
                 fontsize=13, x=0.02, ha="left")
    fig.text(0.02, 0.915, "Oro, 0,01 lotti, costo 0,20 \\$ per operazione, swap esclusi. Conto con le operazioni "
                          "aperte al prezzo del momento.", color=INK2, fontsize=9, ha="left")
    fig.subplots_adjust(left=0.085, right=0.89, top=0.75, bottom=0.07)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def report(res: dict) -> str:
    tab, span = res["tab"], res["span"]
    cols = ["tot_dev", "tot_test", "tot_xau"]
    b, c3 = tab.loc[PASSI[0]], tab.loc[PASSI[3]]
    rt, rb = tab.loc[RIF_TREND], tab.loc[RIF_BH]
    prove = tab[tab["gruppo"] != "riferimento"]
    ok = prove[(prove[cols] > 0).all(axis=1)]
    dev_neg = bool((prove["tot_dev"] < 0).all())
    meglio = bool((rt[cols] > c3[cols]).all())
    lines = [
        "# Correggere il target piccolo, un passo alla volta",
        "",
        "Domanda: con tutti i dati e gli studi fatti, si può correggere il metodo del target piccolo fino a farlo "
        "guadagnare? Le correzioni vengono dagli studi precedenti e sono state fissate prima di guardare i "
        "risultati, aggiunte una sopra l'altra:",
        "",
        "1. **solo a favore del trend** (segnale dell'EA TrendPortfolio): le perdite grandi venivano dalle "
        "operazioni contro il trend (`results/allerta.md`);",
        "2. **lasciare correre i guadagni:** niente target, stop a 100 pip che segue il prezzo. È il contrario del "
        "target piccolo: perdita piccola, guadagno libero;",
        "3. **un'operazione alla volta:** meno operazioni, meno costi.",
        "",
        "Una correzione funziona solo se guadagna in tutti e tre i periodi: 2021-2023, 2024-2026 e XAUUSDT (dal "
        "15/12/2025, i dati più realistici). Oro, 0,01 lotti, costo 0,20 $ per operazione. Codice: "
        "`research/correzioni.py`.",
        "",
        "## In breve",
        "",
    ]
    if ok.empty:
        lines.append(f"- **Nessuna versione guadagna in tutti e tre i periodi**, nemmeno le {len(SOLIDITA) - 1} "
                     "varianti della prova di solidità.")
    else:
        lines.append("- **Guadagnano in tutti e tre i periodi:** " + "; ".join(
            f"{n} ({_tre(r)})" for n, r in ok.iterrows()) + ".")
    yr = res["yearly"]
    su = [str(int(a)) for a, v in yr.loc[PASSI[3]].items() if v > 0]
    giu = [str(int(a)) for a, v in yr.loc[PASSI[3]].items() if v <= 0]
    lines.append(f"- **Con le tre correzioni si perde molto meno:** {_tre(c3)} (EA attuale: {_tre(b)}). Guadagna "
                 f"solo nel {' e nel '.join(su)}; perde nel {', '.join(giu[:-1])} e nel {giu[-1]}.")
    if dev_neg:
        lines.append("- **Nel 2021-2023, con l'oro senza una direzione chiara, perdono tutte.** Un metodo che segue il "
                     "trend guadagna con i grandi movimenti e perde quando il prezzo va su e giù.")
    if meglio:
        lines.append(f"- **La versione più semplice fa meglio:** tenere sempre 0,01 lotti nella direzione del trend, "
                     f"senza target né stop: {_tre(rt)}. Batte la versione corretta in tutti e tre i periodi"
                     + (", ma anche lei perde un po' nel 2021-2023" if rt.tot_dev < 0 else "") + ". È quello che "
                     "fa l'EA TrendPortfolio, che in più usa molti mercati insieme e regola i lotti con la "
                     "volatilità.")
    lines += [
        f"- **Il 9 su 10 non si può tenere.** Corretto, il metodo vince il {_p(c3.vinte_test)} delle operazioni: "
        f"le vincenti portano in media {_n(c3.media_vinte_test, 2)} $, le perdenti costano "
        f"{_n(c3.media_perse_test, 2)} $ (2024-2026). È il contrario di prima.",
        f"- Per confronto, tenere l'oro sempre comprato: {_tre(rb)}.",
        "",
        "![La curva corretta](correzioni.png)",
        "",
        "## Tutti i risultati",
        "",
        "Risultati in $ per 0,01 lotti. Dalla colonna \"Operazioni l'anno\" in poi i numeri sono del 2024-2026.",
        "",
        "| Regola | 2021-2023 | 2024-2026 | XAUUSDT | Operazioni l'anno | Vincenti | Media vincenti | Media perdenti | "
        "Peggiore operazione | Calo massimo del conto | Aperte insieme (max) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, r in tab.iterrows():
        if r.gruppo == "riferimento":
            lines.append(f"| {name} | {_n(r.tot_dev)} | {_n(r.tot_test)} | {_n(r.tot_xau)} | | | | | | "
                         f"{_n(r.calo_test)} | 1 |")
        else:
            lines.append(f"| {name} | {_n(r.tot_dev)} | {_n(r.tot_test)} | {_n(r.tot_xau)} | "
                         f"{_n(r.anno_n_test, sign=False)} | {_p(r.vinte_test)} | {_n(r.media_vinte_test, 2)} | "
                         f"{_n(r.media_perse_test, 2)} | {_n(r.peggiore_test)} | {_n(r.calo_test)} | "
                         f"{int(r.max_aperte)} |")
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
    c2 = tab.loc[PASSI[2]]
    tot = {n: tab.loc[n, "tot_dev"] + tab.loc[n, "tot_test"] for n in (*PASSI, RIF_TREND)}
    scende = all(tot[PASSI[i]] > tot[PASSI[i - 1]] for i in range(1, len(PASSI)))
    lines += [
        "",
        "## Cosa significa",
        "",
        ("- Sul totale 2021-2026 ogni correzione perde meno della precedente (" if scende else
         "- Sul totale 2021-2026: (") + ", ".join(f"{_n(tot[n])} $" for n in PASSI) + "), ma solo tenere la "
        f"posizione nella direzione del trend guadagna ({_n(tot[RIF_TREND])} $). Il metodo corretto è "
        "diventato un sistema che segue il trend: guadagna con i grandi movimenti e perde quando il prezzo va su "
        "e giù.",
        f"- Lasciare correre i guadagni con un'operazione ogni ora (correzione 2) accumula fino a "
        f"{int(c2.max_aperte)} operazioni aperte insieme: {_tre(c2)}. Troppo rischio; un'operazione alla volta "
        "lo riduce.",
        f"- **Uscire presto costa.** Con stop e target grandi (200/600 pip) il risultato è migliore che con stop e "
        f"target piccoli (50/150) in tutti e tre i periodi ({_tre(tab.loc[_br(200)])}, contro "
        f"{_tre(tab.loc[_br(50)])}). Uno stop vicino esce troppo presto e paga i costi molte volte (correzione 3: "
        f"circa {_n(c3.anno_n_test, sign=False)} operazioni l'anno)."
        if (tab.loc[_br(200), cols] > tab.loc[_br(50), cols]).all() else
        f"- Stop e target grandi contro piccoli: {_tre(tab.loc[_br(200)])} contro {_tre(tab.loc[_br(50)])}.",
        "- In pratica la correzione che funziona meglio nei nostri dati è seguire il trend tenendo la posizione: "
        "l'EA TrendPortfolio, già in prova sul conto demo. Anche lì ci sono mesi e anni negativi.",
        "",
        "## Dettagli",
        "",
        f"- Periodo: dal {res['start']:%d/%m/%Y} (serve un anno di storia per il segnale del trend) al "
        f"{res['last']:%d/%m/%Y}. 2021-2023 = {_n(span['dev'], 1, sign=False)} anni, 2024-2026 = "
        f"{_n(span['test'], 1, sign=False)} anni, XAUUSDT = {_n(span['xau'], 1, sign=False)} anni. L'oro è "
        f"passato da {_n(res['prezzi'][0], sign=False)} a {_n(res['prezzi'][1], sign=False)} $.",
        "- Trend: media dei segni dei rendimenti a 20, 60, 120 e 250 giorni, con le chiusure fino al giorno prima "
        "(giorno di borsa dalle 17 alle 17 di New York). Con il segnale a zero non si entra.",
        "- Stop che segue il prezzo: parte a 100 pip dal prezzo di entrata e si sposta con il prezzo migliore "
        "raggiunto, mai indietro. Stop e target sono eseguiti al loro livello, nei gap al primo prezzo.",
        "- Un'operazione alla volta: la successiva si apre all'inizio della prima ora dopo la chiusura, se il trend "
        "non è zero.",
        "- Le operazioni sono contate nel periodo in cui si aprono; i riferimenti, che tengono sempre la posizione, "
        "con la variazione del conto in ogni periodo.",
        "- EA attuale: nella tabella la media esatta di buy e sell di ogni ora; nel grafico e nel calo massimo una "
        "sequenza casuale fissa di buy e sell.",
        f"- **Swap esclusi.** Tenendo la posizione nella direzione del trend si pagano circa "
        f"{_n(rt.notti_anno, sign=False)} notti di swap l'anno (con la correzione 3 circa "
        f"{_n(c3.notti_anno, sign=False)}): con uno swap di esempio di 0,30 $ a notte per 0,01 lotti sono circa "
        f"{_n(0.30 * rt.notti_anno, sign=False)} $ l'anno in meno. Lo swap vero dipende dal broker e dai tassi.",
        "- Prima del 15/12/2025 il prezzo è quello di PAXG (vedi `results/ingressi.md`).",
    ]
    return "\n".join(lines) + "\n"


def main(g: dict | None = None) -> dict:
    if g is None:
        g = load_gold()
    res = analyse(g)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "correzioni.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "correzioni.png")
    cols = ["tot_dev", "tot_test", "tot_xau", "anno_n_test", "vinte_test", "peggiore_test", "calo_test", "notti_anno"]
    with pd.option_context("display.width", 220, "display.max_columns", 20, "display.max_colwidth", 60):
        print(res["tab"][cols].round(2))
    return res


if __name__ == "__main__":
    main()
