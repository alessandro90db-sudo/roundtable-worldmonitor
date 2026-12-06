"""Le prove con le piccole senza stop e il trend (research/combinata.py), con i prelievi: all'inizio di ogni mese
si toglie dal conto una parte del guadagno. Se poi il conto salta, i soldi prelevati restano. Conta il totale:
soldi prelevati + conto alla fine.

Regole fissate PRIMA di guardare i risultati:
  - le stesse 38 prove, gli stessi tre periodi e lo stesso conto di research/combinata.py (10.000 $ all'inizio di
    ogni periodo, leva 1:100, chiusura d'ufficio sotto il 50% del margine, costi 0,20 $ per oncia, swap fuori);
  - prelievo al primo prezzo di ogni mese, con due regole:
      * tutto il guadagno: si preleva tutto quello che il conto ha sopra i 10.000 $ versati;
      * metà del guadagno: si preleva metà di quello che il conto ha sopra il livello lasciato dall'ultimo prelievo
        (all'inizio 10.000 $); l'altra metà resta nel conto e fa crescere i lotti, se crescono con il conto;
    mai più del saldo e del margine libero; per prelevare il guadagno del trend lo si incassa chiudendo e riaprendo
    la posizione (costo 0,20 $ per oncia);
  - un conto saltato si ferma lì: i soldi prelevati restano, non se ne versano altri;
  - totale = prelevato + conto alla fine, da confrontare con i 10.000 $ versati;
  - per ogni direzione delle piccole si sceglie la combinazione (piccole + trend) e la regola di prelievo con il
    totale (medio) più alto nel 2021-2023 e la si verifica negli altri due periodi. Funziona solo se il totale
    supera i 10.000 $ in tutti e tre i periodi; con la direzione casuale in tutte le 20 sequenze.

    python -m research.prelievi
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from research.blocco import N_SEQ, _n
from research.combinata import (CONTO, DIREZIONI, LOTTI, PAUSA, PERIODI, PICCOLE, contesto, nome, one_run, prove)
from research.recovery import load_gold

RESULTS = Path(__file__).resolve().parents[1] / "results"
REGOLE = {0.0: "senza prelievi", 1.0: "preleva tutto il guadagno", 0.5: "preleva metà del guadagno"}
VERDE = nome("casuale", 0, 10, False)     # le due linee del grafico di results/combinata.png che si discutono
NERA = nome("trend", 0, 10, True)
BLU, ARANCIO, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"


# ----------------------------------------------------------------------------- analisi

def analyse(g: dict, n_seq: int = N_SEQ) -> dict:
    ctx, dirs = contesto(g, n_seq)
    H = ctx["H"]
    rows, curves = [], {}
    for direzione, pausa, k, grow in prove():
        name = nome(direzione, pausa, k, grow)
        fasce = PAUSA[direzione] if (direzione is not None and pausa == 1) else (0, 0)
        seqs = dirs[direzione] if direzione is not None else [None]
        for frac in REGOLE:
            row = {"prova": name, "frac": frac, "direzione": direzione, "pausa": pausa, "k": k, "grow": grow}
            for per in PERIODI:
                runs = [one_run(g, ctx, per, d, fasce, k, grow, frac) for d in seqs]
                tot = np.array([r[1]["conto_fine"] + r[1]["prelevato"] for r in runs])
                row[f"totale_{per}"] = float(tot.mean())
                row[f"tot_min_{per}"] = float(tot.min())
                row[f"tot_max_{per}"] = float(tot.max())
                row[f"n_sopra_{per}"] = int((tot > CONTO).sum())
                row[f"n_prove_{per}"] = len(runs)
                row[f"n_saltati_{per}"] = int(sum(bool(r[1]["saltato"]) for r in runs))
                row[f"prelevato_{per}"] = float(np.mean([r[1]["prelevato"] for r in runs]))
                row[f"conto_fine_{per}"] = float(np.mean([r[1]["conto_fine"] for r in runs]))
                row[f"conto_max_{per}"] = float(np.mean([np.nanmax(r[0]) for r in runs]))
                row[f"quando_{per}"] = pd.Series([r[1]["quando"] for r in runs]).dropna().median()
                if name in (VERDE, NERA):
                    curves[(name, frac, per)] = (np.mean([r[0] for r in runs], axis=0),
                                                 np.mean([r[2] for r in runs], axis=0))
            rows.append(row)
    tab = pd.DataFrame(rows).set_index(["prova", "frac"])
    return {"tab": tab, "curves": curves, "scelta": scelta(tab), "n_seq": n_seq,
            "t_ore": {per: pd.to_datetime(g["t"][H[(H >= a) & (H < b)]], unit="ms")
                      for per, (a, b) in ctx["periodi"].items()}}


def combinazioni(tab: pd.DataFrame) -> pd.DataFrame:
    """Piccole + trend, con una regola di prelievo."""
    lv = tab.index.get_level_values("frac")
    return tab[(tab["k"] > 0) & tab["direzione"].notna() & (lv > 0)]


def scelta(tab: pd.DataFrame) -> dict[str, list]:
    """Per ogni direzione delle piccole le combinazioni e le regole di prelievo con il totale più alto nel 2021-2023
    (tutte quelle a pari merito: con il conto che non salta e i lotti che non crescono il prelievo non cambia il
    totale)."""
    c = combinazioni(tab)
    out = {}
    for d in DIREZIONI:
        v = c[c["direzione"] == d]["totale_dev"]
        out[d] = list(v.index[np.isclose(v.to_numpy(), v.max(), rtol=0.0, atol=0.01)])
    return out


def promosse(tab: pd.DataFrame) -> pd.DataFrame:
    """Le righe con il totale sopra i 10.000 $ in tutti e tre i periodi, in ogni sequenza."""
    ok = np.ones(len(tab), dtype=bool)
    for per in PERIODI:
        ok &= (tab[f"n_sopra_{per}"] == tab[f"n_prove_{per}"]).to_numpy()
    return tab[ok]


# ----------------------------------------------------------------------------- resoconto

NOMI_PER = {"dev": "2021-2023", "test": "2024-2026", "xau": "dal 15/12/2025"}
STILI = ((0.0, INK, "Senza prelievi"), (1.0, BLU, "Preleva tutto il guadagno ogni mese"),
         (0.5, ARANCIO, "Preleva metà del guadagno ogni mese"))
LINEE = {NERA: "Linea nera", VERDE: "Linea verde"}


def _tot(r: pd.Series, per: str) -> str:
    """Totale (prelevato + conto), con quanti conti sono saltati."""
    s = f"{_n(r[f'totale_{per}'], sign=False)} $"
    nq, nt = int(r[f"n_saltati_{per}"]), int(r[f"n_prove_{per}"])
    if nt > 1 and nq:
        s += f" ({nq} su {nt} saltati)"
    elif nq:
        s += f" (saltato il {r[f'quando_{per}']:%d/%m/%Y})"
    return s


def _breve(r: pd.Series) -> str:
    """Nome corto: piccole e trend, senza lotti e senza regola di prelievo."""
    return f"piccole {PICCOLE[int(r['pausa'])]} + trend x{int(r['k'])}"


def _uguali(rows: list[pd.Series], per: str) -> bool:
    v = [r[f"totale_{per}"] for r in rows]
    return max(v) - min(v) < 0.5


def _verifica(tab: pd.DataFrame, scelti: list) -> str:
    """Le scelte a pari merito sul 2021-2023 e come vanno negli altri due periodi."""
    righe = [tab.loc[i] for i in scelti]
    fissi = [r for r in righe if not r["grow"]] or righe
    combo = " e ".join(sorted({f"«{_breve(r)}»" for r in fissi}))
    s = f"{combo}: {_n(fissi[0]['totale_dev'], sign=False)} $ nel 2021-2023"
    if len(righe) > 1:
        s += ", uguale con le due regole di prelievo" + (" e con lotti fissi o che crescono" if len(fissi) < len(righe)
                                                         else "")
    s += ". Verifica"
    if len(fissi) < len(righe):
        s += " con i lotti fissi"
    s += ": " + "; ".join(f"{REGOLE[r.name[1]]} {_tot(r, 'test')} nel 2024-2026 e {_tot(r, 'xau')} dal 15/12/2025"
                          for r in fissi) + "."
    crescono = [r for r in righe if r["grow"]]
    if crescono and len(fissi) < len(righe):
        peggio = all(r[f"totale_{per}"] <= tab.loc[(r.name[0].replace(LOTTI[True], LOTTI[False]), r.name[1])]
                     [f"totale_{per}"] + 0.5 for r in crescono for per in ("test", "xau"))
        s += (" Con i lotti che crescono i totali sono uguali o più bassi." if peggio else
              " Con i lotti che crescono: " + "; ".join(f"{REGOLE[r.name[1]]} {_tot(r, 'test')} e {_tot(r, 'xau')}"
                                                       for r in crescono) + ".")
    return s


def plot(res: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    tab = res["tab"]
    fmt = FuncFormatter(lambda v, _: _n(v, sign=False))
    fig = plt.figure(figsize=(10, 9.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.2, 1.0], hspace=0.45, wspace=0.08)
    ax = fig.add_subplot(gs[0, :])
    t = res["t_ore"]["test"]
    fine = []
    for frac, col, lab in STILI:
        eq, pr = res["curves"][(NERA, frac, "test")]
        tot = eq + pr
        ax.plot(t, tot, color=col, lw=2, label=lab)
        r = tab.loc[(NERA, frac)]
        if r["n_saltati_test"]:
            i = min(int(np.searchsorted(t.values, r["quando_test"].to_datetime64())), t.size - 1)
            ax.plot([t[i]], [tot[i]], marker="X", ms=10, color=col, markeredgecolor="white", zorder=4)
        fine.append(float(tot[-1]))
    eq0 = res["curves"][(NERA, 0.0, "test")][0]
    gap = 0.045 * float(np.nanmax(eq0))                  # etichette a destra senza sovrapporsi
    pos = {}
    for v in sorted(fine):
        pos[v] = max(v, max(pos.values(), default=-np.inf) + gap)
    for v in fine:
        ax.annotate(f"{_n(v, sign=False)} \\$", (t[-1], pos[v]), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=9, color=INK)
    ip = int(np.nanargmax(eq0))
    ax.annotate(f"{_n(eq0[ip], sign=False)} \\$ il {t[ip]:%d/%m/%Y}", (t[ip], eq0[ip]), xytext=(-10, -4),
                textcoords="offset points", ha="right", va="top", fontsize=9, color=INK)
    ax.axhline(CONTO, color=INK2, lw=1, ls="--")
    ax.set_title("Linea nera, 2024-2026: soldi prelevati + soldi rimasti nel conto", loc="left", fontsize=11,
                 color=INK, pad=6)
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    ax.set_xlim(t[0], t[-1] + (t[-1] - t[0]) * 0.09)
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_formatter(fmt)
    ax.set_ylabel("\\$", color=INK2, fontsize=9)
    axb = [fig.add_subplot(gs[1, 0])]
    axb.append(fig.add_subplot(gs[1, 1], sharey=axb[0]))
    w = 0.26
    for a, name in zip(axb, (NERA, VERDE)):
        for i, (frac, col, lab) in enumerate(STILI):
            r = tab.loc[(name, frac)]
            for j, per in enumerate(PERIODI):
                v = r[f"totale_{per}"]
                x = j + (i - 1) * w
                a.bar(x, v, width=w * 0.92, color=col, label=lab if j == 0 else None)
                a.annotate(_n(v / 1000, sign=False, dec=1), (x, v), xytext=(0, 3), textcoords="offset points",
                           ha="center", va="bottom", fontsize=7.5, color=INK, zorder=5,
                           bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))
        a.axhline(CONTO, color=INK2, lw=1, ls="--", zorder=1)
        a.set_xticks(range(len(PERIODI)), [NOMI_PER[p] for p in PERIODI])
        a.set_title(f"{LINEE[name]}: totale alla fine", loc="left", fontsize=10.5, color=INK, pad=6)
    axb[1].tick_params(labelleft=False)
    axb[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: _n(v / 1000, sign=False)))
    axb[0].set_ylabel("migliaia di \\$", color=INK2, fontsize=9)
    for a in [ax] + axb:
        a.grid(axis="y", color=GRID, lw=0.8)
        a.set_axisbelow(True)
        a.spines[["top", "right", "left"]].set_visible(False)
        a.tick_params(colors=INK2, labelsize=9, length=0)
    fig.suptitle("I prelievi salvano i soldi già presi, ma non rendono buono il metodo", color=INK,
                 fontsize=12.5, x=0.02, ha="left")
    fig.text(0.02, 0.94, "Conto nuovo da 10.000 \\$ in ogni periodo (linea tratteggiata), oro, leva 1:100; X = conto "
                         "saltato: i soldi prelevati restano. Prelievo il primo di ogni mese.\nLinea nera: piccole "
                         "senza stop (solo a favore del trend) + trend x10, lotti che crescono. Linea verde: piccole "
                         "senza stop (direzione casuale)\n+ trend x10, lotti fissi, media di "
                         f"{res['n_seq']} sequenze. Costo 0,20 \\$ per 0,01 lotti; swap esclusi.",
             color=INK2, fontsize=9, ha="left", va="top")
    fig.subplots_adjust(left=0.09, right=0.97, top=0.845, bottom=0.05)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _prelievo_mancato(res: dict) -> dict:
    """Linea nera dal 15/12/2025, prelevando tutto: il massimo del conto e il conto al prelievo successivo."""
    t = res["t_ore"]["xau"]
    eq, pr = res["curves"][(NERA, 1.0, "xau")]
    ip = int(np.nanargmax(eq))
    mesi = t.year * 12 + t.month
    nuovo = np.flatnonzero(np.r_[False, np.diff(mesi) != 0])
    j = int(nuovo[nuovo > ip][0])
    return {"massimo": float(eq[ip]), "quando": t[ip], "dopo": t[j], "conto_dopo": float(eq[j] + pr[j] - pr[j - 1])}


def report(res: dict) -> str:
    tab = res["tab"]
    sc = res["scelta"]
    comb = combinazioni(tab)
    ok = promosse(comb)
    nera = {f: tab.loc[(NERA, f)] for f in REGOLE}
    verde = {f: tab.loc[(VERDE, f)] for f in REGOLE}
    t10 = {f: tab.loc[(nome(None, None, 10, False), f)] for f in REGOLE}
    t10g = {f: tab.loc[(nome(None, None, 10, True), f)] for f in REGOLE}
    tutto, meta, senza = 1.0, 0.5, 0.0
    px = _prelievo_mancato(res)
    righe = [(NERA, f) for f in REGOLE] + [(VERDE, f) for f in REGOLE]
    altre = [(nome(None, None, 10, gr), f) for gr in (False, True) for f in REGOLE]
    for d in DIREZIONI:
        altre += [i for i in sc[d] if not tab.loc[i]["grow"]]
    lines = [
        "# Prelievi ogni mese: i soldi presi restano, ma il metodo non diventa buono",
        "",
        "L'idea: nel grafico dello studio precedente (`results/combinata.png`) la linea nera guadagna tantissimo e "
        "poi perde tutto. Ma chi preleva i guadagni man mano non perde tutto: perde solo i soldi rimasti nel conto. "
        "Qui si rifanno le stesse prove con i prelievi.",
        "",
        "Regole fissate prima di guardare i risultati:",
        "",
        "- le stesse 38 prove e gli stessi tre periodi dello studio precedente: conto nuovo da 10.000 $ all'inizio "
        "di ogni periodo (2021-2023 per scegliere, 2024-2026 e XAUUSDT dal 15/12/2025 per verificare), leva 1:100, "
        "il broker chiude tutto sotto il 50% del margine;",
        "- il primo di ogni mese si preleva, con due regole:",
        "  - **preleva tutto il guadagno:** tutto quello che il conto ha sopra i 10.000 $ versati;",
        "  - **preleva metà del guadagno:** metà di quello che il conto ha guadagnato dall'ultimo prelievo; l'altra "
        "metà resta nel conto (e fa crescere i lotti, se crescono con il conto);",
        "- mai più del margine libero; per prelevare il guadagno del trend lo si incassa chiudendo e riaprendo la "
        "posizione (costo 0,20 $ per 0,01 lotti);",
        "- se il conto salta la prova finisce: i soldi prelevati restano, non si versano altri soldi;",
        "- **totale = soldi prelevati + soldi rimasti nel conto**, da confrontare con i 10.000 $ versati;",
        "- per ogni direzione delle piccole si sceglie la combinazione e la regola di prelievo con il totale più "
        "alto nel 2021-2023 e la si verifica negli altri due periodi. **Funziona solo se il totale supera i 10.000 $ "
        f"in tutti e tre i periodi** (con la direzione casuale in tutte le {res['n_seq']} sequenze).",
        "",
        "Codice: `research/prelievi.py`; i prelievi sono nella simulazione del conto di `research/combinata.py`.",
        "",
        "## Le due linee del grafico",
        "",
        "Totale alla fine di ogni periodo: soldi prelevati + soldi rimasti nel conto. Si parte ogni volta da "
        "10.000 $. Linea nera: piccole senza stop solo a favore del trend + trend x10, lotti che crescono con il "
        "conto. Linea verde: piccole senza stop con direzione casuale + trend x10, lotti fissi (media di "
        f"{res['n_seq']} sequenze).",
        "",
        "| Prova | 2021-2023 | 2024-2026 | Dal 15/12/2025 |",
        "|---|---:|---:|---:|",
    ]
    for name, f in righe:
        r = tab.loc[(name, f)]
        lines.append(f"| {LINEE[name]}, {REGOLE[f]} | {_tot(r, 'dev')} | {_tot(r, 'test')} | {_tot(r, 'xau')} |")
    dev_uguale = _uguali(list(nera.values()), "dev") and _uguali(list(verde.values()), "dev")
    lines += [
        "",
        f"- **Linea nera: nel 2024-2026 l'idea funziona.** Prelevando tutto il guadagno ogni mese si portano a casa "
        f"{_n(nera[tutto]['prelevato_test'], sign=False)} $ prima che il conto salti, il "
        f"{nera[tutto]['quando_test']:%d/%m/%Y}: totale {_n(nera[tutto]['totale_test'], sign=False)} $ invece di "
        f"{_n(nera[senza]['totale_test'], sign=False)} $. Prelevando metà: "
        f"{_n(nera[meta]['totale_test'], sign=False)} $.",
        f"- **Ma negli altri due periodi la linea nera perde.** Nel 2021-2023 il totale è "
        f"{_n(nera[senza]['totale_dev'], sign=False)} $"
        + (" con o senza prelievi: il conto non salta e i lotti non crescono, quindi prelevare sposta solo i soldi "
           "dal conto alla tasca" if _uguali(list(nera.values()), "dev") else "") +
        f". Dal 15/12/2025 il conto arriva a {_n(px['massimo'], sign=False)} $ il {px['quando']:%d/%m/%Y}, ma al "
        f"prelievo successivo ({px['dopo']:%d/%m/%Y}) è già sceso a {_n(px['conto_dopo'], sign=False)} $"
        + (": non c'è niente da prelevare" if px["conto_dopo"] <= CONTO else "") +
        f". Poi salta a marzo: {_tot(nera[tutto], 'xau')} prelevando tutto, {_tot(nera[meta], 'xau')} prelevando "
        "metà.",
        f"- **Linea verde: nel 2024-2026 saltano tutti i conti anche con i prelievi.** Metà dei conti è già saltata "
        f"il {verde[tutto]['quando_test']:%d/%m/%Y}, quando il guadagno da prelevare era ancora poco: in media si "
        f"portano a casa {_n(verde[tutto]['prelevato_test'], sign=False)} $ e il totale è "
        f"{_n(verde[tutto]['totale_test'], sign=False)} $ (prelevando tutto), "
        f"{_n(verde[meta]['totale_test'], sign=False)} $ (prelevando metà), contro "
        f"{_n(verde[senza]['totale_test'], sign=False)} $ senza prelievi. In nessuna delle {res['n_seq']} sequenze "
        "si torna a 10.000 $."
        if verde[tutto]["n_sopra_test"] == 0 and verde[meta]["n_sopra_test"] == 0 else
        f"- **Linea verde, 2024-2026:** {_tot(verde[tutto], 'test')} prelevando tutto, {_tot(verde[meta], 'test')} "
        "prelevando metà.",
    ]
    if dev_uguale:
        lines.append(f"- Nel 2021-2023 la linea verde guadagna con o senza prelievi "
                     f"({_n(verde[senza]['totale_dev'], sign=False)} $): lì non salta mai.")
    lines += [
        "",
        "## Tutte le prove",
        "",
        "| Prova | 2021-2023 | 2024-2026 | Dal 15/12/2025 |",
        "|---|---:|---:|---:|",
    ]
    marcate = {i for d in DIREZIONI for i in sc[d]}
    for i in altre:
        r = tab.loc[i]
        lab = i[0][0].upper() + i[0][1:]
        extra = " **(scelta sul 2021-2023)**" if i in marcate else ""
        lines.append(f"| {lab}, {REGOLE[i[1]]}{extra} | {_tot(r, 'dev')} | {_tot(r, 'test')} | {_tot(r, 'xau')} |")
    lines += [
        "",
        f"- **Direzione casuale.** La scelta sul 2021-2023 è {_verifica(tab, sc['casuale'])}",
        f"- **Solo a favore del trend.** La scelta sul 2021-2023 è {_verifica(tab, sc['trend'])}",
        ("- **Nessuna delle " if ok.empty else f"- **{len(ok)} delle ") + f"{len(comb)} prove** (le "
        f"{len(comb) // 2} combinazioni di piccole e trend, con le due regole di prelievo) "
        + ("ha il totale sopra i 10.000 $ in tutti e tre i periodi." if ok.empty else
           "hanno il totale sopra i 10.000 $ in tutti e tre i periodi: "
           + "; ".join(f"{a}, {REGOLE[b]}" for a, b in ok.index) + "."),
        "",
        "## Perché i prelievi cambiano poco",
        "",
        "- **Con i lotti fissi un prelievo non cambia le operazioni:** sposta i soldi dal conto alla tasca. Il totale "
        "cambia solo se il conto salta: la perdita si ferma ai soldi che sono nel conto.",
        f"- **Ma con meno soldi nel conto si salta prima.** Il trend x10 da solo, a lotti fissi, senza prelievi non "
        f"salta mai e finisce il 2024-2026 a {_n(t10[senza]['totale_test'], sign=False)} $. Prelevando tutto il "
        f"guadagno ogni mese nel conto restano sempre 10.000 $: con la discesa dell'oro di marzo 2026 il conto salta "
        f"il {t10[tutto]['quando_test']:%d/%m/%Y} e il totale scende a {_n(t10[tutto]['totale_test'], sign=False)} $."
        if t10[tutto]["n_saltati_test"] and not t10[senza]["n_saltati_test"] else
        "- Con meno soldi nel conto il conto salta prima.",
        f"- **Con i lotti che crescono, prelevare frena la crescita dei lotti:** guadagni e perdite più piccoli. "
        f"Trend x10 con lotti che crescono, 2024-2026: {_tot(t10g[senza], 'test')} senza prelievi, "
        f"{_tot(t10g[meta], 'test')} prelevando metà, {_tot(t10g[tutto], 'test')} prelevando tutto.",
        "- **I prelievi decidono quanti soldi restano a rischio, non se il metodo guadagna.** Un periodo che perde "
        "senza far saltare il conto (come il 2021-2023 per la linea nera e per il trend da solo) perde uguale anche "
        "con i prelievi. E prelevare il primo del mese prende quello che c'è quel giorno: il massimo di fine gennaio "
        "2026, per esempio, era già passato.",
        "",
        "## In breve",
        "",
        "È vero che con i prelievi non si perde tutto: si perde solo quello che è rimasto nel conto. "
        "Ma questo non rende buona l'operatività. La linea nera, che nel 2024-2026 con i prelievi finisce in "
        "guadagno, perde nel 2021-2023 e dal 15/12/2025; la linea verde nel 2024-2026 salta prima di aver guadagnato "
        "abbastanza. Nessuna combinazione regge in tutti e tre i periodi, come senza prelievi. I prelievi sono una "
        "buona abitudine per proteggere i soldi già guadagnati, ma servono su un metodo che guadagna da solo.",
        "",
        "![prelievi](prelievi.png)",
    ]
    return "\n".join(lines) + "\n"


def main(g: dict | None = None) -> dict:
    if g is None:
        g = load_gold()
    res = analyse(g)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "prelievi.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "prelievi.png")
    cols = [f"totale_{p}" for p in PERIODI] + [f"n_sopra_{p}" for p in PERIODI]
    with pd.option_context("display.width", 250, "display.max_columns", 20, "display.max_colwidth", 90,
                           "display.max_rows", 200):
        print(res["tab"][cols].round(0))
    return res


if __name__ == "__main__":
    main()
