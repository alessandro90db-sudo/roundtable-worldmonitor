"""Fabbrica di strategie: tante idee su 16 mercati, poi la gestione aggressiva.

Domanda: provando molte idee diverse (non una o due) e usando la leva alta con molto rischio per operazione, si trova
un metodo che fa crescere 100 € abbastanza da prelevare 2.000-3.000 € al mese?

Dati: barre da 1 minuto dei 16 simboli del broker (prezzi bid, ora del server, dal 4/1/2021 al 9/12/2026), salvate
in MT5 con mt5/EsportaDati.mq5 (cartella indicata da MT5_DATI: i file non sono nell'archivio pubblico). Costi dal
file info dello stesso script: lo spread medio dei tick dell'ora di ingresso (andata e ritorno), nessuna commissione.

Regole fissate PRIMA di guardare i risultati.

A. Le idee. Tutte dentro la giornata: al massimo un'operazione al giorno per variante, chiusa al più tardi alle 23:30
   del server. Ore del server (= New York + 7): 10:00 apertura europea, 15:30 dati americani, 16:30 apertura di
   Wall Street, 23:00 chiusura.
   1. orario: a un'ora fissa (13 ore) si entra a mercato. Direzione: sempre buy, sempre sell, oppure a favore o
      contro il movimento dalla chiusura di ieri, dall'apertura di oggi, da 15, 60 o 240 minuti prima (12 regole);
   2. rottura: ordini stop sopra il massimo e sotto il minimo di una fascia (13 fasce: notte asiatica, primi
      5/15/30/60 minuti dell'apertura europea e di Wall Street, il minuto dei dati delle 15:30, l'ora e mezza prima
      di Wall Street, il giorno prima). Entrambi i lati (il primo che parte cancella l'altro), solo buy o solo sell;
   3. finta rottura: ordini limite agli stessi livelli, contro la rottura (stesse fasce e stessi lati);
   4. movimento forte: al primo movimento di almeno 0,10, 0,20 o 0,35 volte l'escursione media del giorno in 5, 15
      o 60 minuti (in tre fasce orarie), si entra alla barra dopo, a favore o contro.
   Uscite di ogni idea: stop a 0,10/0,20/0,35/0,50 volte l'escursione media giornaliera (massimo meno minimo) dei 20
   giorni prima (per rottura e finta anche a metà o a tutta l'ampiezza della fascia); target a 1, 2, 3 o 5 volte lo
   stop, oppure nessun target; chiusura d'ufficio dopo 1 ora, 4 ore o alle 23:30. Si salta il giorno se lo stop è
   meno di 3 spread.
   Dentro ogni barra il prezzo fa apertura, minimo, massimo, chiusura (candela in salita) oppure apertura, massimo,
   minimo, chiusura (in discesa), come il tester di MT5 con "1 minute OHLC". Ordini stop e stop loss scattati da un
   salto all'apertura della barra: al prezzo di apertura; ordini limite e target: al loro prezzo.
B. Idee dai lavori pubblicati, con i loro parametri (nessuna scelta sui dati):
   - apertura a 5 minuti (Zarattini e Aziz, 2023): alle 16:35 nella direzione della prima candela da 5 minuti di
     Wall Street, stop all'altro estremo della candela, target 10 volte lo stop, chiusura alle 23:00; su US500,
     NAS100 e US30, e alle 10:05 su GER40 e UK100 (chiusura alle 18:30);
   - momento dell'ultima mezz'ora (Gao, Han, Li e Zhou, 2018): alle 22:30 nella direzione del movimento dalle 23:00
     di ieri alle 17:00 di oggi, chiusura alle 23:00; stop di sicurezza a 0,5 escursioni;
   - zona di rumore (Zarattini, Aziz e Barbon, 2024): a ogni mezz'ora dalle 17:00 alle 22:30 si compra sopra la zona
     di rumore (movimento medio dall'apertura delle 16:30 a quell'ora, ultimi 14 giorni) e si vende sotto; si esce
     quando il prezzo torna dentro (controllo ogni mezz'ora) o alle 23:00. Senza volumi, niente VWAP.
C. Scelta e verifica. Per ogni idea (simbolo + regola + ora o fascia) si sceglie l'uscita con la t più alta nel
   2021-2023 (almeno 60 operazioni). Poi la stessa variante, senza cambiare nulla, nel 2024-2026. Un'idea "passa"
   se nel 2024-2026: almeno 30 operazioni, t ≥ 2, guadagno in ognuno dei tre anni, guadagno anche con costi doppi.
   Senza nessun vantaggio vero passerebbe circa un'idea su 100 per fortuna: si confronta il numero con questo.
D. Gestione aggressiva, per le idee che passano e, per confronto, per le 10 più belle del 2021-2023: rischio fisso
   dell'1, 2, 5, 10, 20, 35, 50 o 75% del conto a operazione (il lotto si calcola dallo stop), interesse composto,
   leva massima 1:1000, partenza 100 €, conto finito sotto 1 €. Anche 2.000 anni simulati (un anno di operazioni
   rimescolate del 2024-2026) per la probabilità di azzerare il conto.

Controlli aggiunti DOPO aver visto le idee che passano (possono solo toglierne, mai aggiungerne):
E. 1. ritardo: le idee a orario fisso rifatte con l'ingresso 1, 2, 5, 10, 15 e 30 minuti dopo. Se con 5 minuti di
      ritardo la t del 2024-2026 scende sotto 1, il guadagno veniva dal primo prezzo della barra: alla riapertura
      delle 01:00 lo spread è largo e il bid dei dati è basso, mentre un acquisto vero paga l'ask, alto;
   2. passato: la stessa variante con le barre da 1 ora fino al 2020 (dati mai visti dalla scelta). Valgono solo se
      nel 2021-2026 le barre da 1 ora danno le stesse t delle barre da 1 minuto (scarto al massimo 1);
   3. spinta del mercato: un'idea che compra (o vende) sempre deve guadagnare, fino al 2020, anche negli anni in cui
      il mercato è andato contro di lei.
   Giudizio, in quest'ordine: dipende dal primo prezzo; non verificabile (niente barre da 1 ora prima del 2021);
   spinta del mercato; confermata (t ≥ 2 prima del 2021, barre da 1 ora fedeli); debole (t ≥ 1); smentita dal
   passato.
F. Gestione sulla storia lunga delle idee confermate e deboli (barre da 1 ora fino al 2020, da 1 minuto dopo): il
   conto da 100 € anno per anno e 2.000 percorsi di 15 anni con operazioni estratte a caso da tutta la storia. Quanti
   anni servono per arrivare al conto che, con la crescita di un anno tipico, rende 2.000 € al mese.

    MT5_DATI=/percorso/dei/file FABBRICA_CACHE=/cartella/di/lavoro MT5_H1=/barre/da/1/ora python -m research.fabbrica
"""
from __future__ import annotations

import math
import os
import pickle
from dataclasses import dataclass
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from research.mt5data import leggi_info, leggi_simbolo
from research.simboli import SIMBOLI, cartella, specifiche

RADICE = Path(__file__).resolve().parents[1]
RESULTS = RADICE / "results"
MIN_GIORNO = 1440
FINE_GIORNO = 23 * 60 + 30          # chiusura d'ufficio: 23:30 del server
GIORNI_V = 20                       # escursione media dei 20 giorni prima
FINE_SVILUPPO = 2023
ANNI_VERIFICA = (2024, 2025, 2026)
MIN_OP = 60
MIN_OP_VERIFICA = 30
T_PASSA = 2.0
MIN_STOP_SPREAD = 3.0

STOP_V = (0.10, 0.20, 0.35, 0.50)
STOP_F = (0.5, 1.0)
TARGET = (0, 1, 2, 3, 5)            # volte lo stop; 0 = nessun target
DURATE = (60, 240, 0)               # minuti; 0 = fino alle 23:30
ORE = (60, 180, 540, 600, 660, 840, 930, 990, 1020, 1080, 1200, 1320, 1350)
RIFERIMENTI = ("ieri", "apertura", 15, 60, 240)
# fasce: nome, inizio, fine (minuti del server), fine degli ordini
FASCE = (
    ("notte asiatica 01-09", 60, 540, 780),
    ("notte asiatica 01-10", 60, 600, 840),
    ("Europa primi 5 min", 600, 605, 720),
    ("Europa primi 15 min", 600, 615, 720),
    ("Europa primi 30 min", 600, 630, 780),
    ("Europa prima ora", 600, 660, 840),
    ("dati USA 15:30 (1 min)", 930, 931, 1020),
    ("dati USA 15:30 (5 min)", 930, 935, 1020),
    ("prima di Wall Street 15-16:30", 900, 990, 1080),
    ("Wall Street primi 5 min", 990, 995, 1080),
    ("Wall Street primi 15 min", 990, 1005, 1080),
    ("Wall Street primi 30 min", 990, 1020, 1140),
    ("Wall Street prima ora", 990, 1050, 1200),
)
IERI = ("giorno prima", -1, -1, 1320)       # massimo e minimo di ieri, ordini dalle 01:00 alle 22:00
ESTREMI_N = (5, 15, 60)
ESTREMI_K = (0.10, 0.20, 0.35)
ESTREMI_FASCE = ((60, 1380), (600, 900), (930, 1200))
RISCHI = (0.01, 0.02, 0.05, 0.10, 0.20, 0.35, 0.50, 0.75)
LEVA = 1000.0
PARTENZA = 100.0
ROVINA = 1.0
N_ANNI_SIM = 2000
SEME = 20261210
USA = ("US500", "NAS100", "US30")
EUROPA = ("GER40", "UK100")


# ----------------------------------------------------------------------------- dati

@dataclass
class Dati:
    nome: str
    point: float
    t: np.ndarray                   # minuti dal 1970, ora del server
    o: np.ndarray                   # prezzi in punti (float)
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    spread: np.ndarray              # spread (punti) dell'ora di ogni barra
    g_primo: np.ndarray             # prima e ultima barra di ogni giorno del server
    g_ultimo: np.ndarray
    g_giorno: np.ndarray            # giorno (dal 1970)
    anno: np.ndarray
    apertura: np.ndarray
    massimo: np.ndarray
    minimo: np.ndarray
    chiusura: np.ndarray
    V: np.ndarray                   # escursione media (massimo - minimo) dei 20 giorni prima
    minuti_barra: int = 1

    @property
    def md(self) -> np.ndarray:
        return self.t % MIN_GIORNO


def costruisci(nome: str, point: float, t: np.ndarray, o, h, l, c, spread_ora: np.ndarray,
               minuti_barra: int = 1) -> Dati:
    t = np.asarray(t, np.int64)
    o, h, l, c = (np.asarray(x, float) for x in (o, h, l, c))
    sp_ora = np.asarray(spread_ora, float).copy()
    if np.isfinite(sp_ora).any():
        sp_ora[~np.isfinite(sp_ora)] = np.nanmax(sp_ora)       # ora senza tick: lo spread più alto
    else:
        sp_ora[:] = 0.0
    spread = sp_ora[(t % MIN_GIORNO) // 60]
    giorno = t // MIN_GIORNO
    primo = np.flatnonzero(np.r_[True, giorno[1:] != giorno[:-1]])
    ultimo = np.r_[primo[1:] - 1, t.size - 1]
    g = giorno[primo]
    massimo = np.maximum.reduceat(h, primo)
    minimo = np.minimum.reduceat(l, primo)
    esc = pd.Series(massimo - minimo)
    V = esc.shift(1).rolling(GIORNI_V).mean().to_numpy()
    anno = pd.to_datetime(g * MIN_GIORNO * 60, unit="s").year.to_numpy()
    return Dati(nome, float(point), t, o, h, l, c, spread, primo.astype(np.int64), ultimo.astype(np.int64),
                g.astype(np.int64), anno.astype(np.int64), o[primo], massimo, minimo, c[ultimo], V, minuti_barra)


def carica(nome: str, cache: Path | None = None, d: Path | None = None) -> Dati:
    """Barre da 1 minuto di un simbolo, con lo spread di oggi ora per ora (dal file info)."""
    f = cache / f"{nome}.npz" if cache is not None else None
    if f is not None and f.exists():
        z = np.load(f)
        return costruisci(nome, float(z["point"]), z["t"], z["o"], z["h"], z["l"], z["c"], z["spread_ora"])
    d = Path(d or cartella())
    spec = specifiche(leggi_info(d))[nome]
    se = leggi_simbolo(d, nome)
    b = se.barre
    t = b.index.values.astype("datetime64[m]").astype(np.int64)
    arr = {k: b[k].to_numpy(np.int64) for k in ("o", "h", "l", "c")}
    if f is not None:
        f.parent.mkdir(parents=True, exist_ok=True)
        np.savez(f, point=se.point, t=t, spread_ora=spec.spread_ora, **arr)
    return costruisci(nome, se.point, t, arr["o"], arr["h"], arr["l"], arr["c"], spec.spread_ora)


def barra_alle(d: Dati, m) -> np.ndarray:
    """Per ogni giorno, la prima barra dalle `m` (minuti del server, anche uno per giorno) in poi; -1 se non c'è."""
    i = np.searchsorted(d.t, d.g_giorno * MIN_GIORNO + np.asarray(m, np.int64), side="left")
    return np.where(i <= d.g_ultimo, i, -1).astype(np.int64)


def barra_vicina(d: Dati, m: int, tolleranza: int = 15) -> np.ndarray:
    """Come barra_alle, ma -1 se la barra arriva più di `tolleranza` minuti dopo l'ora voluta."""
    i = barra_alle(d, m)
    ok = (i >= 0) & ((d.t[np.maximum(i, 0)] % MIN_GIORNO) < m + tolleranza)
    return np.where(ok, i, -1)


def fine_giornata(d: Dati) -> tuple[np.ndarray, np.ndarray]:
    """Barra della chiusura d'ufficio (all'apertura della barra delle 23:30) o, se non c'è, l'ultima barra del giorno
    (chiusura al suo prezzo di chiusura)."""
    i = barra_alle(d, FINE_GIORNO)
    aperta = i >= 0
    return np.where(aperta, i, d.g_ultimo).astype(np.int64), aperta


# ----------------------------------------------------------------------------- simulazione

@njit(cache=True)
def simula(t, o, h, l, c, i_in, i_fine, i_out, out_open, modo, d0, su, giu, sl, tp, solo, durata, pessimista=False):
    """Al massimo un'operazione per giorno. Prezzi in punti.

    modo 0: a mercato all'apertura della barra i_in, direzione d0 (+1 buy, -1 sell, 0 niente);
    modo 1: ordini stop (buy sopra `su`, sell sotto `giu`), attivi dalla barra i_in fino all'apertura di i_fine;
    modo 2: ordini limite (sell a `su`, buy a `giu`), stessi tempi; solo = +1 solo buy, -1 solo sell, 0 entrambi.
    Stop a `sl` punti, target a `tp` punti (0 = nessuno); chiusura all'apertura della barra i_out (se out_open) o alla
    chiusura di i_out, oppure `durata` minuti dopo l'ingresso (0 = no).
    Ritorna direzione, prezzo di ingresso, prezzo di uscita, barra di ingresso, barra di uscita, esito (1 target,
    -1 stop, 0 tempo) per giorno; direzione 0 = nessuna operazione.
    pessimista: in ogni barra con l'operazione aperta (anche quella dell'ingresso), se lo stop è dentro il minimo e il
    massimo della barra, l'operazione esce allo stop (prima del target).
    """
    n = i_in.size
    dd = np.zeros(n, np.int64)
    EE = np.zeros(n)
    XX = np.zeros(n)
    JI = np.full(n, -1, np.int64)
    JX = np.full(n, -1, np.int64)
    ES = np.zeros(n, np.int64)
    pts = np.empty(4)
    for k in range(n):
        a0 = i_in[k]
        u = i_out[k]
        if a0 < 0 or u < a0 or not (sl[k] > 0):
            continue
        fine = i_fine[k]
        stato = 0
        d = 0
        E = 0.0
        SLl = 0.0
        TPl = 0.0
        X = 0.0
        jin = -1
        jx = -1
        es = 0
        fatto = False
        usa_tp = tp[k] > 0
        t_lim = 0
        for j in range(a0, u + 1):
            # apertura della barra: chiusura d'ufficio
            if stato == 1 and ((j == u and out_open[k]) or (durata > 0 and t[j] >= t_lim)):
                X = o[j]
                es = 0
                jx = j
                fatto = True
                break
            if stato == 0 and (j >= fine or (j == u and out_open[k])):
                break
            if stato == 0:
                if modo == 0:
                    if j == a0 and d0[k] != 0:
                        d = d0[k]
                        E = o[j]
                        stato = 1
                elif modo == 1:
                    if solo >= 0 and o[j] >= su[k]:
                        d = 1
                        E = o[j]
                        stato = 1
                    elif solo <= 0 and o[j] <= giu[k]:
                        d = -1
                        E = o[j]
                        stato = 1
                else:
                    if solo <= 0 and o[j] >= su[k]:
                        d = -1
                        E = o[j]
                        stato = 1
                    elif solo >= 0 and o[j] <= giu[k]:
                        d = 1
                        E = o[j]
                        stato = 1
                if modo == 0 and stato == 0:
                    break
                if stato == 1:
                    jin = j
                    SLl = E - d * sl[k]
                    TPl = E + d * tp[k]
                    t_lim = t[j] + durata
            elif jin < j:
                # salto all'apertura con l'operazione già aperta
                if d > 0:
                    if o[j] <= SLl:
                        X = o[j]
                        es = -1
                        fatto = True
                    elif usa_tp and o[j] >= TPl:
                        X = TPl
                        es = 1
                        fatto = True
                else:
                    if o[j] >= SLl:
                        X = o[j]
                        es = -1
                        fatto = True
                    elif usa_tp and o[j] <= TPl:
                        X = TPl
                        es = 1
                        fatto = True
                if fatto:
                    jx = j
                    break
            if pessimista and stato == 1 and ((d > 0 and l[j] <= SLl) or (d < 0 and h[j] >= SLl)):
                X = SLl
                es = -1
                jx = j
                fatto = True
                break
            # percorso dentro la barra
            pts[0] = o[j]
            if c[j] >= o[j]:
                pts[1] = l[j]
                pts[2] = h[j]
            else:
                pts[1] = h[j]
                pts[2] = l[j]
            pts[3] = c[j]
            for s in range(3):
                a = pts[s]
                b = pts[s + 1]
                if stato == 0:
                    if modo == 1:
                        if b > a and solo >= 0 and a < su[k] <= b:
                            d = 1
                            E = su[k]
                            stato = 1
                        elif b < a and solo <= 0 and a > giu[k] >= b:
                            d = -1
                            E = giu[k]
                            stato = 1
                    elif modo == 2:
                        if b > a and solo <= 0 and a < su[k] <= b:
                            d = -1
                            E = su[k]
                            stato = 1
                        elif b < a and solo >= 0 and a > giu[k] >= b:
                            d = 1
                            E = giu[k]
                            stato = 1
                    if stato == 0:
                        continue
                    jin = j
                    SLl = E - d * sl[k]
                    TPl = E + d * tp[k]
                    t_lim = t[j] + durata
                    a = E
                    if pessimista and ((d > 0 and l[j] <= SLl) or (d < 0 and h[j] >= SLl)):
                        X = SLl
                        es = -1
                        fatto = True
                        break
                if b > a:
                    if d > 0:
                        if usa_tp and b >= TPl:
                            X = TPl
                            es = 1
                            fatto = True
                    elif b >= SLl:
                        X = SLl
                        es = -1
                        fatto = True
                elif b < a:
                    if d > 0:
                        if b <= SLl:
                            X = SLl
                            es = -1
                            fatto = True
                    elif usa_tp and b <= TPl:
                        X = TPl
                        es = 1
                        fatto = True
                if fatto:
                    break
            if fatto:
                jx = j
                break
        if stato == 1 and not fatto:
            X = c[u]
            es = 0
            jx = u
        if stato == 1:
            dd[k] = d
            EE[k] = E
            XX[k] = X
            JI[k] = jin
            JX[k] = jx
            ES[k] = es
    return dd, EE, XX, JI, JX, ES


@njit(cache=True)
def fascia(h, l, i0, i1):
    """Massimo e minimo delle barre [i0, i1) di ogni giorno (nan se vuota)."""
    n = i0.size
    hi = np.full(n, np.nan)
    lo = np.full(n, np.nan)
    for k in range(n):
        a = i0[k]
        b = i1[k]
        if a < 0 or b <= a:
            continue
        mx = h[a]
        mn = l[a]
        for j in range(a + 1, b):
            if h[j] > mx:
                mx = h[j]
            if l[j] < mn:
                mn = l[j]
        hi[k] = mx
        lo[k] = mn
    return hi, lo


@njit(cache=True)
def estremi(t, c, g_primo, g_ultimo, g_giorno, w0, w1, N, soglia, span):
    """Primo movimento di almeno `soglia` punti in N barre (al massimo `span` minuti) con la barra finale nella
    fascia [w0, w1) del giorno. Ritorna la barra (-1 se nessuno) e il segno del movimento."""
    n = g_primo.size
    jj = np.full(n, -1, np.int64)
    ss = np.zeros(n, np.int64)
    for k in range(n):
        if not (soglia[k] > 0):
            continue
        base = g_giorno[k] * 1440
        for j in range(g_primo[k] + N, g_ultimo[k]):
            md = t[j] - base
            if md < w0:
                continue
            if md >= w1:
                break
            if t[j] - t[j - N] > span:
                continue
            mv = c[j] - c[j - N]
            if abs(mv) >= soglia[k]:
                jj[k] = j
                ss[k] = 1 if mv > 0 else -1
                break
    return jj, ss


# ----------------------------------------------------------------------------- le idee

@dataclass
class Ingresso:
    """Come si entra in un'idea, giorno per giorno."""
    modo: int
    i_in: np.ndarray
    i_fine: np.ndarray
    d0: np.ndarray
    su: np.ndarray
    giu: np.ndarray
    F: np.ndarray                   # ampiezza della fascia (nan se non c'è)
    solo: int = 0


def _nome_ora(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}"


def _nome_rif(r) -> str:
    return {"ieri": "dalla chiusura di ieri", "apertura": "dall'apertura di oggi"}.get(r, f"degli ultimi {r} minuti")


def idee() -> list[tuple]:
    """Tutte le idee, come chiavi: (famiglia, parametri...)."""
    out = []
    for m in ORE:
        out += [("orario", m, "buy"), ("orario", m, "sell")]
        for r in RIFERIMENTI:
            out += [("orario", m, "pro", r), ("orario", m, "contro", r)]
    for fam in ("rottura", "finta"):
        for fa in (*FASCE, IERI):
            for solo in (0, 1, -1):
                out.append((fam, fa[0], solo))
    for N in ESTREMI_N:
        for K in ESTREMI_K:
            for w in ESTREMI_FASCE:
                for verso in (1, -1):
                    out.append(("estremo", N, K, w, verso))
    return out


def descrivi(idea: tuple) -> str:
    fam = idea[0]
    if fam == "orario":
        m = _nome_ora(idea[1])
        if idea[2] in ("buy", "sell"):
            return f"alle {m} sempre {idea[2]}"
        return f"alle {m} {'a favore' if idea[2] == 'pro' else 'contro'} del movimento {_nome_rif(idea[3])}"
    if fam in ("rottura", "finta"):
        lato = {0: "", 1: ", solo buy", -1: ", solo sell"}[idea[2]]
        return f"{'rottura' if fam == 'rottura' else 'finta rottura'}: {idea[1]}{lato}"
    if fam == "estremo":
        N, K, (w0, w1), verso = idea[1:]
        return (f"movimento di {K:.2f} escursioni in {N} min ({_nome_ora(w0)}-{_nome_ora(w1)}), "
                f"{'a favore' if verso > 0 else 'contro'}").replace(".", ",")
    return str(idea)


def _segno(x: np.ndarray) -> np.ndarray:
    s = np.sign(np.nan_to_num(x, nan=0.0))
    return s.astype(np.int64)


def ingresso(d: Dati, idea: tuple) -> Ingresso:
    n = d.g_primo.size
    vuoto = np.full(n, np.nan)
    fam = idea[0]
    if fam == "orario":
        m = idea[1]
        a0 = barra_vicina(d, m)
        P = np.where(a0 >= 0, d.o[np.maximum(a0, 0)], np.nan)
        if idea[2] in ("buy", "sell"):
            d0 = np.full(n, 1 if idea[2] == "buy" else -1, np.int64)
        else:
            r = idea[3]
            if r == "ieri":
                ref = np.r_[np.nan, d.chiusura[:-1]]
            elif r == "apertura":
                ref = d.apertura.copy()
            else:
                if m - r < 0:
                    ref = vuoto.copy()
                else:
                    i = barra_vicina(d, m - r)
                    ref = np.where((i >= 0) & (i < a0), d.o[np.maximum(i, 0)], np.nan)
            d0 = _segno(P - ref) * (1 if idea[2] == "pro" else -1)
        d0 = np.where(a0 >= 0, d0, 0).astype(np.int64)
        return Ingresso(0, a0, a0 + 1, d0, vuoto, vuoto, vuoto)
    if fam in ("rottura", "finta"):
        nome, solo = idea[1], idea[2]
        fa = next(f for f in (*FASCE, IERI) if f[0] == nome)
        if fa is IERI:
            su = np.r_[np.nan, d.massimo[:-1]]
            giu = np.r_[np.nan, d.minimo[:-1]]
            i_in = barra_alle(d, 60)
        else:
            _, a, b, _ = fa
            i_a = barra_vicina(d, a)
            i_in = barra_vicina(d, b)
            i1 = np.where(i_in >= 0, i_in, -1)
            su, giu = fascia(d.h, d.l, i_a, i1)
            ok = (i_a >= 0) & (i_in > i_a)
            su, giu = np.where(ok, su, np.nan), np.where(ok, giu, np.nan)
        i_fine = barra_alle(d, fa[3])
        i_fine = np.where(i_fine >= 0, i_fine, d.g_ultimo + 1)
        F = su - giu
        i_in = np.where(np.isfinite(F) & (F > 0), i_in, -1).astype(np.int64)
        return Ingresso(1 if fam == "rottura" else 2, i_in, i_fine.astype(np.int64), np.zeros(n, np.int64),
                        np.nan_to_num(su, nan=np.inf), np.nan_to_num(giu, nan=-np.inf), F, solo)
    if fam == "estremo":
        N, K, (w0, w1), verso = idea[1:]
        soglia = np.nan_to_num(K * d.V, nan=0.0)
        j, s = estremi(d.t, d.c, d.g_primo, d.g_ultimo, d.g_giorno, w0, w1, max(N // d.minuti_barra, 1), soglia,
                       2 * N)
        ok = (j >= 0) & (j + 1 <= d.g_ultimo)
        ok &= d.t[np.minimum(j + 1, d.t.size - 1)] - d.t[np.maximum(j, 0)] <= 5 * d.minuti_barra
        i_in = np.where(ok, j + 1, -1).astype(np.int64)
        return Ingresso(0, i_in, i_in + 1, (s * verso).astype(np.int64), vuoto, vuoto, vuoto)
    raise ValueError(idea)


def uscite(fam: str) -> list[tuple]:
    stop = [("V", x) for x in STOP_V]
    if fam in ("rottura", "finta"):
        stop = [("F", x) for x in STOP_F] + stop
    return [(s, tg, du) for s in stop for tg in TARGET for du in DURATE]


def nome_stop(s: tuple) -> str:
    return (f"{s[1]:.2f} escursioni" if s[0] == "V" else f"{s[1]:.1f} fasce").replace(".", ",")


def esegui(d: Dati, ing: Ingresso, stop: tuple, target: float, durata: int, fine: tuple | None = None,
           pessimista: bool = False, costo_uscita: bool = False) -> dict:
    """Le operazioni di una variante: un dizionario di array (una riga per operazione). `pessimista`: vedi simula.
    `costo_uscita`: le vendite pagano lo spread dell'ora di uscita (le barre sono fatte col bid: chi compra paga lo
    spread all'ingresso, chi vende quando ricompra all'ask); senza, tutte pagano quello dell'ora di ingresso."""
    tipo, x = stop
    sl = x * (d.V if tipo == "V" else ing.F)
    sp = d.spread[np.maximum(ing.i_in, 0)]
    sl = np.where(np.isfinite(sl) & (sl >= MIN_STOP_SPREAD * sp) & np.isfinite(d.V), sl, 0.0)
    tp = target * sl
    i_out, aperta = fine if fine is not None else fine_giornata(d)
    dd, E, X, JI, JX, ES = simula(d.t, d.o, d.h, d.l, d.c, ing.i_in, ing.i_fine, i_out, aperta, ing.modo, ing.d0,
                                  ing.su, ing.giu, sl, tp, ing.solo, int(durata), pessimista)
    k = np.flatnonzero(dd != 0)
    costo = np.where(dd[k] < 0, d.spread[JX[k]], d.spread[JI[k]]) if costo_uscita else d.spread[JI[k]]
    lordo = dd[k] * (X[k] - E[k])
    return {"giorno": d.g_giorno[k], "anno": d.anno[k], "t_in": d.t[JI[k]], "t_out": d.t[JX[k]], "dir": dd[k],
            "E": E[k], "X": X[k], "sl": sl[k], "costo": costo, "lordo": lordo,
            "R": (lordo - costo) / sl[k], "R2": (lordo - 2 * costo) / sl[k], "esito": ES[k]}


def _t(x: np.ndarray) -> float:
    n = x.size
    if n < 2:
        return float("nan")
    s = x.std(ddof=1)
    return float(x.mean() / s * math.sqrt(n)) if s > 0 else float("nan")


def misure(op: dict) -> dict:
    R, R2, anno = op["R"], op["R2"], op["anno"]
    out = {}
    for per, m in (("s", anno <= FINE_SVILUPPO), ("v", anno > FINE_SVILUPPO)):
        x = R[m]
        out[f"n_{per}"] = int(x.size)
        out[f"media_{per}"] = float(x.mean()) if x.size else float("nan")
        out[f"t_{per}"] = _t(x)
        out[f"media2_{per}"] = float(R2[m].mean()) if x.size else float("nan")
        out[f"vinte_{per}"] = float((x > 0).mean()) if x.size else float("nan")
        out[f"costo_{per}"] = float((op["costo"][m] / op["sl"][m]).mean()) if x.size else float("nan")
    for y in range(2021, 2027):
        m = anno == y
        out[f"r_{y}"] = float(R[m].sum())
        out[f"n_{y}"] = int(m.sum())
    return out


def prova_simbolo(args) -> pd.DataFrame:
    """Tutte le varianti di tutte le idee su un simbolo."""
    nome, cache = args
    d = carica(nome, cache)
    fine = fine_giornata(d)
    righe = []
    for idea in idee():
        ing = ingresso(d, idea)
        if (ing.i_in >= 0).sum() < MIN_OP:
            continue
        for stop, tg, du in uscite(idea[0]):
            op = esegui(d, ing, stop, tg, du, fine)
            if op["R"].size == 0:
                continue
            righe.append({"simbolo": nome, "famiglia": idea[0], "idea": idea, "stop": stop, "target": tg,
                          "durata": du, **misure(op)})
    return pd.DataFrame(righe)


def tutte_le_prove(cache: Path, processi: int = 4) -> pd.DataFrame:
    with Pool(processi) as p:
        parti = p.map(prova_simbolo, [(s, cache) for s in SIMBOLI], chunksize=1)
    return pd.concat([x for x in parti if len(x)], ignore_index=True)


# ----------------------------------------------------------------------------- idee dai lavori pubblicati

def apertura_5_minuti(d: Dati, apre: int, chiude: int, target: float = 10.0) -> dict:
    """Zarattini e Aziz (2023): direzione della prima candela da 5 minuti dopo l'apertura, stop all'altro estremo."""
    i_a = barra_vicina(d, apre, 2)
    i_b = barra_vicina(d, apre + 5, 2)
    hi, lo = fascia(d.h, d.l, i_a, np.where(i_b >= 0, i_b, -1))
    ok = (i_a >= 0) & (i_b > i_a)
    c5 = d.c[np.maximum(i_b - 1, 0)]
    o5 = d.o[np.maximum(i_a, 0)]
    d0 = np.where(ok, _segno(c5 - o5), 0).astype(np.int64)
    E = d.o[np.maximum(i_b, 0)]
    sl_p = np.where(d0 > 0, E - lo, hi - E)
    i_in = np.where(ok & (d0 != 0) & (sl_p > 0), i_b, -1).astype(np.int64)
    i_out = barra_alle(d, chiude)
    aperta = i_out >= 0
    i_out = np.where(aperta, i_out, d.g_ultimo).astype(np.int64)
    ing = Ingresso(0, i_in, i_in + 1, d0, np.zeros(i_in.size), np.zeros(i_in.size), np.full(i_in.size, np.nan))
    sl_p = np.nan_to_num(sl_p, nan=0.0)
    return _esegui_sl(d, ing, sl_p, target, 0, (i_out, aperta))


def _esegui_sl(d: Dati, ing: Ingresso, sl: np.ndarray, target: float, durata: int, fine: tuple) -> dict:
    """Come esegui, ma con lo stop in punti dato giorno per giorno."""
    sp = d.spread[np.maximum(ing.i_in, 0)]
    sl = np.where(np.isfinite(sl) & (sl >= MIN_STOP_SPREAD * sp), sl, 0.0)
    i_out, aperta = fine
    dd, E, X, JI, JX, ES = simula(d.t, d.o, d.h, d.l, d.c, ing.i_in, ing.i_fine, i_out, aperta, ing.modo, ing.d0,
                                  ing.su, ing.giu, sl, target * sl, 0, int(durata))
    k = np.flatnonzero(dd != 0)
    costo = d.spread[JI[k]]
    lordo = dd[k] * (X[k] - E[k])
    return {"giorno": d.g_giorno[k], "anno": d.anno[k], "t_in": d.t[JI[k]], "t_out": d.t[JX[k]], "dir": dd[k],
            "E": E[k], "X": X[k], "sl": sl[k], "costo": costo, "lordo": lordo,
            "R": (lordo - costo) / sl[k], "R2": (lordo - 2 * costo) / sl[k], "esito": ES[k]}


def ultima_mezzora(d: Dati) -> dict:
    """Gao, Han, Li e Zhou (2018): il movimento della prima mezz'ora decide la direzione dell'ultima."""
    i_ieri = barra_alle(d, 23 * 60)
    ref = np.r_[np.nan, np.where(i_ieri >= 0, d.o[np.maximum(i_ieri, 0)], np.nan)[:-1]]
    i_17 = barra_vicina(d, 17 * 60, 5)
    p17 = np.where(i_17 >= 0, d.o[np.maximum(i_17, 0)], np.nan)
    a0 = barra_vicina(d, 22 * 60 + 30, 5)
    d0 = np.where(a0 >= 0, _segno(p17 - ref), 0).astype(np.int64)
    n = a0.size
    ing = Ingresso(0, a0, a0 + 1, d0, np.zeros(n), np.zeros(n), np.full(n, np.nan))
    i_out = barra_alle(d, 23 * 60)
    aperta = i_out >= 0
    fine = (np.where(aperta, i_out, d.g_ultimo).astype(np.int64), aperta)
    return _esegui_sl(d, ing, 0.5 * d.V, 0.0, 0, fine)


@njit(cache=True)
def _rumore(t, o, c, a_in, a_out, apre, prec, sigma, controlli, spread):
    """Zona di rumore: per ogni giorno, controlli alla chiusura delle barre che finiscono a ogni mezz'ora; ingressi e
    uscite all'apertura della barra dopo, tutto chiuso all'apertura della barra a_out. Ritorna il guadagno del giorno
    in frazione del prezzo (costi compresi) e il numero di operazioni."""
    n = a_in.size
    ret = np.zeros(n)
    nop = np.zeros(n, np.int64)
    for k in range(n):
        a = a_in[k]
        b = a_out[k]
        if a < 0 or b <= a or not (apre[k] > 0) or not (prec[k] > 0):
            continue
        su_base = max(apre[k], prec[k])
        giu_base = min(apre[k], prec[k])
        pos = 0
        E = 0.0
        base = (t[a] // 1440) * 1440
        q = 0
        for j in range(a, b):
            m_chiude = t[j] - base + 1
            while q < controlli.size and controlli[q] < m_chiude:
                q += 1
            if q >= controlli.size:
                break
            if controlli[q] != m_chiude:
                continue
            s = sigma[k, q]
            if not (s > 0):
                continue
            up = su_base * (1 + s)
            dn = giu_base * (1 - s)
            px = c[j]
            P = o[j + 1]
            if pos == 0:
                if px > up:
                    pos = 1
                    E = P
                elif px < dn:
                    pos = -1
                    E = P
            elif pos > 0 and px < up:
                ret[k] += (P - E) / E - spread[j + 1] / E
                nop[k] += 1
                pos = 0
            elif pos < 0 and px > dn:
                ret[k] += (E - P) / E - spread[j + 1] / E
                nop[k] += 1
                pos = 0
        if pos != 0:
            ret[k] += pos * (o[b] - E) / E - spread[b] / E
            nop[k] += 1
    return ret, nop


def zona_di_rumore(d: Dati, giorni: int = 14) -> dict:
    """Zarattini, Aziz e Barbon (2024), senza VWAP: rendimento giornaliero (frazione del prezzo, costi compresi)."""
    apre = 16 * 60 + 30
    i_a = barra_vicina(d, apre, 2)
    O = np.where(i_a >= 0, d.o[np.maximum(i_a, 0)], np.nan)
    i_c = barra_alle(d, 23 * 60)
    C = np.where(i_c >= 0, d.o[np.maximum(i_c, 0)], np.nan)
    prec = np.r_[np.nan, C[:-1]]
    controlli = np.arange(17 * 60, 22 * 60 + 31, 30, dtype=np.int64)
    # movimento dall'apertura alla chiusura della barra che finisce a ogni controllo
    mosse = np.full((O.size, controlli.size), np.nan)
    for q, m in enumerate(controlli):
        i = barra_vicina(d, m - 1, 2)
        ok = (i >= 0) & (i_a >= 0) & (i > i_a)
        mosse[:, q] = np.where(ok, np.abs(d.c[np.maximum(i, 0)] / O - 1), np.nan)
    sigma = pd.DataFrame(mosse).shift(1).rolling(giorni, min_periods=giorni).mean().to_numpy()
    a_out = np.where(i_c >= 0, i_c, -1).astype(np.int64)
    ret, nop = _rumore(d.t, d.o, d.c, i_a, a_out, np.nan_to_num(O), np.nan_to_num(prec), sigma, controlli, d.spread)
    ok = nop > 0
    return {"giorno": d.g_giorno[ok], "anno": d.anno[ok], "ret": ret[ok], "n": nop[ok]}


# ----------------------------------------------------------------------------- verifica sul passato (barre da 1 ora)

FINE_PASSATO = 2020


def nome_nelle_ore(nome: str, ore: pd.DataFrame, minuti: pd.DataFrame | None) -> str:
    """Il nome di un simbolo nell'esportazione da 1 ora: lo stesso se c'è, se no quello che ha lo stesso simbolo del
    broker che ha nell'esportazione da 1 minuto (le due tabelle "simboli" dei file info). KeyError se non c'è."""
    if nome in set(ore["nostro"]):
        return nome
    if minuti is None or nome not in set(minuti["nostro"]):
        raise KeyError(nome)
    broker = minuti.loc[minuti["nostro"] == nome, "broker"].iloc[0]
    pari = ore.loc[ore["broker"] == broker, "nostro"]
    if not len(pari):
        raise KeyError(nome)
    return str(pari.iloc[0])


def carica_h1(nome: str, d: Path, m1: Path | None = None) -> Dati:
    """Barre da 1 ora dal 2007 (mt5/EsportaDati.mq5 con periodo H1), con lo spread di oggi ora per ora. `m1` è la
    cartella delle barre da 1 minuto (MT5_DATI), per ritrovare i simboli che lì hanno un altro nome."""
    info = leggi_info(d)
    try:
        minuti = leggi_info(Path(m1 or cartella()))["simboli"]
    except (FileNotFoundError, KeyError):
        minuti = None
    f = nome_nelle_ore(nome, info["simboli"], minuti)
    spec = specifiche(info)[f]
    se = leggi_simbolo(d, f, "H1")
    b = se.barre
    b = b[(pd.DatetimeIndex(b.index).dayofweek < 5) & (b["o"] > 0) & (b["c"] > 0)]
    t = b.index.values.astype("datetime64[m]").astype(np.int64)
    return costruisci(nome, se.point, t, *(b[k].to_numpy(np.int64) for k in ("o", "h", "l", "c")),
                      spec.spread_ora, minuti_barra=60)


def si_puo_in_ore(idea: tuple) -> bool:
    """Le idee che si possono rifare con barre da 1 ora: orari e fasce sull'ora piena, movimenti in 60 minuti."""
    fam = idea[0]
    if fam == "orario":
        return idea[1] % 60 == 0 and (idea[2] in ("buy", "sell") or idea[3] != 15)
    if fam in ("rottura", "finta"):
        fa = next(f for f in (*FASCE, IERI) if f[0] == idea[1])
        return fa is IERI or (fa[1] % 60 == 0 and fa[2] % 60 == 0 and fa[3] % 60 == 0)
    if fam == "estremo":
        return idea[1] == 60 and idea[3][0] % 60 == 0 and idea[3][1] % 60 == 0
    return False


def una_direzione(idea: tuple) -> int:
    """+1 se l'idea compra sempre, -1 se vende sempre, 0 se va nei due versi."""
    if idea[0] == "orario" and idea[2] in ("buy", "sell"):
        return 1 if idea[2] == "buy" else -1
    if idea[0] in ("rottura", "finta"):
        return int(idea[2])
    return 0


def movimento_annuo(d: Dati) -> pd.Series:
    """Variazione del prezzo in ogni anno (dalla prima apertura all'ultima chiusura)."""
    return (pd.Series(d.chiusura).groupby(d.anno).last() / pd.Series(d.apertura).groupby(d.anno).first() - 1)


def verifica_passato(riga: pd.Series, d: Dati) -> dict:
    """La stessa variante sulle barre da 1 ora di tutti gli anni.

    Fino al 2020 (dati mai visti dalla scelta): operazioni, media, t e anni in guadagno. Dal 2021: le t delle barre da
    1 ora, da confrontare con quelle delle barre da 1 minuto. Per le idee in una sola direzione: il guadagno (fino al
    2020) negli anni in cui il mercato è andato contro."""
    op = esegui(d, ingresso(d, riga["idea"]), riga["stop"], riga["target"], riga["durata"])
    an, x = op["anno"], op["R"]
    m = an <= FINE_PASSATO
    anni = sorted(set(an[m]))
    per_anno = pd.Series(x[m]).groupby(an[m]).sum()
    verso = una_direzione(riga["idea"])
    mov = movimento_annuo(d)
    contro = [y for y in per_anno.index if verso != 0 and np.sign(mov.get(y, 0.0)) == -verso]
    return {"n_p": int(m.sum()), "media_p": float(x[m].mean()) if m.any() else float("nan"), "t_p": _t(x[m]),
            "anni_p": f"{anni[0]}-{anni[-1]}" if anni else "", "anni_positivi_p": int((per_anno > 0).sum()),
            "anni_tot_p": int(per_anno.size),
            "t_s_ore": _t(x[(an > FINE_PASSATO) & (an <= FINE_SVILUPPO)]), "t_v_ore": _t(x[an > FINE_SVILUPPO]),
            "anni_contro": len(contro), "anni_contro_positivi": int((per_anno[contro] > 0).sum()) if contro else 0,
            "r_anni_contro": float(per_anno[contro].sum()) if contro else float("nan")}


COLONNE_PASSATO = ("n_p", "media_p", "t_p", "anni_p", "anni_positivi_p", "anni_tot_p", "t_s_ore", "t_v_ore",
                   "anni_contro", "anni_contro_positivi", "r_anni_contro")


# ----------------------------------------------------------------------------- controlli sulle idee che passano

RITARDI = (0, 1, 2, 5, 10, 15, 30)          # minuti di ritardo dell'ingresso
RITARDO_PROVA = 5
T_DEBOLE = 1.0
SCARTO_ORE = 1.0
GIUDIZI = ("confermata", "debole", "smentita dal passato", "spinta del mercato", "dipende dal primo prezzo",
           "non verificabile")


def con_ritardo(riga: pd.Series, d: Dati, ritardi: tuple = RITARDI) -> dict:
    """Idee a orario fisso: la t del 2024-2026 con l'ingresso spostato di `r` minuti."""
    idea = riga["idea"]
    out = {}
    for r in ritardi:
        op = esegui(d, ingresso(d, (idea[0], idea[1] + r, *idea[2:])), riga["stop"], riga["target"], riga["durata"])
        out[r] = misure(op)["t_v"]
    return out


def giudizio(r: pd.Series) -> str:
    """Il giudizio su un'idea che passa, con i controlli nell'ordine del punto E."""
    rit = r.get(f"ritardo_{RITARDO_PROVA}", np.nan)
    if np.isfinite(rit) and rit < T_DEBOLE:
        return "dipende dal primo prezzo"
    if not np.isfinite(r.get("t_p", np.nan)) or not r.get("n_p", 0) >= MIN_OP_VERIFICA:
        return "non verificabile"
    if una_direzione(r["idea"]) != 0 and not r.get("r_anni_contro", np.nan) > 0:
        return "spinta del mercato"
    fedele = abs(r["t_s_ore"] - r["t_s"]) <= SCARTO_ORE and abs(r["t_v_ore"] - r["t_v"]) <= SCARTO_ORE
    if r["t_p"] >= T_PASSA and fedele:
        return "confermata"
    if r["t_p"] >= T_DEBOLE:
        return "debole"
    return "smentita dal passato"


# ----------------------------------------------------------------------------- scelta e verifica

def scegli(tab: pd.DataFrame) -> pd.DataFrame:
    """Per ogni idea la variante con la t più alta nel 2021-2023 (almeno MIN_OP operazioni)."""
    x = tab[tab["n_s"] >= MIN_OP].copy()
    x["chiave"] = x["simbolo"] + "|" + x["idea"].map(repr)
    x = x.sort_values("t_s", ascending=False, kind="stable")
    sc = x.drop_duplicates("chiave").copy()
    sc["passa"] = passa(sc)
    return sc.reset_index(drop=True)


def attese_per_fortuna(sc: pd.DataFrame) -> float:
    """Quante idee passerebbero la soglia t >= T_PASSA nel 2024-2026 se nessuna avesse un vantaggio prima dei costi.

    Per ogni idea: senza vantaggio la t si sposta in giù di costo medio / deviazione * radice(n); la probabilità di
    superare la soglia è la coda della normale. Non conta le altre condizioni (anni e costi doppi): è un massimo."""
    n = sc["n_v"].to_numpy(float)
    t = sc["t_v"].to_numpy(float)
    media = sc["media_v"].to_numpy(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        dev = np.where(np.abs(t) > 1e-9, media / t * np.sqrt(n), np.nan)
        centro = -sc["costo_v"].to_numpy(float) / dev * np.sqrt(n)
    centro = np.where(np.isfinite(centro), centro, 0.0)
    coda = 0.5 * np.array([math.erfc((T_PASSA - c) / math.sqrt(2)) for c in centro])
    return float(coda[n >= MIN_OP_VERIFICA].sum())


def passa(sc: pd.DataFrame) -> pd.Series:
    ok = (sc["n_v"] >= MIN_OP_VERIFICA) & (sc["t_v"] >= T_PASSA) & (sc["media2_v"] > 0)
    for y in ANNI_VERIFICA:
        ok &= sc[f"r_{y}"] > 0
    return ok


# ----------------------------------------------------------------------------- gestione aggressiva

@njit(cache=True)
def cresci(u, leva_per_f, f, leva, partenza, rovina):
    """Conto con interesse composto: a ogni operazione conto *= 1 + f_eff * u, con f_eff = min(f, leva / leva_per_f).

    u = risultato dell'operazione in multipli del rischio (R) e leva_per_f = prezzo / stop (oppure u = rendimento del
    prezzo e leva_per_f = 1). Ritorna la curva del conto (0 dopo la rovina) e il calo massimo (frazione)."""
    n = u.size
    curva = np.empty(n)
    eq = partenza
    picco = partenza
    calo = 0.0
    for i in range(n):
        if eq > 0:
            fe = min(f, leva / leva_per_f[i]) if leva_per_f[i] > 0 else f
            eq = eq * (1.0 + fe * u[i])
            if eq < rovina:
                eq = 0.0
            if eq > picco:
                picco = eq
            dd = 1.0 - eq / picco
            if dd > calo:
                calo = dd
        curva[i] = eq
    return curva, calo


def anni_simulati(u: np.ndarray, lpf: np.ndarray, f: float, per_anno: int, n: int = N_ANNI_SIM,
                  seme: int = SEME) -> np.ndarray:
    """Conto alla fine di `n` anni fatti di `per_anno` operazioni estratte a caso (con ripetizione)."""
    rng = np.random.default_rng(seme)
    out = np.empty(n)
    for i in range(n):
        k = rng.integers(0, u.size, per_anno)
        cur, _ = cresci(u[k], lpf[k], f, LEVA, PARTENZA, ROVINA)
        out[i] = cur[-1] if cur.size else PARTENZA
    return out


def kelly(u: np.ndarray) -> float:
    """Frazione (o leva) che fa crescere di più il conto, su 400 valori fino a quella che azzera il conto con la
    peggiore operazione."""
    if u.size == 0 or u.mean() <= 0:
        return 0.0
    peggiore = -u.min()
    massimo = 1.0 / peggiore if peggiore > 0 else 1000.0
    fs = np.geomspace(massimo / 1e4, massimo * 0.999, 400)
    g = np.array([np.log1p(f * u).mean() for f in fs])
    return float(fs[int(np.argmax(g))]) if g.max() > 0 else 0.0


LEVE = (1, 2, 4, 8, 15, 30, 60, 100)     # per le strategie misurate in rendimento del prezzo


def gestione(op: dict, nome: str, livelli: tuple = RISCHI) -> dict:
    """Rischio fisso per operazione (o leva fissa, se op non ha lo stop) dal 2024, dal 2021 per confronto, più gli
    anni simulati."""
    u = op["R"]
    lpf = op["E"] / op["sl"] if "sl" in op else np.ones(u.size)
    s = op["anno"] <= FINE_SVILUPPO
    v = ~s
    gv = op["giorno"][v]
    inizio_v = pd.Timestamp(f"{FINE_SVILUPPO + 1}-01-01").value // 86_400_000_000_000
    anni_v = max((gv.max() - inizio_v + 1) / 365.25, 0.25) if gv.size else 1.0
    per_anno = max(int(round(v.sum() / anni_v)), 1)
    righe = []
    for f in livelli:
        cs, ds = cresci(u[s], lpf[s], f, LEVA, PARTENZA, ROVINA)
        cv, dv = cresci(u[v], lpf[v], f, LEVA, PARTENZA, ROVINA)
        fin = anni_simulati(u[v], lpf[v], f, per_anno) if v.sum() else np.array([PARTENZA])
        righe.append({"rischio": f, "fine_s": cs[-1] if cs.size else PARTENZA, "calo_s": ds,
                      "fine_v": cv[-1] if cv.size else PARTENZA, "calo_v": dv,
                      "anno_mediana": float(np.median(fin)), "anno_p10": float(np.percentile(fin, 10)),
                      "anno_p90": float(np.percentile(fin, 90)), "azzerato": float((fin <= 0).mean()),
                      "sotto_partenza": float((fin < PARTENZA).mean())})
    return {"nome": nome, "tab": pd.DataFrame(righe), "kelly_s": kelly(u[s]), "kelly_v": kelly(u[v]),
            "per_anno": per_anno, "anni_v": anni_v, "n_s": int(s.sum()), "n_v": int(v.sum())}


def portafoglio(ops: list[dict]) -> dict:
    """Le operazioni di più idee in un solo conto, in ordine di ingresso."""
    chiavi = ("giorno", "anno", "t_in", "t_out", "R", "R2", "E", "sl")
    tutto = {k: np.concatenate([o[k] for o in ops]) for k in chiavi}
    ordine = np.argsort(tutto["t_in"], kind="stable")
    return {k: v[ordine] for k, v in tutto.items()}


# ----------------------------------------------------------------------------- gestione sulla storia lunga (punto F)

RISCHI_LUNGA = (0.01, 0.02, 0.05, 0.10, 0.20, 0.35)
ANNI_PERCORSO = 15
STIPENDIO = 2000.0                      # € al mese


def anni_per_stipendio(fine_anno: np.ndarray, crescita: float, stipendio: float = STIPENDIO) -> tuple:
    """Il conto che, crescendo di `crescita` volte in un anno, rende `stipendio` al mese; poi, per i percorsi (righe di
    `fine_anno`: il conto alla fine di ogni anno), gli anni per arrivarci (mediana) e la quota che ci arriva."""
    if not crescita > 1:
        return float("inf"), float("inf"), 0.0
    meta = stipendio / (crescita ** (1 / 12) - 1)
    sopra = fine_anno >= meta
    arriva = sopra.any(axis=1)
    anni = np.where(arriva, sopra.argmax(axis=1) + 1, np.inf)
    return float(meta), float(np.median(anni)), float(arriva.mean())


def gestione_lunga(op: dict, nome: str, livelli: tuple = RISCHI_LUNGA, anni: int = ANNI_PERCORSO,
                   n: int = N_ANNI_SIM, seme: int = SEME) -> dict:
    """Rischio fisso su tutta la storia: il conto da 100 € in ordine vero, anno per anno, e `n` percorsi di `anni`
    anni con operazioni estratte a caso (tante all'anno quante nella storia)."""
    u, an = op["R"], op["anno"]
    lpf = op["E"] / op["sl"]
    durata = max((op["giorno"].max() - op["giorno"].min() + 1) / 365.25, 1.0)
    per_anno = max(int(round(u.size / durata)), 1)
    k = np.random.default_rng(seme).integers(0, u.size, (n, anni * per_anno))
    righe, curve = [], {}
    for f in livelli:
        cur, calo = cresci(u, lpf, f, LEVA, PARTENZA, ROVINA)
        fe = np.minimum(f, LEVA / lpf)
        with np.errstate(divide="ignore"):
            lg = np.log(np.maximum(1.0 + fe * u, 0.0))
        annui = np.exp(pd.Series(lg).groupby(an).sum())
        fine_anno = np.empty((n, anni))
        for i in range(n):
            c, _ = cresci(u[k[i]], lpf[k[i]], f, LEVA, PARTENZA, ROVINA)
            fine_anno[i] = c[per_anno - 1::per_anno][:anni]
        tipico = float(np.median(fine_anno[:, 0]) / PARTENZA)
        meta, anni_med, quota = anni_per_stipendio(fine_anno, tipico)
        righe.append({"rischio": f, "fine": float(cur[-1]), "calo": float(calo), "anno_peggiore": float(annui.min()),
                      "anno_migliore": float(annui.max()), "anno_tipico": tipico,
                      "anni_in_perdita": int((annui < 1).sum()), "anni": int(annui.size),
                      "dopo_1": float(np.median(fine_anno[:, 0])), "dopo_3": float(np.median(fine_anno[:, 2])),
                      "dopo_5": float(np.median(fine_anno[:, 4])),
                      "dopo_5_p10": float(np.percentile(fine_anno[:, 4], 10)),
                      "azzerati": float((fine_anno[:, -1] <= 0).mean()), "meta": meta, "anni_stipendio": anni_med,
                      "quota_stipendio": quota})
        curve[f] = pd.Series(cur, index=pd.to_datetime(op["t_out"] * 60, unit="s"))
    return {"nome": nome, "tab": pd.DataFrame(righe), "kelly": kelly(u), "per_anno": per_anno,
            "primo_anno": int(an.min()), "ultimo_anno": int(an.max()), "n": int(u.size), "media": float(u.mean()),
            "t": _t(u), "curve": curve}


# ----------------------------------------------------------------------------- analisi

def operazioni_di(riga: pd.Series, cache: Path, pessimista: bool = False, costo_uscita: bool = False) -> dict:
    d = carica(riga["simbolo"], cache)
    return esegui(d, ingresso(d, riga["idea"]), riga["stop"], riga["target"], riga["durata"], pessimista=pessimista,
                  costo_uscita=costo_uscita)


def pubblicati(cache: Path) -> dict:
    out = {}
    for nome in (*USA, *EUROPA):
        d = carica(nome, cache)
        apre, chiude = (990, 1380) if nome in USA else (600, 1110)
        out[("apertura 5 min", nome)] = apertura_5_minuti(d, apre, chiude)
        out[("apertura 5 min, senza target", nome)] = apertura_5_minuti(d, apre, chiude, 0.0)
        if nome in USA:
            out[("ultima mezz'ora", nome)] = ultima_mezzora(d)
            out[("zona di rumore", nome)] = zona_di_rumore(d)
    return out


def riassunto_pubblicati(pub: dict) -> pd.DataFrame:
    righe = []
    for (nome, sim), op in pub.items():
        x = op["R"] if "R" in op else op["ret"] * 1e4          # zona di rumore: punti base del prezzo
        anno = op["anno"]
        r = {"strategia": nome, "simbolo": sim, "unita": "R" if "R" in op else "pb"}
        for per, m in (("s", anno <= FINE_SVILUPPO), ("v", anno > FINE_SVILUPPO)):
            r[f"n_{per}"] = int(m.sum())
            r[f"media_{per}"] = float(x[m].mean()) if m.any() else float("nan")
            r[f"t_{per}"] = _t(x[m])
        righe.append(r)
    return pd.DataFrame(righe)


def con_passato(righe: pd.DataFrame, cartella_h1: Path | None) -> pd.DataFrame:
    """Aggiunge la verifica sulle barre da 1 ora fino al 2020, dove si può."""
    righe = righe.copy()
    for k in COLONNE_PASSATO:
        righe[k] = np.nan if k != "anni_p" else ""
    if cartella_h1 is None or not Path(cartella_h1).exists():
        return righe
    dati = {}
    for i, r in righe.iterrows():
        if not si_puo_in_ore(r["idea"]):
            continue
        try:
            if r["simbolo"] not in dati:
                dati[r["simbolo"]] = carica_h1(r["simbolo"], Path(cartella_h1))
        except (FileNotFoundError, KeyError):
            continue
        for k, v in verifica_passato(r, dati[r["simbolo"]]).items():
            righe.at[i, k] = v
    return righe


def controlli(passate: pd.DataFrame, cache: Path, cartella_h1: Path | None) -> pd.DataFrame:
    """Le idee che passano con i controlli del punto E e il giudizio."""
    out = con_passato(passate, cartella_h1)
    for r in RITARDI:
        out[f"ritardo_{r}"] = np.nan
    orari = out[out["idea"].map(lambda x: x[0] == "orario")]
    for sim, gr in orari.groupby("simbolo"):
        d = carica(sim, cache)
        for i, r in gr.iterrows():
            for k, v in con_ritardo(r, d).items():
                out.at[i, f"ritardo_{k}"] = v
    out["giudizio"] = [giudizio(r) for _, r in out.iterrows()]
    return out


def storia_lunga(riga: pd.Series, cache: Path, dh: Dati, pessimista: bool = False,
                 costo_uscita: bool = False) -> dict:
    """Le operazioni di una variante dal primo anno delle barre da 1 ora: barre da 1 ora fino al 2020, da 1 minuto
    dopo."""
    a = esegui(dh, ingresso(dh, riga["idea"]), riga["stop"], riga["target"], riga["durata"], pessimista=pessimista,
               costo_uscita=costo_uscita)
    b = operazioni_di(riga, cache, pessimista, costo_uscita)
    ka = a["anno"] <= FINE_PASSATO
    return {k: np.concatenate([a[k][ka], b[k]]) for k in b}


def analyse(tab: pd.DataFrame, cache: Path, cartella_h1: Path | None = None) -> dict:
    sc = scegli(tab)
    pub = pubblicati(cache)
    migliori = con_passato(sc.sort_values("t_s", ascending=False).head(10), cartella_h1)
    passate = controlli(sc[sc["passa"]].sort_values("t_v", ascending=False), cache, cartella_h1)
    gest = {}
    for _, r in migliori.head(1).iterrows():            # la più bella del 2021-2023: com'era sulla carta
        gest[r["chiave"]] = gestione(operazioni_di(r, cache), f"{r['simbolo']}: {descrivi(r['idea'])}")
    port = None
    if len(passate) > 1:
        ops = [operazioni_di(r, cache) for _, r in passate.iterrows()]
        port = gestione(portafoglio(ops), f"tutte le {len(passate)} idee che passano insieme")
    lunghe = {}
    buone = passate[passate["giudizio"].isin(("confermata", "debole"))]
    if len(buone) and cartella_h1 is not None:
        dh, storie = {}, {}
        for _, r in buone.iterrows():
            if r["simbolo"] not in dh:
                dh[r["simbolo"]] = carica_h1(r["simbolo"], Path(cartella_h1))
            storie[r["chiave"]] = storia_lunga(r, cache, dh[r["simbolo"]])
        conf = buone[buone["giudizio"] == "confermata"]
        if len(conf):
            r = conf.iloc[0]
            lunghe["confermata"] = gestione_lunga(storie[r["chiave"]], f"{r['simbolo']}: {descrivi(r['idea'])}")
        if len(buone) > 1:
            lunghe["insieme"] = gestione_lunga(portafoglio(list(storie.values())),
                                               f"le {len(buone)} idee confermate o deboli insieme")
    gest_pub = {}
    for k, op in pub.items():
        if "R" in op:
            gest_pub[k] = gestione(op, f"{k[0]} su {k[1]}")
        else:
            gest_pub[k] = gestione({"R": op["ret"], "anno": op["anno"], "giorno": op["giorno"]}, f"{k[0]} su {k[1]}",
                                   LEVE)
    return {"tab": tab, "scelte": sc, "migliori": migliori, "passate": passate, "gestione": gest,
            "portafoglio": port, "lunghe": lunghe, "pubblicati": riassunto_pubblicati(pub), "gestione_pub": gest_pub,
            "n_varianti": len(tab), "n_idee": len(sc)}


# ----------------------------------------------------------------------------- rapporto

BLU, ARANCIO, ACQUA, INK, INK2, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e6e6e6"


def _n(x: float, dec: int = 0, segno: bool = False) -> str:
    s = f"{x:+,.{dec}f}" if segno else f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _p(x: float, dec: int = 0) -> str:
    return f"{_n(100 * x, dec)}%"


def _euro(x: float) -> str:
    if not np.isfinite(x):
        return "?"
    if x <= 0:
        return "0 € (conto azzerato)"
    if x >= 1e12:
        return "più di 1.000 miliardi €"
    if x >= 1e9:
        return f"{_n(x / 1e9, 1)} miliardi €"
    if x >= 1e6:
        return f"{_n(x / 1e6, 1)} milioni €"
    return f"{_n(x, 0 if x >= 100 else 2)} €"


def _uscita(r: pd.Series) -> str:
    tg = "nessun target" if r["target"] == 0 else f"target {r['target']} volte lo stop"
    du = {60: "chiusura dopo 1 ora", 240: "chiusura dopo 4 ore", 0: "chiusura alle 23:30"}[r["durata"]]
    return f"stop {nome_stop(r['stop'])}, {tg}, {du}"


def _ft(x: float) -> str:
    return _n(x, 1, segno=True) if np.isfinite(x) else "-"


def fasce_t(sc: pd.DataFrame) -> pd.DataFrame:
    """Le idee divise per quanto erano belle nel 2021-2023: cosa fanno nel 2024-2026."""
    bordi = [-np.inf, 1, 2, 3, 4, np.inf]
    nomi = ["meno di 1", "da 1 a 2", "da 2 a 3", "da 3 a 4", "4 o più"]
    g = pd.cut(sc["t_s"], bordi, labels=nomi, right=False)
    return sc.groupby(g, observed=False).agg(idee=("t_s", "size"), t_v=("t_v", "mean"),
                                             guadagnano=("media_v", lambda x: (x > 0).mean()),
                                             passano=("passa", "sum"))


def per_famiglia(sc: pd.DataFrame) -> pd.DataFrame:
    return sc.groupby("famiglia").agg(idee=("t_s", "size"), t_s=("t_s", "mean"), t_v=("t_v", "mean"),
                                      guadagnano=("media_v", lambda x: (x > 0).mean()),
                                      passano=("passa", "sum"),
                                      contrario=("t_v", lambda x: (x <= -T_PASSA).sum()))


def _tab_gestione(g: dict, rischi=(0.05, 0.20, 0.50), leva: bool = False) -> list[str]:
    tab = g["tab"].set_index("rischio")
    L = ["| " + ("Leva" if leva else "Rischio per operazione") + " | 100 € dal 2021 a fine 2023 | 100 € dal 2024 a oggi "
         "| Un anno simulato: a metà dei casi | Conti azzerati |", "|---|---:|---:|---:|---:|"]
    for f in rischi:
        if f not in tab.index:
            continue
        r = tab.loc[f]
        nome = f"1:{f:g}" if leva else _p(f)
        L.append(f"| {nome} | {_euro(r['fine_s'])} | {_euro(r['fine_v'])} | {_euro(r['anno_mediana'])} | "
                 f"{_p(r['azzerato'])} |")
    return L


def _passato(r: pd.Series, lungo: bool = False) -> str:
    if not np.isfinite(r.get("t_p", np.nan)):
        return "non si può" if lungo else "-"
    if not lungo:
        return _ft(r["t_p"])
    return (f"{_n(r['n_p'])} operazioni in {_n(r['anni_tot_p'])} anni ({r['anni_p']}), media "
            f"{_n(r['media_p'], 2, True)} R, t {_ft(r['t_p'])}, in guadagno {_n(r['anni_positivi_p'])} anni su "
            f"{_n(r['anni_tot_p'])}")


def _art(prep: str, x: float, dec: int = 0) -> str:
    """Preposizione e percentuale: "il 5%", "l'1%", "del 78%", "dell'8%", "nel 95%", "nell'11%"."""
    v = _p(x, dec)
    voc = v.startswith("8") or v.split("%")[0].split(",")[0] in ("1", "11")
    return {"il": "l'", "del": "dell'", "nel": "nell'"}[prep] + v if voc else f"{prep} {v}"


def _var(x: float) -> str:
    """Un fattore di crescita come variazione: 1,59 -> +59%."""
    return f"{_n(100 * (x - 1), 0, segno=True)}%" if np.isfinite(x) else "?"


def _anni(x: float) -> str:
    return f"più di {ANNI_PERCORSO}" if not np.isfinite(x) else _n(x)


def scelta_rischio(g: dict) -> float:
    """Il rischio con il conto più alto dopo 5 anni (a metà dei casi) tra quelli che azzerano al massimo l'1% dei
    percorsi."""
    tab = g["tab"]
    ok = tab[tab["azzerati"] <= 0.01]
    if not len(ok):
        return float(tab["rischio"].min())
    return float(ok.sort_values("dopo_5", ascending=False).iloc[0]["rischio"])


def _tab_lunga(g: dict) -> list[str]:
    L = [f"| Rischio per operazione | 100 € dal {g['primo_anno']} a oggi | Calo massimo | Anno peggiore | Anno tipico | "
         f"Anni in perdita | Dopo 5 anni (a metà dei casi) | Conto che rende {_n(STIPENDIO)} € al mese | Anni per "
         f"arrivarci da 100 € | Conti azzerati in {ANNI_PERCORSO} anni |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in g["tab"].iterrows():
        ok = np.isfinite(r["meta"])
        anni = _anni(r["anni_stipendio"]) if ok else "-"
        if ok and r["quota_stipendio"] > 0:
            q = _art("il", r["quota_stipendio"]) if r["quota_stipendio"] >= 0.01 else "meno dell'1%"
            anni += f" (ci arriva {q} dei percorsi)"
        L.append(f"| {_p(r['rischio'])} | {_euro(r['fine'])} | {_p(r['calo'])} | {_var(r['anno_peggiore'])} | "
                 f"{_var(r['anno_tipico'])} | {_n(r['anni_in_perdita'])} su {_n(r['anni'])} | {_euro(r['dopo_5'])} | "
                 f"{_euro(r['meta']) if ok else '-'} | {anni} | {_p(r['azzerati'])} |")
    return L


def _uscita_semplice(r: pd.Series) -> str:
    tipo, x = r["stop"]
    stop = (f"stop a {x:g} volte l'escursione media di un giorno" if tipo == "V" else
            f"stop a {x:g} volte l'ampiezza della fascia").replace(".", ",")
    tg = "nessun target" if r["target"] == 0 else f"target a {r['target']} volte lo stop"
    du = {60: "chiusura dopo 1 ora", 240: "chiusura dopo 4 ore", 0: "chiusura alle 23:30"}[r["durata"]]
    return f"{stop}, {tg}, {du}"


def spiega(idea: tuple) -> str:
    """L'idea a parole semplici."""
    if idea[0] == "rottura":
        nome = idea[1]
        return {1: f"comprare quando il prezzo supera il massimo della fascia «{nome}»",
                -1: f"vendere quando il prezzo scende sotto il minimo della fascia «{nome}»",
                0: f"entrare dalla parte in cui il prezzo esce dalla fascia «{nome}»"}[idea[2]]
    if idea[0] == "finta":
        nome = idea[1]
        return {1: f"comprare quando il prezzo scende al minimo della fascia «{nome}»",
                -1: f"vendere quando il prezzo sale al massimo della fascia «{nome}»",
                0: f"entrare contro il prezzo quando tocca il massimo o il minimo della fascia «{nome}»"}[idea[2]]
    return descrivi(idea)


def report(res: dict) -> str:
    sc, passate, migliori = res["scelte"], res["passate"], res["migliori"]
    fam = per_famiglia(sc)
    ft = fasce_t(sc)
    n_pass = len(passate)
    attese = attese_per_fortuna(sc)
    contrario = int((sc["t_v"] <= -T_PASSA).sum())
    belle = sc[sc["t_s"] >= 3]
    conta = passate["giudizio"].value_counts() if n_pass else pd.Series(dtype=int)
    c = lambda k: int(conta.get(k, 0))          # noqa: E731
    lunghe = res.get("lunghe", {})
    conf = passate[passate["giudizio"] == "confermata"] if n_pass else passate
    L = ["# Fabbrica di strategie: tante idee, gestione aggressiva\n"]
    L.append("Domanda: provando **molte** idee diverse, con la leva alta e tanto rischio per operazione, si trova un "
             "metodo che fa crescere 100 € fino a poter prelevare 2.000-3.000 € al mese?\n")
    L.append("Dati veri del broker: barre da 1 minuto di 16 mercati (oro, argento, petrolio, 6 indici, 7 valute) dal "
             "4/1/2021 al 9/12/2026, con lo spread di oggi ora per ora; per il passato, barre da 1 ora dal 2007. "
             "Regole fissate prima di vedere i risultati (in testa a `research/fabbrica.py`); i controlli del punto 4 "
             "sono stati aggiunti dopo, e possono solo togliere idee.\n")

    L.append("## In breve\n")
    L.append(f"- **Provate {_n(res['n_idee'])} idee diverse ({_n(res['n_varianti'])} varianti con le uscite)** su 16 "
             f"mercati: entrate a orario fisso, rotture e finte rotture di 14 fasce orarie, movimenti forti. Gestione "
             f"aggressiva: fino al 75% del conto a operazione, leva 1:1000.")
    if res["gestione"] and len(migliori) and res["portafoglio"] is not None:
        r0 = migliori.iloc[0]
        g0 = res["gestione"][r0["chiave"]]["tab"].set_index("rischio")
        gp = res["portafoglio"]["tab"].set_index("rischio")
        L.append(f"- **Sulla carta si diventa miliardari.** L'idea più bella del 2021-2023 ({r0['simbolo']}: "
                 f"{descrivi(r0['idea'])}) con il 20% di rischio a operazione: 100 € diventano "
                 f"{_euro(g0.loc[0.20, 'fine_s'])} in tre anni. Le {n_pass} idee che passano la verifica del "
                 f"2024-2026, tutte insieme con il 5%: {_euro(gp.loc[0.05, 'fine_v'])} in tre anni.")
    if n_pass:
        L.append(f"- **Ma quasi tutto è falso o non si può dimostrare.** Delle {n_pass} idee che passano (solo per "
                 f"fortuna ne passerebbero circa {_n(attese)}): {c('dipende dal primo prezzo')} dipendono dal primo "
                 f"prezzo (entrando 1-5 minuti dopo il guadagno sparisce; alle 01:00 è lo spread largo della "
                 f"riapertura), {c('spinta del mercato')} sono solo la spinta del mercato (comprano un mercato che "
                 f"saliva e perdono negli anni in cui scende), {c('smentita dal passato')} sono smentite dal passato "
                 f"(2007-2020), {c('non verificabile')} non si possono controllare nel passato. Restano "
                 f"{c('debole')} idee deboli e {c('confermata')} confermate.")
    if "confermata" in lunghe and len(conf):
        g = lunghe["confermata"]
        rc = conf.iloc[0]
        contro = ""
        if una_direzione(rc["idea"]) != 0 and rc.get("anni_contro", 0) > 0:
            contro = (f", anche negli anni in cui {rc['simbolo']} è andato contro "
                      f"({_n(rc['anni_contro_positivi'])} su {_n(rc['anni_contro'])} in guadagno)")
        altre = ""
        if len(conf) > 1:
            simili = all(r["simbolo"] == rc["simbolo"] and r["idea"][0] == rc["idea"][0] and
                         una_direzione(r["idea"]) == una_direzione(rc["idea"]) for _, r in conf.iloc[1:].iterrows())
            altre = (" (" + ("l'altra confermata è" if len(conf) == 2 else f"le altre {len(conf) - 1} confermate sono")
                     + (" una variante della stessa idea" if len(conf) == 2 else " varianti della stessa idea")
                     + ": " + "; ".join(descrivi(r["idea"]) for _, r in conf.iloc[1:].iterrows()) + ")") if simili \
                else (" (confermate anche: " + "; ".join(f"{r['simbolo']}, {descrivi(r['idea'])}"
                                                         for _, r in conf.iloc[1:].iterrows()) + ")")
        L.append(f"- **Confermata in {g['ultimo_anno'] - g['primo_anno'] + 1} anni: {rc['simbolo']}, "
                 f"{spiega(rc['idea'])}**; {_uscita_semplice(rc)}{altre}. Guadagna in tutti e tre i periodi (fino al 2020, "
                 f"2021-2023, 2024-2026){contro}: in media {_n(g['media'], 2, True)} R a operazione, circa "
                 f"{_n(g['per_anno'])} operazioni l'anno.")
        f = scelta_rischio(g)
        t = g["tab"].set_index("rischio")
        r = t.loc[f]
        az = t.loc[0.20, "azzerati"] if 0.20 in t.index else float("nan")
        L.append(f"- **Con la gestione aggressiva**: con {_art('il', f)} di rischio a operazione (la scelta che fa "
                 f"crescere di più senza azzerare il conto) l'anno tipico fa {_var(r['anno_tipico'])}, il peggiore "
                 f"{_var(r['anno_peggiore'])}, il calo massimo è {_art('del', r['calo'])}; 100 € messi nel "
                 f"{g['primo_anno']} oggi sarebbero {_euro(r['fine'])}. Per arrivare a guadagnare {_n(STIPENDIO)} € "
                 f"al mese servono circa {_anni(r['anni_stipendio'])} anni. Con il 20% di rischio il conto si azzera "
                 f"{_art('nel', az)} dei casi.")
    if "insieme" in lunghe:
        g = lunghe["insieme"]
        t = g["tab"].set_index("rischio")
        f = scelta_rischio(g)
        prima = [x for x in t.index if x < f]
        parti = []
        for x in ([prima[-1]] if prima else []) + [f]:
            r = t.loc[x]
            parti.append(f"con {_art('il', x)} a operazione l'anno tipico fa {_var(r['anno_tipico'])}, i "
                         f"{_n(STIPENDIO)} € al mese arrivano in circa {_anni(r['anni_stipendio'])} anni, ma il conto "
                         f"passa per un calo {_art('del', r['calo'])} (anno peggiore {_var(r['anno_peggiore'])})")
        L.append(f"- **L'idea confermata e le {c('debole')} deboli tutte insieme** (circa {_n(g['per_anno'])} "
                 f"operazioni l'anno): " + "; ".join(parti) + ". Le idee deboli però potrebbero essere fortuna.")
    L.append(f"- **Una crescita del 70-80% al giorno non esce da nessuna delle {_n(res['n_idee'])} idee.** Con il "
             f"20% o più di rischio a operazione anche l'idea vera azzera il conto.")
    L.append("")

    L.append("## 1. Cosa ho provato\n")
    L.append("| Famiglia | Idee | t media 2021-2023 (scelta) | t media 2024-2026 | Guadagnano nel 2024-2026 | "
             "Passano | Contrario netto |")
    L.append("|---|---:|---:|---:|---:|---:|---:|")
    nomi = {"orario": "Entrata a orario fisso", "rottura": "Rottura di una fascia", "finta": "Finta rottura",
            "estremo": "Movimento forte"}
    for k in ("orario", "rottura", "finta", "estremo"):
        if k in fam.index:
            r = fam.loc[k]
            L.append(f"| {nomi[k]} | {_n(r['idee'])} | {_ft(r['t_s'])} | {_ft(r['t_v'])} | {_p(r['guadagnano'])} | "
                     f"{_n(r['passano'])} | {_n(r['contrario'])} |")
    L.append("\nPer ogni idea si sceglie l'uscita migliore del 2021-2023 (stop, target, durata). \"t\" misura quanto il "
             "guadagno è chiaro: sopra 2 è difficile che sia fortuna, se si prova una cosa sola. \"Contrario netto\" = "
             f"idee che nel 2024-2026 perdono con t sotto -2: sono {_n(contrario)}, quasi tutte per i costi.\n")

    L.append("## 2. Le idee più belle del 2021-2023, nel 2024-2026\n")
    L.append("| t nel 2021-2023 | Idee | t media nel 2024-2026 | Guadagnano nel 2024-2026 | Passano |")
    L.append("|---|---:|---:|---:|---:|")
    for nome, r in ft.iterrows():
        L.append(f"| {nome} | {_n(r['idee'])} | {_ft(r['t_v'])} | {_p(r['guadagnano']) if r['idee'] else '-'} | "
                 f"{_n(r['passano'])} |")
    L.append(f"\nLe {_n(len(belle))} idee con t di almeno 3 nel 2021-2023 (per un'idea sola vorrebbe dire meno di 1 "
             f"caso su 700 di essere fortuna) nel 2024-2026 fanno in media t = {_ft(belle['t_v'].mean())}. Le più "
             f"belle in assoluto sono quelle delle 01:00, che però dipendono dal primo prezzo (punto 4).\n")
    L.append("Le 10 più belle del 2021-2023:\n")
    L.append("| Mercato | Idea | Uscita | Operazioni | t 2021-2023 | t 2024-2026 | Media 2024-2026 (R) | "
             "t prima del 2021 (barre da 1 ora) |")
    L.append("|---|---|---|---:|---:|---:|---:|---:|")
    for _, r in migliori.iterrows():
        L.append(f"| {r['simbolo']} | {descrivi(r['idea'])} | {_uscita(r)} | {_n(r['n_s'])} + {_n(r['n_v'])} | "
                 f"{_ft(r['t_s'])} | {_ft(r['t_v'])} | {_n(r['media_v'], 2, True)} | {_passato(r)} |")
    L.append("\nR = guadagno o perdita in multipli del rischio (1 R = quanto si perde se si prende lo stop), costi "
             "compresi.\n")

    L.append("## 3. Le idee che passano la verifica del 2024-2026\n")
    if n_pass == 0:
        L.append("Nessuna.\n")
    else:
        L.append(f"Passano {n_pass} idee su {_n(len(sc))}: nel 2024-2026 almeno 30 operazioni, t di almeno 2, guadagno in "
                 f"ognuno dei tre anni e anche con costi doppi. Solo per fortuna ne passerebbero circa {_n(attese)}.\n")
        L.append("| Mercato | Idea | Uscita | Operazioni 2024-2026 | Media (R) | t 2021-2023 | t 2024-2026 | "
                 "t prima del 2021 | Giudizio (punto 4) |")
        L.append("|---|---|---|---:|---:|---:|---:|---:|---|")
        for _, r in passate.iterrows():
            L.append(f"| {r['simbolo']} | {descrivi(r['idea'])} | {_uscita(r)} | {_n(r['n_v'])} | "
                     f"{_n(r['media_v'], 2, True)} | {_ft(r['t_s'])} | {_ft(r['t_v'])} | {_passato(r)} | "
                     f"{r['giudizio']} |")
        L.append("\nt prima del 2021: la stessa regola con le barre da 1 ora, fino al 2020 (dati che la scelta non ha "
                 "mai visto). Si può fare solo per le idee con orari sull'ora piena.\n")

        L.append("## 4. Vere o false? I controlli\n")
        L.append("**Il primo prezzo.** Le idee a orario fisso rifatte entrando qualche minuto dopo. Alle 01:00 del "
                 "server il mercato riapre dopo la pausa e per qualche minuto lo spread è largo. I dati hanno solo il "
                 "prezzo bid, che in quei minuti è basso; un acquisto vero paga l'ask, che è alto. Comprare al primo "
                 "prezzo delle 01:00 sembra un affare, ma è un errore dei dati. Negli altri casi il guadagno c'è solo "
                 "nel primo minuto: troppo fragile per un EA.\n")
        L.append("| Mercato | Idea | t 2024-2026 entrando subito | +1 min | +2 min | +5 min | +10 min | +15 min | "
                 "+30 min | Giudizio |")
        L.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---|")
        rit = passate[passate["idea"].map(lambda x: x[0] == "orario") &
                      ((passate["giudizio"] == "dipende dal primo prezzo") |
                       passate["idea"].map(lambda x: x[0] == "orario" and x[1] == 60))]
        for _, r in rit.iterrows():
            L.append(f"| {r['simbolo']} | {descrivi(r['idea'])} | "
                     + " | ".join(_ft(r[f'ritardo_{k}']) for k in RITARDI) + f" | {r['giudizio']} |")
        L.append("\n**La spinta del mercato.** Un'idea che compra sempre guadagna anche solo perché il mercato sale. "
                 "Deve guadagnare anche negli anni in cui il mercato è andato contro di lei (fino al 2020).\n")
        L.append("| Mercato | Idea | Anni in cui il mercato è andato contro | In guadagno | Somma in quegli anni (R) "
                 "| Giudizio |")
        L.append("|---|---|---:|---:|---:|---|")
        dirette = passate[passate["idea"].map(una_direzione).ne(0) & np.isfinite(passate["t_p"].astype(float))]
        for _, r in dirette.iterrows():
            if r["giudizio"] == "dipende dal primo prezzo":
                continue
            L.append(f"| {r['simbolo']} | {descrivi(r['idea'])} | {_n(r['anni_contro'])} | "
                     f"{_n(r['anni_contro_positivi'])} | {_n(r['r_anni_contro'], 0, True) if r['anni_contro'] else '-'} "
                     f"| {r['giudizio']} |")
        L.append("\n**Il passato con barre da 1 ora.** Prima si controlla che le barre da 1 ora diano gli stessi "
                 "numeri delle barre da 1 minuto nel 2021-2026; se no, il passato non vale (le barre da 1 ora vedono "
                 "male gli stop stretti).\n")
        L.append("| Mercato | Idea | t 2021-2023: 1 min / 1 ora | t 2024-2026: 1 min / 1 ora | Prima del 2021 | "
                 "Giudizio |")
        L.append("|---|---|---:|---:|---|---|")
        conpass = passate[np.isfinite(passate["t_p"].astype(float)) & passate["giudizio"].isin(
            ("confermata", "debole", "smentita dal passato"))]
        for _, r in conpass.iterrows():
            L.append(f"| {r['simbolo']} | {descrivi(r['idea'])} | {_ft(r['t_s'])} / {_ft(r['t_s_ore'])} | "
                     f"{_ft(r['t_v'])} / {_ft(r['t_v_ore'])} | {_passato(r, True)} | {r['giudizio']} |")
        L.append("\n**Riassunto.**\n")
        L.append("| Giudizio | Idee |")
        L.append("|---|---:|")
        for k in GIUDIZI:
            L.append(f"| {k} | {c(k)} |")
        L.append("")

    L.append("## 5. Gestione aggressiva\n")
    L.append("Rischio fisso: a ogni operazione si rischia la stessa quota del conto (il lotto si calcola dallo stop); "
             "il conto cresce con l'interesse composto. Leva massima 1:1000, partenza 100 €.\n")
    if res["gestione"]:
        L.append("**Sulla carta.** \"Un anno simulato\": operazioni del 2024-2026 estratte a caso.\n")
        for g in res["gestione"].values():
            L.append(f"{g['nome']} (la più bella del 2021-2023):\n")
            L += _tab_gestione(g)
            L.append("")
        if res["portafoglio"] is not None:
            L.append(f"{res['portafoglio']['nome']}:\n")
            L += _tab_gestione(res["portafoglio"])
            L.append("")
    for k, titolo in (("confermata", "L'idea confermata"), ("insieme", "L'idea confermata e le deboli insieme")):
        if k not in lunghe:
            continue
        g = lunghe[k]
        L.append(f"**{titolo}, dal {g['primo_anno']}** ({g['nome']}: {_n(g['n'])} operazioni, media "
                 f"{_n(g['media'], 2, True)} R, t {_ft(g['t'])}; il rischio che fa crescere di più è "
                 f"{_p(g['kelly'], 1)}).\n")
        L += _tab_lunga(g)
        L.append("")
    if lunghe:
        L.append(f"Barre da 1 ora fino al 2020, da 1 minuto dopo. Anno tipico: a metà dei {_n(N_ANNI_SIM)} anni simulati "
                 f"(operazioni di tutta la storia estratte a caso) il conto cresce almeno così. Conto che rende "
                 f"{_n(STIPENDIO)} € al mese: quello che, con la crescita dell'anno tipico, guadagna {_n(STIPENDIO)} € "
                 f"al mese. Anni per arrivarci: partendo da 100 €, a metà dei {_n(N_ANNI_SIM)} percorsi simulati di "
                 f"{ANNI_PERCORSO} anni. Le operazioni di idee diverse aperte insieme si contano una dopo l'altra.\n")

    L.append("## 6. Idee dai lavori pubblicati\n")
    L.append("Regole prese dai lavori, senza scegliere niente sui dati.\n")
    L.append("| Strategia | Mercato | Operazioni 2021-2023 | Media | t | Operazioni 2024-2026 | Media | t |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for _, r in res["pubblicati"].iterrows():
        u = " R" if r["unita"] == "R" else " pb"
        L.append(f"| {r['strategia']} | {r['simbolo']} | {_n(r['n_s'])} | {_n(r['media_s'], 2, True)}{u} | "
                 f"{_ft(r['t_s'])} | {_n(r['n_v'])} | {_n(r['media_v'], 2, True)}{u} | {_ft(r['t_v'])} |")
    L.append("\npb = punti base del prezzo per giorno (1 pb = 0,01%), costi compresi.\n")
    return "\n".join(L)


def plot(res: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    sc, passate = res["scelte"], res["passate"]
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(17, 5.4), gridspec_kw={"width_ratios": [1, 0.9, 1.15]})
    bins = np.arange(-6, 8.01, 0.25)
    a1.hist(sc["t_s"].clip(-6, 8), bins=bins, histtype="stepfilled", color=ARANCIO, alpha=0.35, lw=0,
            label="2021-2023 (scelta)")
    a1.hist(sc["t_v"].clip(-6, 8), bins=bins, histtype="step", color=BLU, lw=2, label="2024-2026 (stesse regole)")
    x = np.linspace(-4, 4, 200)
    a1.plot(x, len(sc) * 0.25 * np.exp(-x ** 2 / 2) / np.sqrt(2 * np.pi), color=INK2, lw=1.2, ls="--",
            label="solo fortuna")
    a1.axvline(T_PASSA, color=INK2, lw=0.8)
    a1.set_xlabel("t (sopra 2: guadagno chiaro)", color=INK2, fontsize=9)
    a1.set_ylabel("idee", color=INK2, fontsize=9)
    a1.legend(frameon=False, fontsize=7.5, loc="upper left")
    a1.set_title(f"{_n(res['n_idee'])} idee: le belle del 2021-2023 tornano normali", color=INK, fontsize=10.5,
                 loc="left")

    pos = np.arange(len(RITARDI))
    rit = passate[passate["idea"].map(lambda i: i[0] == "orario" and i[1] == 60)] if len(passate) else passate
    primo = True
    for _, r in rit.iterrows():
        y = [r[f"ritardo_{k}"] for k in RITARDI]
        falso = r["giudizio"] == "dipende dal primo prezzo"
        a2.plot(pos, y, color=ARANCIO if falso else INK2, lw=1.6, marker="o", ms=4,
                label=("dipende dal primo prezzo" if (falso and primo) else
                       (f"{r['simbolo']}: {descrivi(r['idea'])} ({r['giudizio']})" if not falso else None)))
        if falso:
            primo = False
    a2.axhline(T_PASSA, color=INK2, lw=0.8)
    a2.axhline(0, color=INK2, lw=0.8, ls=":")
    a2.set_xticks(pos, ["subito"] + [f"+{k}" for k in RITARDI[1:]])
    a2.set_xlabel("minuti dopo le 01:00", color=INK2, fontsize=9)
    a2.set_ylabel("t nel 2024-2026", color=INK2, fontsize=9)
    a2.legend(frameon=False, fontsize=8, loc="upper right")
    a2.set_title("Idee delle 01:00: entrando poco dopo, sparisce", color=INK, fontsize=10.5, loc="left")

    lunghe = res.get("lunghe", {})
    if "confermata" in lunghe:
        g = lunghe["confermata"]
        blu = {0.02: "#9cc3f0", 0.05: BLU, 0.10: "#0b4a91"}
        for f, col in blu.items():
            if f in g["curve"]:
                s = g["curve"][f].clip(lower=0.01)
                a3.plot(s.index, s.values, color=col, lw=1.6, label=f"rischio {_p(f)} a operazione")
        for anno, testo in ((2021, "da qui barre da 1 minuto"), (2024, "da qui verifica")):
            a3.axvline(pd.Timestamp(f"{anno}-01-01"), color=INK2, lw=0.8)
            a3.text(pd.Timestamp(f"{anno - 1}-11-01"), 0.03, testo, transform=a3.get_xaxis_transform(), color=INK2,
                    fontsize=7.5, rotation=90, va="bottom", ha="right")
        a3.axhline(PARTENZA, color=INK2, lw=0.8, ls=":")
        a3.set_yscale("log")
        a3.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _euro(v).replace(" (conto azzerato)", "")))
        a3.legend(frameon=False, fontsize=8, loc="upper left")
        a3.set_title(f"L'idea confermata: 100 € dal {g['primo_anno']}", color=INK, fontsize=10.5, loc="left")
    for a in (a1, a2, a3):
        a.grid(axis="y", color=GRID, lw=0.8)
        a.set_axisbelow(True)
        a.spines[["top", "right"]].set_visible(False)
        a.tick_params(colors=INK2, labelsize=8.5)
    conf = int((passate["giudizio"] == "confermata").sum()) if len(passate) else 0
    fig.suptitle(f"{_n(res['n_idee'])} idee su 16 mercati: {len(passate)} passano la verifica, {conf} confermate "
                 f"dal passato", color=INK, fontsize=13, x=0.02, ha="left")
    fig.subplots_adjust(left=0.045, right=0.985, top=0.86, bottom=0.11, wspace=0.2)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main(cache: Path | None = None, processi: int = 4, cartella_h1: Path | None = None) -> dict:
    cache = Path(cache or os.environ.get("FABBRICA_CACHE", RADICE / "data" / "raw" / "fabbrica"))
    cartella_h1 = Path(cartella_h1 or os.environ.get("MT5_H1", RADICE / "data" / "raw" / "mt5_h1"))
    cache.mkdir(parents=True, exist_ok=True)
    f = cache / "prove.pkl"
    if f.exists():
        tab = pd.read_pickle(f)
    else:
        for s in SIMBOLI:                       # prima i file di lavoro, uno alla volta
            carica(s, cache)
        tab = tutte_le_prove(cache, processi)
        tab.to_pickle(f)
    res = analyse(tab, cache, cartella_h1)
    with open(cache / "analisi.pkl", "wb") as fh:
        pickle.dump({k: v for k, v in res.items() if k != "tab"}, fh)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "fabbrica.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "fabbrica.png")
    return res


if __name__ == "__main__":
    main()
