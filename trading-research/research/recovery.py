"""Controbilanciare le operazioni mai chiuse: chiusura di gruppo, media e copertura (oro).

Il metodo "target fisso, nessuno stop" chiude in profitto tutte le operazioni che si chiudono, ma
perde per quelle che restano aperte. Si possono controbilanciare? Qui si provano i tre modi usati
dagli EA in commercio, cercando i valori migliori su oltre sei anni di oro:

  1. Chiusura di gruppo: un'operazione ogni ora con target fisso; quando il guadagno delle
     operazioni chiuse nel ciclo piu' il valore di quelle ancora aperte arriva a +G dollari si
     chiude tutto: le vincite pagano le operazioni rimaste aperte.
  2. Media (griglia): se il prezzo va contro di D pip si apre un'altra operazione nella stessa
     direzione (lotto uguale o moltiplicato) e tutto il gruppo chiude a +T pip dal prezzo medio.
  3. Copertura a lotti crescenti (zone recovery): se il prezzo va contro di Z pip si apre
     un'operazione opposta con il lotto che serve perche' il gruppo, all'uscita (T pip oltre la
     zona), chiuda in profitto; se il prezzo torna indietro si ricopre dall'altro lato, e cosi' via.

La copertura con lotto uguale (blocco) non serve simularla: la perdita resta congelata qualunque
cosa faccia il prezzo, come uno stop loss (in piu' si paga lo swap su due posizioni).

Dati: candele da 1 minuto. Fino al 14/12/2025 PAXG (token coperto da oro fisico: segue l'oro entro
pochi decimi di punto percentuale; prezzi riscalati per raccordarsi), poi XAUUSDT perpetual di
Binance fino al 30/11/2026 (i primi giorni dopo la quotazione, 11-14/12, sono caotici e restano
fuori). Picchi isolati di Binance tolti (vedi clean). Ogni candela diventa 4 prezzi: apertura, estremo piu' vicino, altro
estremo, chiusura. Orari del CFD sull'oro (ora di New York): chiuso dalle 17 alle 18 e dal venerdi'
alle 17 alla domenica alle 18; alla riapertura si esegue al primo prezzo (gap compreso).
Prima del 2024 PAXG scambiava poco: molti minuti hanno lo stesso prezzo del minuto prima.

Broker: costo 0,20 $/oncia andata e ritorno (spread + commissione); leva 1:100; margine delle
posizioni coperte = lato piu' grande (la regola piu' favorevole); il broker chiude d'ufficio,
cominciando dalla posizione che perde di piu', quando equity / margine scende sotto il 50%.
0,01 lotti = 1 oncia; lotto massimo per operazione 100 lotti. Swap non contati (sulle posizioni
tenute per giorni o settimane peggiorerebbero tutto). Target e livelli eseguiti al loro prezzo,
nei gap al primo prezzo disponibile.

Ricerca: ogni combinazione di valori e' provata anno per anno (ogni anno si riparte da zero) e su
tutto il periodo di fila, con un conto senza limiti per misurare il capitale necessario, cioe' i
soldi che servivano sul conto per non essere mai chiusi dal broker. Test onesto (walk-forward):
ogni anno si scelgono i valori migliori sui due anni precedenti e si usano nell'anno dopo, con il
capitale che sarebbe bastato nei due anni precedenti piu' il 50%, e il broker che chiude davvero.

    python -m research.recovery
"""
from __future__ import annotations

import math
import multiprocessing as mp
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from data.binance import load_klines

RESULTS = Path(__file__).resolve().parents[1] / "results"
PIP = 0.10                     # 1 pip sull'oro = 0,10 $ di prezzo
COST = 0.20                    # $/oncia andata e ritorno
LEV = 100.0                    # leva 1:100
SO = 0.50                      # chiusura d'ufficio sotto il 50% di equity / margine
OZ0 = 1.0                      # lotto di partenza: 0,01 lotti = 1 oncia
MAX_OZ = 10_000.0              # 100 lotti per operazione
CAP = 100_000                  # posizioni aperte insieme, al massimo
SEED = 11
SAFETY = 1.5                   # nel walk-forward: capitale dei due anni prima + 50%
MIN_ACCOUNT = 1_000.0
SPLICE = "2025-12-15"          # prima PAXG, poi XAUUSDT perpetual

BASE, GRID, ZONE, RET = 0, 1, 2, 3
FAMIGLIE = {BASE: "Chiusura di gruppo", GRID: "Media (griglia)", ZONE: "Copertura a lotti crescenti",
            RET: "Chiusura sul ritracciamento"}
DIREZIONI = {0: "casuale", 1: "solo buy", 2: "solo sell", 3: "buy e sell"}


# ----------------------------------------------------------------------------- motore

@njit(cache=True)
def _float(P, cost, S):
    """Valore delle posizioni aperte al prezzo P (costi di apertura gia' pagati)."""
    return S[0] * P - S[1] + S[3] - S[2] * P - cost * (S[0] + S[2])


@njit(cache=True)
def _margin(P, lev, S):
    return max(S[0], S[2]) * P / lev


@njit(cache=True)
def _can_open(d, oz, P, cost, lev, S, finite):
    if not finite:
        return True
    nb = S[0] + (oz if d > 0 else 0.0)
    ns = S[2] + (oz if d < 0 else 0.0)
    eq = S[4] + _float(P, cost, S) - cost * oz
    return eq >= max(nb, ns) * P / lev


@njit(cache=True)
def _open(d, oz, price, tp, grp, pdir, poz, pent, ptp, pgrp, act, where, free, S, I):
    if I[1] == 0:
        I[3] = 1
        return -1
    I[1] -= 1
    k = free[I[1]]
    pdir[k] = d
    poz[k] = oz
    pent[k] = price
    ptp[k] = tp
    pgrp[k] = grp
    where[k] = I[0]
    act[I[0]] = k
    I[0] += 1
    if d > 0:
        S[0] += oz
        S[1] += oz * price
    else:
        S[2] += oz
        S[3] += oz * price
    if I[0] > I[2]:
        I[2] = I[0]
    if S[0] + S[2] > S[11]:
        S[11] = S[0] + S[2]
    return k


@njit(cache=True)
def _close(k, price, cost, pdir, poz, pent, act, where, free, S, I):
    d = pdir[k]
    oz = poz[k]
    pnl = d * (price - pent[k]) * oz - cost * oz
    if d > 0:
        S[0] -= oz
        S[1] -= oz * pent[k]
        if S[0] < 1e-9:
            S[0] = 0.0
            S[1] = 0.0
    else:
        S[2] -= oz
        S[3] -= oz * pent[k]
        if S[2] < 1e-9:
            S[2] = 0.0
            S[3] = 0.0
    j = where[k]
    last = act[I[0] - 1]
    act[j] = last
    where[last] = j
    I[0] -= 1
    where[k] = -1
    free[I[1]] = k
    I[1] += 1
    S[4] += pnl
    S[5] += pnl
    if pnl > 0:
        S[6] += 1
    else:
        S[7] += 1
        S[15] += pnl
    return pnl


@njit(cache=True)
def _stop_out(P, cost, lev, so, pdir, poz, pent, act, where, free, S, I):
    """Il broker chiude la posizione che perde di piu' finche' equity >= 50% del margine."""
    n = 0
    while I[0] > 0:
        if S[4] + _float(P, cost, S) >= so * _margin(P, lev, S):
            break
        worst = -1
        wv = 1e300
        for j in range(I[0]):
            k = act[j]
            v = pdir[k] * (P - pent[k]) * poz[k]
            if v < wv:
                wv = v
                worst = k
        S[9] += _close(worst, P, cost, pdir, poz, pent, act, where, free, S, I)
        S[8] += 1
        n += 1
    return n


@njit(cache=True)
def _lot_round(x):
    return min(10_000.0, max(1.0, math.floor(x + 0.5)))


@njit(cache=True)
def _lot_up(x):
    return min(10_000.0, max(1.0, math.ceil(x - 1e-9)))


@njit(cache=True)
def engine(px, gap, hstart, roll, day, n_days, fam, prm, finite, bal0, cost, lev, so, swl, sws, seed, cap):
    """Simula un conto su una serie di prezzi.

    prm: BASE [T, direzione, G, max aperte]; GRID [T, direzione, D, moltiplicatore, livelli];
    ZONE [T, partenza, Z, -, passi]; RET [T, direzione, A, R]. Distanze in $ di prezzo. G < 0: nessuna
    chiusura di gruppo. RET: un'operazione che va contro di A si chiude quando il prezzo recupera la
    frazione R della perdita massima (R = 0: stop a A; R = 1: chiude al prezzo di entrata).

    Restituisce (equity e saldo a fine giornata, minimo giornaliero di equity - 50% margine,
    minimo giornaliero di equity, S, I, info). S: 4 saldo, 6/7 chiusure in profitto/in perdita,
    8/9 chiusure del broker e loro risultato, 10 gruppi chiusi, 11 once aperte al massimo,
    12 gruppi chiusi in profitto, 13 swap, 14 valore delle aperte alla fine, 15 somma delle chiusure in
    perdita. I: 0 aperte alla fine,
    2 aperte insieme al massimo, 3 capacita' superata. info: 0 primo intervento del broker,
    1 conto finito, 2 indice del minimo, 3 minimo di equity - 50% margine, 4 minimo di equity.
    """
    n = px.size
    np.random.seed(seed)
    pdir = np.zeros(cap)
    poz = np.zeros(cap)
    pent = np.zeros(cap)
    ptp = np.zeros(cap)
    pgrp = np.zeros(cap, np.int64)
    pa = np.zeros(cap, np.int64)               # RET: 1 se l'operazione e' andata contro di A
    pw = np.zeros(cap)                         # RET: prezzo peggiore da allora
    act = np.zeros(cap, np.int64)
    where = np.full(cap, -1, np.int64)
    free = np.arange(cap - 1, -1, -1).astype(np.int64)
    S = np.zeros(16)
    I = np.zeros(4, np.int64)
    I[1] = cap
    S[4] = bal0
    eqc = np.full(n_days, np.nan)
    balc = np.full(n_days, np.nan)
    bufmin = np.full(n_days, np.inf)
    eqmin = np.full(n_days, np.inf)
    info = np.full(6, -1.0)
    info[3] = np.inf
    info[4] = np.inf

    T = prm[0]
    mode = int(prm[1])
    G = prm[2]
    M = int(prm[3]) if fam == 0 else 0
    RA = prm[2]
    RR = prm[3]
    D = prm[2]
    mult = prm[3]
    N = int(prm[4])
    Z = prm[2]
    target = OZ0 * (T - cost)

    minL = np.inf
    maxS = -np.inf
    side_on = np.zeros(2, np.bool_)
    side_on[0] = mode == 1 or mode == 3
    side_on[1] = mode == 2 or mode == 3
    bact = np.zeros(2, np.bool_)
    L = np.zeros(2, np.int64)
    E = np.zeros(2)
    O = np.zeros(2)
    SG = np.zeros(2)
    TPb = np.zeros(2)
    zact = False
    top = 0.0
    bot = 0.0
    upx = 0.0
    dnx = 0.0
    last = 0
    steps = 0
    cdir = 1
    dead = False
    P = px[0] if n > 0 else 0.0

    for i in range(n):
        prev = P
        P = px[i]
        g = gap[i]
        if roll[i] > 0 and I[0] > 0 and (swl != 0.0 or sws != 0.0):
            ch = roll[i] * (swl * S[0] + sws * S[2])
            S[4] += ch
            S[5] += ch
            S[13] += ch

        # ---------------------------------------------------------------- uscite
        if fam == 0:
            if P >= minL or P <= maxS:
                nminL = np.inf
                nmaxS = -np.inf
                j = 0
                while j < I[0]:
                    k = act[j]
                    if pdir[k] > 0:
                        if P >= ptp[k]:
                            _close(k, P if g else ptp[k], cost, pdir, poz, pent, act, where, free, S, I)
                            continue
                        if ptp[k] < nminL:
                            nminL = ptp[k]
                    else:
                        if P <= ptp[k]:
                            _close(k, P if g else ptp[k], cost, pdir, poz, pent, act, where, free, S, I)
                            continue
                        if ptp[k] > nmaxS:
                            nmaxS = ptp[k]
                    j += 1
                minL = nminL
                maxS = nmaxS
            if I[0] == 0:
                S[5] = 0.0
            elif G >= 0.0 and S[5] + _float(P, cost, S) >= G:
                # chiude al prezzo esatto in cui il totale tocca +G (nei gap al primo prezzo)
                fill = P
                net = S[0] - S[2]
                if not g and net != 0.0:
                    pstar = (G - S[5] + S[1] - S[3] + cost * (S[0] + S[2])) / net
                    if min(prev, P) <= pstar <= max(prev, P):
                        fill = pstar
                while I[0] > 0:
                    _close(act[I[0] - 1], fill, cost, pdir, poz, pent, act, where, free, S, I)
                S[10] += 1
                S[12] += 1
                S[5] = 0.0
                minL = np.inf
                maxS = -np.inf
        elif fam == 1:
            for b in range(2):
                if not (side_on[b] and bact[b]):
                    continue
                if (b == 0 and P >= TPb[b]) or (b == 1 and P <= TPb[b]):
                    fill = P if g else TPb[b]
                    before = S[4]
                    j = 0
                    while j < I[0]:
                        k = act[j]
                        if pgrp[k] == b:
                            _close(k, fill, cost, pdir, poz, pent, act, where, free, S, I)
                            continue
                        j += 1
                    S[10] += 1
                    if S[4] > before:
                        S[12] += 1
                    bact[b] = False
        elif fam == 3:
            j = 0
            while j < I[0]:
                k = act[j]
                e = pent[k]
                if pdir[k] > 0:
                    if P >= ptp[k]:
                        _close(k, P if g else ptp[k], cost, pdir, poz, pent, act, where, free, S, I)
                        continue
                    if pa[k] == 0:
                        if P <= e - RA:
                            if RR <= 0.0:
                                _close(k, P if g else e - RA, cost, pdir, poz, pent, act, where, free, S, I)
                                continue
                            pa[k] = 1
                            pw[k] = P
                    else:
                        if P < pw[k]:
                            pw[k] = P
                        thr = pw[k] + RR * (e - pw[k])
                        if P >= thr:
                            _close(k, P if g else thr, cost, pdir, poz, pent, act, where, free, S, I)
                            continue
                else:
                    if P <= ptp[k]:
                        _close(k, P if g else ptp[k], cost, pdir, poz, pent, act, where, free, S, I)
                        continue
                    if pa[k] == 0:
                        if P >= e + RA:
                            if RR <= 0.0:
                                _close(k, P if g else e + RA, cost, pdir, poz, pent, act, where, free, S, I)
                                continue
                            pa[k] = 1
                            pw[k] = P
                    else:
                        if P > pw[k]:
                            pw[k] = P
                        thr = pw[k] - RR * (pw[k] - e)
                        if P <= thr:
                            _close(k, P if g else thr, cost, pdir, poz, pent, act, where, free, S, I)
                            continue
                j += 1
        else:
            if zact and (P >= upx or P <= dnx):
                fill = P if g else (upx if P >= upx else dnx)
                while I[0] > 0:
                    _close(act[I[0] - 1], fill, cost, pdir, poz, pent, act, where, free, S, I)
                S[10] += 1
                if S[5] > 0.0:
                    S[12] += 1
                S[5] = 0.0
                zact = False

        # ---------------------------------------------------------------- broker
        if finite and I[0] > 0 and _stop_out(P, cost, lev, so, pdir, poz, pent, act, where, free, S, I) > 0:
            if info[0] < 0:
                info[0] = i
            if fam == 0:
                minL = -np.inf
                maxS = np.inf
            elif fam == 1:
                for b in range(2):
                    O[b] = 0.0
                    SG[b] = 0.0
                    L[b] = 0
                    E[b] = np.inf if b == 0 else -np.inf
                for j in range(I[0]):
                    k = act[j]
                    b = pgrp[k]
                    O[b] += poz[k]
                    SG[b] += poz[k] * pent[k]
                    L[b] += 1
                    if (b == 0 and pent[k] < E[b]) or (b == 1 and pent[k] > E[b]):
                        E[b] = pent[k]
                for b in range(2):
                    if O[b] > 0.0:
                        TPb[b] = SG[b] / O[b] + (T if b == 0 else -T)
                    else:
                        bact[b] = False
            elif fam == 2:
                if I[0] == 0:
                    zact = False
                    S[5] = 0.0
        if finite and I[0] == 0 and S[4] < P * OZ0 / lev * 2.0:
            dead = True                                 # non ci sono piu' soldi per aprire
            info[1] = i

        # ---------------------------------------------------------------- entrate
        if not dead:
            if fam == 0 or fam == 3:
                if hstart[i]:
                    if mode == 3:
                        if (M <= 0 or I[0] + 2 <= M) and _can_open(1.0, OZ0, P, cost, lev, S, finite) \
                                and _can_open(-1.0, OZ0, P, cost, lev, S, finite):
                            k = _open(1.0, OZ0, P, P + T, 0, pdir, poz, pent, ptp, pgrp, act, where, free, S, I)
                            if k >= 0:
                                pa[k] = 0
                                pw[k] = P
                            k = _open(-1.0, OZ0, P, P - T, 0, pdir, poz, pent, ptp, pgrp, act, where, free, S, I)
                            if k >= 0:
                                pa[k] = 0
                                pw[k] = P
                            minL = min(minL, P + T)
                            maxS = max(maxS, P - T)
                    elif M <= 0 or I[0] < M:
                        if mode == 1:
                            d = 1.0
                        elif mode == 2:
                            d = -1.0
                        else:
                            d = 1.0 if np.random.random() < 0.5 else -1.0
                        if _can_open(d, OZ0, P, cost, lev, S, finite):
                            k = _open(d, OZ0, P, P + d * T, 0, pdir, poz, pent, ptp, pgrp, act, where, free, S, I)
                            if k >= 0:
                                pa[k] = 0
                                pw[k] = P
                            if d > 0:
                                minL = min(minL, P + T)
                            else:
                                maxS = max(maxS, P - T)
            elif fam == 1:
                for b in range(2):
                    if not side_on[b]:
                        continue
                    db = 1.0 if b == 0 else -1.0
                    if not bact[b]:
                        if _can_open(db, OZ0, P, cost, lev, S, finite):
                            _open(db, OZ0, P, 0.0, b, pdir, poz, pent, ptp, pgrp, act, where, free, S, I)
                            bact[b] = True
                            L[b] = 1
                            E[b] = P
                            O[b] = OZ0
                            SG[b] = OZ0 * P
                            TPb[b] = P + db * T
                    else:
                        while L[b] < N:
                            lvl = E[b] - db * D
                            if (b == 0 and P > lvl) or (b == 1 and P < lvl):
                                break
                            fill = P if g else lvl
                            oz = _lot_round(OZ0 * mult ** L[b])
                            if not _can_open(db, oz, P, cost, lev, S, finite):
                                break
                            if _open(db, oz, fill, 0.0, b, pdir, poz, pent, ptp, pgrp, act, where, free, S, I) < 0:
                                break
                            L[b] += 1
                            E[b] = fill
                            O[b] += oz
                            SG[b] += oz * fill
                            TPb[b] = SG[b] / O[b] + db * T
            else:
                if not zact:
                    d0 = 1 if mode == 1 else cdir
                    if _can_open(float(d0), OZ0, P, cost, lev, S, finite):
                        cdir = -cdir
                        _open(float(d0), OZ0, P, 0.0, 0, pdir, poz, pent, ptp, pgrp, act, where, free, S, I)
                        zact = True
                        S[5] = 0.0
                        if d0 > 0:
                            top = P
                            bot = P - Z
                        else:
                            bot = P
                            top = P + Z
                        upx = top + T
                        dnx = bot - T
                        last = d0
                        steps = 1
                elif steps < N:
                    if last > 0 and P <= bot:
                        fill = P                        # ordine stop: eseguito al prezzo reale
                        if fill > dnx + cost:
                            oz = _lot_up((target - S[5] - _float(dnx, cost, S)) / (fill - dnx - cost))
                            if _can_open(-1.0, oz, P, cost, lev, S, finite):
                                _open(-1.0, oz, fill, 0.0, 0, pdir, poz, pent, ptp, pgrp, act, where, free, S, I)
                                last = -1
                                steps += 1
                    elif last < 0 and P >= top:
                        fill = P
                        if fill < upx - cost:
                            oz = _lot_up((target - S[5] - _float(upx, cost, S)) / (upx - fill - cost))
                            if _can_open(1.0, oz, P, cost, lev, S, finite):
                                _open(1.0, oz, fill, 0.0, 0, pdir, poz, pent, ptp, pgrp, act, where, free, S, I)
                                last = 1
                                steps += 1

        # ---------------------------------------------------------------- registro
        eq = S[4] + _float(P, cost, S)
        buf = eq - so * _margin(P, lev, S)
        dd = day[i]
        eqc[dd] = eq
        balc[dd] = S[4]
        if buf < bufmin[dd]:
            bufmin[dd] = buf
        if eq < eqmin[dd]:
            eqmin[dd] = eq
        if buf < info[3]:
            info[3] = buf
            info[2] = i
        if eq < info[4]:
            info[4] = eq
        if dead:
            break
    S[14] = _float(P, cost, S)
    return eqc, balc, bufmin, eqmin, S, I, info


# ----------------------------------------------------------------------------- dati

def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Toglie i picchi isolati (stampe fuori mercato di Binance che sul CFD dell'oro non esistono).

    Ogni prezzo della candela resta entro un margine dalla mediana delle chiusure vicine (5 minuti):
    margine = 15 volte l'escursione mediana dell'ora precedente, almeno 5 $. I movimenti veri, che
    durano piu' di un paio di minuti, spostano la mediana e restano.
    """
    ref = df["close"].rolling(5, center=True, min_periods=1).median()
    rng = (df["high"] - df["low"]).rolling(60, min_periods=10).median().shift(1)
    cap = np.maximum(5.0, 15.0 * rng.fillna(rng.median()))
    out = df.copy()
    for c in ("open", "high", "low", "close"):
        out[c] = df[c].clip(ref - cap, ref + cap)
    out["high"] = out[["open", "high", "close"]].max(axis=1)
    out["low"] = out[["open", "low", "close"]].min(axis=1)
    changed = int((out[["open", "high", "low", "close"]] != df[["open", "high", "low", "close"]]).any(axis=1).sum())
    return out, changed


def load_gold() -> dict:
    """Candele da 1 minuto dell'oro, agosto 2020 -> novembre 2026, solo negli orari del CFD."""
    x = load_klines("um", "XAUUSDT", "1m")
    p = load_klines("spot", "PAXGUSDT", "1m")
    s = pd.Timestamp(SPLICE, tz="UTC")              # i primi giorni del perpetual sono caotici
    x = x[x.index >= s]
    p = p[p.index < s]
    cols = ["open", "high", "low", "close"]
    k = float(x["open"].iloc[0] / p["close"].iloc[-1])
    p, cp = clean(p[cols] * k)
    x, cx = clean(x[cols])
    g = ticks_from_minutes(pd.concat([p, x]))
    g.update({"splice": s, "k": k, "puliti": cp + cx})
    return g


def ticks_from_minutes(df: pd.DataFrame) -> dict:
    """4 prezzi per candela, solo negli orari del CFD, con riaperture, inizio ora e rollover."""
    cols = ["open", "high", "low", "close"]
    ny = df.index.tz_convert("America/New_York")
    dow, hr = ny.dayofweek.to_numpy(), ny.hour.to_numpy()
    closed = (dow == 5) | ((dow == 4) & (hr >= 17)) | ((dow == 6) & (hr < 18)) | (hr == 17)
    df = df[~closed]
    ny = df.index.tz_convert("America/New_York")
    o, h, lo, c = (df[c_].to_numpy(np.float64) for c_ in cols)
    up_first = (h - o) <= (o - lo)
    px = np.column_stack([o, np.where(up_first, h, lo), np.where(up_first, lo, h), c]).ravel()
    tb = df.index.as_unit("ms").asi8
    t = (tb[:, None] + np.array([0, 15_000, 30_000, 45_000], dtype=np.int64)).ravel()
    nb = tb.size
    gap_bar = np.r_[True, np.diff(tb) > 60_000]
    first = np.zeros((nb, 4), dtype=np.bool_)
    gap = first.copy()
    gap[:, 0] = gap_bar
    hstart = first.copy()
    hstart[:, 0] = (df.index.minute == 0)
    roll = np.zeros((nb, 4), dtype=np.int64)
    nyh, nyd = ny.hour.to_numpy(), ny.dayofweek.to_numpy()
    reopen = gap_bar & (nyh == 18) & (nyd != 6)        # dopo la pausa delle 17, non la domenica
    roll[:, 0] = np.where(reopen, np.where(nyd == 2, 3, 1), 0)
    dates = df.index.tz_convert("UTC").date
    day_bar, days = pd.factorize(pd.Index(dates))
    day = np.repeat(day_bar.astype(np.int64), 4)
    years = np.repeat(df.index.year.to_numpy(), 4)
    return {"t": t, "px": px, "gap": gap.ravel(), "hstart": hstart.ravel(), "roll": roll.ravel(),
            "day": day, "n_days": int(len(days)), "days": pd.to_datetime(np.array(days, dtype="datetime64[D]")),
            "year": years, "candele": int(nb)}


def year_slices(g: dict) -> dict[int, tuple[int, int]]:
    yrs = g["year"]
    out = {}
    for y in np.unique(yrs):
        idx = np.flatnonzero(yrs == y)
        out[int(y)] = (int(idx[0]), int(idx[-1]) + 1)
    return out


def run(g: dict, fam: int, prm, a: int = 0, b: int | None = None, finite: bool = False, bal0: float = 0.0,
        swap: tuple[float, float] = (0.0, 0.0)):
    b = g["px"].size if b is None else b
    return engine(g["px"][a:b], g["gap"][a:b], g["hstart"][a:b], g["roll"][a:b], g["day"][a:b], g["n_days"],
                  fam, np.asarray(prm, dtype=np.float64), finite, bal0, COST, LEV, SO, swap[0], swap[1], SEED, CAP)


def summary(out, bal0: float = 0.0) -> dict:
    eqc, balc, bufmin, eqmin, S, I, info = out
    return {"risultato": float(S[4] + S[14] - bal0), "capitale": float(max(0.0, -info[3])),
            "minimo": float(info[4] - bal0), "chiuse_profitto": int(S[6]), "chiuse_perdita": int(S[7]),
            "gruppi": int(S[10]), "gruppi_profitto": int(S[12]), "forzate": int(S[8]), "perdita_forzata": float(S[9]),
            "aperte_fine": int(I[0]), "valore_aperte": float(S[14]), "once_max": float(S[11]),
            "aperte_max": int(I[2]), "pieno": int(I[3]), "intervento": int(info[0]), "finito": int(info[1]),
            "saldo": float(S[4]), "swap": float(S[13]), "perdite": float(S[15])}


# ----------------------------------------------------------------------------- combinazioni

def configs() -> list[tuple[int, tuple]]:
    out = []
    for T, mode, G, M in product((12, 30, 100), (0, 1, 2, 3), (-1.0, 0.0, 5.0, 50.0), (0, 10)):
        out.append((BASE, (T * PIP, mode, G, M, 0.0)))
    for mode, D, m, N, T in product((1, 2, 3), (20, 50, 100, 200, 500, 1000), (1.0, 1.5, 2.0), (3, 5, 10, 20, 50),
                                    (12, 50, 200)):
        out.append((GRID, (T * PIP, mode, D * PIP, m, N)))
    for Z, T, N in product((20, 50, 100, 200, 500, 1000), (20, 50, 100, 200, 500), (3, 5, 8, 12, 30)):
        out.append((ZONE, (T * PIP, 0, Z * PIP, 0.0, N)))
    return out


def configs_ret() -> list[tuple[int, tuple]]:
    """Chiusura sul ritracciamento: target T, direzione, soglia A, frazione R recuperata."""
    return [(RET, (T * PIP, mode, A * PIP, R, 0.0))
            for T, mode, A, R in product((12, 30, 100), (0, 1, 2, 3), (20, 50, 100, 200, 500, 1000),
                                         (0.0, 0.25, 0.5, 0.75, 1.0))]


def uscita_ret(A: float, R: float) -> str:
    if R <= 0:
        return f"stop a {A / PIP:.0f} pip"
    if R >= 1:
        return f"se va contro di {A / PIP:.0f} pip chiude quando torna al prezzo di entrata"
    return f"se va contro di {A / PIP:.0f} pip chiude quando recupera il {R * 100:.0f}% della perdita massima"


def describe(fam: int, prm) -> str:
    T, mode, x, y, N = prm
    tp = f"{T / PIP:.0f}"
    if fam == RET:
        return f"ogni ora, {DIREZIONI[int(mode)]}, target {tp} pip, {uscita_ret(x, y)}"
    if fam == BASE:
        g = "senza chiusura di gruppo" if x < 0 else f"chiude tutto a +{x:.0f} $"
        mx = "senza limite di aperte" if y <= 0 else f"massimo {y:.0f} aperte"
        return f"ogni ora, {DIREZIONI[int(mode)]}, target {tp} pip, {g}, {mx}"
    if fam == GRID:
        lot = "lotto uguale" if y == 1.0 else f"lotto x{y:g}".replace(".", ",")
        return f"{DIREZIONI[int(mode)]}, nuova operazione ogni {x / PIP:.0f} pip contro, {lot}, " \
               f"massimo {N:.0f} operazioni, chiude a +{tp} pip dal prezzo medio"
    return f"zona di {x / PIP:.0f} pip, uscita a {tp} pip oltre la zona, massimo {N:.0f} coperture"


_G: dict = {}


def _work(task):
    fam, prm = task
    g = _G
    rows = {}
    for y, (a, b) in g["slices"].items():
        rows[y] = summary(run(g, fam, prm, a, b))
    rows["tutto"] = summary(run(g, fam, prm))
    return fam, prm, rows


def search(g: dict, workers: int = 4, tasks: list | None = None) -> pd.DataFrame:
    _G.clear()
    _G.update(g)
    _G["slices"] = year_slices(g)
    tasks = configs() if tasks is None else tasks
    t0 = time.time()
    ctx = mp.get_context("fork")
    recs = []
    with ProcessPoolExecutor(workers, mp_context=ctx) as ex:
        for k, (fam, prm, rows) in enumerate(ex.map(_work, tasks, chunksize=4)):
            rec = {"famiglia": fam, "prm": prm, "valori": describe(fam, prm)}
            for per, r in rows.items():
                for key, v in r.items():
                    rec[f"{key}_{per}"] = v
            recs.append(rec)
            if (k + 1) % 100 == 0:
                print(f"  {k + 1}/{len(tasks)} combinazioni ({time.time() - t0:.0f} s)", flush=True)
    return pd.DataFrame(recs)


# ----------------------------------------------------------------------------- analisi

CAP_MAX = 100_000.0            # conti fino a 100.000 $
SWAP_EX = 0.30                 # esempio di swap, $ per oncia a notte
COLORI = {BASE: "#257de0", GRID: "#f47230", ZONE: "#00b894"}


def add_scores(df: pd.DataFrame, years: list[int]) -> pd.DataFrame:
    res = df[[f"risultato_{y}" for y in years]]
    cap = df[[f"capitale_{y}" for y in years]].max(axis=1)
    return df.assign(cap_anno=cap, somma=res.sum(axis=1), ogni_anno=(res > 0).all(axis=1),
                     resa=res.sum(axis=1) / np.maximum(cap, MIN_ACCOUNT))


def best(df: pd.DataFrame, fam: int) -> pd.Series:
    d = df[(df.famiglia == fam) & (df.cap_anno <= CAP_MAX)]
    return d.sort_values("resa", ascending=False).iloc[0]


def twin(df: pd.DataFrame, fam: int, prm, mode: int) -> pd.Series | None:
    key = (prm[0], mode, prm[2], prm[3], prm[4])
    m = df[(df.famiglia == fam) & df.prm.apply(lambda p: tuple(p) == key)]
    return m.iloc[0] if len(m) else None


def walk_forward(df: pd.DataFrame, g: dict, fam: int, years: list[int]) -> list[dict]:
    """Ogni anno: valori migliori sui due anni prima, conto = capitale che bastava allora + 50%."""
    sl = year_slices(g)
    d = df[df.famiglia == fam]
    rows = []
    for y in years[2:]:
        tr = [y - 2, y - 1]
        cap_tr = d[[f"capitale_{t}" for t in tr]].max(axis=1)
        pnl_tr = d[[f"risultato_{t}" for t in tr]].sum(axis=1)
        score = (pnl_tr / np.maximum(cap_tr, MIN_ACCOUNT))[cap_tr <= CAP_MAX]
        r = d.loc[score.idxmax()]
        conto = max(MIN_ACCOUNT, SAFETY * float(cap_tr[r.name]))
        a, b = sl[y]
        out = run(g, fam, r.prm, a, b, finite=True, bal0=conto)
        s = summary(out, conto)
        morto = s["finito"] >= 0 or conto + s["risultato"] <= 0
        giorno = g["days"][g["day"][a + s["finito"]]] if s["finito"] >= 0 else None
        eq = pd.Series(out[0], index=g["days"]).dropna()
        rows.append({"anno": y, "valori": r.valori, "prm": r.prm, "passato": float(pnl_tr[r.name]),
                     "cap_passato": float(cap_tr[r.name]), "conto": conto, "risultato": s["risultato"],
                     "finale": conto + s["risultato"], "massimo": float(eq.max()), "giorno_max": eq.idxmax(),
                     "pct": s["risultato"] / conto, "azzerato": morto, "giorno": giorno, "forzate": s["forzate"],
                     "eqc": out[0]})
    return rows


def overlap_check(tops: dict) -> dict:
    """Stessi valori sullo stesso periodo con due prezzi dell'oro quasi uguali (PAXG e XAUUSDT)."""
    x = load_klines("um", "XAUUSDT", "1m")
    p = load_klines("spot", "PAXGUSDT", "1m")
    a, b = pd.Timestamp(SPLICE, tz="UTC"), p.index[-1] + pd.Timedelta(minutes=1)
    cols = ["open", "high", "low", "close"]
    gx = ticks_from_minutes(clean(x[(x.index >= a) & (x.index < b)][cols])[0])
    gp = ticks_from_minutes(clean(p[(p.index >= a) & (p.index < b)][cols])[0])
    out = {}
    for fam, r in tops.items():
        out[fam] = (summary(run(gx, fam, r.prm)), summary(run(gp, fam, r.prm)))
    return out, a, b - pd.Timedelta(minutes=1)


def gold_daily(g: dict) -> pd.Series:
    last = pd.Series(g["px"]).groupby(g["day"]).last()
    return pd.Series(last.to_numpy(), index=g["days"][last.index.to_numpy()])


# ----------------------------------------------------------------------------- grafico

def plot_year(g: dict, wf: dict, year: int, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    rows = wf_rows(wf, year)
    fine = max(r["giorno"] for r in rows if r["giorno"] is not None) if any(r["azzerato"] for r in rows) else None
    x0 = pd.Timestamp(f"{year}-01-01")
    x1 = (fine + pd.Timedelta(days=27)) if fine is not None else pd.Timestamp(f"{year}-12-31")
    gold = gold_daily(g)
    gold = gold[(gold.index >= x0) & (gold.index <= x1)]
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7.4), sharex=True, gridspec_kw={"height_ratios": [1, 1.7]})
    ink, ink2, grid = "#191919", "#666666", "#e6e6e6"
    ax1.plot(gold.index, gold.to_numpy(), color="#8a8a8a", lw=2)
    ax1.set_ylabel("Oro (\\$ per oncia)", color=ink2)
    hi = gold.idxmax()
    ax1.annotate(f"{_n(gold.max(), sign=False)} \\$ il {hi:%d/%m}", xy=(hi, gold.max()), xytext=(8, -2),
                 textcoords="offset points", color=ink2, fontsize=9, va="top")
    ax2.axhline(100, color="#bdbdbd", lw=1, ls="--")
    ax2.text(x1, 104, "deposito iniziale", color=ink2, fontsize=9, ha="right", va="bottom")
    ax2.axhline(0, color=ink2, lw=1)
    top, picco = 100.0, None
    for fam, r in zip(wf, rows):
        eq = pd.Series(r["eqc"], index=g["days"]).dropna()
        pct = (eq / r["conto"] * 100).clip(lower=0)
        if r["azzerato"]:
            esito = f"azzerato il {r['giorno']:%d/%m}"
        else:
            esito = f"fine anno {_pct(r['pct'])}"
        lab = f"{FAMIGLIE[fam]}: deposito {_n(r['conto'], sign=False)} \\$, {esito}"
        ax2.plot(pct.index, pct.to_numpy(), color=COLORI[fam], lw=2, label=lab)
        if r["azzerato"]:
            ax2.plot([pct.index[-1]], [pct.iloc[-1]], marker="o", ms=8, color=COLORI[fam], mec="white", mew=2,
                     zorder=5)
        if float(pct.max()) > top:
            top = float(pct.max())
            picco = (pct.idxmax(), top, r["massimo"])
    if picco is not None and picco[1] > 300:
        ax2.annotate(f"{_n(picco[2], sign=False)} \\$ il {picco[0]:%d/%m}", xy=(picco[0], picco[1]), xytext=(8, -2),
                     textcoords="offset points", color=ink, fontsize=9, va="top")
    ax2.set_ylim(-8, top * 1.1)
    ax2.set_xlim(x0 - pd.Timedelta(days=2), x1 + pd.Timedelta(days=1))
    ax2.set_ylabel("Valore del conto (% del deposito)", color=ink2)
    ax2.legend(loc="upper right", frameon=False, fontsize=9, handlelength=1.6)
    for ax in (ax1, ax2):
        ax.grid(axis="y", color=grid, lw=0.8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(colors=ink2, labelsize=9)
    ax2.xaxis.set_major_locator(mdates.MonthLocator())
    ax2.xaxis.set_minor_locator(mdates.MonthLocator(bymonthday=15))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m/%y"))
    fig.suptitle(f"{year}: i valori migliori dei due anni prima, usati con un conto vero", color=ink, fontsize=13,
                 x=0.07, ha="left")
    fig.text(0.07, 0.925, "Deposito = capitale che sarebbe bastato nei due anni precedenti + 50%. "
                          "Il broker chiude sotto il 50% di margine. 0,01 lotti di partenza, senza swap.",
             color=ink2, fontsize=9, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    fig.savefig(path, dpi=200)
    plt.close(fig)


def wf_rows(wf: dict, year: int) -> list[dict]:
    return [next(x for x in rows if x["anno"] == year) for rows in wf.values()]


# ----------------------------------------------------------------------------- ritracciamento

A_ESEMPIO = 100 * PIP              # soglia degli esempi: 100 pip = 10 $ di prezzo
R_VALORI = (0.0, 0.25, 0.5, 0.75, 1.0)


def _sel(df: pd.DataFrame, fam: int, prm) -> pd.Series:
    m = df[(df.famiglia == fam) & df.prm.apply(lambda p: bool(np.allclose(p, prm)))]
    return m.iloc[0]


def _nome_r(R: float, A: float = A_ESEMPIO) -> str:
    if R <= 0:
        return f"stop a {A / PIP:.0f} pip"
    if R >= 1:
        return "chiude quando torna al prezzo di entrata"
    return f"chiude quando recupera il {R * 100:.0f}% della perdita"


def _costi(r: pd.Series, per: str = "tutto") -> float:
    return COST * OZ0 * (r[f"chiuse_profitto_{per}"] + r[f"chiuse_perdita_{per}"] + r[f"aperte_fine_{per}"])


def report_ret(df: pd.DataFrame, dr: pd.DataFrame, years: list[int], wf_r: list[dict], top_r: pd.Series) -> list[str]:
    L = []
    w = L.append
    base = _sel(df, BASE, (12 * PIP, 0, -1.0, 0, 0.0))
    u = dr[dr.prm.apply(lambda p: p[1] == 0 and abs(p[0] - 12 * PIP) < 1e-9)]
    sel = {R: _sel(dr, RET, (12 * PIP, 0, A_ESEMPIO, R, 0.0)) for R in R_VALORI}
    w("## Chiudere le perdite sul ritracciamento")
    w("")
    w("Invece di aspettare che un'operazione in perdita torni al target, si aspetta che vada contro di A pip e poi "
      "la si chiude sul primo rimbalzo che recupera una parte R della perdita massima. Esempio con A = 200 pip e "
      "R = 50%: buy a 4.400, il prezzo scende a 4.380 e poi fino a 4.360 (-40 $); si chiude quando risale a 4.380, "
      "perdendo 20 $ invece di 40. R = 0 e' un normale stop a A pip; R = 100% chiude quando il prezzo torna a quello "
      "di entrata (si pagano solo i costi).")
    w("")
    w(f"Il sistema di partenza (un'operazione ogni ora, direzione casuale, target 12 pip, 0,01 lotti), con "
      f"A = {A_ESEMPIO / PIP:.0f} pip ({_n(A_ESEMPIO, sign=False)} $) e diversi R, tutto il periodo di fila:")
    w("")
    w("| Uscita dalle perdite | Chiuse in profitto | Chiuse in perdita | Perdita media | Mai chiuse | Risultato | "
      "Capitale necessario |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    w(f"| nessuna (com'e' ora) | {_n(base.chiuse_profitto_tutto, sign=False)} | 0 | - | "
      f"{_n(base.aperte_fine_tutto, sign=False)} | **{_n(base.risultato_tutto)} $** | "
      f"{_n(base.capitale_tutto, sign=False)} $ |")
    for R in reversed(R_VALORI):
        r = sel[R]
        media = r.perdite_tutto / max(r.chiuse_perdita_tutto, 1)
        w(f"| {_nome_r(R)} | {_n(r.chiuse_profitto_tutto, sign=False)} | {_n(r.chiuse_perdita_tutto, sign=False)} | "
          f"{_n(media, 1)} $ | {_n(r.aperte_fine_tutto, sign=False)} | **{_n(r.risultato_tutto)} $** | "
          f"{_n(r.capitale_tutto, sign=False)} $ |")
    w("")
    r50, r0 = sel[0.5], sel[0.0]
    m50 = r50.perdite_tutto / r50.chiuse_perdita_tutto
    m0 = r0.perdite_tutto / r0.chiuse_perdita_tutto
    scesa = (-m50 - COST * OZ0) / (1 - 0.5) / OZ0
    w("Chiudere sul rimbalzo toglie le operazioni mai chiuse e taglia perdita e capitale necessario, ma solo se non "
      "si aspetta troppo: aspettando un rimbalzo grande, o il ritorno al prezzo di entrata, restano aperte proprio "
      f"le operazioni che non tornano mai. E la perdita media e' quasi quella dello stop ({_n(m50, 1)} $ contro "
      f"{_n(m0, 1)} $): prima di rimbalzare del 50% il prezzo e' sceso in media di circa {_n(scesa, sign=False)} $.")
    w("")
    w("Tutte le combinazioni di soglia e recupero per lo stesso sistema (risultato in $ su tutto il periodo; tra "
      "parentesi il capitale necessario):")
    w("")
    w("| Soglia | " + " | ".join(("stop" if R <= 0 else "prezzo di entrata" if R >= 1 else f"recupera il {R * 100:.0f}%")
                                 for R in R_VALORI) + " |")
    w("|---|" + "---:|" * len(R_VALORI))
    for A in sorted({p[2] for p in u.prm}):
        cells = []
        for R in R_VALORI:
            r = _sel(u, RET, (12 * PIP, 0, A, R, 0.0))
            cells.append(f"{_n(r.risultato_tutto)} ({_n(r.capitale_tutto, sign=False)})")
        w(f"| {A / PIP:.0f} pip | " + " | ".join(cells) + " |")
    w("")
    lordo = [r.risultato_tutto + _costi(r) for _, r in u.iterrows() if r.prm[3] <= 0.5 and r.prm[2] <= 200 * PIP]
    w(f"Tutte in perdita. Prima dei costi, con soglia fino a 200 pip e recupero fino al 50%, il risultato va da "
      f"{_n(min(lordo))} a {_n(max(lordo))} $, mentre i costi pagati sono circa {_n(round(_costi(r50), -2), sign=False)} $ "
      f"({_n(_costi(r50) / COST / OZ0, sign=False)} operazioni per 0,20 $): nemmeno la migliore li copre. Anno per "
      "anno, con soglia 100 pip:")
    w("")
    w("| Uscita dalle perdite | " + " | ".join(str(y) for y in years) + " | Totale |")
    w("|---|" + "---:|" * (len(years) + 1))
    for R in (0.0, 0.5):
        r = sel[R]
        w(f"| {_nome_r(R)} | " + " | ".join(_n(r[f'risultato_{y}']) for y in years)
          + f" | **{_n(r.risultato_tutto)}** |")
    w("")
    w("Il rimbalzo fa un po' meglio dello stop negli anni in cui l'oro oscilla (e prima del 2024 i dati PAXG, meno "
      "precisi, esagerano i rimbalzi) e peggio nel 2025-2026, anni di tendenze forti: quando il prezzo corre, "
      "le operazioni contro rimbalzano poco e chiudono piu' lontano.")
    w("")
    n_dir = {m: dr[dr.prm.apply(lambda p, m=m: p[1] == m)] for m in range(4)}
    n_ult = (n_dir[0][[f"risultato_{y}" for y in years[-2:]]] < 0).all(axis=1).sum()
    w(f"Guardando il passato su tutte le {len(dr)} combinazioni (target 12, 30, 100 pip; quattro direzioni; soglia "
      "20, 50, 100, 200, 500, 1000 pip; recupero 0, 25, 50, 75, 100%): "
      + (f"in guadagno ogni anno {int(dr.ogni_anno.sum())}" if dr.ogni_anno.any() else "nessuna e' in guadagno ogni anno")
      + f"; in guadagno su tutto il periodo {int((dr.risultato_tutto > 0).sum())}: "
      + ", ".join(f"{DIREZIONI[m]} {int((d.risultato_tutto > 0).sum())} su {len(d)}" for m, d in n_dir.items())
      + ". Con direzione casuale, negli ultimi due anni ("
      + " e ".join(str(y) for y in years[-2:]) + f") perdono {int(n_ult)} combinazioni su {len(n_dir[0])}"
      + f". La migliore: {top_r.valori}, {_n(top_r.somma)} $ con {_n(top_r.cap_anno, sign=False)} $ di capitale "
        "nell'anno peggiore. Stessi valori, cambia solo la direzione:")
    w("")
    w("| Direzione | " + " | ".join(str(y) for y in years) + " | Totale | Capitale anno peggiore |")
    w("|---|" + "---:|" * (len(years) + 2))
    for mode in range(4):
        t = twin(dr, RET, top_r.prm, mode)
        if t is None:
            continue
        w(f"| {DIREZIONI[mode]} | " + " | ".join(_n(t[f'risultato_{y}']) for y in years)
          + f" | **{_n(t.somma)}** | {_n(t.cap_anno, sign=False)} |")
    w("")
    w("Valori scelti prima (migliori dei due anni precedenti), conto vero come sopra:")
    w("")
    L.extend(_wf_table(wf_r))
    w("")
    n_pari = sum(r["prm"][3] >= 1.0 for r in wf_r)
    if n_pari:
        w(f"Il test sceglie spesso proprio le varianti che aspettano il ritorno al prezzo di entrata ({n_pari} anni su "
          f"{len(wf_r)}): nei due anni prima sembravano le migliori, perche' quasi tutte le operazioni tornavano; poi "
          "arriva il movimento che non torna.")
        w("")
    w("![ritracciamento](recovery_ritracciamento.png)")
    w("")
    return L


def plot_ret(df: pd.DataFrame, dr: pd.DataFrame, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    base = _sel(df, BASE, (12 * PIP, 0, -1.0, 0, 0.0))
    rows = [("Nessuna uscita (com'e' ora)", base, "#8a8a8a")]
    for R in reversed(R_VALORI):
        nome = _nome_r(R)
        rows.append((nome[0].upper() + nome[1:], _sel(dr, RET, (12 * PIP, 0, A_ESEMPIO, R, 0.0)), "#257de0"))
    ink, ink2, grid = "#191919", "#666666", "#e6e6e6"
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.6), sharey=True)
    y = np.arange(len(rows))[::-1]
    res = np.array([r.risultato_tutto for _, r, _ in rows])
    cap = np.array([r.capitale_tutto for _, r, _ in rows])
    col = [c for _, _, c in rows]
    ax1.barh(y, res, color=col, height=0.62)
    ax2.barh(y, cap, color=col, height=0.62)
    for yy, v in zip(y, res):
        ax1.text(v - abs(res).max() * 0.02, yy, f"{_n(v)} \\$", va="center", ha="right", fontsize=9, color=ink)
    for yy, v in zip(y, cap):
        ax2.text(v + cap.max() * 0.02, yy, f"{_n(v, sign=False)} \\$", va="center", ha="left", fontsize=9, color=ink)
    ax1.set_xlim(res.min() * 1.42, 0)
    ax2.set_xlim(0, cap.max() * 1.42)
    ax1.set_yticks(y, [n for n, _, _ in rows])
    ax1.set_title("Risultato in sei anni", color=ink, fontsize=10, loc="left")
    ax2.set_title("Capitale necessario", color=ink, fontsize=10, loc="left")
    fmt = FuncFormatter(lambda v, _: f"{_n(v / 1000, sign=v < 0)}k" if v else "0")
    for ax in (ax1, ax2):
        ax.xaxis.set_major_formatter(fmt)
        ax.grid(axis="x", color=grid, lw=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(colors=ink2, labelsize=9, length=0)
    ax1.axvline(0, color=ink2, lw=1)
    fig.suptitle("Chiudere le perdite sul rimbalzo: si perde molto meno, ma si perde", color=ink, fontsize=13,
                 x=0.02, ha="left")
    fig.text(0.02, 0.885, "Un'operazione ogni ora, direzione casuale, target 12 pip, 0,01 lotti, oro 2020-2026. "
                          f"Uscite dopo {A_ESEMPIO / PIP:.0f} pip contro. Costi pagati: circa "
                          f"{_n(round(_costi(rows[3][1]), -2), sign=False)} \\$.", color=ink2, fontsize=9,
             ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(path, dpi=200)
    plt.close(fig)


# ----------------------------------------------------------------------------- testo

def _n(x: float, dec: int = 0, sign: bool = True) -> str:
    s = f"{x:+,.{dec}f}" if sign else f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _pct(x: float) -> str:
    return _n(100 * x, 0) + "%"


def _esito(r: dict) -> str:
    if r["azzerato"]:
        quando = f" il {r['giorno']:%d/%m}" if r["giorno"] is not None else ""
        return f"**azzerato{quando}**"
    return _pct(r["pct"])


def _wf_table(rows: list[dict]) -> list[str]:
    out = ["| Anno | Valori scelti (migliori nei due anni prima) | Deposito | Valore massimo | Valore finale | Esito |",
           "|---|---|---:|---:|---:|---|"]
    for r in rows:
        out.append(f"| {r['anno']} | {r['valori']} | {_n(r['conto'], sign=False)} | "
                   f"{_n(r['massimo'], sign=False)} ({r['giorno_max']:%d/%m}) | "
                   f"{_n(max(r['finale'], 0.0), sign=False)} | {_esito(r)} |")
    dep = sum(r["conto"] for r in rows)
    kept = sum(max(r["finale"], 0.0) for r in rows)
    nz = sum(r["azzerato"] for r in rows)
    out += ["", f"Conti azzerati: {nz} su {len(rows)}. Versati in tutto {_n(dep, sign=False)} $ (un conto nuovo ogni "
                f"anno), rimasti {_n(kept, sign=False)} $: {_n(kept - dep)} $."]
    return out


def report(g: dict, df: pd.DataFrame, years: list[int], wf: dict, tops: dict, over, swaps: dict,
           dr: pd.DataFrame, wf_r: list[dict], top_r: pd.Series) -> str:
    L = []
    w = L.append
    base = df[(df.famiglia == BASE) & df.prm.apply(lambda p: tuple(p) == (12 * PIP, 0, -1.0, 0, 0.0))].iloc[0]
    first, last = g["days"][0], g["days"][-1]
    gold = gold_daily(g)
    w("# Controbilanciare le operazioni mai chiuse")
    w("")
    w("Con target fisso e nessuno stop ogni operazione chiusa e' in profitto, ma quelle che non si chiudono mai "
      "fanno perdere tutto. Si possono controbilanciare? Qui si provano i modi usati dagli EA in commercio, "
      f"cercando i valori migliori su oltre sei anni di oro ({first:%d/%m/%Y} -> {last:%d/%m/%Y}), con le regole "
      "vere del broker (margine, leva 1:100, chiusura d'ufficio sotto il 50%). Si parte sempre da 0,01 lotti. "
      "Codice: `research/recovery.py`.")
    w("")
    w("## I modi per controbilanciare")
    w("")
    w("1. **Blocco** (copertura con lo stesso lotto): quando un buy perde, si apre un sell uguale. Esempio: buy a "
      "4.429, il prezzo scende a 4.300, si apre il sell. Da quel momento la coppia vale -129 $ a qualunque prezzo: "
      "a 4.429 il buy vale 0 e il sell -129; a 3.626 il buy vale -803 e il sell +674: sempre -129, piu' lo swap "
      "su due posizioni. E' uno stop loss che non chiude: la perdita resta, congelata. Non serve simularlo.")
    w("2. **Chiusura di gruppo**: un'operazione ogni ora con target fisso; quando il guadagno delle chiuse piu' il "
      "valore delle aperte arriva a +G $, si chiude tutto. Le vincite pagano quelle rimaste aperte.")
    w("3. **Media (griglia)**: se il prezzo va contro di D pip si apre un'altra operazione nella stessa direzione "
      "(lotto uguale o moltiplicato); tutto il gruppo chiude a +T pip dal prezzo medio.")
    w("4. **Copertura a lotti crescenti** (zone recovery): se il prezzo va contro di Z pip si apre un'operazione "
      "opposta con il lotto che serve perche' il gruppo, all'uscita (T pip oltre la zona), chiuda in profitto; se "
      "il prezzo torna indietro si ricopre dall'altro lato con un lotto ancora piu' grande, e cosi' via.")
    w("5. **Chiusura sul ritracciamento**: se un'operazione va contro di A pip, la si chiude sul primo rimbalzo che "
      "recupera una parte della perdita massima (sezione dedicata piu' sotto).")
    w("")
    w("## Il punto di partenza: target fisso di 12 pip, nessun contrappeso")
    w("")
    w("Un'operazione ogni ora, direzione casuale, 0,01 lotti, tutto il periodo di fila:")
    w("")
    w("| Chiuse in profitto | Chiuse in perdita | Mai chiuse | Valore delle mai chiuse | Risultato | Capitale necessario |")
    w("|---:|---:|---:|---:|---:|---:|")
    w(f"| {_n(base.chiuse_profitto_tutto, sign=False)} (+{_n(base.saldo_tutto, sign=False)} $) | "
      f"{_n(base.chiuse_perdita_tutto, sign=False)} | {_n(base.aperte_fine_tutto, sign=False)} | "
      f"{_n(base.valore_aperte_tutto)} $ | **{_n(base.risultato_tutto)} $** | {_n(base.capitale_tutto, sign=False)} $ |")
    w("")
    w("Capitale necessario = soldi che servivano sul conto per non essere mai chiusi dal broker.")
    w("")
    w("## I valori migliori, scelti guardando il passato")
    w("")
    n_comb = {f: int((df.famiglia == f).sum()) for f in (BASE, GRID, ZONE)}
    w("Ogni combinazione e' provata anno per anno, ripartendo da zero a gennaio (il 2020 parte a fine agosto, il "
      "2026 finisce a novembre). Migliore = guadagno totale diviso il capitale necessario nell'anno peggiore "
      "(conti fino a 100.000 $).")
    w("")
    w("| Metodo | Combinazioni provate | In guadagno su tutto il periodo | In guadagno ogni anno |")
    w("|---|---:|---:|---:|")
    for f in (BASE, GRID, ZONE):
        d = df[df.famiglia == f]
        w(f"| {FAMIGLIE[f]} | {n_comb[f]} | {int((d.risultato_tutto > 0).sum())} | {int(d.ogni_anno.sum())} |")
    w("")
    w("| Metodo | Valori migliori | " + " | ".join(str(y) for y in years) + " | Totale | Capitale anno peggiore |")
    w("|---|---|" + "---:|" * (len(years) + 2))
    for f, r in tops.items():
        cells = " | ".join(f"{_n(r[f'risultato_{y}'])}" for y in years)
        w(f"| {FAMIGLIE[f]} | {r.valori} | {cells} | **{_n(r.somma)}** | {_n(r.cap_anno, sign=False)} |")
    w("")
    w("Capitale necessario anno per anno, stessi valori:")
    w("")
    w("| Metodo | " + " | ".join(str(y) for y in years) + " |")
    w("|---|" + "---:|" * len(years))
    for f, r in tops.items():
        w(f"| {FAMIGLIE[f]} | " + " | ".join(_n(r[f'capitale_{y}'], sign=False) for y in years) + " |")
    w("")
    y0, y1 = gold.iloc[0], gold.iloc[-1]
    w("## Perche' hanno funzionato: l'oro e' piu' che raddoppiato")
    w("")
    w(f"L'oro e' passato da {_n(y0, sign=False)} a un massimo di {_n(gold.max(), sign=False)} $ "
      f"({gold.idxmax():%m/%Y}) ed e' finito a {_n(y1, sign=False)} $. I valori migliori della chiusura di gruppo e "
      "della media sono \"solo buy\". Stessi valori, cambia solo la direzione:")
    w("")
    w("| Metodo | Direzione | " + " | ".join(str(y) for y in years) + " | Totale | Capitale anno peggiore |")
    w("|---|---|" + "---:|" * (len(years) + 2))
    for f, r in tops.items():
        if f == ZONE:
            continue
        for mode in (1, 2, 3):
            t = twin(df, f, r.prm, mode)
            if t is None:
                continue
            cells = " | ".join(_n(t[f'risultato_{y}']) for y in years)
            w(f"| {FAMIGLIE[f]} | {DIREZIONI[mode]} | {cells} | **{_n(t.somma)}** | {_n(t.cap_anno, sign=False)} |")
    w("")
    w("La copertura a lotti crescenti alterna buy e sell, ma guadagna solo quando il prezzo esce dalla zona e corre: "
      "il grosso del suo guadagno arriva dal 2025-2026, gli anni dei movimenti piu' violenti.")
    w("")
    res, a, b = over
    w("## Due prezzi quasi uguali, risultati diversi")
    w("")
    w(f"Dal {a:%d/%m/%Y} al {b:%d/%m/%Y} ci sono due serie dell'oro: PAXG e XAUUSDT, che differiscono di pochi decimi "
      "di punto percentuale. Stessi valori, conto senza limiti:")
    w("")
    w("| Metodo | Risultato con XAUUSDT | Capitale necessario | Risultato con PAXG | Capitale necessario |")
    w("|---|---:|---:|---:|---:|")
    for f, (sx, sp) in res.items():
        w(f"| {FAMIGLIE[f]} | {_n(sx['risultato'])} | {_n(sx['capitale'], sign=False)} | {_n(sp['risultato'])} | "
          f"{_n(sp['capitale'], sign=False)} |")
    w("")
    w("Il capitale necessario dipende da pochi momenti estremi: basta una differenza minima nel percorso del prezzo "
      "per cambiarlo di molte volte.")
    w("")
    w("## Il test onesto: valori scelti prima, usati dopo")
    w("")
    w("Chi usa un EA deve scegliere i valori prima. Ogni anno si prendono i valori migliori dei due anni precedenti "
      "e si usano nell'anno dopo, con un deposito pari al capitale che sarebbe bastato nei due anni precedenti "
      "piu' il 50% (almeno 1.000 $), e il broker che chiude davvero sotto il 50% di margine. Molti conti prima "
      "crescono, anche di molte volte, e poi si azzerano in pochi giorni:")
    w("")
    for f, rows in wf.items():
        w(f"**{FAMIGLIE[f]}**")
        w("")
        L.extend(_wf_table(rows))
        w("")
    neg = min(r["finale"] for rows in wf.values() for r in rows)
    if neg < 0:
        w(f"Valore finale contato fino a zero. Nei crolli piu' veloci il saldo simulato scende sotto zero (fino a "
          f"{_n(neg)} $): il broker chiude d'ufficio, ma il prezzo corre piu' veloce delle chiusure (la simulazione "
          "usa 4 prezzi al minuto, quindi esagera un po' questa parte). Con la protezione dal saldo negativo, "
          "obbligatoria per i clienti privati nell'Unione Europea, la perdita si ferma al deposito.")
        w("")
    w("![2026](recovery_2026.png)")
    w("")
    w("## Swap")
    w("")
    w("I risultati non contano lo swap. Le posizioni restano aperte per giorni o settimane: sommando ogni oncia per "
      f"ogni notte, con i valori migliori (tutto il periodo di fila) e uno swap di esempio di {_n(SWAP_EX, 2, sign=False)} $ "
      "per oncia a notte (il valore vero e' nelle specifiche di XAUUSD in MT5):")
    w("")
    w("| Metodo | Once x notti | Costo dello swap | Risultato senza swap |")
    w("|---|---:|---:|---:|")
    for f, (on, r) in swaps.items():
        w(f"| {FAMIGLIE[f]} | {_n(on, sign=False)} | {_n(-SWAP_EX * on)} $ | {_n(r)} $ |")
    w("")
    L.extend(report_ret(df, dr, years, wf_r, top_r))
    w("## Conclusione")
    w("")
    w("- Le operazioni mai chiuse si possono far sparire solo pagandole con qualcos'altro: con le vincite (chiusura "
      "di gruppo), con altre operazioni nella stessa direzione (media) o con lotti sempre piu' grandi (copertura). "
      "Il blocco con lo stesso lotto non le paga: congela la perdita.")
    w("- Cosi' quasi tutti i gruppi chiudono in profitto, ma il rischio non sparisce: si concentra in pochi momenti, "
      "quando il prezzo corre senza tornare indietro, e in quei momenti il conto si azzera.")
    w("- I valori che hanno funzionato si conoscono solo dopo. Per la chiusura di gruppo e la media sono \"solo buy\", "
      "in anni in cui l'oro e' piu' che raddoppiato: con la direzione opposta perdono o chiedono molto piu' capitale. "
      "La copertura guadagna quando il prezzo corre, e il grosso del suo guadagno arriva dal 2025-2026.")
    w("- Scegliendo i valori prima, come deve fare chi usa un EA, il conto si e' azzerato in "
      + ", ".join(f"{sum(r['azzerato'] for r in rows)} anni su {len(rows)} ({FAMIGLIE[f].lower()})"
                  for f, rows in wf.items()) + ". In dollari, con un conto nuovo ogni anno: "
      + ", ".join(f"{FAMIGLIE[f].lower()} {_n(sum(max(r['finale'], 0.0) - r['conto'] for r in rows))} $"
                  for f, rows in wf.items())
      + ". Dove il totale e' positivo lo e' perche' uno o due anni ottimi hanno pagato i conti azzerati: "
        "e' una scommessa sull'anno, non un metodo stabile.")
    big = max((r for rows in wf.values() for r in rows if r["azzerato"]), key=lambda r: r["massimo"] / r["conto"])
    w(f"- Prima di azzerarsi i conti crescono: nel {big['anno']} un conto e' passato da "
      f"{_n(big['conto'], sign=False)} a {_n(big['massimo'], sign=False)} $ ({big['giorno_max']:%d/%m}) e si e' "
      f"azzerato il {big['giorno']:%d/%m}. Per questo questi EA convincono nei primi mesi: il conto sale quasi "
      "ogni giorno, finche' arriva il movimento che non torna indietro.")
    u50 = _sel(dr, RET, (12 * PIP, 0, A_ESEMPIO, 0.5, 0.0))
    nu = dr[dr.prm.apply(lambda p: p[1] == 0 and abs(p[0] - 12 * PIP) < 1e-9)]
    w(f"- Chiudere le perdite sul ritracciamento fa perdere molto meno che tenerle aperte: con direzione casuale e "
      f"target 12 pip, da {_n(base.risultato_tutto)} a {_n(u50.risultato_tutto)} $ (recupero del 50% dopo 100 pip), "
      f"con {_n(u50.capitale_tutto, sign=False)} $ di capitale invece di {_n(base.capitale_tutto, sign=False)}. Ma "
      f"tutte le {len(nu)} combinazioni di quel sistema perdono: funziona come uno stop, e si perde circa quanto si "
      "paga di costi.")
    w("- Il guadagno di questi metodi non viene dai valori ma da cosa fa il mercato (sale, scende con rimbalzi, "
      "corre). Per guadagnare in modo stabile serve un ingresso che indovini la direzione piu' spesso di una "
      "moneta, abbastanza da coprire i costi; nessuna regola di uscita o di copertura lo crea.")
    w("")
    w("## Dettagli")
    w("")
    w(f"- Dati: candele da 1 minuto. Fino al {pd.Timestamp(SPLICE) - pd.Timedelta(days=1):%d/%m/%Y} PAXG (token "
      "coperto da oro fisico, prezzi riscalati per raccordarsi), poi XAUUSDT perpetual di Binance. "
      f"{_n(g['candele'], sign=False)} candele negli orari del CFD; {_n(g['puliti'], sign=False)} ritoccate perche' "
      "contenevano picchi isolati di Binance (stampe fuori mercato) che sul CFD dell'oro non esistono. Prima del "
      "2024 PAXG scambiava poco: i dati di quegli anni sono meno precisi.")
    w("- Ogni candela diventa 4 prezzi (apertura, estremo piu' vicino, altro estremo, chiusura). Target, livelli "
      "della media e uscite eseguiti al loro prezzo; coperture (ordini stop) e chiusure d'ufficio al prezzo vero; "
      "chiusura di gruppo al prezzo esatto in cui il totale tocca +G; nei gap di riapertura al primo prezzo.")
    w("- Broker: costo 0,20 $/oncia andata e ritorno, leva 1:100, margine delle posizioni coperte = lato piu' grande, "
      "chiusura d'ufficio sotto il 50% di equity/margine cominciando dalla posizione che perde di piu', lotto "
      "massimo 100 lotti per operazione. Nessuna protezione dal saldo negativo nel calcolo.")
    w("- Valori provati. Chiusura di gruppo: target 12, 30, 100 pip; direzione casuale, solo buy, solo sell, buy e "
      "sell; chiusura del gruppo a 0, 5, 50 $ o mai; aperte senza limite o al massimo 10. Media: solo buy, solo sell, "
      "buy e sell; distanza 20, 50, 100, 200, 500, 1000 pip; lotto uguale, x1,5, x2; massimo 3, 5, 10, 20, 50 "
      "operazioni; chiusura a +12, +50, +200 pip dal prezzo medio. Copertura: zona 20, 50, 100, 200, 500, 1000 pip; "
      "uscita 20, 50, 100, 200, 500 pip oltre la zona; massimo 3, 5, 8, 12, 30 coperture. Ritracciamento: target "
      "12, 30, 100 pip; direzione casuale, solo buy, solo sell, buy e sell; soglia 20, 50, 100, 200, 500, 1000 "
      "pip; recupero 0 (stop), 25, 50, 75, 100% (prezzo di entrata). Le uscite sul rimbalzo sono eseguite al "
      "prezzo di soglia, nei gap al primo prezzo.")
    w("")
    w("    python -m research.recovery")
    return "\n".join(L) + "\n"


def main() -> None:
    t0 = time.time()
    g = load_gold()
    print(f"dati: {g['candele']} candele, {g['puliti']} ritoccate ({time.time() - t0:.0f} s)")
    years = sorted(year_slices(g))
    df = add_scores(search(g), years)
    tops = {f: best(df, f) for f in (BASE, GRID, ZONE)}
    wf = {f: walk_forward(df, g, f, years) for f in (BASE, GRID, ZONE)}
    dr = add_scores(search(g, tasks=configs_ret()), years)
    top_r = best(dr, RET)
    wf_r = walk_forward(dr, g, RET, years)
    over = overlap_check(tops)
    swaps = {}
    for f, r in tops.items():
        s = summary(run(g, f, r.prm, swap=(-1.0, -1.0)))
        swaps[f] = (-s["swap"], float(r.risultato_tutto))
    RESULTS.mkdir(exist_ok=True)
    plot_year(g, wf, 2026, RESULTS / "recovery_2026.png")
    plot_ret(df, dr, RESULTS / "recovery_ritracciamento.png")
    cols = ["famiglia", "valori", "somma", "cap_anno", "ogni_anno", "risultato_tutto", "capitale_tutto"] + \
           [f"{k}_{y}" for y in years for k in ("risultato", "capitale")]
    pd.concat([df, dr])[cols].sort_values(["famiglia", "somma"], ascending=[True, False]).to_csv(
        RESULTS / "recovery_combinazioni.csv", index=False, float_format="%.2f")
    (RESULTS / "recovery.md").write_text(report(g, df, years, wf, tops, over, swaps, dr, wf_r, top_r))
    print(f"fatto in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
