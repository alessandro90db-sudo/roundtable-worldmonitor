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

Aggiunti DOPO la prima prova (visto solo quante idee passano, 22; possono solo togliere idee):
E. Dati: per indici, oro, petrolio e platino il broker ha una sola barra al giorno fino al 2018, quindi nel 2007-2017
   non c'è la barra delle 02:00 e nessuna operazione: la prima prova vale per le valute e l'argento. Controlli sulle
   idee che passano, in quest'ordine:
   1. spinta del mercato: le idee in una sola direzione (solo buy, solo sell, giorno della settimana, fine mese,
      sopra la media di 200 giorni) devono guadagnare, sommando gli R, negli anni 2007-2026 in cui il mercato è
      andato contro di loro;
   2. sviluppo: nel 2007-2017 la variante scelta deve avere t ≥ 1;
   giudizio: "spinta del mercato", "debole nel 2007-2017" o "regge".
F. Gestione su tutta la storia (2007-2026) delle idee che reggono, una per una e tutte insieme: rischio fisso
   dell'1-35% con le operazioni sovrapposte, anno per anno; percorsi di 15 anni fatti di anni veri estratti a caso
   (2.000 percorsi); anni per arrivare al conto che rende 2.000 € al mese con la crescita dell'anno tipico.
G. Swap del passato (aggiunto dopo i punti E-F): gli swap di oggi del broker spostati mese per mese con i tassi del
   passato (data/tassi.csv), come nello studio largo. Tutta la prova (scelta, verifica, controlli) rifatta così.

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

from data.fred import leggi as leggi_tassi
from research import fabbrica as fb
from research import largo as lg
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


def nomi_pubblici(d: Path) -> dict[str, str]:
    """Nomi dei mercati per il rapporto, dal file universo.csv dell'archivio privato (accanto ai dati o una cartella
    sopra, come per research/largo.py); senza il file restano i nomi dei file."""
    for f in (Path(d) / "universo.csv", Path(d).parent / "universo.csv"):
        if f.exists():
            u = pd.read_csv(f, dtype=str, keep_default_na=False, comment="#", skipinitialspace=True)
            u.columns = [c.strip() for c in u.columns]
            return {r["pronti"].strip(): r["mercato"].strip() for _, r in u.iterrows() if r["pronti"].strip()}
    return {}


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


def spostamento(d: fb.Dati, nome: str, spec: Spec, tassi: pd.DataFrame | None = None) -> np.ndarray:
    """Per ogni giorno: di quanto lo swap dei long (frazione annua del prezzo) era diverso da quello di oggi, con i
    tassi del mese (data/tassi.csv, come research/largo.py punto 6); per gli short il contrario. Valute: differenza dei
    tassi delle due valute; argento e altri: tasso della valuta del contratto. Senza il tasso: 0 (swap di oggi)."""
    tassi = leggi_tassi() if tassi is None else tassi
    mesi_g = pd.to_datetime(d.g_giorno * 86400, unit="s").to_period("M")
    mesi = pd.period_range(mesi_g.min(), mesi_g.max(), freq="M")
    valute = len(nome) == 6 and nome[3:] == spec.valuta and not nome.startswith(("XA", "XP"))
    dl = lg.spostamento("valute" if valute else "metalli", False, spec.valuta, nome[:3], tassi, mesi, mesi[-1])
    return pd.Series(dl, index=mesi).reindex(mesi_g).to_numpy(float)


def esegui(d: fb.Dati, spec: Spec, pn: dict, d0: np.ndarray, tenuta: int, stop: float, target: float,
           spost: np.ndarray | None = None, pessimista: bool = False, costo_uscita: bool = False) -> dict:
    """Le operazioni di una variante. `spost`: lo spostamento dello swap giorno per giorno (swap del passato); senza,
    gli swap di oggi per tutti gli anni. `pessimista` e `costo_uscita`: come in fabbrica.simula e fabbrica.esegui."""
    i_in = np.where((pn["uscite"][tenuta] >= 0) & (d0 != 0), pn["i_in"], -1).astype(np.int64)
    i_out = np.where(pn["uscite"][tenuta] >= 0, pn["uscite"][tenuta], 0).astype(np.int64)
    sl = stop * d.V
    sp = d.spread[np.maximum(i_in, 0)]
    sl = np.where(np.isfinite(sl) & (sl >= fb.MIN_STOP_SPREAD * sp), sl, 0.0)
    n = i_in.size
    dd, E, X, JI, JX, ES = fb.simula(d.t, d.o, d.h, d.l, d.c, i_in, i_in + 1, i_out, np.ones(n, bool), 0,
                                     d0.astype(np.int64), np.zeros(n), np.zeros(n), sl, target * sl, 0, 0, pessimista)
    k = np.flatnonzero(dd != 0)
    costo = np.where(dd[k] < 0, d.spread[JX[k]], d.spread[JI[k]]) if costo_uscita else d.spread[JI[k]]
    g_in, g_out = d.t[JI[k]] // fb.MIN_GIORNO, d.t[JX[k]] // fb.MIN_GIORNO
    nn = notti(g_in, g_out, spec.swap_triplo)
    sw = swap_punti(spec, E[k], dd[k]) * nn
    if spost is not None:
        sw = sw + dd[k] * spost[np.searchsorted(d.g_giorno, g_in)] * E[k] / 365.0 * nn
    lordo = dd[k] * (X[k] - E[k])
    netto = lordo - costo + sw
    netto2 = lordo - 2 * costo + np.where(sw < 0, 2 * sw, sw)
    return {"giorno": d.g_giorno[k], "anno": d.anno[k], "t_in": d.t[JI[k]], "t_out": d.t[JX[k]], "dir": dd[k],
            "E": E[k], "X": X[k], "sl": sl[k], "costo": costo - sw, "lordo": lordo, "swap": sw,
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
    nome, d_h1, cache, storici = (*args, False)[:4]
    d, spec = carica(nome, d_h1, cache)
    if d.anno.min() > FINE_SVILUPPO - 3:
        return pd.DataFrame()
    s = segnali(d)
    pn = piano(d)
    spost = spostamento(d, nome, spec) if storici else None
    righe = []
    for idea in idee():
        d0 = direzione(idea, s, d)
        if (d0 != 0).sum() < MIN_OP:
            continue
        for N in TENUTE:
            for st in STOP_V:
                for tg in TARGET:
                    op = esegui(d, spec, pn, d0, N, st, tg, spost)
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
        while a < n and t_in[ordine_in[a]] <= t_out[j]:        # anche chi entra ed esce nella stessa barra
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

def operazioni_di(r: pd.Series, d_h1: Path, cache: Path, storici: bool = False, pessimista: bool = False,
                  costo_uscita: bool = False) -> dict:
    d, spec = carica(r["simbolo"], d_h1, cache)
    spost = spostamento(d, r["simbolo"], spec) if storici else None
    return esegui(d, spec, piano(d), direzione(r["idea"], segnali(d), d), r["tenuta"], r["stop"], r["target"], spost,
                  pessimista, costo_uscita)


# ----------------------------------------------------------------------------- controlli (punto E)

T_SVILUPPO_MIN = 1.0
GIUDIZI = ("regge", "debole nel 2007-2017", "spinta del mercato")


def una_direzione(idea: tuple) -> int:
    """+1 se l'idea compra sempre, -1 se vende sempre, 0 se va nei due versi."""
    k = idea[0]
    if k in ("ibs", "rsi2", "serie3", "rottura", "giorno forte"):
        return int(idea[-1])
    if k in ("ibs sopra media 200", "rsi2 sopra media 200", "fine mese"):
        return 1
    if k == "settimana":
        return int(idea[2])
    return 0


def contro_il_mercato(idea: tuple, d: fb.Dati, op: dict) -> dict:
    """Per le idee in una sola direzione: il guadagno (somma degli R) negli anni in cui il mercato è andato contro."""
    verso = una_direzione(idea)
    per_anno = pd.Series(op["R"]).groupby(op["anno"]).sum()
    mov = fb.movimento_annuo(d)
    contro = [y for y in per_anno.index if verso != 0 and np.sign(mov.get(y, 0.0)) == -verso]
    return {"anni_contro": len(contro), "anni_contro_positivi": int((per_anno[contro] > 0).sum()) if contro else 0,
            "r_anni_contro": float(per_anno[contro].sum()) if contro else float("nan")}


def giudizio(r: pd.Series) -> str:
    if una_direzione(r["idea"]) != 0 and not r.get("r_anni_contro", np.nan) > 0:
        return "spinta del mercato"
    if not r["t_s"] >= T_SVILUPPO_MIN:
        return "debole nel 2007-2017"
    return "regge"


# ----------------------------------------------------------------------------- gestione su tutta la storia (punto F)

RISCHI_LUNGA = (0.01, 0.02, 0.05, 0.10, 0.20, 0.35)


def fattori_annui(op: dict, f: float) -> pd.Series:
    """Per ogni anno (dell'ingresso) quante volte cresce un conto che parte da 100 € all'inizio dell'anno, con le
    operazioni di quell'anno sovrapposte come nella realtà (0 = azzerato)."""
    out = {}
    for y in np.unique(op["anno"]):
        m = op["anno"] == y
        c, _ = cresci_insieme(op["t_in"][m], op["t_out"][m], op["R"][m], op["E"][m] / op["sl"][m], f, fb.LEVA,
                              fb.PARTENZA, fb.ROVINA)
        out[int(y)] = (c[-1] if c.size else fb.PARTENZA) / fb.PARTENZA
    return pd.Series(out)


def gestione_lunga(op: dict, nome: str, livelli: tuple = RISCHI_LUNGA, anni: int = fb.ANNI_PERCORSO,
                   n: int = fb.N_ANNI_SIM, seme: int = fb.SEME) -> dict:
    """Come fabbrica.gestione_lunga, ma con le operazioni sovrapposte: il conto da 100 € in ordine vero e percorsi di
    `anni` anni fatti di anni veri estratti a caso."""
    ordine = np.argsort(op["t_out"], kind="stable")
    rng = np.random.default_rng(seme)
    righe, curve = [], {}
    for f in livelli:
        cur, calo = cresci_insieme(op["t_in"], op["t_out"], op["R"], op["E"] / op["sl"], f, fb.LEVA, fb.PARTENZA,
                                   fb.ROVINA)
        fa = fattori_annui(op, f)
        k = rng.integers(0, fa.size, (n, anni))
        fine_anno = fb.PARTENZA * np.cumprod(fa.to_numpy()[k], axis=1)
        fine_anno = np.where(np.minimum.accumulate(fine_anno, axis=1) < fb.ROVINA, 0.0, fine_anno)
        tipico = float(fa.median())
        meta, anni_med, quota = fb.anni_per_stipendio(fine_anno, tipico)
        righe.append({"rischio": f, "fine": float(cur[-1]) if cur.size else fb.PARTENZA, "calo": float(calo),
                      "anno_peggiore": float(fa.min()), "anno_migliore": float(fa.max()), "anno_tipico": tipico,
                      "anni_in_perdita": int((fa < 1).sum()), "anni": int(fa.size),
                      "dopo_1": float(np.median(fine_anno[:, 0])), "dopo_3": float(np.median(fine_anno[:, 2])),
                      "dopo_5": float(np.median(fine_anno[:, 4])),
                      "dopo_5_p10": float(np.percentile(fine_anno[:, 4], 10)),
                      "azzerati": float((fine_anno[:, -1] <= 0).mean()), "meta": meta, "anni_stipendio": anni_med,
                      "quota_stipendio": quota})
        curve[f] = pd.Series(cur, index=pd.to_datetime(op["t_out"][ordine] * 60, unit="s"))
    u = op["R"]
    durata = max((op["t_out"].max() - op["t_in"].min()) / fb.MIN_GIORNO / 365.25, 1.0)
    return {"nome": nome, "tab": pd.DataFrame(righe), "kelly": fb.kelly(u), "per_anno": int(round(u.size / durata)),
            "primo_anno": int(op["anno"].min()), "ultimo_anno": int(op["anno"].max()), "n": int(u.size),
            "media": float(u.mean()), "t": fb._t(u), "curve": curve}


def unisci(ops: list[dict]) -> dict:
    chiavi = ("giorno", "anno", "t_in", "t_out", "R", "R2", "E", "sl")
    tutto = {k: np.concatenate([o[k] for o in ops]) for k in chiavi}
    ordine = np.argsort(tutto["t_in"], kind="stable")
    return {k: v[ordine] for k, v in tutto.items()}


def analyse(tab: pd.DataFrame, d_h1: Path, cache: Path, storici: bool = False) -> dict:
    sc = scegli(tab)
    migliori = sc.sort_values("t_s", ascending=False).head(10)
    passate = sc[sc["passa"]].sort_values("t_v", ascending=False)
    gest = {}
    for _, r in pd.concat([migliori.head(3), passate.head(10)]).drop_duplicates("chiave").iterrows():
        nome = nomi_pubblici(d_h1).get(r["simbolo"], r["simbolo"])
        gest[r["chiave"]] = gestione(operazioni_di(r, d_h1, cache, storici), f"{nome}: {descrivi(r['idea'])}")
    port = None
    if len(passate) > 1:
        ops = [operazioni_di(r, d_h1, cache, storici) for _, r in passate.iterrows()]
        tutto = {k: np.concatenate([o[k] for o in ops]) for k in ("t_in", "t_out", "R", "E", "sl", "anno")}
        port = gestione(tutto, f"tutte le {len(passate)} idee che passano insieme")
    passate = passate.copy()
    ops = {}
    for i, r in passate.iterrows():
        d, spec = carica(r["simbolo"], d_h1, cache)
        spost = spostamento(d, r["simbolo"], spec) if storici else None
        ops[r["chiave"]] = op = esegui(d, spec, piano(d), direzione(r["idea"], segnali(d), d), r["tenuta"], r["stop"],
                                      r["target"], spost)
        for k, x in contro_il_mercato(r["idea"], d, op).items():
            passate.at[i, k] = x
    passate["giudizio"] = [giudizio(r) for _, r in passate.iterrows()] if len(passate) else []
    lunghe = {}
    reggono = passate[passate["giudizio"] == "regge"] if len(passate) else passate
    nomi = nomi_pubblici(d_h1)
    for _, r in reggono.iterrows():
        lunghe[r["chiave"]] = gestione_lunga(ops[r["chiave"]], f"{nomi.get(r['simbolo'], r['simbolo'])}: "
                                                               f"{descrivi(r['idea'])}")
    if len(reggono) > 1:
        lunghe["insieme"] = gestione_lunga(unisci([ops[k] for k in reggono["chiave"]]),
                                           f"le {len(reggono)} idee che reggono, insieme")
    return {"tab": tab, "scelte": sc, "migliori": migliori, "passate": passate, "gestione": gest,
            "portafoglio": port, "lunghe": lunghe, "n_varianti": len(tab), "n_idee": len(sc),
            "n_mercati": sc["simbolo"].nunique(), "nomi": nomi}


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
    nomi = res.get("nomi", {})
    nm = lambda x: nomi.get(x, x)
    belle = sc[sc["t_s"] >= 3]
    attese = fb.attese_per_fortuna(sc)
    L = ["# Operazioni di più giorni: tante idee sulle valute dal 2007\n"]
    L.append(f"Seconda parte della fabbrica di strategie: operazioni da 1 a 10 giorni sui 42 mercati a pronti del "
             f"broker, barre da 1 ora dal 2007. Per indici, oro, petrolio e platino però il broker ha una sola barra "
             f"al giorno fino al 2018: senza la barra delle 02:00 non c'è nessuna operazione nel 2007-2017. Restano "
             f"{res['n_mercati']} mercati con 20 anni di barre da 1 ora: le valute e l'argento. Costi: spread e swap "
             f"di oggi. Regole fissate prima (in testa a `research/giorni.py`); i controlli dei punti E e F sono "
             f"stati aggiunti dopo aver visto quante idee passano, e possono solo togliere idee.\n")
    L.append("## In breve\n")
    L.append(f"- **Provate {fb._n(res['n_idee'])} idee ({fb._n(res['n_varianti'])} varianti)**: IBS, RSI a 2 giorni, "
             f"serie di chiusure, rotture dei massimi e minimi, giorni forti, giorni della settimana, fine mese.")
    L.append(f"- **Nel 2007-2017 sembravano ottime {fb._n(len(belle))} idee** (t di almeno 3)." +
             (f" Nel 2018-2026 le stesse fanno in media t = {fb._ft(belle['t_v'].mean())}; ne guadagna "
              f"{fb._art('il', (belle['media_v'] > 0).mean())}." if len(belle) else ""))
    L.append(f"- **Passano la verifica {len(passate)} idee su {fb._n(len(sc))}** (guadagno chiaro nel 2018-2026, in "
             f"almeno 6 anni su 9, anche con costi doppi). Per fortuna ne passerebbero al massimo circa "
             f"{fb._n(attese)}.")
    if "giudizio" in passate:
        conta = passate["giudizio"].value_counts()
        L.append(f"- **Delle {len(passate)} idee che passano, {conta.get('spinta del mercato', 0)} sono solo la spinta "
                 f"del mercato** (comprano o vendono sempre e perdono negli anni in cui il mercato va contro), "
                 f"{conta.get('debole nel 2007-2017', 0)} erano deboli nel 2007-2017 e "
                 f"**{conta.get('regge', 0)} reggono**.")
    ins = res.get("lunghe", {}).get("insieme")
    if ins is not None:
        tab = ins["tab"].set_index("rischio")
        for f in (0.01, 0.02):
            if f in tab.index:
                r = tab.loc[f]
                L.append(f"- **Le idee che reggono, tutte insieme ({fb._n(ins['per_anno'])} operazioni l'anno), "
                         f"con {fb._art('il', f)} a operazione:** anno tipico {fb._var(r['anno_tipico'])}, anno "
                         f"peggiore {fb._var(r['anno_peggiore'])}, calo massimo {fb._p(r['calo'])}; 2.000 € al mese "
                         f"in {fb._anni(r['anni_stipendio'])} anni.")
    st = res.get("storici")
    if st and "giudizio" in st["passate"]:
        cs = st["passate"]["giudizio"].value_counts()
        riga = (f"- **Con gli swap del passato** (tassi di allora, punto 6) passano {len(st['passate'])} idee e ne "
                f"reggono {cs.get('regge', 0)}")
        g = st.get("lunghe", {}).get("insieme")
        if g is not None and 0.02 in set(g["tab"]["rischio"]):
            r = g["tab"].set_index("rischio").loc[0.02]
            riga += (f"; insieme, con il 2% a operazione: anno tipico {fb._var(r['anno_tipico'])}, anno peggiore "
                     f"{fb._var(r['anno_peggiore'])}, calo massimo {fb._p(r['calo'])}; 2.000 € al mese in "
                     f"{fb._anni(r['anni_stipendio'])} anni")
        L.append(riga + ".")
    L.append("")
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
        L.append(f"| {nm(r['simbolo'])} | {descrivi(r['idea'])} | {_uscita(r)} | {fb._n(r['n_s'])} + {fb._n(r['n_v'])} | "
                 f"{fb._ft(r['t_s'])} | {fb._ft(r['t_v'])} | {fb._n(r['media_v'], 2, True)} |")
    L.append("\n## 3. Le idee che passano\n")
    if len(passate) == 0:
        L.append("Nessuna.\n")
    else:
        L.append("| Mercato | Idea | Uscita | Operazioni 2018-2026 | Vinte | Media (R) | Costi doppi (R) | t 2007-2017 | "
                 "t 2018-2026 | Anni in guadagno | Anni col mercato contro: in guadagno (R) | Giudizio |")
        L.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
        for _, r in passate.iterrows():
            contro = "-"
            if una_direzione(r["idea"]) != 0 and r.get("anni_contro", 0) > 0:
                contro = (f"{fb._n(r['anni_contro_positivi'])} su {fb._n(r['anni_contro'])} "
                          f"({fb._n(r['r_anni_contro'], 1, True)})")
            L.append(f"| {nm(r['simbolo'])} | {descrivi(r['idea'])} | {_uscita(r)} | {fb._n(r['n_v'])} | "
                     f"{fb._p(r['vinte_v'])} | {fb._n(r['media_v'], 2, True)} | {fb._n(r['media2_v'], 2, True)} | "
                     f"{fb._ft(r['t_s'])} | {fb._ft(r['t_v'])} | {r['anni_positivi']} su 9 | {contro} | "
                     f"{r.get('giudizio', '')} |")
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
    lunghe = res.get("lunghe", {})
    if lunghe:
        L.append("## 5. Le idee che reggono, su tutta la storia (2007-2026)\n")
        L.append("Rischio fisso a operazione, operazioni sovrapposte come nella realtà. \"Anno tipico\" = la crescita "
                 "di un anno a metà dei casi; i percorsi di 15 anni sono fatti di anni veri estratti a caso. Il conto "
                 "che rende 2.000 € al mese è quello che, crescendo come l'anno tipico, guadagna 2.000 € al mese.\n")
        L.append("| Idea | Operazioni l'anno | Media (R) | t | Rischio | Anno tipico | Anno peggiore | Calo massimo | "
                 "2.000 € al mese dopo (anni) |")
        L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
        for k, g in lunghe.items():
            if k == "insieme":
                continue
            f = fb.scelta_rischio(g)
            r = g["tab"].set_index("rischio").loc[f]
            L.append(f"| {g['nome']} | {fb._n(g['per_anno'])} | {fb._n(g['media'], 2, True)} | {fb._ft(g['t'])} | "
                     f"{fb._p(f)} | {fb._var(r['anno_tipico'])} | {fb._var(r['anno_peggiore'])} | "
                     f"{fb._p(r['calo'])} | {fb._anni(r['anni_stipendio'])} |")
        L.append("\nPer ogni idea il rischio che fa crescere di più dopo 5 anni senza azzerare più dell'1% dei conti.\n")
        if "insieme" in lunghe:
            g = lunghe["insieme"]
            L.append(f"**{g['nome']}**: {fb._n(g['n'])} operazioni ({fb._n(g['per_anno'])} l'anno), in media "
                     f"{fb._n(g['media'], 2, True)} R, t = {fb._ft(g['t'])}.\n")
            L += fb._tab_lunga(g)
            L.append("")
    st = res.get("storici")
    if st:
        L.append("## 6. Con gli swap del passato\n")
        L.append("Gli swap di oggi valgono per tutti gli anni solo per comodità: negli anni passati i tassi erano "
                 "diversi. Rifatta tutta la prova con gli swap spostati mese per mese con i tassi del passato.\n")
        p = st["passate"]
        conta = p["giudizio"].value_counts() if len(p) else pd.Series(dtype=int)
        L.append(f"Passano {len(p)} idee; {conta.get('spinta del mercato', 0)} sono la spinta del mercato, "
                 f"{conta.get('debole nel 2007-2017', 0)} erano deboli nel 2007-2017, **{conta.get('regge', 0)} "
                 f"reggono**:\n")
        L.append("| Mercato | Idea | Uscita | t 2007-2017 | t 2018-2026 |")
        L.append("|---|---|---|---:|---:|")
        for _, r in p[p["giudizio"] == "regge"].iterrows():
            L.append(f"| {nm(r['simbolo'])} | {descrivi(r['idea'])} | {_uscita(r)} | {fb._ft(r['t_s'])} | "
                     f"{fb._ft(r['t_v'])} |")
        g = st.get("lunghe", {}).get("insieme")
        if g is not None:
            L.append(f"\n**{g['nome']}** (swap del passato): {fb._n(g['n'])} operazioni ({fb._n(g['per_anno'])} "
                     f"l'anno), in media {fb._n(g['media'], 2, True)} R, t = {fb._ft(g['t'])}.\n")
            L += fb._tab_lunga(g)
        L.append("")
    return "\n".join(L)


def main(cache: Path | None = None, d_h1: Path | None = None, processi: int = 4) -> dict:
    cache = Path(cache or os.environ.get("FABBRICA_CACHE", RADICE / "data" / "raw" / "fabbrica"))
    d_h1 = Path(d_h1 or cartella_h1())
    tabelle = {}
    for storici, f in ((False, cache / "giorni.pkl"), (True, cache / "giorni_storici.pkl")):
        if f.exists():
            tabelle[storici] = pd.read_pickle(f)
            continue
        nomi = mercati(leggi_info(d_h1))
        for n in nomi:
            carica(n, d_h1, cache)
        with Pool(processi) as p:
            parti = p.map(prova_mercato, [(n, d_h1, cache, storici) for n in nomi], chunksize=1)
        tabelle[storici] = tab = pd.concat([x for x in parti if len(x)], ignore_index=True)
        tab.to_pickle(f)
    res = analyse(tabelle[False], d_h1, cache)
    res["storici"] = {k: v for k, v in analyse(tabelle[True], d_h1, cache, True).items() if k != "tab"}
    with open(cache / "giorni_analisi.pkl", "wb") as fh:
        pickle.dump({k: v for k, v in res.items() if k != "tab"}, fh)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "giorni.md").write_text(report(res), encoding="utf-8")
    return res


if __name__ == "__main__":
    main()
