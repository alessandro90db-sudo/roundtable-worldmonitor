"""Operazioni di più giorni su 42 mercati dal 2007: tante idee, poi la gestione aggressiva.

Seconda parte della fabbrica di strategie (research/fabbrica.py, dentro la giornata): qui le operazioni durano da 1 a
10 giorni e la storia è lunga (dal 2007 al 2026).

Dati: barre da 1 ora dei mercati del broker (mt5/EsportaDati.mq5 con periodo H1, cartella indicata da MT5_H1: i file
non sono nell'archivio pubblico). Si escludono i CFD sui future (al cambio di contratto il prezzo salta): restano
indici a pronti, valute, metalli, petrolio e fondi sui titoli di stato. Costi dal file info: lo spread medio dei tick
dell'ora di ingresso (andata e ritorno) e gli swap di oggi per ogni notte (tripli nel giorno indicato dal broker).

Regole fissate PRIMA di guardare i risultati.

A. Segnale alla chiusura del giorno del server; ingresso alla prima barra dalle 02:00 del server del giorno dopo
   (dopo il cambio di giornata, quando lo spread è di nuovo normale; per i mercati che aprono più tardi, alla loro
   apertura); un'operazione per segnale (possono sovrapporsi).
   1. IBS (dove chiude il giorno tra minimo e massimo): sotto 0,2 buy, sopra 0,8 sell;
   2. RSI a 2 giorni: sotto 10 buy, sopra 90 sell;
   3. tre chiusure di fila in discesa: buy; in salita: sell;
   4. chiusura al massimo (o al minimo) degli ultimi 10, 20 o 55 giorni: a favore o contro;
   5. giorno forte (chiusura meno apertura oltre 1 escursione media): a favore o contro;
   6. giorno della settimana: buy o sell il lunedì, martedì, ... venerdì;
   7. fine mese: buy il penultimo giorno di borsa del mese;
   IBS e RSI anche "solo buy sopra la media di 200 giorni" (come Connors); le regole 1-5 con entrambi i lati, solo
   buy o solo sell.
B. Uscite: alla stessa barra dopo 1, 2, 3, 5 o 10 giorni di borsa; stop a 0,5, 1 o 2 volte l'escursione media giornaliera (massimo
   meno minimo) dei 20 giorni prima; target nessuno, 1 o 2 volte lo stop. Dentro le barre da 1 ora il prezzo fa
   apertura, minimo, massimo, chiusura (in salita) o apertura, massimo, minimo, chiusura (in discesa); salti oltre lo
   stop: si esce all'apertura.
C. Per ogni idea (mercato + regola) l'uscita con la t più alta nel 2007-2017 (almeno 60 operazioni); poi la stessa
   variante nel 2018-2026. Passa se nel 2018-2026: almeno 30 operazioni, t ≥ 2, guadagno in almeno 6 anni su 9,
   guadagno anche con spread doppio e swap negativo doppio.
D. Gestione aggressiva come nella fabbrica: rischio fisso dell'1-75% del conto a operazione, interesse composto,
   leva massima 1:1000, partenza 100 €; le operazioni aperte insieme si sommano (il lotto si calcola sul conto
   all'ingresso).

    MT5_H1=/percorso/dei/file FABBRICA_CACHE=/cartella/di/lavoro python -m research.giorni
"""
from __future__ import annotations

import math
import os
import pickle
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from research import fabbrica as fb
from research.mt5data import leggi_info, leggi_simbolo
from research.simboli import Spec, specifiche

RADICE = Path(__file__).resolve().parents[1]
RESULTS = RADICE / "results"
FINE_SVILUPPO = 2017
ANNI_VERIFICA = tuple(range(2018, 2027))
MIN_ANNI_POSITIVI = 6
ORA_INGRESSO = 2 * 60
TENUTE = (1, 2, 3, 5, 10)
STOP_V = (0.5, 1.0, 2.0)
TARGET = (0, 1, 2)
ROTTURE = (10, 20, 55)
MIN_OP = 60
MIN_OP_VERIFICA = 30
T_PASSA = 2.0


def cartella_h1() -> Path:
    return Path(os.environ.get("MT5_H1", RADICE / "data" / "raw" / "mt5_h1"))


def mercati(info: dict) -> list[str]:
    """I mercati a pronti (niente CFD sui future)."""
    return sorted(n for n, s in specifiche(info).items() if not s.future)


def carica(nome: str, d: Path, cache: Path | None = None) -> tuple[fb.Dati, Spec]:
    spec = specifiche(leggi_info(d))[nome]
    f = cache / f"h1_{nome}.npz" if cache is not None else None
    if f is not None and f.exists():
        z = np.load(f)
        t, o, h, l, c, point = z["t"], z["o"], z["h"], z["l"], z["c"], float(z["point"])
    else:
        se = leggi_simbolo(d, nome, "H1")
        b = se.barre
        b = b[(pd.DatetimeIndex(b.index).dayofweek < 5) & (b["o"] > 0) & (b["c"] > 0)]
        t = b.index.values.astype("datetime64[m]").astype(np.int64)
        o, h, l, c = (b[k].to_numpy(np.int64) for k in ("o", "h", "l", "c"))
        point = se.point
        if f is not None:
            f.parent.mkdir(parents=True, exist_ok=True)
            np.savez(f, t=t, o=o, h=h, l=l, c=c, point=point)
    return fb.costruisci(nome, point, t, o, h, l, c, spec.spread_ora, minuti_barra=60), spec


# ----------------------------------------------------------------------------- segnali giornalieri

def rsi(c: np.ndarray, n: int = 2) -> np.ndarray:
    """RSI di Wilder sulle chiusure."""
    d = np.diff(c, prepend=np.nan)
    su = pd.Series(np.where(d > 0, d, 0.0)).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
    giu = pd.Series(np.where(d < 0, -d, 0.0)).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        r = 100 - 100 / (1 + su / giu)
    r[giu == 0] = 100.0
    r[:n] = np.nan
    return r


def segnali(d: fb.Dati) -> dict[str, np.ndarray]:
    O, H, L, C = d.apertura, d.massimo, d.minimo, d.chiusura
    with np.errstate(divide="ignore", invalid="ignore"):
        ibs = np.where(H > L, (C - L) / (H - L), np.nan)
    c = pd.Series(C)
    s = {"ibs": ibs, "rsi2": rsi(C), "ma200": c.rolling(200).mean().to_numpy(),
         "giu3": ((c < c.shift(1)) & (c.shift(1) < c.shift(2)) & (c.shift(2) < c.shift(3))).to_numpy(),
         "su3": ((c > c.shift(1)) & (c.shift(1) > c.shift(2)) & (c.shift(2) > c.shift(3))).to_numpy(),
         "corpo": (C - O) / d.V}
    for N in ROTTURE:
        s[f"max{N}"] = (c >= c.rolling(N).max()).to_numpy() & c.shift(N - 1).notna().to_numpy()
        s[f"min{N}"] = (c <= c.rolling(N).min()).to_numpy() & c.shift(N - 1).notna().to_numpy()
    return s


def idee() -> list[tuple]:
    out = []
    for lato in (0, 1, -1):
        out += [("ibs", lato), ("rsi2", lato), ("serie3", lato)]
        for N in ROTTURE:
            out += [("rottura", N, 1, lato), ("rottura", N, -1, lato)]
        out += [("giorno forte", 1, lato), ("giorno forte", -1, lato)]
    out += [("ibs sopra media 200",), ("rsi2 sopra media 200",)]
    for g in range(5):
        out += [("settimana", g, 1), ("settimana", g, -1)]
    out.append(("fine mese",))
    return out


GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì")


def descrivi(idea: tuple) -> str:
    lato = {0: "", 1: ", solo buy", -1: ", solo sell"}
    k = idea[0]
    if k == "ibs":
        return f"IBS (chiusura vicino al minimo: buy, al massimo: sell){lato[idea[1]]}"
    if k == "rsi2":
        return f"RSI a 2 giorni (sotto 10 buy, sopra 90 sell){lato[idea[1]]}"
    if k == "serie3":
        return f"dopo 3 chiusure di fila contro{lato[idea[1]]}"
    if k == "rottura":
        return f"chiusura al massimo/minimo di {idea[1]} giorni, {'a favore' if idea[2] > 0 else 'contro'}{lato[idea[3]]}"
    if k == "giorno forte":
        return f"dopo un giorno forte, {'a favore' if idea[1] > 0 else 'contro'}{lato[idea[2]]}"
    if k in ("ibs sopra media 200", "rsi2 sopra media 200"):
        return f"{k.split()[0].upper()} solo buy, sopra la media di 200 giorni"
    if k == "settimana":
        return f"{'buy' if idea[2] > 0 else 'sell'} il {GIORNI[idea[1]]}"
    if k == "fine mese":
        return "buy il penultimo giorno del mese"
    return str(idea)


def direzione(idea: tuple, s: dict, d: fb.Dati) -> np.ndarray:
    """Direzione dell'operazione che entra il giorno j (segnale del giorno j-1): +1, -1 o 0."""
    k = idea[0]
    n = d.g_giorno.size
    if k in ("ibs", "rsi2", "serie3", "rottura", "giorno forte"):
        if k == "ibs":
            x = np.where(s["ibs"] < 0.2, 1, np.where(s["ibs"] > 0.8, -1, 0))
        elif k == "rsi2":
            x = np.where(s["rsi2"] < 10, 1, np.where(s["rsi2"] > 90, -1, 0))
        elif k == "serie3":
            x = np.where(s["giu3"], 1, np.where(s["su3"], -1, 0))
        elif k == "rottura":
            N, verso = idea[1], idea[2]
            x = (np.where(s[f"max{N}"], 1, 0) - np.where(s[f"min{N}"], 1, 0)) * verso
        else:
            verso = idea[1]
            x = np.where(s["corpo"] > 1.0, 1, np.where(s["corpo"] < -1.0, -1, 0)) * verso
        lato = idea[-1]
        if lato != 0:
            x = np.where(x == lato, x, 0)
    elif k in ("ibs sopra media 200", "rsi2 sopra media 200"):
        sopra = d.chiusura > s["ma200"]
        x = np.where((s["ibs"] < 0.2 if k.startswith("ibs") else s["rsi2"] < 10) & sopra, 1, 0)
    elif k == "settimana":
        dow = pd.to_datetime(d.g_giorno * 86400, unit="s").dayofweek.to_numpy()
        x = np.zeros(n, np.int64)
        x[1:] = np.where(dow[1:] == idea[1], idea[2], 0)       # già spostato: giorno di ingresso
        return x
    elif k == "fine mese":
        g = pd.to_datetime(d.g_giorno * 86400, unit="s")
        mese = (g.year * 12 + g.month).to_numpy()
        # penultimo giorno di borsa del mese: il giorno dopo è l'ultimo del mese (nell'ultimo mese dei dati non si sa)
        ultimo = np.r_[mese[1:] != mese[:-1], False]
        penultimo = np.r_[ultimo[1:], False] & ~ultimo
        x = np.zeros(n, np.int64)
        x[1:] = np.where(penultimo[1:], 1, 0)
        return x
    else:
        raise ValueError(idea)
    x = np.nan_to_num(np.asarray(x, float), nan=0.0).astype(np.int64)
    out = np.zeros(n, np.int64)
    out[1:] = x[:-1]                                           # segnale di ieri, ingresso oggi
    return out


# ----------------------------------------------------------------------------- operazioni

def swap_punti(spec: Spec, prezzo: np.ndarray, lato: np.ndarray) -> np.ndarray:
    """Swap di una notte in punti del prezzo (+ = si incassa), per buy (lato > 0) e sell."""
    v = np.where(lato > 0, spec.swap_long, spec.swap_short)
    if spec.swap_modo == 1:
        return v.astype(float)
    if spec.swap_modo in (2, 3, 4):
        return v / (spec.point * spec.contratto)
    if spec.swap_modo in (5, 6):
        return prezzo * spec.point * v / 100.0 / 360.0 / spec.point
    return np.zeros(prezzo.size)


def notti(g_in: np.ndarray, g_out: np.ndarray, triplo: int) -> np.ndarray:
    """Notti pagate tra il giorno di ingresso e quello di uscita (alle 02:00): una per ogni giorno dal lunedì al
    venerdì in [ingresso, uscita), tre nel giorno `triplo` (come in MT5: 0 = domenica, 3 = mercoledì, 5 = venerdì)."""
    if g_in.size == 0:
        return np.zeros(0)
    lo = int(min(g_in.min(), g_out.min()))
    hi = int(max(g_in.max(), g_out.max())) + 1
    wd = (np.arange(lo, hi) + 4) % 7                   # giorno della settimana come in MT5 (1/1/1970 = giovedì = 4)
    fer = ((wd >= 1) & (wd <= 5)).astype(float)
    tri = fer * (wd == triplo)
    cf = np.r_[0.0, np.cumsum(fer)]
    ct = np.r_[0.0, np.cumsum(tri)]
    a, b = g_in - lo, g_out - lo
    return (cf[b] - cf[a]) + 2 * (ct[b] - ct[a])


def piano(d: fb.Dati) -> dict:
    """Barra di ingresso (alle 02:00) per ogni giorno e, per ogni tenuta, la barra di uscita."""
    i_in = fb.barra_alle(d, ORA_INGRESSO)
    uscite = {}
    for N in TENUTE:
        u = np.full(i_in.size, -1, np.int64)
        u[:-N] = i_in[N:]
        uscite[N] = np.where((i_in >= 0) & (u > i_in), u, -1)
    return {"i_in": i_in, "uscite": uscite}


def esegui(d: fb.Dati, spec: Spec, pn: dict, d0: np.ndarray, tenuta: int, stop: float, target: float) -> dict:
    i_in = np.where((pn["uscite"][tenuta] >= 0) & (d0 != 0), pn["i_in"], -1).astype(np.int64)
    i_out = np.where(pn["uscite"][tenuta] >= 0, pn["uscite"][tenuta], 0).astype(np.int64)
    sl = stop * d.V
    sp = d.spread[np.maximum(i_in, 0)]
    sl = np.where(np.isfinite(sl) & (sl >= fb.MIN_STOP_SPREAD * sp), sl, 0.0)
    n = i_in.size
    dd, E, X, JI, JX, ES = fb.simula(d.t, d.o, d.h, d.l, d.c, i_in, i_in + 1, i_out, np.ones(n, bool), 0,
                                     d0.astype(np.int64), np.zeros(n), np.zeros(n), sl, target * sl, 0, 0)
    k = np.flatnonzero(dd != 0)
    costo = d.spread[JI[k]]
    g_in, g_out = d.t[JI[k]] // fb.MIN_GIORNO, d.t[JX[k]] // fb.MIN_GIORNO
    sw = swap_punti(spec, E[k], dd[k]) * notti(g_in, g_out, spec.swap_triplo)
    lordo = dd[k] * (X[k] - E[k])
    netto = lordo - costo + sw
    netto2 = lordo - 2 * costo + np.where(sw < 0, 2 * sw, sw)
    return {"giorno": d.g_giorno[k], "anno": d.anno[k], "t_in": d.t[JI[k]], "t_out": d.t[JX[k]], "dir": dd[k],
            "E": E[k], "X": X[k], "sl": sl[k], "costo": costo - sw, "lordo": lordo,
            "R": netto / sl[k], "R2": netto2 / sl[k], "esito": ES[k]}


def misure(op: dict) -> dict:
    R, R2, anno = op["R"], op["R2"], op["anno"]
    out = {}
    for per, m in (("s", anno <= FINE_SVILUPPO), ("v", anno > FINE_SVILUPPO)):
        x = R[m]
        out[f"n_{per}"] = int(x.size)
        out[f"media_{per}"] = float(x.mean()) if x.size else float("nan")
        out[f"t_{per}"] = fb._t(x)
        out[f"media2_{per}"] = float(R2[m].mean()) if x.size else float("nan")
        out[f"vinte_{per}"] = float((x > 0).mean()) if x.size else float("nan")
        out[f"costo_{per}"] = float((op["costo"][m] / op["sl"][m]).mean()) if x.size else float("nan")
    for y in ANNI_VERIFICA:
        out[f"r_{y}"] = float(R[anno == y].sum())
    return out


def prova_mercato(args) -> pd.DataFrame:
    nome, d_h1, cache = args
    d, spec = carica(nome, d_h1, cache)
    if d.anno.min() > FINE_SVILUPPO - 3:
        return pd.DataFrame()
    s = segnali(d)
    pn = piano(d)
    righe = []
    for idea in idee():
        d0 = direzione(idea, s, d)
        if (d0 != 0).sum() < MIN_OP:
            continue
        for N in TENUTE:
            for st in STOP_V:
                for tg in TARGET:
                    op = esegui(d, spec, pn, d0, N, st, tg)
                    if op["R"].size == 0:
                        continue
                    righe.append({"simbolo": nome, "famiglia": idea[0], "idea": idea, "tenuta": N, "stop": st,
                                  "target": tg, **misure(op)})
    return pd.DataFrame(righe)


def passa(sc: pd.DataFrame) -> pd.Series:
    anni_pos = sum((sc[f"r_{y}"] > 0).astype(int) for y in ANNI_VERIFICA)
    return ((sc["n_v"] >= MIN_OP_VERIFICA) & (sc["t_v"] >= T_PASSA) & (sc["media2_v"] > 0)
            & (anni_pos >= MIN_ANNI_POSITIVI))


def scegli(tab: pd.DataFrame) -> pd.DataFrame:
    x = tab[tab["n_s"] >= MIN_OP].copy()
    x["chiave"] = x["simbolo"] + "|" + x["idea"].map(repr)
    sc = x.sort_values("t_s", ascending=False, kind="stable").drop_duplicates("chiave").copy()
    sc["anni_positivi"] = sum((sc[f"r_{y}"] > 0).astype(int) for y in ANNI_VERIFICA)
    sc["passa"] = passa(sc)
    return sc.reset_index(drop=True)


# ----------------------------------------------------------------------------- gestione con operazioni sovrapposte

@njit(cache=True)
def cresci_insieme(t_in, t_out, u, lpf, f, leva, partenza, rovina):
    """Conto con operazioni che possono sovrapporsi: all'ingresso si rischia f del conto di quel momento (leva
    massima `leva`), all'uscita si aggiunge rischio * u. Ritorna il conto dopo ogni uscita (in ordine di uscita) e
    il calo massimo."""
    n = u.size
    ordine_in = np.argsort(t_in, kind="mergesort")
    ordine_out = np.argsort(t_out, kind="mergesort")
    rischio = np.zeros(n)
    eq = partenza
    picco = partenza
    calo = 0.0
    curva = np.empty(n)
    a = 0
    for b in range(n):
        j = ordine_out[b]
        while a < n and t_in[ordine_in[a]] < t_out[j]:
            i = ordine_in[a]
            fe = min(f, leva / lpf[i]) if lpf[i] > 0 else f
            rischio[i] = fe * eq if eq > 0 else 0.0
            a += 1
        if eq > 0:
            eq = eq + rischio[j] * u[j]
            if eq < rovina:
                eq = 0.0
            if eq > picco:
                picco = eq
            dd = 1.0 - eq / picco if picco > 0 else 1.0
            if dd > calo:
                calo = dd
        curva[b] = eq
    return curva, calo


def gestione(op: dict, nome: str, livelli: tuple = fb.RISCHI) -> dict:
    u, lpf = op["R"], op["E"] / op["sl"]
    s = op["anno"] <= FINE_SVILUPPO
    v = ~s
    righe = []
    anni_v = len(ANNI_VERIFICA) - 1 + 343 / 365.25           # dal 1/1/2018 al 9/12/2026
    for f in livelli:
        cs, ds = cresci_insieme(op["t_in"][s], op["t_out"][s], u[s], lpf[s], f, fb.LEVA, fb.PARTENZA, fb.ROVINA)
        cv, dv = cresci_insieme(op["t_in"][v], op["t_out"][v], u[v], lpf[v], f, fb.LEVA, fb.PARTENZA, fb.ROVINA)
        fin_v = cv[-1] if cv.size else fb.PARTENZA
        righe.append({"rischio": f, "fine_s": cs[-1] if cs.size else fb.PARTENZA, "calo_s": ds,
                      "fine_v": fin_v, "calo_v": dv,
                      "annuo_v": (fin_v / fb.PARTENZA) ** (1 / anni_v) - 1 if fin_v > 0 else -1.0})
    return {"nome": nome, "tab": pd.DataFrame(righe), "kelly_s": fb.kelly(u[s]), "kelly_v": fb.kelly(u[v]),
            "n_s": int(s.sum()), "n_v": int(v.sum())}


# ----------------------------------------------------------------------------- analisi e rapporto

def operazioni_di(r: pd.Series, d_h1: Path, cache: Path) -> dict:
    d, spec = carica(r["simbolo"], d_h1, cache)
    return esegui(d, spec, piano(d), direzione(r["idea"], segnali(d), d), r["tenuta"], r["stop"], r["target"])


def analyse(tab: pd.DataFrame, d_h1: Path, cache: Path) -> dict:
    sc = scegli(tab)
    migliori = sc.sort_values("t_s", ascending=False).head(10)
    passate = sc[sc["passa"]].sort_values("t_v", ascending=False)
    gest = {}
    for _, r in pd.concat([migliori.head(3), passate.head(10)]).drop_duplicates("chiave").iterrows():
        gest[r["chiave"]] = gestione(operazioni_di(r, d_h1, cache), f"{r['simbolo']}: {descrivi(r['idea'])}")
    port = None
    if len(passate) > 1:
        ops = [operazioni_di(r, d_h1, cache) for _, r in passate.iterrows()]
        tutto = {k: np.concatenate([o[k] for o in ops]) for k in ("t_in", "t_out", "R", "E", "sl", "anno")}
        port = gestione(tutto, f"tutte le {len(passate)} idee che passano insieme")
    return {"tab": tab, "scelte": sc, "migliori": migliori, "passate": passate, "gestione": gest,
            "portafoglio": port, "n_varianti": len(tab), "n_idee": len(sc),
            "n_mercati": sc["simbolo"].nunique()}


def _uscita(r: pd.Series) -> str:
    tg = "nessun target" if r["target"] == 0 else f"target {r['target']} volte lo stop"
    return (f"stop {fb._n(r['stop'], 1)} escursioni, {tg}, chiusura dopo {r['tenuta']} "
            f"{'giorno' if r['tenuta'] == 1 else 'giorni'}")


def _tab_gestione(g: dict, rischi=(0.02, 0.05, 0.20, 0.50)) -> list[str]:
    tab = g["tab"].set_index("rischio")
    L = ["| Rischio per operazione | 100 € dal 2007 a fine 2017 | 100 € dal 2018 a oggi | All'anno dal 2018 | "
         "Calo massimo dal 2018 |", "|---|---:|---:|---:|---:|"]
    for f in rischi:
        if f in tab.index:
            r = tab.loc[f]
            L.append(f"| {fb._p(f)} | {fb._euro(r['fine_s'])} | {fb._euro(r['fine_v'])} | "
                     f"{fb._p(r['annuo_v']) if r['fine_v'] > 0 else '-'} | {fb._p(r['calo_v'])} |")
    return L


def report(res: dict) -> str:
    sc, passate, migliori = res["scelte"], res["passate"], res["migliori"]
    belle = sc[sc["t_s"] >= 3]
    attese = fb.attese_per_fortuna(sc)
    L = ["# Operazioni di più giorni: tante idee su 42 mercati dal 2007\n"]
    L.append(f"Seconda parte della fabbrica di strategie: operazioni da 1 a 10 giorni, {res['n_mercati']} mercati a "
             f"pronti (indici, valute, metalli, petrolio, titoli di stato), barre da 1 ora dal 2007. Costi: spread "
             f"e swap di oggi. Regole fissate prima (in testa a `research/giorni.py`).\n")
    L.append("## In breve\n")
    L.append(f"- **Provate {fb._n(res['n_idee'])} idee ({fb._n(res['n_varianti'])} varianti)**: IBS, RSI a 2 giorni, "
             f"serie di chiusure, rotture dei massimi e minimi, giorni forti, giorni della settimana, fine mese.")
    L.append(f"- **Nel 2007-2017 sembravano ottime {fb._n(len(belle))} idee** (t di almeno 3)." +
             (f" Nel 2018-2026 le stesse fanno in media t = {fb._ft(belle['t_v'].mean())}; guadagna "
              f"{fb._p((belle['media_v'] > 0).mean())} di loro." if len(belle) else ""))
    L.append(f"- **Passano la verifica {len(passate)} idee su {fb._n(len(sc))}** (guadagno chiaro nel 2018-2026, in "
             f"almeno 6 anni su 9, anche con costi doppi). Per fortuna ne passerebbero al massimo circa "
             f"{fb._n(attese)}.\n")
    L.append("## 1. Per famiglia\n")
    fam = sc.groupby("famiglia").agg(idee=("t_s", "size"), t_s=("t_s", "mean"), t_v=("t_v", "mean"),
                                     guadagnano=("media_v", lambda x: (x > 0).mean()), passano=("passa", "sum"))
    L.append("| Famiglia | Idee | t media 2007-2017 (scelta) | t media 2018-2026 | Guadagnano nel 2018-2026 | Passano |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for k, r in fam.iterrows():
        L.append(f"| {k} | {fb._n(r['idee'])} | {fb._ft(r['t_s'])} | {fb._ft(r['t_v'])} | {fb._p(r['guadagnano'])} | "
                 f"{fb._n(r['passano'])} |")
    L.append("\n## 2. Le 10 più belle del 2007-2017\n")
    L.append("| Mercato | Idea | Uscita | Operazioni | t 2007-2017 | t 2018-2026 | Media 2018-2026 (R) |")
    L.append("|---|---|---|---:|---:|---:|---:|")
    for _, r in migliori.iterrows():
        L.append(f"| {r['simbolo']} | {descrivi(r['idea'])} | {_uscita(r)} | {fb._n(r['n_s'])} + {fb._n(r['n_v'])} | "
                 f"{fb._ft(r['t_s'])} | {fb._ft(r['t_v'])} | {fb._n(r['media_v'], 2, True)} |")
    L.append("\n## 3. Le idee che passano\n")
    if len(passate) == 0:
        L.append("Nessuna.\n")
    else:
        L.append("| Mercato | Idea | Uscita | Operazioni 2018-2026 | Vinte | Media (R) | Costi doppi (R) | t 2007-2017 | "
                 "t 2018-2026 | Anni in guadagno |")
        L.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|")
        for _, r in passate.iterrows():
            L.append(f"| {r['simbolo']} | {descrivi(r['idea'])} | {_uscita(r)} | {fb._n(r['n_v'])} | "
                     f"{fb._p(r['vinte_v'])} | {fb._n(r['media_v'], 2, True)} | {fb._n(r['media2_v'], 2, True)} | "
                     f"{fb._ft(r['t_s'])} | {fb._ft(r['t_v'])} | {r['anni_positivi']} su 9 |")
    L.append("\n## 4. Gestione aggressiva\n")
    L.append("Rischio fisso a operazione con interesse composto, leva massima 1:1000, partenza 100 €. Le operazioni "
             "aperte insieme si sommano.\n")
    for g in res["gestione"].values():
        L.append(f"**{g['nome']}** (rischio che fa crescere di più: {fb._p(g['kelly_s'], 1)} col 2007-2017, "
                 f"{fb._p(g['kelly_v'], 1)} col 2018-2026)\n")
        L += _tab_gestione(g)
        L.append("")
    if res["portafoglio"] is not None:
        g = res["portafoglio"]
        L.append(f"**{g['nome']}**\n")
        L += _tab_gestione(g)
        L.append("")
    return "\n".join(L)


def main(cache: Path | None = None, d_h1: Path | None = None, processi: int = 4) -> dict:
    cache = Path(cache or os.environ.get("FABBRICA_CACHE", RADICE / "data" / "raw" / "fabbrica"))
    d_h1 = Path(d_h1 or cartella_h1())
    f = cache / "giorni.pkl"
    if f.exists():
        tab = pd.read_pickle(f)
    else:
        nomi = mercati(leggi_info(d_h1))
        for n in nomi:
            carica(n, d_h1, cache)
        with Pool(processi) as p:
            parti = p.map(prova_mercato, [(n, d_h1, cache) for n in nomi], chunksize=1)
        tab = pd.concat([x for x in parti if len(x)], ignore_index=True)
        tab.to_pickle(f)
    res = analyse(tab, d_h1, cache)
    with open(cache / "giorni_analisi.pkl", "wb") as fh:
        pickle.dump({k: v for k, v in res.items() if k != "tab"}, fh)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "giorni.md").write_text(report(res), encoding="utf-8")
    return res


if __name__ == "__main__":
    main()
