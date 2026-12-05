"""La copertura doppia sul target piccolo: quando un'operazione perde D pip, si apre un'operazione opposta con il
doppio del lotto, per assorbire la perdita.

Metodo di base (quello che vince più spesso): un'operazione da 0,01 lotti all'inizio di ogni ora, target 12 pip,
nessuno stop. Vince quasi sempre, ma le operazioni che vanno contro restano aperte e una sola può mangiare tutto.

Regole fissate PRIMA di guardare i risultati:
  - direzione: casuale (media di 20 sequenze casuali fisse, le stesse dello studio del blocco) oppure solo a favore
    del trend (segnale dell'EA TrendPortfolio, con il segnale a zero non si entra);
  - soglia D = 100, 250, 500, 1000 pip (10, 25, 50, 100 $ a 0,01 lotti), come le soglie del blocco;
  - A, copertura doppia: quando l'operazione perde D pip si apre un'operazione opposta da 0,02 lotti e il target
    dell'operazione si sospende; le due si chiudono insieme quando tornano in pareggio (costi compresi). Nient'altro;
  - B, copertura doppia con stop: come A, ma la copertura ha uno stop a D/2: se il prezzo torna indietro di D/2 la
    copertura si chiude in perdita e l'operazione riprende il suo target; se torna a perdere D si riapre la copertura;
  - riferimenti: nessuna copertura; stop a D pip (si chiude l'operazione in perdita e basta).
Per ogni direzione si sceglie la copertura migliore sul 2021-2023 e la si verifica sul 2024-2026 e sul periodo
XAUUSDT (dal 15/12/2025, i dati più realistici). Funziona solo se guadagna in tutti e tre i periodi.

    python -m research.copertura
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from research.allerta import max_drop, sessions, trend_signal
from research.blocco import DEV_END, N_SEQ, SEED, T_PIP, _n, _p, _tre
from research.ingressi import hours
from research.recovery import COST, PIP, SPLICE, load_gold

RESULTS = Path(__file__).resolve().parents[1] / "results"
SOGLIE = (100, 250, 500, 1000)            # pip (10, 25, 50, 100 $ a 0,01 lotti)
MODI = {0: "nessuna copertura", 1: "stop", 2: "copertura doppia", 3: "copertura doppia con stop"}
PARI = 0.005                              # $: risultati entro mezzo centesimo = pareggio
BLU, ARANCIO, ACQUA, INK, INK2, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e6e6e6"
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre")


# ----------------------------------------------------------------------------- simulazione

@njit(cache=True)
def _livelli(px, H, dirs, st, ph, op, n, T, Dp, mode, cost):
    """Il livello più basso che scatta salendo e il più alto che scatta scendendo, tra le operazioni aperte."""
    lo_up = np.inf
    hi_dn = -np.inf
    for q in range(n):
        kk = op[q]
        d = dirs[kk]
        e = px[H[kk]]
        if st[kk] == 1:
            lv = e + d * T                                   # target
            if d > 0:
                lo_up = min(lo_up, lv)
            else:
                hi_dn = max(hi_dn, lv)
            if mode > 0:
                lv = e - d * Dp                              # soglia (stop o copertura)
                if d > 0:
                    hi_dn = max(hi_dn, lv)
                else:
                    lo_up = min(lo_up, lv)
        else:
            lv = 2.0 * ph[kk] - e - 3.0 * cost * d           # pareggio della coppia
            if d > 0:
                hi_dn = max(hi_dn, lv)
            else:
                lo_up = min(lo_up, lv)
            if mode == 3:
                lv = ph[kk] + d * 0.5 * Dp                   # stop della copertura
                if d > 0:
                    lo_up = min(lo_up, lv)
                else:
                    hi_dn = max(hi_dn, lv)
    return lo_up, hi_dn


@njit(cache=True)
def hedge_sim(px, gap, H, dirs, T, Dp, mode, cost):
    """Un'operazione da 1 unità (0,01 lotti) a ogni ora H[k] in direzione dirs[k] (0 = nessuna), target T.

    mode 0: nessuna copertura, nessuno stop. mode 1: stop quando l'operazione perde Dp. mode 2 (A): quando perde Dp
    si apre un'operazione opposta da 2 unità e il target si sospende; la coppia si chiude quando torna in pareggio,
    costi compresi. mode 3 (B): come A, più uno stop della copertura a Dp/2 dal suo prezzo di apertura; dopo lo stop
    l'operazione riprende il target e se torna a perdere Dp si riapre la copertura. Costo cost per unità, andata e
    ritorno (la copertura costa 2 cost). Livelli eseguiti al loro prezzo se il prezzo li attraversa, nei salti
    (gap) o se il prezzo era già oltre al primo prezzo disponibile.

    Restituisce: indice di uscita (-2 nessuna operazione, -1 aperta alla fine), risultato di ogni operazione con le
    sue coperture (costi compresi; le aperte alla fine all'ultimo prezzo), motivo dell'uscita (0 target, 1 stop,
    2 coppia in pareggio, 3 aperta alla fine), coperture aperte per operazione, conto a ogni inizio ora, massimo di
    posizioni aperte insieme e massimo di unità aperte insieme (somma dei lotti, coperture comprese).
    """
    m = H.size
    xi = np.full(m, -2, np.int64)
    res = np.zeros(m)
    why = np.full(m, -1, np.int64)
    nh = np.zeros(m, np.int64)
    eq = np.zeros(m)
    st = np.zeros(m, np.int64)              # 0 chiusa o mai aperta, 1 aperta, 2 aperta e coperta
    ph = np.zeros(m)                        # prezzo di apertura della copertura
    hj = np.zeros(m, np.int64)              # tick di apertura della copertura
    op = np.empty(m, np.int64)
    n = 0                                   # operazioni aperte
    nc = 0                                  # coperture aperte
    U = 0.0                                 # unità aperte con il segno (+ buy, - sell)
    S = 0.0                                 # somma di unità x prezzo di apertura
    C = 0.0                                 # costi delle posizioni aperte
    realized = 0.0
    lo_up = np.inf
    hi_dn = -np.inf
    max_pos = 0
    max_units = 0.0
    k = 0
    for j in range(H[0], px.size):
        P = px[j]
        g = gap[j]
        prev = px[j - 1]
        if n > 0 and (P >= lo_up or P <= hi_dn):
            q = 0
            while q < n:
                kk = op[q]
                d = dirs[kk]
                e = px[H[kk]]
                chiusa = False
                if st[kk] == 1:
                    lv = e + d * T
                    if d * (P - lv) >= 0:                                    # target
                        f = lv if (not g and d * (prev - lv) < 0) else P
                        r = d * (f - e) - cost
                        realized += r
                        res[kk] += r
                        xi[kk] = j
                        why[kk] = 0
                        U -= d
                        S -= d * e
                        C -= cost
                        chiusa = True
                    elif mode > 0 and d * (P - (e - d * Dp)) <= 0:          # soglia
                        lv = e - d * Dp
                        f = lv if (not g and d * (prev - lv) > 0) else P
                        if mode == 1:
                            r = d * (f - e) - cost
                            realized += r
                            res[kk] += r
                            xi[kk] = j
                            why[kk] = 1
                            U -= d
                            S -= d * e
                            C -= cost
                            chiusa = True
                        else:
                            st[kk] = 2
                            ph[kk] = f
                            hj[kk] = j
                            nh[kk] += 1
                            nc += 1
                            U -= 2.0 * d
                            S -= 2.0 * d * f
                            C += 2.0 * cost
                else:
                    h = ph[kk]
                    lv = 2.0 * h - e - 3.0 * cost * d
                    if d * (P - lv) <= 0:                                    # coppia in pareggio
                        f = lv if (not g and d * (prev - lv) > 0) else P
                        r = d * (f - e) - cost - 2.0 * d * (f - h) - 2.0 * cost
                        realized += r
                        res[kk] += r
                        xi[kk] = j
                        why[kk] = 2
                        U += d
                        S += d * (2.0 * h - e)
                        C -= 3.0 * cost
                        nc -= 1
                        chiusa = True
                    elif mode == 3 and hj[kk] < j and d * (P - (h + d * 0.5 * Dp)) >= 0:   # stop della copertura
                        lv = h + d * 0.5 * Dp
                        f = lv if (not g and d * (prev - lv) < 0) else P
                        r = -2.0 * d * (f - h) - 2.0 * cost
                        realized += r
                        res[kk] += r
                        st[kk] = 1
                        nc -= 1
                        U += 2.0 * d
                        S += 2.0 * d * h
                        C -= 2.0 * cost
                        continue                      # la stessa operazione può toccare il target nello stesso salto
                if chiusa:
                    st[kk] = 0
                    op[q] = op[n - 1]
                    n -= 1
                else:
                    q += 1
            lo_up, hi_dn = _livelli(px, H, dirs, st, ph, op, n, T, Dp, mode, cost)
            if n + nc > max_pos:
                max_pos = n + nc
            if n + 2 * nc > max_units:
                max_units = n + 2.0 * nc
        if k < m and H[k] == j:
            d = dirs[k]
            if d != 0:
                st[k] = 1
                op[n] = k
                n += 1
                U += d
                S += d * P
                C += cost
                lv = P + d * T
                if d > 0:
                    lo_up = min(lo_up, lv)
                else:
                    hi_dn = max(hi_dn, lv)
                if mode > 0:
                    lv = P - d * Dp
                    if d > 0:
                        hi_dn = max(hi_dn, lv)
                    else:
                        lo_up = min(lo_up, lv)
                if n + nc > max_pos:
                    max_pos = n + nc
                if n + 2 * nc > max_units:
                    max_units = n + 2.0 * nc
            eq[k] = realized + U * P - S - C
            k += 1
    last = px[px.size - 1]
    for q in range(n):
        kk = op[q]
        d = dirs[kk]
        e = px[H[kk]]
        r = d * (last - e) - cost
        if st[kk] == 2:
            r += -2.0 * d * (last - ph[kk]) - 2.0 * cost
        res[kk] += r
        xi[kk] = -1
        why[kk] = 3
    return xi, res, why, nh, eq, max_pos, max_units


# ----------------------------------------------------------------------------- analisi

DIREZIONI = {"casuale": "Direzione casuale", "trend": "Solo a favore del trend"}
VARIANTI = ((0, 0),) + tuple((mode, D) for mode in (1, 2, 3) for D in SOGLIE)


def nome_modo(mode: int, D: int) -> str:
    if mode == 0:
        return MODI[0]
    if mode == 1:
        return f"stop a {D} pip"
    return f"{MODI[mode]} a {D} pip"


def nome_regola(direzione: str, mode: int, D: int) -> str:
    return f"{DIREZIONI[direzione]}, {nome_modo(mode, D)}"


def one_run(g: dict, ctx: dict, dirs: np.ndarray, mode: int, D: int) -> dict:
    """Una simulazione: risultati per periodo (operazioni contate nell'ora in cui si aprono)."""
    px, H, per = g["px"], ctx["H"], ctx["per"]
    xi, res, why, nh, eq, max_pos, max_units = hedge_sim(px, g["gap"], H, dirs, T_PIP * PIP, D * PIP, mode, COST)
    taken = xi != -2
    out = {"max_aperte": max_pos, "max_lotti": max_units / 100.0, "eq": eq,
           "aperte_fine": int((why == 3).sum()),
           "aperte_fine_buy": int(((why == 3) & (dirs > 0)).sum()),
           "valore_aperte_fine": float(res[why == 3].sum())}
    for k, m in per.items():
        x = res[taken & m]
        out[f"tot_{k}"] = float(res[m].sum())
        out[f"n_{k}"] = int(x.size)
        out[f"vinte_{k}"] = float((x > PARI).mean())
        out[f"pari_{k}"] = float((np.abs(x) <= PARI).mean())
        out[f"perse_{k}"] = float((x < -PARI).mean())
        out[f"media_vinte_{k}"] = float(x[x > PARI].mean()) if (x > PARI).any() else np.nan
        out[f"media_perse_{k}"] = float(x[x < -PARI].mean()) if (x < -PARI).any() else np.nan
        out[f"coperte_{k}"] = float((nh[taken & m] > 0).mean())
        out[f"coperture_anno_{k}"] = float(nh[taken & m].sum() / ctx["span"][k])
        out[f"calo_{k}"] = max_drop(eq[m])
    out["anni"] = pd.Series(res).groupby(ctx["anno"]).sum()
    return out


def scelta(tab: pd.DataFrame) -> dict:
    """Per ogni direzione la copertura (A o B) con il risultato migliore nel 2021-2023."""
    c = tab[tab["mode"] >= 2]
    return {d: c[c["direzione"] == d]["tot_dev"].idxmax() for d in DIREZIONI}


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
    ctx = {"H": H, "per": per, "span": span, "anno": anno, "dirs_trend": np.sign(st[H]).astype(np.float64)}
    coins = np.random.default_rng(SEED).random((n_seq, H.size)) < 0.5   # le stesse sequenze dello studio del blocco
    rows, curves, yearly = [], {}, {}
    for direzione in DIREZIONI:
        for mode, D in VARIANTI:
            if direzione == "casuale":
                runs = [one_run(g, ctx, np.where(c, 1.0, -1.0), mode, D) for c in coins]
            else:
                runs = [one_run(g, ctx, ctx["dirs_trend"], mode, D)]
            name = nome_regola(direzione, mode, D)
            row = {"regola": name, "direzione": direzione, "mode": mode, "D": D}
            for key in runs[0]:
                if key in ("eq", "anni"):
                    continue
                vals = np.array([r[key] for r in runs], dtype=float)
                row[key] = float(np.nanmean(vals))
                if key.startswith("tot_"):
                    row[key.replace("tot_", "min_")] = float(vals.min())
                    row[key.replace("tot_", "max_")] = float(vals.max())
            row["conto_min"] = float(min(r["eq"].min() for r in runs))
            rows.append(row)
            curves[name] = np.mean([r["eq"] for r in runs], axis=0)
            yearly[name] = pd.concat([r["anni"] for r in runs], axis=1).mean(axis=1)
    tab = pd.DataFrame(rows).set_index("regola")
    return {"tab": tab, "curves": curves, "t": t, "per": per, "span": span, "yearly": pd.DataFrame(yearly).T,
            "start": t.min(), "last": t.max(), "n_seq": n_seq, "scelta": scelta(tab),
            "prezzi": (float(px[H[0]]), float(px[H[-1]])), "p2024": float(px[H[anno == DEV_END + 1][0]]),
            "pmax": float(px[H[0]:].max()), "tmax": pd.Timestamp(g["t"][H[0] + int(np.argmax(px[H[0]:]))], unit="ms")}


# ----------------------------------------------------------------------------- resoconto

def _breve(name: str) -> str:
    return name.split(", ", 1)[1]


def _sez(name: str) -> str:
    """Il nome della regola con la minuscola iniziale, per metterlo dentro una frase."""
    return name[0].lower() + name[1:]


def plot(res: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    t = res["t"].tz_convert(None)
    tab = res["tab"]
    a = tab[(tab["mode"] == 2) & (tab["direzione"] == "trend")]["tot_dev"].idxmax()
    b = tab[(tab["mode"] == 3) & (tab["direzione"] == "casuale")]["tot_dev"].idxmax()
    sb = nome_regola("casuale", 1, int(tab.loc[b, "D"]))
    fig, axes = plt.subplots(2, 1, figsize=(10, 8.4), sharex=True)
    pannelli = ((axes[0], ((nome_regola("trend", 0, 0), BLU), (a, ARANCIO)),
                 "Copertura doppia, si aspetta il pareggio (solo a favore del trend)"),
                (axes[1], ((sb, BLU), (b, ARANCIO)),
                 "Copertura doppia con stop, confrontata con uno stop semplice (direzione casuale)"))
    for ax, linee, titolo in pannelli:
        ys = [res["curves"][name] for name, _ in linee]
        lo, hi = min(y.min() for y in ys), max(max(y.max() for y in ys), 0.0)
        for (name, col), y in zip(linee, ys):
            lab = _breve(name)
            if name in (a, b):
                lab += " (la migliore nel 2021-2023)"
            ax.plot(t, y, color=col, lw=2, label=lab[0].upper() + lab[1:])
        ends = [y[-1] for y in ys]
        order = np.argsort(ends)
        pos = [ends[i] for i in order]
        for i in range(1, len(pos)):                  # allontana le etichette troppo vicine
            pos[i] = max(pos[i], pos[i - 1] + 0.06 * (hi - lo))
        for i, yl in zip(order, pos):
            ax.text(1.008, yl, f"{_n(ends[i])} \\$", transform=ax.get_yaxis_transform(), va="center", fontsize=9,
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
        ax.text(pd.Timestamp("2022-10-15"), 0.97, "2021-2023: scelta della copertura", transform=tr, ha="center",
                va="top", fontsize=9, color=INK2)
        ax.text(pd.Timestamp("2024-12-20"), 0.97, "2024-2026: verifica", transform=tr, ha="center", va="top",
                fontsize=9, color=INK2)
        ax.text(pd.Timestamp(SPLICE) + pd.Timedelta(days=25), 0.97, "XAUUSDT", transform=tr, ha="left", va="top",
                fontsize=9, color=INK2)
    fig.suptitle("La copertura doppia non ripara le perdite: le sposta", color=INK, fontsize=13, x=0.02, ha="left")
    fig.text(0.02, 0.935, "Oro, un'operazione da 0,01 lotti ogni ora, target 12 pip, costo 0,20 \\$ per 0,01 lotti; "
                          "la copertura è da 0,02 lotti. Conto con le operazioni aperte\nal prezzo del momento. "
                          f"Direzione casuale: media di {res['n_seq']} sequenze casuali. Attenzione: le due scale sono "
                          "molto diverse.", color=INK2, fontsize=9, ha="left", va="top")
    fig.subplots_adjust(left=0.1, right=0.885, top=0.86, bottom=0.05, hspace=0.22)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def report(res: dict) -> str:
    tab, span, yr = res["tab"], res["span"], res["yearly"]
    cols = ["tot_dev", "tot_test", "tot_xau"]
    sc = res["scelta"]
    ch = {d: tab.loc[sc[d]] for d in DIREZIONI}
    cop = tab[tab["mode"] >= 2]
    ok = cop[(cop[cols] > 0).all(axis=1)]
    base = {d: tab.loc[nome_regola(d, 0, 0)] for d in DIREZIONI}
    a_t = tab[(tab["mode"] == 2) & (tab["direzione"] == "trend")]
    a_best = a_t.loc[a_t["tot_dev"].idxmax()]
    a_all = tab[tab["mode"] == 2]
    b_all = tab[tab["mode"] == 3]
    b_best = b_all.loc[b_all["tot_dev"].idxmax()]
    meglio = peggio = 0
    for d in DIREZIONI:                                  # copertura con stop contro lo stop semplice, stessa soglia
        for D in SOGLIE:
            bb = tab.loc[nome_regola(d, 3, D), cols].to_numpy(float)
            ss = tab.loc[nome_regola(d, 1, D), cols].to_numpy(float)
            meglio += bool((bb > ss).all())
            peggio += bool((bb < ss).all())
    anni = [int(x) for x in yr.columns]
    ya = yr.loc[a_best.name]
    yb = yr.loc[base["trend"].name]
    p0, p1 = res["prezzi"]
    lines = [
        "# La copertura doppia sul target piccolo",
        "",
        "L'idea: quando un'operazione va in perdita, aprire un'operazione nella direzione opposta, cioè a favore del "
        "movimento che la fa perdere, con il doppio del lotto. Così un movimento più piccolo dovrebbe assorbire la "
        "perdita e riportare l'operazione in pareggio.",
        "",
        "Regole fissate prima di guardare i risultati:",
        "",
        "- **metodo di base:** un'operazione da 0,01 lotti all'inizio di ogni ora, target 12 pip, nessuno stop "
        "(quello dello studio del blocco, `results/blocco.md`);",
        f"- **direzione:** casuale come l'EA (media di {res['n_seq']} sequenze casuali fisse) oppure solo a favore "
        "del trend (segnale dell'EA TrendPortfolio);",
        "- **soglia D** = " + ", ".join(str(x) for x in SOGLIE) + " pip di perdita (10, 25, 50, 100 $ a 0,01 lotti);",
        "- **A, copertura doppia:** quando l'operazione perde D pip si apre un'operazione opposta da 0,02 lotti; il "
        "target si sospende e le due si chiudono insieme quando tornano in pareggio, costi compresi. Nient'altro;",
        "- **B, copertura doppia con stop:** come A, ma la copertura ha uno stop: se il prezzo torna indietro di metà "
        "della soglia, la copertura si chiude in perdita e l'operazione riprende il suo target; se torna a perdere D "
        "pip si riapre la copertura;",
        "- **per confronto:** nessuna copertura; stop a D pip (si chiude l'operazione in perdita e basta);",
        "- per ogni direzione si sceglie la copertura migliore sul 2021-2023 e la si verifica sul 2024-2026 e su "
        "XAUUSDT (dal 15/12/2025, i dati più realistici). Funziona solo se guadagna in tutti e tre i periodi.",
        "",
        "Oro, costo 0,20 $ per 0,01 lotti (la copertura costa 0,40 $). Codice: `research/copertura.py`.",
        "",
        "## Prima i conti: cosa fa davvero la copertura doppia",
        "",
        "Esempio, prima dei costi: buy da 0,01 lotti a 4.000 $. Il prezzo scende a 3.990 $ (100 pip): il buy perde "
        "10 $. Si apre un sell da 0,02 lotti a 3.990 $.",
        "",
        "| Prezzo | Buy 0,01 (da 4.000) | Sell 0,02 (da 3.990) | Insieme |",
        "|---|---:|---:|---:|",
        "| 3.990 (si apre la copertura) | -10 $ | 0 $ | -10 $ |",
        "| 3.985 | -15 $ | +10 $ | -5 $ |",
        "| 3.980 | -20 $ | +20 $ | **0 $ (pareggio)** |",
        "| 3.995 | -5 $ | -10 $ | -15 $ |",
        "| 4.000 (il prezzo torna dove si era entrati) | 0 $ | -20 $ | **-20 $** |",
        "| 4.001,20 (il target del buy) | +1,20 $ | -22,40 $ | -21,20 $ |",
        "",
        "- **Insieme si muovono come un solo sell da 0,01 lotti:** ogni dollaro di discesa vale +1 $, ogni dollaro di "
        "salita -1 $. Buy 0,01 + sell 0,02 = sell 0,01.",
        "- **Per tornare in pareggio il prezzo deve fare altri 100 pip** nella stessa direzione: lo stesso movimento "
        "che ha creato la perdita, non uno più piccolo.",
        "- **Se il prezzo torna indietro la perdita raddoppia.** Ed è il caso più comune: nel 2021-2023, di 100 "
        "operazioni arrivate a -100 pip, 98 sono poi tornate al target (`results/blocco.md`).",
        "- È come chiudere il buy in perdita e aprire un sell da 0,01 lotti, ma con più costi: spread e commissioni "
        "su 0,02 lotti invece di 0,01, swap su 0,03 lotti invece di 0,01.",
        "- Con un lotto ancora più grande (per esempio il triplo) il pareggio arriva a metà strada, ma se il prezzo "
        "torna indietro la perdita cresce il doppio più in fretta. La scommessa è più grande, non più sicura.",
        "",
        "## In breve",
        "",
    ]
    if ok.empty:
        lines.append(f"- **Nessuna delle {len(cop)} coperture guadagna in tutti e tre i periodi.**")
    else:
        lines.append("- **Guadagnano in tutti e tre i periodi:** " + "; ".join(
            f"{_sez(n)} ({_tre(r)})" for n, r in ok.iterrows()) + ".")
    lines += [
        f"- **A, si aspetta il pareggio: nessuna operazione chiusa in perdita, ma il conto crolla.** Le coppie che "
        f"non tornano in pareggio restano aperte, come prima le operazioni mai chiuse. Solo a favore del trend, "
        f"copertura a {a_best.D:.0f} pip: fino a {a_best.max_aperte:.0f} posizioni aperte insieme "
        f"({_n(a_best.max_lotti, 2, sign=False)} lotti) e il conto scende fino a {_n(a_best.conto_min)} $. Alla fine "
        f"dei dati restano aperte {a_best.aperte_fine:.0f} coppie, che valgono {_n(a_best.valore_aperte_fine)} $. "
        f"Senza copertura il conto scendeva fino a {_n(base['trend'].conto_min)} $.",
        f"- **La scelta sul 2021-2023 inganna.** Solo a favore del trend, la copertura migliore nel 2021-2023 era "
        f"{_sez(_breve(ch['trend'].name))}: {_n(ch['trend'].tot_dev)} $, quasi in pari. Nel 2024-2026: "
        f"{_n(ch['trend'].tot_test)} $.",
        f"- **Perché.** La copertura gira l'operazione dall'altra parte. Nel 2022-2023 il trend era in parte al "
        "ribasso e poi l'oro è risalito: senza copertura quei sell restavano bloccati, con la copertura diventavano "
        "buy e la salita li chiudeva in pareggio. Nel 2024-2025 il segnale era quasi sempre agli acquisti: i buy scesi "
        f"di {a_best.D:.0f} pip diventavano sell, e l'oro è salito da {_n(res['p2024'], sign=False)} $ (inizio 2024) "
        f"a {_n(res['pmax'], sign=False)} $ ({MESI[res['tmax'].month - 1]} {res['tmax'].year}). Quelle coppie sono "
        f"rimaste aperte in perdita: delle {a_best.aperte_fine:.0f} coppie aperte alla fine, "
        f"{a_best.aperte_fine_buy:.0f} sono nate da un buy. Il trend dava ragione ai buy; la copertura li ha girati "
        "contro il trend.",
        f"- **B, con lo stop sulla copertura: perde meno, ma perde sempre.** La migliore nel 2021-2023 è "
        f"{_sez(b_best.name)}: {_tre(b_best)}. Rispetto a uno stop semplice alla stessa soglia fa meglio in tutti e "
        f"tre i periodi in {meglio} {'caso' if meglio == 1 else 'casi'} su {2 * len(SOGLIE)} e peggio in tutti e "
        f"tre in {peggio}. Ogni volta che il "
        "prezzo torna indietro la copertura si chiude in perdita, e si riapre se il prezzo riscende: con la soglia "
        f"a {SOGLIE[0]} pip e la direzione casuale si aprono in media "
        f"{_n(tab.loc[nome_regola('casuale', 3, SOGLIE[0]), 'coperture_anno_test'], sign=False)} coperture l'anno.",
        "",
        "![Le curve](copertura.png)",
        "",
        "## Tutte le regole",
        "",
        "Risultati in $. Le operazioni sono contate nel periodo in cui si aprono, con le loro coperture; quelle "
        "ancora aperte alla fine dei dati sono valutate all'ultimo prezzo. Vincenti, in pareggio, media perdenti, "
        "coperture e calo massimo: 2024-2026. Conto più basso: il punto più basso del conto in tutto il periodo "
        "(direzione casuale: la sequenza peggiore). Lotti con 0,01 lotti per operazione.",
        "",
        "| Regola | 2021-2023 | 2024-2026 | XAUUSDT | Vincenti | In pareggio | Media perdenti | Coperture l'anno | "
        "Calo massimo del conto | Conto più basso | Posizioni aperte insieme (max) | Lotti aperti insieme (max) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, r in tab.iterrows():
        lines.append(f"| {name} | {_n(r.tot_dev)} | {_n(r.tot_test)} | {_n(r.tot_xau)} | {_p(r.vinte_test)} | "
                     f"{_p(r.pari_test)} | {_n(r.media_perse_test, 2)} | {_n(r.coperture_anno_test, sign=False)} | "
                     f"{_n(r.calo_test)} | {_n(r.conto_min)} | {r.max_aperte:.0f} | "
                     f"{_n(r.max_lotti, 2, sign=False)} |")
    lines += ["", "## Scelta sul 2021-2023 e verifica", ""]
    for d in DIREZIONI:
        r = ch[d]
        passa = r.tot_dev > 0 and r.tot_test > 0 and r.tot_xau > 0
        lines.append(f"- **{DIREZIONI[d]}:** la copertura migliore nel 2021-2023 è {_sez(_breve(r.name))} "
                     f"({_n(r.tot_dev)} $" + (", comunque in perdita" if r.tot_dev < 0 else "") + "). Verifica: "
                     f"{_n(r.tot_test)} $ nel 2024-2026 e {_n(r.tot_xau)} $ su XAUUSDT. "
                     + ("**Supera la verifica.**" if passa else "**Non funziona.**"))
    lines += [
        "",
        "## Anno per anno",
        "",
        "| Regola | " + " | ".join(str(x) for x in anni) + " |",
        "|---|" + "---:|" * len(anni),
    ]
    for name, r in yr.iterrows():
        lines.append(f"| {name} | " + " | ".join(_n(v) for v in r.to_numpy()) + " |")
    lines += [
        "",
        "## Cosa significa",
        "",
        "- **Un'operazione in perdita non si ripara aprendone altre.** Ogni operazione nuova è una scommessa nuova "
        "sulla direzione del prezzo. La copertura doppia scommette che il prezzo continui a scendere (o a salire) "
        "proprio quando, nella maggior parte dei casi, torna indietro.",
        f"- **Sposta il problema, non lo toglie.** Senza copertura restano bloccate le operazioni contro il "
        f"movimento grande; con la copertura restano bloccate le coppie girate contro il movimento grande. Solo a "
        f"favore del trend, senza copertura: {_n(yb.get(2023, np.nan))} $ nel 2023 e {_n(yb.get(2024, np.nan))} $ "
        f"nel 2024; con la copertura a {a_best.D:.0f} pip: {_n(ya.get(2023, np.nan))} $ nel 2023 e "
        f"{_n(ya.get(2024, np.nan))} $ nel 2024. La perdita si è spostata di un anno ed è cresciuta.",
        f"- **Con la copertura il conto vero salterebbe prima.** Le posizioni aperte arrivano fino a "
        f"{a_all.max_aperte.max():.0f} e i lotti fino a {_n(a_all.max_lotti.max(), 2, sign=False)} con 0,01 lotti per "
        "operazione: servirebbe molto margine, e lo swap (qui non contato) si paga su tre volte i lotti.",
        "- **Le coperture a lotti sempre più grandi** (zone recovery) sono già state provate: guadagnano solo "
        "quando il prezzo corre e chiedono molto capitale (`results/recovery.md`).",
        "- **Quello che resta:** la perdita si può solo limitare (stop, blocco giornaliero, poche operazioni aperte) "
        "e il guadagno deve venire dalla direzione giusta. Il prossimo passo resta la prova sui 16 simboli con i dati "
        "e i costi veri del broker.",
        "",
        "## Dettagli",
        "",
        f"- Periodo: dal {res['start']:%d/%m/%Y} (serve un anno di storia per il segnale del trend) al "
        f"{res['last']:%d/%m/%Y}. 2021-2023 = {_n(span['dev'], 1, sign=False)} anni, 2024-2026 = "
        f"{_n(span['test'], 1, sign=False)} anni, XAUUSDT = {_n(span['xau'], 1, sign=False)} anni. L'oro è passato "
        f"da {_n(p0, sign=False)} a {_n(p1, sign=False)} $, con un massimo di oltre 5.500 $ a gennaio 2026.",
        "- Un'operazione da 0,01 lotti all'inizio di ogni ora di mercato, target 12 pip (1,20 $), costo 0,20 $: la "
        "vincita netta è 1,00 $. La copertura è da 0,02 lotti e costa 0,40 $.",
        "- Pareggio della coppia: la somma delle due posizioni aperte, costi compresi, torna a zero. Nella versione B "
        "le coperture chiuse prima in perdita non contano per il pareggio: sono già perse.",
        "- Target, soglie, stop e pareggi eseguiti al loro livello; nei salti di prezzo al primo prezzo disponibile.",
        "- Trend: media dei segni dei rendimenti a 20, 60, 120 e 250 giorni, con le chiusure fino al giorno prima. "
        "Con il segnale a zero non si entra.",
        f"- Direzione casuale: le stesse {res['n_seq']} sequenze dello studio del blocco (seme {SEED}). Senza "
        "copertura i risultati sono identici a quelli del blocco senza blocco.",
        "- Swap esclusi: con la copertura aperta si pagherebbe su 0,03 lotti invece di 0,01. Prima del 15/12/2025 "
        "il prezzo è quello di PAXG (vedi `results/ingressi.md`).",
    ]
    return "\n".join(lines) + "\n"


def main(g: dict | None = None) -> dict:
    if g is None:
        g = load_gold()
    res = analyse(g)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "copertura.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "copertura.png")
    cols = ["tot_dev", "tot_test", "tot_xau", "vinte_test", "pari_test", "coperte_test", "coperture_anno_test",
            "calo_test", "conto_min", "max_aperte"]
    with pd.option_context("display.width", 220, "display.max_columns", 20, "display.max_colwidth", 70):
        print(res["tab"][cols].round(2))
    return res
