"""Il paniere grande su un conto prop a due fasi (regole tipo FTMO): quante volte si passano le fasi, in quanto tempo,
e quanto si preleva dal conto finanziato.

Scritto DOPO prove veloci fuori dal progetto, con le stesse misure (senza la difesa dell'EA e senza contare le
operazioni aperte nelle ore in cui il loro mercato è chiuso): questo file le rende ripetibili e le corregge. Non è una
verifica nuova: le idee, i pesi e le operazioni sono quelli del paniere grande, scelti prima; qui cambia solo il conto.

A. Le operazioni: quelle del paniere grande con i costi doppi (research/portafoglio.py punto G5), con i pesi del punto
   B, nel loro ordine vero. Ogni operazione rischia f per il peso della sua idea, in percentuale del saldo iniziale
   (sempre lo stesso; l'EA usa il saldo del momento, che su un conto prop si muove poco).
B. Il conto ora per ora, su tutte le ore in cui almeno un mercato del paniere ha una barra:
   1. il saldo cambia quando un'operazione si chiude (il suo R con i costi doppi);
   2. il conto (saldo più operazioni aperte) si misura due volte in ogni ora: al prezzo peggiore dell'ora (il minimo
      per chi compra, il massimo per chi vende) per le perdite, al prezzo di chiusura dell'ora per l'obiettivo.
      Nell'ora d'ingresso conta la chiusura (il prezzo peggiore può venire prima dell'ingresso), nell'ora d'uscita il
      prezzo peggiore dell'ora; una perdita non va oltre lo stop più i costi (o oltre il risultato vero, se è
      peggiore); nelle ore in cui il mercato dell'operazione è chiuso conta la sua ultima chiusura;
   3. il giorno della prop riparte all'1 di notte, ora del server (mezzanotte in Europa centrale).
C. Le regole della prop: fase 1 con obiettivo +10%, fase 2 con obiettivo +5%, almeno 4 giorni, nessun limite di tempo.
   Il conto si rompe se scende sotto il saldo di inizio giorno meno il 5% del saldo iniziale (perdita del giorno) o
   sotto il saldo iniziale meno il 10% (perdita massima); un conto rotto è perso. La fase 2 parte 2 giorni dopo la
   fine della fase 1, il conto finanziato 3 giorni dopo la fine della fase 2.
D. L'EA con la difesa per le prop (mt5/PaniereGrande.mq5 con 4% e 9%): quando il conto perde il 4% del saldo
   iniziale nel giorno, chiude tutto e riparte il giorno dopo (della prop) con le operazioni nuove; al 9% sotto il
   saldo iniziale chiude tutto e si ferma (conto fermo: per le misure è come perso); all'obiettivo chiude tutto.
   Da pessimisti, le chiusure della difesa avvengono al prezzo peggiore dell'ora: se in quell'ora il conto passa
   anche il 5% o il 10%, il conto è rotto. Confronto: lo stesso EA senza difesa.
   Aggiunto dopo aver visto i risultati con il 9%: l'EA fermava conti finanziati che senza difesa non si sarebbero
   rotti (partenze del 2018-2019: il calo più profondo arriva tra il 9 e il 9,5%). La perdita massima dell'EA serve
   solo contro gli slittamenti, quindi va appena sotto il limite della prop: le conclusioni usano il 9,5% (il nuovo
   valore predefinito dell'EA); il 9% resta nel rapporto come confronto. La perdita del giorno (4%) non cambia.
E. Il conto finanziato, per 12 mesi: le stesse perdite massime, nessun obiettivo; ogni 14 giorni si preleva il
   guadagno chiuso sopra il saldo iniziale (nella variante con il cuscinetto, solo quello sopra il saldo iniziale più
   il 5%); la prop ne paga l'80%.
F. Rischio a operazione: nelle due fasi 0,15, 0,2, 0,25, 0,3, 0,4 e 0,5%; nel conto finanziato 0,1, 0,15 e 0,2%.
G. Partenze: ogni giorno con i prezzi, dal 2010 (con gli anni prima le idee non sono tutte attive). Per le fasi fino
   alla fine del 2024 (così restano quasi 2 anni di prezzi), per il conto finanziato fino a 12 mesi prima della fine
   dei dati. Anche solo le partenze dal 2023, gli anni di verifica di tutte le idee.
H. Solo una descrizione: il valore delle posizioni aperte insieme (dal 2019), per tipo di mercato, e il margine con
   alcune leve di esempio, che vanno controllate sul conto vero.
I. Aggiunto dopo, su domanda, quando i risultati delle due fasi erano già noti: la prova a una fase sola, con le
   regole tipo FTMO di fine 2026. Obiettivo +10% in una fase, nessun minimo di giorni; perdita del giorno 3% (dal
   saldo di inizio giorno); perdita massima 10% contata dal saldo più alto di inizio giorno (sale e non scende;
   dopo un prelievo riparte dal saldo iniziale); regola del 50%: il guadagno chiuso del giorno migliore non può
   superare metà del guadagno chiuso totale, per passare (se all'obiettivo non è rispettata il conto va avanti) e
   per ogni prelievo (dal prelievo precedente; se non è rispettata si aspetta il prelievo dopo). Il conto
   finanziato parte 3 giorni dopo la fine della prova, si preleva ogni 14 giorni come nelle due fasi e la prop paga
   il 90%. L'EA con la difesa del giorno al 2,5%; la sua perdita massima resta fissa a −9,5% dal saldo iniziale
   (l'EA non segue il limite che sale). Rischi del punto F; nel racconto lo 0,2% nella prova (scelto guardando le
   prove veloci: si passa quanto con le due fasi allo 0,2-0,25%) e lo 0,1% nel conto finanziato. Confronto: la
   regola al 30% per i prelievi (le pagine della prop non sono chiare su quale valga per il conto finanziato).
   Aggiunto dopo, con la regola nell'EA: le impostazioni della guida dell'EA hanno un piccolo margine per le
   commissioni d'uscita (obiettivo +10,2%, regola al 48%), misurato a parte con il rischio del racconto.

    MT5_H1=/cartella/1h FABBRICA_CACHE=/cartella/lavoro python -m research.paniere_prop

FABBRICA_CACHE deve contenere il paniere grande (paniere_grande.pkl, da `python -m research.portafoglio grande`) e i
risultati degli studi da cui vengono le idee.
"""
from __future__ import annotations

import os
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from research import fabbrica as fb
from research import giorni as gi
from research import portafoglio as pf

RADICE = Path(__file__).resolve().parents[1]
RESULTS = RADICE / "results"
OBIETTIVI = (0.10, 0.05)            # punto C: fase 1 e fase 2
PERDITA_GIORNO = 0.05
PERDITA_MAX = 0.10
GIORNI_MINIMI = 4
PAUSE = (2, 3)                      # giorni prima della fase 2 e prima del conto finanziato
ORA_GIORNO = 1                      # punto B3
DIFESA = (0.04, 0.095)              # punto D: perdita del giorno e perdita massima dell'EA
VARIANTI = {"EA": (True, DIFESA), "EA 9%": (True, (0.04, 0.09)), "senza difesa": (False, DIFESA)}
GIORNI_FIN = 365                    # punto E
OGNI = 14
QUOTA = 0.80
CUSCINI = (0.0, 0.05)
RISCHI_SFIDA = (0.0015, 0.002, 0.0025, 0.003, 0.004, 0.005)     # punto F
RISCHI_FIN = (0.001, 0.0015, 0.002)
DA = "2010-01-01"                   # punto G
FINE_FASI = "2024-12-31"
DA_VERIFICA = "2023-01-01"
DA_MARGINE = "2019-01-01"           # punto H
SALDO = 100_000.0
RIF_SFIDA = 0.0025                  # i rischi del racconto e del grafico (scelti guardando le prove veloci)
RIF_FIN = 0.001
CLASSI = {"XAUUSD": "oro", "JPN225": "indici", "SPA35": "indici", "EU50": "indici", "UKOIL": "petrolio",
          "USOIL": "petrolio"}      # gli altri mercati del paniere sono valute
TIPI = ("valute", "oro", "indici", "petrolio")
LEVE = {"1:30 per tutto": {"valute": 30, "oro": 30, "indici": 30, "petrolio": 30},
        "valute 1:30, oro 1:9, indici 1:15, petrolio 1:9": {"valute": 30, "oro": 9, "indici": 15, "petrolio": 9},
        "valute 1:100, oro 1:50, indici 1:50, petrolio 1:20": {"valute": 100, "oro": 50, "indici": 50,
                                                               "petrolio": 20}}
RISCHI_MARGINE = (0.001, 0.0025, 0.003)
UNA_FASE = {"obiettivo": 0.10, "regole": (0.03, 0.10), "costanza": 0.5, "quota": 0.90}     # punto I
DIFESA_UNA = (0.025, 0.095)
RIF_UNA = 0.002
COSTANZA_PROVA = 0.3
MARGINE_EA = (0.102, 0.48)        # punto I: obiettivo e regola nella guida dell'EA (margine per le uscite)
ESITI = {0: "aperto", 1: "obiettivo", 2: "rotto", 3: "fermo"}
BLU, ARANCIO, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"


def _minuti(data: str) -> int:
    return int(pd.Timestamp(data).value // 60_000_000_000)


# ----------------------------------------------------------------------------- operazioni e conto ora per ora

def operazioni(cache: Path, d_h1: Path, d_m1: Path | None = None) -> tuple[dict, list[dict]]:
    """Punto A: le operazioni del paniere grande con i costi doppi, in ordine d'ingresso, con il peso dell'idea."""
    items = pf.idee(cache, d_h1, d_m1) + pf.idee_nuove(cache, d_h1)
    ide = pickle.load(open(cache / "paniere_grande.pkl", "rb"))["idee"]
    if list(ide["idea"]) != [x["nome"] for x in items]:
        raise ValueError("le idee non sono quelle del paniere grande: rifare python -m research.portafoglio grande")
    w = ide["peso"].to_numpy(float)
    parti: dict[str, list] = {k: [] for k in ("idea", "t_in", "t_out", "dir", "E", "sl", "R", "lordo", "w")}
    for i, x in enumerate(items):
        o = x["op"]
        n = o["R"].size
        parti["idea"].append(np.full(n, i))
        parti["w"].append(np.full(n, w[i]))
        parti["R"].append(np.asarray(o["R2"], float))
        for k in ("t_in", "t_out", "dir", "E", "sl", "lordo"):
            parti[k].append(np.asarray(o[k]))
    op = {k: np.concatenate(v) for k, v in parti.items()}
    ordine = np.argsort(op["t_in"], kind="stable")
    return {k: v[ordine] for k, v in op.items()}, items


def valori(op: dict, simboli: list[str], dati: dict[str, fb.Dati], ora_giorno: int = ORA_GIORNO) -> dict:
    """Punto B: il valore (R per il peso) di ogni operazione aperta in ogni ora del paniere, dall'ora d'ingresso a
    quella d'uscita, al prezzo peggiore (VW) e alla chiusura (VC) dell'ora; nell'ora d'uscita VC è 0 (conta il
    risultato chiuso, RW). Le operazioni escono in ordine d'ora d'ingresso (g_in)."""
    glob = np.unique(np.concatenate([d.t for d in dati.values()]))
    n = op["R"].size
    costo = op["lordo"] / op["sl"] - op["R"]
    fondo = np.minimum(op["R"], -1.0 - costo)
    sim = np.asarray(simboli)[op["idea"]]
    g_in = np.zeros(n, np.int64)
    g_out = np.zeros(n, np.int64)
    pezzi_w: list = [None] * n
    pezzi_c: list = [None] * n
    for s, d in dati.items():
        gmap = np.searchsorted(glob, d.t)
        idx = np.flatnonzero(sim == s)
        k0 = np.searchsorted(d.t, op["t_in"][idx], "right") - 1
        k1 = np.maximum(np.searchsorted(d.t, op["t_out"][idx], "right") - 1, k0)
        for j, i in enumerate(idx):
            ks = np.arange(k0[j], k1[j] + 1)
            dr, E, sl = op["dir"][i], op["E"][i], op["sl"][i]
            peggio = d.l[ks] if dr > 0 else d.h[ks]
            fw = dr * (peggio - E) / sl - costo[i]
            fc = dr * (d.c[ks] - E) / sl - costo[i]
            fw[0] = min(fc[0], -costo[i])
            fw = np.maximum(fw, fondo[i])
            fc = np.maximum(fc, fondo[i])
            fc[-1] = 0.0
            if ks.size == 1:
                fw[0] = min(op["R"][i], -costo[i])
            gh = gmap[ks]
            tutte = np.arange(gh[0], gh[-1] + 1)
            pos = np.searchsorted(gh, tutte, "right") - 1
            sua = gh[pos] == tutte
            pezzi_w[i] = op["w"][i] * np.where(sua, fw[pos], fc[pos])
            pezzi_c[i] = op["w"][i] * fc[pos]
            g_in[i], g_out[i] = gh[0], gh[-1]
    return struttura(glob, g_in, g_out, pezzi_w, pezzi_c, op["w"] * op["R"], ora_giorno)


def struttura(glob: np.ndarray, g_in: np.ndarray, g_out: np.ndarray, pezzi_w: list, pezzi_c: list, RW: np.ndarray,
              ora_giorno: int = ORA_GIORNO) -> dict:
    """Le tabelle per `conti`: per ogni operazione l'ora d'ingresso e d'uscita (indici di glob), i valori ora per ora
    (pezzi_w e pezzi_c, uno per ogni ora da g_in a g_out) e il risultato chiuso RW; le somme di ogni ora; i giorni
    della prop (ripartono all'ora ora_giorno del server)."""
    g_in, g_out = np.asarray(g_in, np.int64), np.asarray(g_out, np.int64)
    ordine = np.argsort(g_in, kind="stable")
    g_in, g_out = g_in[ordine], g_out[ordine]
    VW = np.concatenate([np.asarray(pezzi_w[i], float) for i in ordine])
    VC = np.concatenate([np.asarray(pezzi_c[i], float) for i in ordine])
    lun = g_out - g_in + 1
    if VW.size != lun.sum() or VC.size != VW.size:
        raise ValueError("i valori di ogni operazione devono coprire le ore da g_in a g_out")
    doff = np.r_[0, np.cumsum(lun)[:-1]].astype(np.int64)
    RW = np.asarray(RW, float)[ordine]
    G = glob.size
    ore = np.repeat(g_in, lun) + (np.arange(VW.size) - np.repeat(doff, lun))
    giorno = (np.asarray(glob, np.int64) - 60 * ora_giorno) // 1440
    nuovo = np.r_[True, giorno[1:] != giorno[:-1]]
    inizi = np.flatnonzero(nuovo).astype(np.int64)
    prossimo = np.r_[inizi, G][np.searchsorted(inizi, np.arange(G), "right")].astype(np.int64)
    return {"glob": glob, "giorno": giorno.astype(np.int64), "ngiorni": np.cumsum(nuovo).astype(np.int64),
            "prossimo": prossimo, "inizi": inizi, "giorni": giorno[inizi].astype(np.int64),
            "TW": np.bincount(ore, weights=VW, minlength=G), "TC": np.bincount(ore, weights=VC, minlength=G),
            "RC": np.bincount(g_out, weights=RW, minlength=G), "g_in": g_in, "g_out": g_out, "RW": RW,
            "doff": doff, "VW": VW, "VC": VC,
            "primo": np.searchsorted(g_in, np.arange(G + 1), "left").astype(np.int64),
            "max_dur": int(lun.max())}


# ----------------------------------------------------------------------------- un conto, da un'ora di partenza

@njit(cache=True)
def _esclusi(s, buf, g_in, g_out, primo, max_dur):
    """Le operazioni entrate prima dell'ora s e ancora aperte in s: il conto che parte in s non le ha."""
    n = 0
    for i in range(primo[max(s - max_dur, 0)], primo[s]):
        if g_out[i] >= s and n < buf.size:
            buf[n] = i
            n += 1
    return n


@njit(cache=True)
def _conto(hs, fine, f, obiettivo, min_giorni, D, M, difesa, dg, dm, prelievi, ogni, cuscino, mobile, costanza,
           giorno, ngiorni, prossimo, TW, TC, RC, g_in, g_out, RW, doff, VW, VC, primo, max_dur, buf):
    """Un conto dall'ora hs all'ora fine (esclusa), con le operazioni entrate da hs in poi. Ritorna (esito, ora,
    prelevato, minimo): esito 0 nessun evento, 1 obiettivo, 2 conto rotto, 3 fermato dalla difesa (perdita massima
    dell'EA); minimo è il punto più basso del conto (al prezzo peggiore, dopo i prelievi) rispetto al saldo iniziale.
    I valori sono in R per il peso; f li porta in frazione del saldo iniziale.
    Regole della fase unica (punto I): con `mobile` la perdita massima della prop si conta dal saldo più alto di
    inizio giorno (mai sotto quello iniziale; dopo un prelievo si riparte dal saldo iniziale), quella dell'EA resta
    fissa dal saldo iniziale (come nell'EA vero); con `costanza` > 0 il guadagno chiuso del giorno migliore non può
    superare quella parte del guadagno chiuso totale: per l'obiettivo (contando la chiusura di tutto all'obiettivo;
    se non basta il conto va avanti) e per ogni prelievo (dal prelievo precedente; se non basta si aspetta)."""
    ne = _esclusi(hs, buf, g_in, g_out, primo, max_dur)
    minimo = 0.0
    chiuso = 0.0
    inizio = 0.0
    oggi = giorno[hs]
    preso = 0.0
    paga = giorno[hs] + ogni
    picco = 0.0                                  # saldo più alto di inizio giorno sopra quello iniziale (mobile)
    meglio = 0.0                                 # guadagno chiuso del giorno migliore (costanza)
    h = hs
    while h < fine:
        if giorno[h] != oggi:
            meglio = max(meglio, (chiuso - inizio) * f)
            oggi = giorno[h]
            inizio = chiuso
            if prelievi:
                while oggi >= paga:
                    p = chiuso * f - preso - cuscino
                    if p > 0.0 and (costanza <= 0.0 or meglio <= costanza * p):
                        preso += p
                        meglio = 0.0
                        picco = 0.0
                    paga += ogni
            if mobile:
                picco = max(picco, chiuso * f - preso)
        ew = TW[h]
        ec = TC[h]
        rc = RC[h]
        j = 0
        while j < ne:
            i = buf[j]
            if g_out[i] < h:
                ne -= 1
                buf[j] = buf[ne]
                continue
            k = doff[i] + h - g_in[i]
            ew -= VW[k]
            ec -= VC[k]
            if g_out[i] == h:
                rc -= RW[i]
            j += 1
        peggiore = chiuso + ew
        nuovo = chiuso + rc
        minimo = min(minimo, peggiore * f - preso)
        if (peggiore - inizio) * f < -D or peggiore * f - preso < picco - M:
            return 2, h, preso, minimo
        if difesa:
            if peggiore * f - preso <= -dm:
                return 3, h, preso, minimo
            if (peggiore - inizio) * f <= -dg:          # chiude tutto e riparte il giorno dopo
                chiuso = peggiore
                h = prossimo[h]
                if h < fine:
                    ne = _esclusi(h, buf, g_in, g_out, primo, max_dur)
                continue
        if obiettivo > 0.0 and (nuovo + ec) * f >= obiettivo and ngiorni[h] - ngiorni[hs] + 1 >= min_giorni:
            if costanza <= 0.0 or max(meglio, (nuovo + ec - inizio) * f) <= costanza * (nuovo + ec) * f:
                return 1, h, preso, minimo
        chiuso = nuovo
        h += 1
    if prelievi:
        meglio = max(meglio, (chiuso - inizio) * f)
        p = chiuso * f - preso - cuscino
        if p > 0.0 and (costanza <= 0.0 or meglio <= costanza * p):
            preso += p
    return 0, fine - 1, preso, minimo


@njit(cache=True)
def _tutti(inizi, fini, f, obiettivo, min_giorni, D, M, difesa, dg, dm, prelievi, ogni, cuscino, mobile, costanza,
           giorno, ngiorni, prossimo, TW, TC, RC, g_in, g_out, RW, doff, VW, VC, primo, max_dur):
    n = inizi.size
    es = np.full(n, -1, np.int64)
    ore = np.zeros(n, np.int64)
    preso = np.zeros(n)
    minimo = np.zeros(n)
    buf = np.empty(4096, np.int64)
    for k in range(n):
        if fini[k] <= inizi[k]:
            continue
        e, h, p, m = _conto(inizi[k], fini[k], f, obiettivo, min_giorni, D, M, difesa, dg, dm, prelievi, ogni,
                         cuscino, mobile, costanza, giorno, ngiorni, prossimo, TW, TC, RC, g_in, g_out, RW, doff,
                         VW, VC, primo, max_dur, buf)
        es[k] = e
        ore[k] = h
        preso[k] = p
        minimo[k] = m
    return es, ore, preso, minimo


def conti(P: dict, f: float, obiettivo: float = 0.0, difesa: bool = True, prelievi: bool = False,
          cuscino: float = 0.0, giorni: int | None = None, regole: tuple = (PERDITA_GIORNO, PERDITA_MAX),
          protezione: tuple = DIFESA, min_giorni: int = GIORNI_MINIMI, ogni: int = OGNI, mobile: bool = False,
          costanza: float = 0.0) -> tuple:
    """Un conto da ogni giorno (la prima ora del giorno della prop): (esito, ora finale, prelevato, minimo) come in
    `_conto`. Con `giorni` il conto dura quei giorni di calendario (esito -1 se i prezzi finiscono prima), senza dura
    fino alla fine dei dati."""
    G = P["glob"].size
    inizi = P["inizi"]
    if giorni is None:
        fini = np.full(inizi.size, G, np.int64)
    else:
        fini = np.searchsorted(P["giorno"], P["giorni"] + giorni).astype(np.int64)
        fini[fini >= G] = -1
    return _tutti(inizi, fini, float(f), float(obiettivo), int(min_giorni), float(regole[0]), float(regole[1]),
                  bool(difesa), float(protezione[0]), float(protezione[1]), bool(prelievi), int(ogni),
                  float(cuscino), bool(mobile), float(costanza), P["giorno"], P["ngiorni"], P["prossimo"], P["TW"],
                  P["TC"], P["RC"], P["g_in"], P["g_out"], P["RW"], P["doff"], P["VW"], P["VC"], P["primo"],
                  int(P["max_dur"]))


# ----------------------------------------------------------------------------- fasi, conto finanziato, catena

def catena(P: dict, f1: dict, f2: dict | None, fin: dict | None = None, pause: tuple = PAUSE) -> pd.DataFrame:
    """Da ogni giorno: fase 1 (risultati f1 di `conti`), fase 2 (f2) e, se c'è, il conto finanziato (fin, con
    giorni=GIORNI_FIN). Con f2=None la fase è una sola: il conto finanziato parte pause[1] giorni dopo la sua fine.
    Ritorna una riga per giorno di partenza."""
    giorni, giorno = P["giorni"], P["giorno"]
    nd = giorni.size
    if f2 is None:                    # una fase 2 finta che passa subito, nel giorno in cui finisce la fase 1
        f2 = (np.ones(nd, np.int64), P["inizi"])
        pause = (0, pause[1])
    e1, h1 = f1[:2]
    e2, h2 = f2[:2]
    k2 = np.full(nd, nd)
    ok1 = e1 == 1
    k2[ok1] = np.searchsorted(giorni, giorno[h1[ok1]] + pause[0])
    ha2 = k2 < nd
    s2 = np.where(ha2, e2[np.minimum(k2, nd - 1)], 0)
    s2 = np.where(ok1 & ha2, s2, -2)
    ok2 = ok1 & ha2 & (s2 == 1)
    k3 = np.full(nd, nd)
    k3[ok2] = np.searchsorted(giorni, giorno[h2[k2[ok2]]] + pause[1])
    stato = np.full(nd, "aperta", dtype=object)
    stato[(e1 == 2) | (ok1 & (s2 == 2))] = "rotta"
    stato[(e1 == 3) | (ok1 & (s2 == 3))] = "ferma"
    stato[ok2] = "passata"
    out = pd.DataFrame({"giorno": giorni, "anno": pd.to_datetime(giorni * 86400, unit="s").year,
                        "stato": stato, "fase1": e1, "giorni_fase1": np.where(ok1, giorno[h1] - giorni, -1),
                        "giorni_al_fin": np.where(ok2, giorni[np.minimum(k3, nd - 1)] - giorni, -1)})
    out.loc[ok2 & (k3 >= nd), "giorni_al_fin"] = -1
    if fin is not None:
        eF, _, pF, _ = fin
        kk = np.minimum(k3, nd - 1)
        ha = ok2 & (k3 < nd)
        out["fin_esito"] = np.where(ha, eF[kk], -1)
        out["fin_preso"] = np.where(ha & (eF[kk] >= 0), pF[kk], np.nan)
        out.loc[out["fin_esito"] < 0, "fin_preso"] = np.nan
    return out


def misura_fasi(c: pd.DataFrame) -> dict:
    """Le misure delle due fasi su un insieme di partenze (righe di `catena`)."""
    finite = c[c["stato"] != "aperta"]
    ok = finite["stato"] == "passata"
    gg = finite.loc[ok & (finite["giorni_al_fin"] >= 0), "giorni_al_fin"].to_numpy(float)
    g1 = c.loc[c["fase1"] == 1, "giorni_fase1"].to_numpy(float)
    fin = finite[ok & (finite.get("fin_esito", pd.Series(-1, index=finite.index)) >= 0)] \
        if "fin_esito" in finite else finite.iloc[:0]
    return {"partenze": len(c), "finite": len(finite), "aperte": int((c["stato"] == "aperta").sum()),
            "p_fase1": float((c.loc[c["fase1"] != 0, "fase1"] == 1).mean()) if (c["fase1"] != 0).any() else np.nan,
            "p_passa": float(ok.mean()) if len(finite) else np.nan,
            "p_rotta": float((finite["stato"] == "rotta").mean()) if len(finite) else np.nan,
            "p_ferma": float((finite["stato"] == "ferma").mean()) if len(finite) else np.nan,
            "giorni_fase1": float(np.median(g1)) if g1.size else np.nan,
            "giorni_med": float(np.median(gg)) if gg.size else np.nan,
            "giorni_p90": float(np.percentile(gg, 90)) if gg.size else np.nan,
            "n_fin": len(fin),
            "fin_perso": float(fin["fin_esito"].isin([2, 3]).mean()) if len(fin) else np.nan,
            "fin_preso": float(fin["fin_preso"].mean()) if len(fin) else np.nan}


def misura_fin(fin: tuple, sel: np.ndarray, quota: float = QUOTA) -> dict:
    """Le misure del conto finanziato (risultati di `conti` con giorni=GIORNI_FIN) sulle partenze `sel`."""
    e, _, p, m = fin
    k = sel & (e >= 0)
    e, p, m = e[k], p[k], m[k]
    return {"partenze": int(k.sum()), "p_rotto": float((e == 2).mean()), "p_fermo": float((e == 3).mean()),
            "p_perso": float(np.isin(e, (2, 3)).mean()), "calo_peggiore": float(m.min()),
            "preso_medio": float(p.mean()),
            "preso_mediano": float(np.median(p)), "preso_p10": float(np.percentile(p, 10)),
            "euro_mese": float(p.mean() * SALDO * quota / 12)}


def margine(op: dict, simboli: list[str], da: str = DA_MARGINE, rischi=RISCHI_MARGINE) -> tuple[pd.DataFrame, ...]:
    """Punto H: il valore delle posizioni aperte insieme (volte il conto) e il margine con le leve di esempio."""
    sim = np.asarray(simboli)[op["idea"]]
    tipo = np.array([CLASSI.get(s, "valute") for s in sim])
    m = op["t_in"] >= _minuti(da)
    valore = (op["w"] * op["E"] / op["sl"])[m]           # valore della posizione per un rischio pari al conto
    tipo, t_in, t_out = tipo[m], op["t_in"][m], op["t_out"][m]

    def picchi(v: np.ndarray, sel: np.ndarray) -> tuple[float, float]:
        t = np.concatenate([t_in[sel], t_out[sel]])
        x = np.concatenate([v[sel], -v[sel]])
        s = np.cumsum(x[np.lexsort((-np.sign(x), t))])         # a parità d'ora prima le uscite
        return float(s.max()), float(np.percentile(s, 99))

    righe = []
    for nome in TIPI + ("tutti",):
        sel = np.ones(tipo.size, bool) if nome == "tutti" else tipo == nome
        if sel.any():
            mx, p99 = picchi(valore, sel)
            righe.append({"mercati": nome, "massimo": mx * RIF_FIN, "p99": p99 * RIF_FIN})
    val = pd.DataFrame(righe)
    righe = []
    for nome, leve in LEVE.items():
        lev = np.array([leve[x] for x in tipo], float)
        mx, p99 = picchi(valore / lev, np.ones(tipo.size, bool))
        righe.append({"leve": nome, **{f"max_{f}": mx * f for f in rischi}, **{f"p99_{f}": p99 * f for f in rischi}})
    return val, pd.DataFrame(righe)


def analyse(P: dict, op: dict, simboli: list[str]) -> dict:
    giorni = P["giorni"]
    g_da = _minuti(DA) // 1440
    g_fine = _minuti(FINE_FASI) // 1440
    g_ver = _minuti(DA_VERIFICA) // 1440
    sel_fasi = {"tutte": (giorni >= g_da) & (giorni <= g_fine), "verifica": (giorni >= g_ver) & (giorni <= g_fine)}
    sel_fin = {"tutte": giorni >= g_da, "verifica": giorni >= g_ver}
    fin = {(f, c, v): conti(P, f, difesa=d, prelievi=True, cuscino=c, giorni=GIORNI_FIN, protezione=pr)
           for f in RISCHI_FIN for c in CUSCINI for v, (d, pr) in VARIANTI.items()}
    righe_fasi, catene = [], {}
    for f in RISCHI_SFIDA:
        for v, (d, pr) in VARIANTI.items():
            c = catena(P, conti(P, f, OBIETTIVI[0], d, protezione=pr), conti(P, f, OBIETTIVI[1], d, protezione=pr),
                       fin[(RIF_FIN, 0.0, v)])
            catene[(f, v)] = c
            righe_fasi += [{"rischio": f, "variante": v, "partenze_da": nome, **misura_fasi(c[sel])}
                           for nome, sel in sel_fasi.items()]
    righe_fin = [{"rischio": f, "cuscino": c, "variante": v, "partenze_da": nome, **misura_fin(fin[(f, c, v)], sel)}
                 for (f, c, v) in fin for nome, sel in sel_fin.items()]
    # punto I: una fase sola
    una = {"regole": UNA_FASE["regole"], "protezione": DIFESA_UNA, "mobile": True}
    una_fin = {(f, v): conti(P, f, difesa=d, prelievi=True, giorni=GIORNI_FIN, costanza=UNA_FASE["costanza"], **una)
               for f in RISCHI_FIN for v, d in (("EA", True), ("senza difesa", False))}
    una_fin[(RIF_FIN, "regola del 30%")] = conti(P, RIF_FIN, prelievi=True, giorni=GIORNI_FIN,
                                                 costanza=COSTANZA_PROVA, **una)
    righe_una, catene_una, ritardi = [], {}, {}
    for f in RISCHI_SFIDA:
        for v, d in (("EA", True), ("senza difesa", False)):
            r1 = conti(P, f, UNA_FASE["obiettivo"], d, min_giorni=1, costanza=UNA_FASE["costanza"], **una)
            c = catena(P, r1, None, una_fin[(RIF_FIN, v)])
            catene_una[(f, v)] = c
            righe_una += [{"rischio": f, "variante": v, "partenze_da": nome, **misura_fasi(c[sel])}
                          for nome, sel in sel_fasi.items()]
            if v == "EA":                           # quante volte la regola del 50% sposta il passaggio
                r0 = conti(P, f, UNA_FASE["obiettivo"], d, min_giorni=1, **una)
                ok = (r1[0] == 1) & (r0[0] == 1) & sel_fasi["tutte"]
                ritardi[f] = float((r1[1][ok] != r0[1][ok]).mean())
    r1 = conti(P, RIF_UNA, MARGINE_EA[0], True, min_giorni=1, costanza=MARGINE_EA[1], **una)
    con_margine = misura_fasi(catena(P, r1, None, una_fin[(RIF_FIN, "EA")])[sel_fasi["tutte"]])
    righe_una_fin = [{"rischio": f, "variante": v, "partenze_da": nome,
                      **misura_fin(una_fin[(f, v)], sel, UNA_FASE["quota"])}
                     for (f, v) in una_fin for nome, sel in sel_fin.items()]
    c = catene[(RIF_SFIDA, "EA")]
    cu = catene_una[(RIF_UNA, "EA")]
    e, _, p, m = fin[(RIF_FIN, 0.0, "EA")]
    anni = pd.to_datetime(giorni * 86400, unit="s").year.to_numpy()
    righe_anni = []
    for a in range(int(pd.Timestamp(DA).year), int(anni.max()) + 1):
        r = {"anno": a}
        ca = c[(c["anno"] == a) & sel_fasi["tutte"]]
        if len(ca):
            r.update({k: v for k, v in misura_fasi(ca).items() if k in ("partenze", "p_passa", "giorni_med")})
            mu = misura_fasi(cu[(cu["anno"] == a) & sel_fasi["tutte"]])
            r.update({"una_passa": mu["p_passa"], "una_giorni": mu["giorni_med"]})
        k = (anni == a) & (e >= 0)
        if k.any():
            r.update({"fin_partenze": int(k.sum()), "fin_perso": float(np.isin(e[k], (2, 3)).mean()),
                      "fin_preso": float(p[k].mean()), "fin_calo": float(m[k].min())})
        righe_anni.append(r)
    valore, leve = margine(op, simboli)
    return {"fasi": pd.DataFrame(righe_fasi), "fin": pd.DataFrame(righe_fin), "anni": pd.DataFrame(righe_anni),
            "valore": valore, "leve": leve, "catena_rif": c, "n_op": int(op["R"].size),
            "una": pd.DataFrame(righe_una), "una_fin": pd.DataFrame(righe_una_fin), "ritardi": ritardi,
            "con_margine": con_margine,
            "primo_giorno": int(giorni[sel_fasi["tutte"]].min()), "ultimo_dato": int(P["giorno"][-1])}


# ----------------------------------------------------------------------------- rapporto

def _r(f: float) -> str:
    return fb._n(100 * f, 2 if round(100 * f, 2) != round(100 * f, 1) else 1) + "%"


def _pp(x: float) -> str:
    return "–" if not np.isfinite(x) else fb._p(x, 0 if x >= 0.1 or x == 0 else 1)


def _gg(x: float) -> str:
    return "–" if not np.isfinite(x) else fb._n(x)


def _euro(x: float) -> str:
    return fb._n(round(x, -1)) + " €"


def _data(g: int) -> str:
    return pd.Timestamp(g * 86400, unit="s").strftime("%d/%m/%Y")


def _calo(x: float) -> str:
    return "–" if not np.isfinite(x) else ("−" if x < 0 else "") + fb._n(abs(100 * x), 1) + "%"


def _su100(x: float) -> str:
    return f"{int(round(100 * x))} volte su 100"


def _anni(lista: list[int]) -> str:
    lista = [str(a) for a in lista]
    return lista[0] if len(lista) == 1 else ", ".join(lista[:-1]) + " e " + lista[-1]


def report(res: dict) -> str:
    fa, fi, an = res["fasi"], res["fin"], res["anni"]

    def fasi(nome: str, v: str = "EA") -> pd.DataFrame:
        return fa[(fa["partenze_da"] == nome) & (fa["variante"] == v)].set_index("rischio")

    def fin(nome: str, c: float = 0.0, v: str = "EA") -> pd.DataFrame:
        return fi[(fi["partenze_da"] == nome) & (fi["variante"] == v) & (fi["cuscino"] == c)].set_index("rischio")

    ua, uf = res["una"], res["una_fin"]

    def una(nome: str, v: str = "EA") -> pd.DataFrame:
        return ua[(ua["partenze_da"] == nome) & (ua["variante"] == v)].set_index("rischio")

    def una_fin(nome: str, v: str = "EA") -> pd.DataFrame:
        return uf[(uf["partenze_da"] == nome) & (uf["variante"] == v)].set_index("rischio")

    t, tv = fasi("tutte"), fasi("verifica")
    r, rv = t.loc[RIF_SFIDA], tv.loc[RIF_SFIDA]
    f0, f0v, f09 = fin("tutte").loc[RIF_FIN], fin("verifica").loc[RIF_FIN], fin("tutte", v="EA 9%").loc[RIF_FIN]
    f15 = fin("tutte").loc[RISCHI_FIN[1]]
    u, uv = una("tutte"), una("verifica")
    ru, ruv = u.loc[RIF_UNA], uv.loc[RIF_UNA]
    g0, g30 = una_fin("tutte").loc[RIF_FIN], una_fin("tutte", "regola del 30%").loc[RIF_FIN]
    duri = an[an["p_passa"].notna() & (an["p_passa"] < 0.4)]
    calo = float(an["fin_calo"].min())
    peggio = an.loc[an["fin_calo"] <= calo + 0.002, "anno"].astype(int).tolist() if np.isfinite(calo) else []
    persi = "non si è mai perso" if f0["p_perso"] == 0 else f"si perde {_su100(f0['p_perso'])}"
    persi_u = "non si è mai perso" if g0["p_perso"] == 0 else f"si perde {_su100(g0['p_perso'])}"
    L = ["# Il paniere grande su un conto prop da 100.000", "",
         "Il paniere grande (punto 29 del README, con i costi doppi) su un conto di una prop a due fasi con regole "
         "tipo FTMO: obiettivo +10% e poi +5%, perdita del giorno 5%, perdita massima 10%, almeno 4 giorni. Le regole "
         "dello studio sono in `research/paniere_prop.py`. Il conto è valutato ora per ora con le operazioni vere nel "
         "loro ordine, e le perdite aperte al prezzo peggiore di ogni ora. L'EA è `mt5/PaniereGrande.mq5` con la "
         f"difesa per le prop: chiude tutto a −{fb._n(100 * DIFESA[0], 1)}% nel giorno (e riparte il giorno dopo) e a "
         f"−{fb._n(100 * DIFESA[1], 1)}% in tutto. Più in basso, la prova a una fase sola.", "",
         f"Operazioni del paniere: {fb._n(res['n_op'])}. Partenze: ogni giorno dal {_data(res['primo_giorno'])}. "
         f"Prezzi fino al {_data(res['ultimo_dato'])}.", "",
         "## In breve", "",
         f"- **Le due fasi, con lo {_r(RIF_SFIDA)} a operazione:** si passano {_su100(r['p_passa'])} (con le "
         f"partenze dal 2023: {int(round(100 * rv['p_passa']))} su 100). Dalla partenza al conto finanziato servono "
         "in mediana "
         f"{_gg(r['giorni_med'])} giorni (9 volte su 10 meno di {_gg(r['giorni_p90'])})."]
    if len(duri):
        L.append(f"- **In alcuni anni passare è difficile:** con le partenze del {_anni(duri['anno'].astype(int))} si "
                 f"passa solo da {int(round(100 * duri['p_passa'].min()))} a "
                 f"{_su100(duri['p_passa'].max())}.")
    L.append(f"- **Il conto finanziato, con lo {_r(RIF_FIN)} a operazione:** in 12 mesi {persi}"
             + (f", ma con le partenze del {_anni(peggio)} il conto è sceso fino al {_calo(calo)}, vicino al "
                "limite del 10%: il rischio non va alzato" if peggio else "")
             + f". Si preleva in media il {fb._n(100 * f0['preso_medio'], 1)}% del conto in 12 mesi (dal 2023: "
             f"{fb._n(100 * f0v['preso_medio'], 1)}%): con 100.000 e l'80% al trader sono circa "
             f"**{_euro(f0['euro_mese'])} al mese** (dal 2023: {_euro(f0v['euro_mese'])}).")
    L += ["- **Per 2.000-3.000 € al mese servono 2-3 conti da 100.000.** Con lo stesso EA i conti vanno su e giù "
          "insieme: se uno si perde, di solito si perdono tutti.",
          "- **Con la prova a una fase sola** (perdita del giorno 3%, perdita massima che sale con il conto, regola "
          f"del 50%, il 90% al trader): con lo {_r(RIF_UNA)} a operazione si passa {_su100(ru['p_passa'])} (dal 2023: "
          f"{int(round(100 * ruv['p_passa']))} su 100) e servono in mediana {_gg(ru['giorni_med'])} giorni, contro "
          f"{_gg(t.loc[RIF_UNA, 'giorni_med'])} delle due fasi con lo stesso rischio. Nel conto finanziato con lo "
          f"{_r(RIF_FIN)} {persi_u} e con il 90% sono circa {_euro(g0['euro_mese'])} al mese. L'EA va impostato con "
          f"la difesa del giorno al {fb._n(100 * DIFESA_UNA[0], 1)}%.",
          f"- **Più rischio nel conto finanziato rende di più, ma il conto si perde più spesso:** con lo "
          f"{_r(RISCHI_FIN[1])} si preleva il {fb._n(100 * f15['preso_medio'], 1)}% in 12 mesi, ma il conto si perde "
          f"{_su100(f15['p_perso'])}.",
          "- **La difesa dell'EA nei numeri cambia poco:** le perdite del paniere sono lente, non crolli di un "
          "giorno. Serve contro i crolli veloci e gli slittamenti, che le barre da 1 ora non vedono. Va messa "
          f"appena sotto i limiti della prop: con la perdita massima al 9% invece del {fb._n(100 * DIFESA[1], 1)}% "
          f"l'EA si sarebbe fermato nel {_pp(f09['p_perso'])} dei conti finanziati.",
          "- I risultati passati non garantiscono quelli futuri, e le regole delle prop cambiano. Prima di comprare "
          "una prova: l'EA su un conto di prova gratuito della prop, per vedere nomi dei mercati, leva, costi e "
          "margine.",
          "", "## Le due fasi", "",
          "Su 100 partenze, quante passano le due fasi (contando solo quelle finite: le altre sono ancora in corso "
          "alla fine dei prezzi). *Rotte*: il conto si rompe per la perdita del giorno o la perdita massima. "
          f"*Ferme*: l'EA si ferma da solo a −{fb._n(100 * DIFESA[1], 1)}%. Giorni di calendario dalla partenza al "
          "conto finanziato.",
          "", "| Rischio a operazione | Passa la fase 1 | Passa le due fasi | Rotte | Ferme | Giorni (mediana) | 9 "
          "volte su 10 meno di | Dal 2023: passa | Dal 2023: giorni | Difesa al 9%: passa | Senza difesa: passa |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    t9, ts = fasi("tutte", "EA 9%"), fasi("tutte", "senza difesa")
    for f in RISCHI_SFIDA:
        a, b = t.loc[f], tv.loc[f]
        L.append(f"| {_r(f)} | {_pp(a['p_fase1'])} | **{_pp(a['p_passa'])}** | {_pp(a['p_rotta'])} | "
                 f"{_pp(a['p_ferma'])} | {_gg(a['giorni_med'])} | {_gg(a['giorni_p90'])} | {_pp(b['p_passa'])} | "
                 f"{_gg(b['giorni_med'])} | {_pp(t9.loc[f, 'p_passa'])} | {_pp(ts.loc[f, 'p_passa'])} |")
    L += ["", f"Partenze: {fb._n(t['partenze'].iloc[0])} (dal 2023: {fb._n(tv['partenze'].iloc[0])}). Da pessimisti "
          "le chiusure della difesa avvengono al prezzo peggiore dell'ora: nei numeri la difesa non salva mai un "
          "conto nell'ora stessa del crollo.", "",
          "## Il conto finanziato (12 mesi)", "",
          "Da ogni giorno, un conto finanziato da 100.000 per 12 mesi, con la difesa dell'EA. Ogni 14 giorni si "
          "preleva il guadagno chiuso (con il cuscinetto: solo quello oltre il +5%). *Perso*: conto rotto o EA "
          "fermo. *Calo peggiore*: il punto più basso del conto rispetto al saldo iniziale, tra tutte le partenze. "
          "*Prelevato*: % del conto in 12 mesi, prima della quota della prop (si riceve l'80%).", "",
          "| Rischio a operazione | Cuscinetto | Perso in 12 mesi | Calo peggiore | Prelevato (media) | Mediana | 1 "
          "volta su 10 meno di | € al mese (80%, conto da 100.000) | Dal 2023: perso | Dal 2023: prelevato | "
          "Difesa al 9%: perso | Senza difesa: perso |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for f in RISCHI_FIN:
        for c in CUSCINI:
            a, b = fin("tutte", c).loc[f], fin("verifica", c).loc[f]
            L.append(f"| {_r(f)} | {fb._p(c, 0)} | **{_pp(a['p_perso'])}** | {_calo(a['calo_peggiore'])} | "
                     f"{fb._n(100 * a['preso_medio'], 1)}% | {fb._n(100 * a['preso_mediano'], 1)}% | "
                     f"{fb._n(100 * a['preso_p10'], 1)}% | {_euro(a['euro_mese'])} | {_pp(b['p_perso'])} | "
                     f"{fb._n(100 * b['preso_medio'], 1)}% | {_pp(fin('tutte', c, 'EA 9%').loc[f, 'p_perso'])} | "
                     f"{_pp(fin('tutte', c, 'senza difesa').loc[f, 'p_perso'])} |")
    L += ["", f"Partenze: {fb._n(fin('tutte')['partenze'].iloc[0])} (dal 2023: "
          f"{fb._n(fin('verifica')['partenze'].iloc[0])}).", "",
          "## Una fase sola", "",
          "Aggiunta dopo, su domanda (punto I delle regole): la prova a una fase sola con regole tipo FTMO di fine "
          "2026. Obiettivo +10% in una fase, nessun minimo di giorni; perdita del giorno 3%; perdita massima 10% "
          "contata dal saldo più alto di inizio giorno (sale con il conto e non scende; dopo un prelievo riparte dal "
          "saldo iniziale); regola del 50%: il giorno migliore (guadagno chiuso) non può superare metà del guadagno "
          "totale, per passare e per prelevare. La prop paga il 90%. L'EA ha la difesa del giorno al "
          f"{fb._n(100 * DIFESA_UNA[0], 1)}%; la sua perdita massima resta fissa a −{fb._n(100 * DIFESA_UNA[1], 1)}% "
          "dal saldo iniziale, quindi non segue il limite che sale.", "",
          "| Rischio a operazione | Passa | Rotte | Ferme | Giorni (mediana) | 9 volte su 10 meno di | Dal 2023: passa "
          "| Dal 2023: giorni | Senza difesa: passa | Due fasi: passa | Due fasi: giorni |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    us = una("tutte", "senza difesa")
    for f in RISCHI_SFIDA:
        a, b = u.loc[f], uv.loc[f]
        L.append(f"| {_r(f)} | **{_pp(a['p_passa'])}** | {_pp(a['p_rotta'])} | {_pp(a['p_ferma'])} | "
                 f"{_gg(a['giorni_med'])} | {_gg(a['giorni_p90'])} | {_pp(b['p_passa'])} | {_gg(b['giorni_med'])} | "
                 f"{_pp(us.loc[f, 'p_passa'])} | {_pp(t.loc[f, 'p_passa'])} | {_gg(t.loc[f, 'giorni_med'])} |")
    L += ["", "*Giorni*: dalla partenza al conto finanziato, che parte 3 giorni dopo la fine della prova. Con lo "
          f"{_r(RIF_UNA)}, al primo +10% la regola del 50% non è rispettata in "
          f"{int(round(100 * res['ritardi'][RIF_UNA]))} passaggi su 100: il conto va avanti e passa più tardi. L'EA "
          "fa lo stesso: con `InpPropCostanza` all'obiettivo si ferma solo quando la regola è rispettata. Nella "
          "guida dell'EA obiettivo e regola hanno un piccolo margine per le commissioni d'uscita "
          f"(+{MARGINE_EA[0] * 100:.1f}% e {MARGINE_EA[1] * 100:.0f}%): con lo {_r(RIF_UNA)} si passa "
          f"{int(round(100 * res['con_margine']['p_passa']))} volte su 100 in "
          f"{_gg(res['con_margine']['giorni_med'])} "
          "giorni (mediana).".replace("10.2", "10,2"), "",
          "Il conto finanziato a una fase, per 12 mesi, con i prelievi ogni 14 giorni e la regola del 50%:", "",
          "| Rischio a operazione | Perso in 12 mesi | Calo peggiore | Prelevato (media) | € al mese (90%, conto da "
          "100.000) | Dal 2023: perso | Dal 2023: prelevato | Senza difesa: perso | Due fasi: € al mese (80%) |",
          "|---|---|---|---|---|---|---|---|---|"]
    gf, gfv, gs = una_fin("tutte"), una_fin("verifica"), una_fin("tutte", "senza difesa")
    for f in RISCHI_FIN:
        a, b = gf.loc[f], gfv.loc[f]
        L.append(f"| {_r(f)} | **{_pp(a['p_perso'])}** | {_calo(a['calo_peggiore'])} | "
                 f"{fb._n(100 * a['preso_medio'], 1)}% | {_euro(a['euro_mese'])} | {_pp(b['p_perso'])} | "
                 f"{fb._n(100 * b['preso_medio'], 1)}% | {_pp(gs.loc[f, 'p_perso'])} | "
                 f"{_euro(fin('tutte').loc[f, 'euro_mese'])} |")
    L += ["", f"Con la regola al 30% per i prelievi, con lo {_r(RIF_FIN)}: si preleva il "
          f"{fb._n(100 * g30['preso_medio'], 1)}% in 12 mesi, circa {_euro(g30['euro_mese'])} al mese.", "",
          "## Anno per anno", "",
          f"Le due fasi con lo {_r(RIF_SFIDA)}, la fase unica con lo {_r(RIF_UNA)} e il conto finanziato delle due "
          f"fasi con lo {_r(RIF_FIN)}, per anno di partenza (con la difesa).", "",
          f"| Anno di partenza | Passa le due fasi | Giorni (mediana) | Una fase ({_r(RIF_UNA)}): passa | Una fase: "
          "giorni | Conto finanziato perso in 12 mesi | Calo peggiore | Prelevato in 12 mesi (media) |",
          "|---|---|---|---|---|---|---|---|"]
    for _, a in an.iterrows():
        pr = a.get("fin_preso", np.nan)
        L.append(f"| {int(a['anno'])} | {_pp(a.get('p_passa', np.nan))} | {_gg(a.get('giorni_med', np.nan))} | "
                 f"{_pp(a.get('una_passa', np.nan))} | {_gg(a.get('una_giorni', np.nan))} | "
                 f"{_pp(a.get('fin_perso', np.nan))} | {_calo(a.get('fin_calo', np.nan))} | "
                 f"{'–' if not np.isfinite(pr) else fb._n(100 * pr, 1) + '%'} |")
    va, le = res["valore"], res["leve"]
    L += ["", "## Margine", "",
          f"Valore delle posizioni aperte insieme, in volte il conto, con lo {_r(RIF_FIN)} a operazione (operazioni "
          f"dal {DA_MARGINE[:4]}). Con un rischio doppio il valore è doppio.", "",
          "| Mercati | Massimo | 99 volte su 100 meno di |", "|---|---|---|"]
    for _, a in va.iterrows():
        L.append(f"| {a['mercati']} | {fb._n(a['massimo'], 1)} | {fb._n(a['p99'], 1)} |")
    L += ["", "Margine usato (in % del conto) con alcune leve di esempio. La leva vera va controllata sul conto: "
          "cambia da prop a prop, da conto a conto e nel tempo.", "",
          "| Leve | " + " | ".join(f"Rischio {_r(f)}: massimo" for f in RISCHI_MARGINE) + " |",
          "|---|" + "---|" * len(RISCHI_MARGINE)]
    for _, a in le.iterrows():
        L.append(f"| {a['leve']} | " + " | ".join(fb._p(a[f'max_{f}'], 0) for f in RISCHI_MARGINE) + " |")
    L += ["", "Se il margine non basta, l'EA apre un lotto più piccolo o salta l'operazione (lo scrive nel log): "
          "lo studio invece le conta tutte.", "",
          "## Limiti", "",
          "- **Barre da 1 ora.** Dentro l'ora non si sa l'ordine dei prezzi: le perdite aperte sono contate al prezzo "
          "peggiore dell'ora di ogni operazione, tutte insieme (da pessimisti).",
          "- **Costi:** quelli doppi del paniere (uno spread in più a ogni operazione). La commissione della prop e "
          "lo spread del suo server possono essere diversi.",
          "- **Regole della prop:** quelle di oggi delle prop più note, semplificate (per esempio i giorni minimi sono "
          "giorni di calendario con i prezzi). Le regole su notizie e posizioni tenute nel fine settimana cambiano da "
          "conto a conto: per un EA che tiene le posizioni più giorni serve un conto che lo permetta. Per la fase "
          "unica le pagine della prop non sono chiare su tutto (quando si preleva, la regola del 50% o del 30% sui "
          "prelievi).",
          "- **Il conto finanziato non cresce:** niente aumenti del conto e niente quote più alte nel tempo.",
          "- **Molti conti con lo stesso EA** non dividono il rischio: perdono negli stessi giorni.",
          "- I risultati passati non garantiscono quelli futuri. Una parte del guadagno del paniere può essere "
          "fortuna, anche se le regole delle idee sono state fissate prima degli anni di verifica.", ""]
    return "\n".join(L)


def plot(res: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fa, fi, ua = res["fasi"], res["fin"], res["una"]
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(15, 4.8))
    x = [100 * f for f in RISCHI_SFIDA]
    for tab, nome, colore, stile, et in ((fa, "tutte", BLU, "-", "due fasi, partenze dal 2010"),
                                        (fa, "verifica", ARANCIO, "-", "due fasi, partenze dal 2023"),
                                        (ua, "tutte", BLU, "--", "una fase, partenze dal 2010")):
        t = tab[(tab["partenze_da"] == nome) & (tab["variante"] == "EA")].set_index("rischio").loc[list(RISCHI_SFIDA)]
        mk = "o" if stile == "-" else "s"
        a1.plot(x, 100 * t["p_passa"], color=colore, lw=2, ls=stile, marker=mk, ms=5, label=et)
        a2.plot(x, t["giorni_med"], color=colore, lw=2, ls=stile, marker=mk, ms=5, label=et)
    a1.set_ylim(0, 105)
    a1.set_title("Su 100 partenze, quante passano la prova", color=INK, fontsize=10.5, loc="left")
    a2.set_ylim(bottom=0)
    a2.set_title("Giorni fino al conto finanziato (mediana)", color=INK, fontsize=10.5, loc="left")
    for a in (a1, a2):
        a.set_xlabel("rischio a operazione nella prova (%)", color=INK2, fontsize=9)
        a.set_xticks(x)
        a.set_xticklabels([fb._n(v, 2) for v in x])
        a.legend(frameon=False, fontsize=8.5)
    t = fi[(fi["partenze_da"] == "tutte") & (fi["variante"] == "EA") & (fi["cuscino"] == 0.0)].set_index("rischio")
    t = t.loc[list(RISCHI_FIN)]
    pos = np.arange(len(RISCHI_FIN))
    a3.bar(pos - 0.2, 100 * t["preso_medio"], width=0.38, color=BLU, label="prelevato in 12 mesi (media)")
    a3.bar(pos + 0.2, 100 * t["p_perso"], width=0.38, color=ARANCIO, label="conti persi in 12 mesi")
    for p, v1, v2 in zip(pos, 100 * t["preso_medio"], 100 * t["p_perso"]):
        a3.text(p - 0.2, v1 + 0.5, f"{fb._n(v1, 1)}%", ha="center", va="bottom", color=INK, fontsize=8.5)
        a3.text(p + 0.2, v2 + 0.5, f"{fb._n(v2, 1)}%", ha="center", va="bottom", color=INK, fontsize=8.5)
    a3.set_ylim(0, 1.15 * max(100 * t["preso_medio"].max(), 100 * t["p_perso"].max()))
    a3.set_xticks(pos)
    a3.set_xticklabels([f"rischio {_r(f)}" for f in RISCHI_FIN])
    a3.set_ylabel("% del conto / % dei conti", color=INK2, fontsize=9)
    a3.set_title("Conto finanziato delle due fasi, partenze dal 2010", color=INK, fontsize=10.5, loc="left")
    a3.legend(frameon=False, fontsize=8.5, loc="upper left")
    for a in (a1, a2, a3):
        a.grid(axis="y", color=GRID, lw=0.8)
        a.set_axisbelow(True)
        a.spines[["top", "right"]].set_visible(False)
        a.tick_params(colors=INK2, labelsize=8.5)
    fig.suptitle("Il paniere grande su un conto prop da 100.000, a due fasi e a una fase (con la difesa dell'EA)",
                 color=INK, fontsize=13, x=0.02, ha="left")
    fig.subplots_adjust(left=0.05, right=0.985, top=0.85, bottom=0.12, wspace=0.22)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main(cache: Path | None = None, d_h1: Path | None = None, d_m1: Path | None = None) -> dict:
    cache = Path(cache or os.environ.get("FABBRICA_CACHE", RADICE / "data" / "raw" / "fabbrica"))
    d_h1 = Path(d_h1 or gi.cartella_h1())
    d_m1 = d_m1 or (Path(os.environ["MT5_DATI"]) if "MT5_DATI" in os.environ else None)
    op, items = operazioni(cache, d_h1, d_m1)
    simboli = [x["simbolo"] for x in items]
    dati = {s: gi.carica(s, d_h1, cache)[0] for s in sorted(set(simboli))}
    P = valori(op, simboli, dati)
    res = analyse(P, op, simboli)
    pickle.dump({k: v for k, v in res.items() if k != "catena_rif"}, open(cache / "paniere_prop.pkl", "wb"))
    (RESULTS / "paniere_prop.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "paniere_prop.png")
    return res


if __name__ == "__main__":
    main()
