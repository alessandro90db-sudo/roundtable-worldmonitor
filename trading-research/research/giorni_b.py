"""Giorni, parte B: le idee di più giorni su indici, oro, petrolio e platino dal 2010.

Lo studio research/giorni.py ha provato le idee di più giorni su 42 mercati, ma per indici, oro, petrolio e platino
il broker ha una sola barra al giorno fino a novembre 2018: senza la barra delle 02:00 quei mercati non avevano
operazioni nel 2007-2017 e non potevano passare (giorni.py punto E). Qui li riprendo con una regola per i giorni con
una sola barra. Dati: barre da 1 ora del broker (cartella MT5_H1: i file non sono nell'archivio pubblico).

Regole fissate PRIMA di guardare i risultati (tutto il resto come in research/giorni.py, punti A-G):
A. Mercati: i mercati a pronti di giorni.py con meno di 8 barre al giorno, in media, nel 2010-2017 (indici, oro,
   petrolio, platino), con almeno 3 anni di dati prima del 2018 (come in giorni.py).
B. Giorni con una sola barra: si entra all'apertura di quella barra (il primo prezzo del giorno) e si esce
   all'apertura dell'unica barra N giorni di borsa dopo (o della barra delle 02:00, se quel giorno ha già le barre da
   1 ora). Lo spread di quei giorni è quello di oggi della prima ora in cui il mercato è aperto. Nei giorni con le
   barre da 1 ora tutto come in giorni.py (ingresso e uscita alla prima barra dalle 02:00).
C. Dentro una barra non si sa se viene prima lo stop o il target (con una barra al giorno ancora meno): si fa
   sempre da pessimisti, in ogni barra con l'operazione aperta, se lo stop è tra il minimo e il massimo si esce allo
   stop (come research/ore.py punto D3).
D. Costi: swap del passato (giorni.py punto G); chi vende paga lo spread dell'ora di uscita (research/ore.py punto G).
E. Stesse idee e uscite di giorni.py; scelta fino al 2017 (dall'inizio dei dati: 2007 per l'oro, 2010-2012 per gli
   altri; almeno 60 operazioni), verifica sul
   2018-2026 con le stesse soglie (almeno 30 operazioni, t ≥ 2, guadagno in almeno 6 anni su 9, guadagno anche con
   spread doppio e swap negativo doppio); stessi controlli (spinta del mercato; t ≥ 1 nella scelta). Le idee che
   reggono, insieme con i pesi del paniere (research/ore.py punto I), gestite come in giorni.py punto F. L'aggiunta
   al paniere (research/portafoglio.py) viene dopo.

Aggiunto DOPO aver visto i risultati (può solo togliere idee):
F. 6 delle 9 idee che reggevano comprano petrolio, e oggi lo swap dei long del petrolio è a favore (chi tiene il
   petrolio incassa, perché i contratti dei mesi dopo costano meno). Negli anni passati è cambiato più volte (nel
   2020 chi teneva il petrolio pagava molto) e i tassi non bastano a ricostruirlo: per questo lo studio largo lascia
   fuori l'energia. Controllo: per l'energia, con gli swap a favore messi a zero, nel 2018-2026 l'idea deve avere
   ancora t ≥ 2; giudizio "swap del petrolio".

    MT5_H1=/cartella/1h FABBRICA_CACHE=/cartella/lavoro python -m research.giorni_b
"""
from __future__ import annotations

import os
import pickle
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

from research import fabbrica as fb
from research import giorni as gi
from research import largo as lg
from research import ore
from research.mt5data import leggi_info

RADICE = Path(__file__).resolve().parents[1]
RESULTS = RADICE / "results"
BARRE_MAX = 8.0
ANNI_BARRE = (2010, 2017)


# ----------------------------------------------------------------------------- mercati e operazioni

def barre_al_giorno(d: fb.Dati) -> float:
    b = pd.Series(d.g_ultimo - d.g_primo + 1).groupby(d.anno).mean()
    b = b[(b.index >= ANNI_BARRE[0]) & (b.index <= ANNI_BARRE[1])]
    return float(b.mean()) if len(b) else float("nan")


def di_parte_b(d: fb.Dati) -> bool:
    return barre_al_giorno(d) < BARRE_MAX and d.anno.min() <= gi.FINE_SVILUPPO - 3


def carica(nome: str, d_h1: Path, cache: Path | None = None) -> tuple[fb.Dati, object]:
    """Come giorni.carica, con lo spread dei giorni con una sola barra preso dalla prima ora in cui il mercato è
    aperto oggi (punto B)."""
    d, spec = gi.carica(nome, d_h1, cache)
    spread_una_barra(d, spec.spread_ora)
    return d, spec


def spread_una_barra(d: fb.Dati, spread_ora: np.ndarray) -> None:
    """Punto B: nei giorni con una sola barra lo spread è quello di oggi della prima ora in cui il mercato è aperto
    (la barra ha l'ora 00:00, dove oggi spesso il mercato è chiuso)."""
    so = np.asarray(spread_ora, float)
    aperte = np.flatnonzero(np.isfinite(so))
    if aperte.size:
        uno = d.g_ultimo == d.g_primo
        d.spread[d.g_primo[uno]] = so[aperte[0]]


def piano(d: fb.Dati) -> dict:
    """Come giorni.piano, ma nei giorni con una sola barra si entra (e si esce) all'apertura di quella barra."""
    i_in = fb.barra_alle(d, gi.ORA_INGRESSO)
    i_in = np.where((i_in < 0) & (d.g_ultimo == d.g_primo), d.g_primo, i_in).astype(np.int64)
    uscite = {}
    for N in gi.TENUTE:
        u = np.full(i_in.size, -1, np.int64)
        u[:-N] = i_in[N:]
        uscite[N] = np.where((i_in >= 0) & (u > i_in), u, -1)
    return {"i_in": i_in, "uscite": uscite}


def esegui(d: fb.Dati, spec, pn: dict, d0: np.ndarray, tenuta: int, stop: float, target: float,
           spost: np.ndarray) -> dict:
    return gi.esegui(d, spec, pn, d0, tenuta, stop, target, spost, pessimista=True, costo_uscita=True)


def prova_mercato(args) -> pd.DataFrame:
    nome, d_h1, cache = args
    d, spec = carica(nome, d_h1, cache)
    if not di_parte_b(d):
        return pd.DataFrame()
    s = gi.segnali(d)
    pn = piano(d)
    spost = gi.spostamento(d, nome, spec)
    righe = []
    for idea in gi.idee():
        d0 = gi.direzione(idea, s, d)
        if (d0 != 0).sum() < gi.MIN_OP:
            continue
        for N in gi.TENUTE:
            for st in gi.STOP_V:
                for tg in gi.TARGET:
                    op = esegui(d, spec, pn, d0, N, st, tg, spost)
                    if op["R"].size == 0:
                        continue
                    righe.append({"simbolo": nome, "famiglia": idea[0], "idea": idea, "tenuta": N, "stop": st,
                                  "target": tg, **gi.misure(op)})
    return pd.DataFrame(righe)


def classi(d_h1: Path) -> dict[str, str]:
    """La classe di ogni mercato (indici, energia, metalli, valute) dal file universo.csv dell'archivio privato."""
    for f in (Path(d_h1) / "universo.csv", Path(d_h1).parent / "universo.csv"):
        if f.exists():
            u = pd.read_csv(f, dtype=str, keep_default_na=False, comment="#", skipinitialspace=True)
            u.columns = [c.strip() for c in u.columns]
            return {r["pronti"].strip(): r["classe"].strip() for _, r in u.iterrows() if r["pronti"].strip()}
    return {}


def senza_swap_a_favore(op: dict) -> np.ndarray:
    """Punto F: gli R con gli swap a favore messi a zero (quelli a sfavore restano)."""
    return (op["lordo"] - op["costo"] - np.maximum(op["swap"], 0.0)) / op["sl"]


def giudizio(r: pd.Series) -> str:
    g = gi.giudizio(r)
    if g == "regge" and r.get("energia", False) and not r.get("t_v_senza_swap", np.nan) >= gi.T_PASSA:
        return "swap del petrolio"
    return g


def operazioni_di(r: pd.Series, d_h1: Path, cache: Path) -> dict:
    d, spec = carica(r["simbolo"], d_h1, cache)
    return esegui(d, spec, piano(d), gi.direzione(r["idea"], gi.segnali(d), d), r["tenuta"], r["stop"], r["target"],
                  gi.spostamento(d, r["simbolo"], spec))


# ----------------------------------------------------------------------------- analisi

def analyse(tab: pd.DataFrame, d_h1: Path, cache: Path) -> dict:
    sc = gi.scegli(tab)
    passate = sc[sc["passa"]].sort_values("t_v", ascending=False).copy()
    cl = classi(d_h1)
    ops = {}
    for i, r in passate.iterrows():
        d, _ = carica(r["simbolo"], d_h1, cache)
        ops[r["chiave"]] = op = operazioni_di(r, d_h1, cache)
        for k, x in gi.contro_il_mercato(r["idea"], d, op).items():
            passate.at[i, k] = x
        passate.at[i, "energia"] = cl.get(r["simbolo"]) in lg.ESCLUSE
        v = op["anno"] > gi.FINE_SVILUPPO
        passate.at[i, "t_v_senza_swap"] = fb._t(senza_swap_a_favore(op)[v])
    passate["giudizio"] = [giudizio(r) for _, r in passate.iterrows()] if len(passate) else []
    reggono = passate[passate["giudizio"] == "regge"] if len(passate) else passate
    res = {"scelte": sc, "passate": passate, "n_varianti": len(tab), "n_idee": len(sc),
           "n_mercati": sc["simbolo"].nunique(), "migliori": sc.sort_values("t_s", ascending=False).head(10),
           "attese": fb.attese_per_fortuna(sc), "nomi": gi.nomi_pubblici(d_h1), "lunghe": {},
           "ops": {k: ops[k] for k in reggono["chiave"]}}
    if len(reggono):
        res["lunghe"]["insieme"], res["n_gruppi"] = ore.insieme([ops[k] for k in reggono["chiave"]])
    return res


# ----------------------------------------------------------------------------- rapporto

def report(res: dict) -> str:
    sc, passate = res["scelte"], res["passate"]
    nm = lambda x: res["nomi"].get(x, x)
    belle = sc[sc["t_s"] >= 3]
    L = ["# Operazioni di più giorni su indici, oro, petrolio e platino\n",
         f"Le idee di `research/giorni.py` (IBS, RSI a 2 giorni, serie di chiusure, rotture, giorni forti, giorni della "
         f"settimana, fine mese) sui {res['n_mercati']} mercati che fino a novembre 2018 hanno una sola barra al "
         f"giorno: in quei giorni si entra e si esce al primo prezzo del giorno. Scelta fino al 2017, verifica sul "
         f"2018-2026. Sempre da pessimisti (se lo stop è dentro una barra, si esce allo stop), swap del passato, chi "
         f"vende paga lo spread dell'uscita. Regole fissate prima, in testa a `research/giorni_b.py`.\n",
         "## In breve\n",
         f"- **Provate {fb._n(res['n_idee'])} idee ({fb._n(res['n_varianti'])} varianti)** su {res['n_mercati']} "
         f"mercati."]
    L.append(f"- **Fino al 2017 sembravano ottime {fb._n(len(belle))} idee** (t di almeno 3)." +
             (f" Nel 2018-2026 le stesse fanno in media t = {fb._ft(belle['t_v'].mean())}; ne guadagna "
              f"{fb._art('il', (belle['media_v'] > 0).mean())}." if len(belle) else ""))
    L.append(f"- **Passano la verifica {len(passate)} idee su {fb._n(len(sc))}**; per fortuna ne passerebbero al "
             f"massimo circa {fb._n(res['attese'])}.")
    if len(passate):
        conta = passate["giudizio"].value_counts()
        L.append(f"- **Delle {len(passate)} idee che passano**: {conta.get('spinta del mercato', 0)} spinta del "
                 f"mercato, {conta.get('debole nel 2007-2017', 0)} deboli nella scelta, "
                 f"{conta.get('swap del petrolio', 0)} "
                 f"{'vive' if conta.get('swap del petrolio', 0) == 1 else 'vivono'} dello swap del petrolio di oggi "
                 f"(punto F), "
                 f"**{conta.get('regge', 0)} reggono**.")
    ins = res["lunghe"].get("insieme")
    if ins is not None:
        tab = ins["tab"].set_index("rischio")
        for f in (0.01, 0.02):
            if f in tab.index:
                r = tab.loc[f]
                L.append(f"- **Le idee che reggono, insieme ({fb._n(ins['per_anno'])} operazioni l'anno, "
                         f"{res.get('n_gruppi', '-')} gruppi di idee simili), con {fb._art('il', f)} a operazione "
                         f"(diviso nel gruppo):** anno tipico {fb._var(r['anno_tipico'])}, anno peggiore "
                         f"{fb._var(r['anno_peggiore'])}, calo massimo {fb._p(r['calo'])}.")
    L.append("")
    L.append("## 1. Per famiglia\n")
    fam = sc.groupby("famiglia").agg(idee=("t_s", "size"), t_s=("t_s", "mean"), t_v=("t_v", "mean"),
                                     guadagnano=("media_v", lambda x: (x > 0).mean()), passano=("passa", "sum"))
    L.append("| Famiglia | Idee | t media fino al 2017 (scelta) | t media 2018-2026 | Guadagnano nel 2018-2026 | Passano |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for k, r in fam.iterrows():
        L.append(f"| {k} | {fb._n(r['idee'])} | {fb._ft(r['t_s'])} | {fb._ft(r['t_v'])} | {fb._p(r['guadagnano'])} | "
                 f"{fb._n(r['passano'])} |")
    L.append("\n## 2. Le 10 più belle fino al 2017\n")
    L.append("| Mercato | Idea | Uscita | Operazioni | t fino al 2017 | t 2018-2026 | Media 2018-2026 (R) |")
    L.append("|---|---|---|---:|---:|---:|---:|")
    for _, r in res["migliori"].iterrows():
        L.append(f"| {nm(r['simbolo'])} | {gi.descrivi(r['idea'])} | {gi._uscita(r)} | {fb._n(r['n_s'])} + "
                 f"{fb._n(r['n_v'])} | {fb._ft(r['t_s'])} | {fb._ft(r['t_v'])} | {fb._n(r['media_v'], 2, True)} |")
    L.append("\n## 3. Le idee che passano\n")
    if not len(passate):
        L.append("Nessuna.\n")
    else:
        L.append("| Mercato | Idea | Uscita | Operazioni 2018-2026 | Media (R) | Costi doppi (R) | t fino al 2017 | "
                 "t 2018-2026 | Senza swap a favore | Anni in guadagno | Anni col mercato contro: in guadagno (R) | "
                 "Giudizio |")
        L.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
        for _, r in passate.iterrows():
            contro = "-"
            if gi.una_direzione(r["idea"]) != 0 and r.get("anni_contro", 0) > 0:
                contro = (f"{fb._n(r['anni_contro_positivi'])} su {fb._n(r['anni_contro'])} "
                          f"({fb._n(r['r_anni_contro'], 1, True)})")
            giud = r["giudizio"].replace("nel 2007-2017", "nella scelta")
            L.append(f"| {nm(r['simbolo'])} | {gi.descrivi(r['idea'])} | {gi._uscita(r)} | {fb._n(r['n_v'])} | "
                     f"{fb._n(r['media_v'], 2, True)} | {fb._n(r['media2_v'], 2, True)} | {fb._ft(r['t_s'])} | "
                     f"{fb._ft(r['t_v'])} | {fb._ft(r['t_v_senza_swap'])} | {r['anni_positivi']} su 9 | {contro} | "
                     f"{giud} |")
        L.append("\nSenza swap a favore: la t del 2018-2026 con gli swap che si incassano messi a zero (conta per "
                 "l'energia, punto F).\n")
    if ins is not None:
        L.append("## 4. Le idee che reggono, insieme\n")
        L.append(f"**{ins['nome']}**: {fb._n(ins['n'])} operazioni ({fb._n(ins['per_anno'])} l'anno, dal "
                 f"{ins['primo_anno']}), in media {fb._n(ins['media'], 2, True)} R, t = {fb._ft(ins['t'])}.\n")
        L += fb._tab_lunga(ins)
    return "\n".join(L) + "\n"


def plot(res: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sc = res["scelte"]
    fig, a = plt.subplots(figsize=(9, 5))
    bins = np.arange(-6, 8.01, 0.25)
    a.hist(sc["t_s"].clip(-6, 8), bins=bins, histtype="stepfilled", color=fb.ARANCIO, alpha=0.35, lw=0,
           label="fino al 2017 (scelta)")
    a.hist(sc["t_v"].clip(-6, 8), bins=bins, histtype="step", color=fb.BLU, lw=2, label="2018-2026 (stesse regole)")
    x = np.linspace(-4, 4, 200)
    a.plot(x, len(sc) * 0.25 * np.exp(-x ** 2 / 2) / np.sqrt(2 * np.pi), color=fb.INK2, lw=1.2, ls="--",
           label="solo fortuna")
    a.axvline(gi.T_PASSA, color=fb.INK2, lw=0.8)
    a.set_xlabel("t (sopra 2: guadagno chiaro)", color=fb.INK2, fontsize=9)
    a.set_ylabel("idee", color=fb.INK2, fontsize=9)
    a.legend(frameon=False, fontsize=8, loc="upper left")
    a.set_title(f"Indici, oro, petrolio, platino: {fb._n(len(sc))} idee di più giorni, {int(sc['passa'].sum())} "
                f"passano", color=fb.INK, fontsize=11.5, loc="left")
    a.grid(axis="y", color=fb.GRID, lw=0.8)
    a.set_axisbelow(True)
    a.spines[["top", "right"]].set_visible(False)
    a.tick_params(colors=fb.INK2, labelsize=8.5)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.9, bottom=0.11)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main(cache: Path | None = None, d_h1: Path | None = None, processi: int = 4) -> dict:
    cache = Path(cache or os.environ.get("FABBRICA_CACHE", RADICE / "data" / "raw" / "fabbrica"))
    d_h1 = Path(d_h1 or gi.cartella_h1())
    f = cache / "giorni_b.pkl"
    if f.exists():
        tab = pd.read_pickle(f)
    else:
        nomi = gi.mercati(leggi_info(d_h1))
        with Pool(processi) as p:
            parti = p.map(prova_mercato, [(n, d_h1, cache) for n in nomi], chunksize=1)
        tab = pd.concat([x for x in parti if len(x)], ignore_index=True)
        tab.to_pickle(f)
    res = analyse(tab, d_h1, cache)
    with open(cache / "giorni_b_analisi.pkl", "wb") as fh:
        pickle.dump(res, fh)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "giorni_b.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "giorni_b.png")
    return res


if __name__ == "__main__":
    main()
