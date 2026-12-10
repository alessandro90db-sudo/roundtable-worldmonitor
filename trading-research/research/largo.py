"""L'EA TrendPortfolio su tanti mercati del broker, dal 2008 a oggi, con i costi veri: fa crescere il conto?

Dati: barre da 1 ora del broker (prezzi bid, ora del server) dal 2007, salvate con mt5/EsportaDati.mq5, e il file
info della stessa esportazione (spread dei tick ora per ora, swap di oggi, lotti, contratti). Cartella indicata da
MT5_H1 (di default data/raw/mt5_h1): i file restano privati. Nella stessa cartella c'è universo.csv (privato): per
ogni mercato il nome, la classe e i file del CFD "a pronti" e del CFD che segue i futures (se c'è). Tassi d'interesse
storici: data/tassi.csv (archivio pubblico FRED, vedi data/fred.py).

REGOLE FISSATE PRIMA DI AVERE I DATI (9/12/2026, prima dell'esportazione)

1. Mercati (42 nel portafoglio principale)
   - indici azionari: 17 (Stati Uniti 4, Europa 8, Asia e Pacifico 5);
   - energia: petrolio WTI e Brent;
   - metalli: oro, argento, platino;
   - valute: 20 coppie (7 principali, 6 incroci, 7 con valute emergenti o nordiche).
   Fuori: rame, gas, cacao, caffè, soia, volatilità e indice del dollaro (il broker li ha solo come CFD sui futures,
   senza un prezzo a pronti per riconoscere il cambio di contratto, punto 3). I due fondi sui titoli di stato USA a
   lunga scadenza si provano a parte (punto 8).

2. Strumento per ogni mercato
   - indici con tutti e due i CFD (11): quello sui futures dal primo giorno in cui esistono tutti e due (niente swap
     ogni notte, solo lo spread al cambio di contratto); prima, quello a pronti. Il passaggio chiude uno e apre
     l'altro: mezzo spread su ciascuno;
   - petrolio: solo il CFD sui futures. Quello a pronti serve solo per riconoscere i cambi di contratto: i suoi swap
     dipendono dalla curva dei futures (oggi +4% l'anno per chi compra e −36% per chi vende), che nel passato non si
     conosce. Prima che ci sia il CFD sui futures il petrolio resta fuori;
   - tutti gli altri mercati: il CFD a pronti.

3. Cambio di contratto dei CFD sui futures (il prezzo salta, il broker compensa sul conto: si paga solo lo spread)
   - si confronta con il CFD a pronti dello stesso mercato, alle ore in cui hanno entrambi una barra:
     base = log(futures) − log(pronti);
   - c'è un cambio tra due barre comuni consecutive (al massimo 4 giorni di distanza) se la base salta almeno di
     8 volte la sua variazione tipica (1,4826 × mediana degli scarti assoluti) e almeno dello 0,1%, e il salto
     resta: la mediana delle 20 barre comuni dopo meno quella delle 20 prima ha lo stesso segno e almeno metà della
     grandezza. Due cambi a meno di 10 giorni: vale il salto più grande;
   - salto in prezzo: D = futures dopo − futures prima × (pronti dopo / pronti prima); vale dalla prima barra del
     CFD sui futures dopo l'ultima barra comune prima del salto;
   - il risultato di una posizione toglie D (come la compensazione del broker); a ogni cambio con una posizione
     aperta si paga uno spread intero. Per il segnale ogni chiusura si confronta con la precedente senza D;
   - controllo: se in media si trovano meno di 1 o più di 16 cambi l'anno, il riconoscimento non ha funzionato e il
     CFD sui futures non si usa (indice: solo CFD a pronti; petrolio: fuori).

4. Segnale e pesi: l'EA TrendPortfolio senza cambiare niente (research/trend_portfolio.py)
   - segno dei rendimenti a 20, 60, 120 e 250 giorni; volatilità e correlazioni a 60 giorni; obiettivo 8% annuo;
     esposizione massima 3 volte il conto; peso massimo 0,5; ribilancio solo oltre il 25%; carry spento;
   - chiusura del giorno = chiusura dell'ultima barra del giorno del server; il segnale di oggi usa le chiusure fino
     a ieri; il segnale continua senza salti quando si passa dal CFD a pronti a quello sui futures;
   - un mercato entra quando ha 250 giorni di storia; se i suoi dati finiscono più di 30 giorni prima della fine
     dello studio, la posizione si chiude all'ultimo prezzo e il mercato esce;
   - giorni: quelli dal lunedì al venerdì in cui ha una barra almeno metà degli strumenti già quotati.

5. Quando si opera: ogni strumento alla sua ora
   - l'ora del server con lo spread medio dei tick più basso; tra le ore entro il 5% del minimo, quella con più
     tick (la più liquida). L'ora deve avere una barra in almeno metà degli ultimi 250 giorni dello strumento.
     Strumento senza tick negli ultimi giorni: l'ora con lo spread medio delle barre più basso, e come spread il più
     grande tra quello delle barre a quell'ora e quello del momento dell'esportazione; senza nessuno spread resta
     fuori;
   - prezzo = apertura della prima barra del giorno da quell'ora in poi (se il giorno finisce prima: apertura
     dell'ultima barra del giorno). Senza barre quel giorno si riprova il giorno dopo;
   - barre sbagliate tolte prima di tutto: chiusura (o apertura) che salta di oltre 15 volte la variazione tipica
     delle barre e torna subito indietro di almeno il 70% (alla barra dopo, o per l'apertura dentro la stessa barra).

6. Costi
   - spread: metà dello spread medio dei tick a quell'ora per ogni lotto comprato o venduto (andata e ritorno = uno
     spread); nessuna commissione (conto standard);
   - swap (solo CFD a pronti): quelli di oggi del broker (in % del prezzo di oggi), spostati ogni mese di quanto si
     è spostato il tasso:
     coppie di valute = differenza tra il tasso della valuta base e quello della valuta di quotazione; indici,
     metalli e fondi = tasso della valuta del contratto (dollaro di Hong Kong = tasso USA, yuan offshore = yuan;
     dove manca una serie restano gli swap di oggi). Ogni notte dal lunedì al venerdì, anche nei giorni di festa;
     tre notti nel giorno indicato dal broker;
   - dividendi: gli indici a pronti che non li reinvestono pagano ai long (e tolgono agli short) il rendimento medio
     da dividendo dell'indice, giorno per giorno (DIVIDENDI qui sotto). Nei CFD sui futures sono già nel prezzo;
   - conto in dollari: valore di un punto = contratto × cambio in dollari della chiusura del giorno prima.

7. Lotti e conti
   - lotti veri del broker (per difetto al passo, zero sotto il lotto minimo, come l'EA) con conti da 10.000,
     25.000, 50.000 e 100.000 $; lotti ideali (qualsiasi frazione) per vedere il metodo senza arrotondamenti;
   - conto minimo consigliato: il più piccolo dei quattro che nel 2018-2026 rende al massimo 1 punto all'anno meno
     dei lotti ideali.

8. Prove (tutte con le stesse regole)
   - EA (principale): i 42 mercati, rischio 8%;
   - indici a pronti: gli 11 indici sempre con il CFD a pronti (quanto vale usare quello sui futures);
   - i 16 di prima: i mercati dello studio precedente (results/simboli.md), con la storia lunga;
   - EA + titoli di stato: i 42 mercati più i due fondi USA a lunga scadenza (cedola = rendimento dei titoli a
     20 anni; commissione dal file info se il conto ne ha pagate, altrimenti 0,10% per lato);
   - rischio 4% e 12% (solo per vedere guadagni e perdite, non per scegliere);
   - solidità dell'EA: spread doppio; swap di oggi senza spostarli; senza costi né swap.

9. Periodi e giudizio
   - sviluppo: fino al 31/12/2017; prova: dal 1/1/2018 alla fine dei dati. Niente si sceglie guardando i risultati;
   - l'EA "funziona" se, con lotti ideali e rischio 8%, nel 2018-2026 guadagna (rendimento annuo > 0) con
     probabilità almeno 95% che lo Sharpe vero sia positivo (PSR sui rendimenti giornalieri), e guadagna anche nel
     2008-2017. Si riporta anche lo Sharpe "sgonfiato" (DSR) per 12 prove (4 portafogli × 3 rischi);
   - il CFD sui futures "conviene" se l'EA guadagna più di "indici a pronti" in entrambi i periodi.

MODIFICHE DEL 10/12/2026, PRIMA DI GUARDARE I RISULTATI (visto solo come sono fatti i dati arrivati)

a. Fino al 20/11/2018 quasi tutti i CFD (non le valute) hanno una sola barra al giorno (alle 00:00, con l'apertura
   e la chiusura del giorno). In quei giorni il prezzo d'esecuzione è l'apertura del giorno (punto 5: ultima barra
   del giorno). Il filtro delle barre sbagliate misura la variazione tipica a parte per le barre sole nel loro
   giorno: con una misura unica, presa quasi tutta dalle barre da 1 ora, toglieva normali rimbalzi tra due giorni.
b. Il riconoscimento dei cambi di contratto (punto 3) non regge su questi dati. Sulle barre giornaliere trova 14-20
   cambi l'anno sull'S&P 500 (veri: 4); anche sulle barre da 1 ora ne trova 2-3 volte troppi su FTSE 100, Euro
   Stoxx 50, ASX 200 e Nikkei (probabilmente i giorni di stacco dei dividendi) e sul petrolio da 9 a 23 l'anno
   (veri: 12). Togliere salti sbagliati falserebbe il risultato. Quindi il punto 3 non si usa più e:
   - indici: il CFD sui futures si simula con il prezzo del CFD a pronti (che non ha salti) e il costo dei futures:
     chi compra paga il tasso d'interesse della valuta più 0,5 punti l'anno e incassa i dividendi; chi vende
     incassa il tasso meno 0,5 punti e paga i dividendi (i 0,5 punti sono una stima prudente del costo in più dei
     futures). Spread: quello del CFD sui futures a ogni operazione, più uno spread intero a ogni scadenza (4
     l'anno; 12 per CAC 40, Hang Seng e China A50), contato giorno per giorno. Vale dal primo giorno in cui il
     broker ha il CFD sui futures; prima, il CFD a pronti con i suoi swap (punto 2);
   - petrolio: fuori, perché il suo costo dipende dalla curva dei futures, che nel passato non si conosce.
c. L'esportazione ha saltato il CFD a pronti del Nasdaq 100 e quello di Singapore (un errore dello script con i
   nomi di 6 lettere senza cifre, presi per coppie di valute): Nasdaq 100 e Singapore restano fuori.

    MT5_H1=/percorso/dei/file python -m research.largo
"""
from __future__ import annotations

import math
import os
import pickle
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
import pandas as pd

from data.fred import leggi as leggi_tassi
from research.mt5data import leggi_info, leggi_simbolo
from research.simboli import _d, _n, _p, anni, lotti_ea, misure
from research.trend_portfolio import Params, signals, target_weights_row
from validation.stats import deflated_sharpe, moments, probabilistic_sharpe, sharpe

RADICE = Path(__file__).resolve().parents[1]
RESULTS = RADICE / "results"
MIN_GIORNO = 1440

CLASSI = ("indici", "energia", "metalli", "valute")      # portafoglio principale
ESCLUSE = ("energia",)                                  # fuori: il costo dipende dalla curva dei futures (modifica b)
FINE_DEV = "2017-12-31"
INIZIO_TEST = "2018-01-01"
CONTI = (10_000.0, 25_000.0, 50_000.0, 100_000.0)
CONTO_IDEALE = 100_000.0
PROVE_DSR = 12
CALENDARIO = 0.5             # giorni con una barra in almeno metà degli strumenti già quotati

# cambio di contratto (punto 3)
ROLL_SIGMA = 8.0
ROLL_MIN = 0.001
ROLL_BARRE = 20
ROLL_RESTA = 0.5
ROLL_GIORNI = 10
ROLL_BUCO = 4 * MIN_GIORNO
ROLL_ANNO = (1.0, 16.0)
# ora delle operazioni e barre sbagliate (punto 5)
ORA_TOLLERANZA = 1.05
ORA_PRESENZA = 0.5
ORA_GIORNI = 250
SPIKE_SIGMA = 15.0
SPIKE_RITORNO = 0.7
FINITO_GIORNI = 30           # dati finiti prima: il mercato esce (punto 4)
# CFD sui futures degli indici simulati dal CFD a pronti (modifica b)
FUTURES_RICARICO = 0.005     # in più sul tasso per chi compra, in meno per chi vende
SCADENZE = {"CAC 40": 12, "Hang Seng": 12, "China A50": 12}      # gli altri indici: 4 scadenze l'anno
# fondi sui titoli di stato (punto 8)
COMMISSIONE_FONDI = 0.001
HKD_PER_USD = 7.80

# rendimento medio da dividendo (% annuo) degli indici a pronti; il DAX li reinveste (0)
DIVIDENDI = {
    "S&P 500": 1.9, "Nasdaq 100": 0.9, "Dow Jones": 2.1, "Russell 2000": 1.4,
    "DAX": 0.0, "FTSE 100": 3.8, "CAC 40": 3.1, "Euro Stoxx 50": 3.4, "FTSE MIB": 4.0, "IBEX 35": 4.0,
    "SMI": 3.0, "AEX": 2.8,
    "Nikkei 225": 1.8, "ASX 200": 4.3, "Hang Seng": 3.5, "China A50": 2.5, "Singapore": 4.0,
}
VALUTA_TASSO = {"HKD": "USD", "CNH": "CNY"}


def cartella() -> Path:
    return Path(os.environ.get("MT5_H1", RADICE / "data" / "raw" / "mt5_h1"))


# ----------------------------------------------------------------------------- strumenti e mercati

@dataclass
class Strumento:
    file: str
    mercato: str
    classe: str
    futuro: bool
    point: float
    contratto: float
    valuta: str                     # valuta del profitto
    lotto_min: float
    lotto_passo: float
    ora: int = 0                    # ora del server delle operazioni
    spread: float = 0.0             # spread medio dei tick a quell'ora (punti)
    swap_long: float = 0.0          # swap di oggi: frazione annua del nozionale (+ = si incassa)
    swap_short: float = 0.0
    swap_triplo: int = 3            # giorno della settimana come in MT5 (0 = domenica)
    dividendo: float = 0.0          # frazione annua (indici a pronti)
    cedola: bool = False            # fondi sui titoli di stato: cedola = rendimento a 20 anni
    commissione: float = 0.0        # frazione del nozionale per lato
    scadenze: float = 0.0           # CFD sui futures simulato: scadenze l'anno (uno spread intero ciascuna)
    inizio: pd.Timestamp | None = None
    # serie giornaliere sul calendario comune
    chiusura: np.ndarray = field(default=None, repr=False)
    t_chiusura: np.ndarray = field(default=None, repr=False)
    esec: np.ndarray = field(default=None, repr=False)
    t_esec: np.ndarray = field(default=None, repr=False)
    roll_t: np.ndarray = field(default_factory=lambda: np.zeros(0, np.int64), repr=False)
    roll_d: np.ndarray = field(default_factory=lambda: np.zeros(0), repr=False)
    swap_cum: dict = field(default_factory=dict, repr=False)   # "spostati" / "oggi" -> (long, short)

    def rolls(self, t0: int, t1: int) -> tuple[float, int]:
        """Somma dei salti D e numero di cambi di contratto con ora in (t0, t1] (minuti dal 1970)."""
        if self.roll_t.size == 0:
            return 0.0, 0
        a = np.searchsorted(self.roll_t, t0, side="right")
        b = np.searchsorted(self.roll_t, t1, side="right")
        return float(self.roll_d[a:b].sum()), int(b - a)


@dataclass
class Mercato:
    nome: str
    classe: str
    pezzi: list                      # [(Strumento, primo giorno)] in ordine di tempo
    pronti: Strumento | None = None  # il CFD a pronti, se si può usare
    u1: bool = False                 # tra i 16 dello studio precedente


@dataclass
class Mondo:
    cal: pd.DatetimeIndex
    mercati: list
    fx: dict                        # valuta -> $ per unità (chiusura del giorno prima), giorno per giorno
    ust20: np.ndarray               # rendimento dei titoli USA a 20 anni (frazione), giorno per giorno
    note: dict = field(default_factory=dict)


# ----------------------------------------------------------------------------- barre da 1 ora

def sigma_tipica(x: np.ndarray) -> float:
    """Variazione tipica robusta: 1,4826 × mediana degli scarti assoluti dalla mediana."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return float("nan")
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def togli_barre_sbagliate(o: np.ndarray, c: np.ndarray, t: np.ndarray | None = None) -> np.ndarray:
    """Maschera delle barre buone: via chiusure e aperture fuori posto che tornano subito indietro.

    t (minuti dal 1970): se c'è, la variazione tipica si misura a parte per le barre sole nel loro giorno (modifica a).
    """
    ok = np.ones(c.size, bool)
    if c.size < 3:
        return ok
    lc, lo = np.log(c), np.log(o)
    r = np.diff(lc)                                   # r[k]: chiusura k+1 rispetto alla chiusura k
    g = lo[1:] - lc[:-1]                              # apertura k+1 rispetto alla chiusura k
    v = lc[1:] - lo[1:]                               # dentro la barra k+1
    tipo = np.zeros(r.size, bool)
    if t is not None:
        _, inv, cnt = np.unique(t // MIN_GIORNO, return_inverse=True, return_counts=True)
        tipo = (cnt[inv] == 1)[1:]                    # la barra k+1 è sola nel suo giorno
    lim = np.full(r.size, np.inf)
    for x in (False, True):
        m = tipo == x
        sig = sigma_tipica(r[m]) if m.any() else float("nan")
        if sig > 0:
            lim[m] = SPIKE_SIGMA * sig
    for k in np.flatnonzero(np.abs(r[:-1]) > lim[:-1]):
        if r[k + 1] * r[k] < 0 and abs(r[k + 1]) >= SPIKE_RITORNO * abs(r[k]):
            ok[k + 1] = False
    for k in np.flatnonzero(np.abs(g) > lim):
        if v[k] * g[k] < 0 and abs(v[k]) >= SPIKE_RITORNO * abs(g[k]):
            ok[k + 1] = False
    return ok


def ora_operazioni(st: pd.DataFrame, t: np.ndarray, spread_ora: float = float("nan")) -> tuple[int, float]:
    """Ora del server con lo spread più basso (tra quelle entro il 5%: la più liquida) e il suo spread in punti.

    st: righe di spread_tick dello strumento; t: ore delle barre (minuti dal 1970); spread_ora: spread al momento
    dell'esportazione, usato solo se mancano i tick.
    """
    giorni = t // MIN_GIORNO
    ultimi = np.unique(giorni)[-ORA_GIORNI:]
    rec = np.isin(giorni, ultimi)
    ore, g = (t[rec] % MIN_GIORNO) // 60, giorni[rec]
    presenza = {h: np.unique(g[ore == h]).size / max(ultimi.size, 1) for h in range(24)}
    st = st.assign(presenza=st["ora"].astype(int).map(presenza).fillna(0.0))

    def presenti(x: pd.DataFrame) -> pd.DataFrame:
        b = x[x["presenza"] >= ORA_PRESENZA]
        return b if not b.empty else x

    tick = st[(st["tick"].fillna(0) > 0) & st["media"].notna()]
    if not tick.empty:
        buone = presenti(tick)
        vicine = buone[buone["media"] <= ORA_TOLLERANZA * buone["media"].min()]
        r = vicine.sort_values(["tick", "ora"], ascending=[False, True]).iloc[0]
        return int(r["ora"]), float(r["media"])
    barre = st[st["media_barre"].notna()] if "media_barre" in st.columns else st.iloc[0:0]
    if barre.empty:
        raise ValueError("nessuno spread")
    r = presenti(barre).sort_values(["media_barre", "presenza", "ora"], ascending=[True, False, True]).iloc[0]
    spread = float(r["media_barre"])
    if np.isfinite(spread_ora):
        spread = max(spread, float(spread_ora))
    return int(r["ora"]), spread


def _metti(valori: np.ndarray, tempi: np.ndarray, g_cal: np.ndarray, giorni: np.ndarray, v: np.ndarray,
           t: np.ndarray) -> None:
    pos = np.searchsorted(g_cal, giorni)
    ok = pos < g_cal.size
    ok[ok] = g_cal[pos[ok]] == giorni[ok]
    valori[pos[ok]] = v[ok]
    tempi[pos[ok]] = t[ok]


def giornaliere(t: np.ndarray, o: np.ndarray, c: np.ndarray, ora: int, g_cal: np.ndarray) -> dict:
    """Per ogni giorno del calendario (g_cal = giorni dal 1970): chiusura dell'ultima barra e prezzo d'esecuzione
    (apertura della prima barra dall'ora `ora` in poi, o dell'ultima barra se il giorno finisce prima)."""
    n = g_cal.size
    out = {"chiusura": np.full(n, np.nan), "t_chiusura": np.full(n, -1, np.int64),
           "esec": np.full(n, np.nan), "t_esec": np.full(n, -1, np.int64)}
    if t.size == 0:
        return out
    giorno = t // MIN_GIORNO
    inizi = np.flatnonzero(np.r_[True, giorno[1:] != giorno[:-1]])
    fini = np.r_[inizi[1:], t.size]
    _metti(out["chiusura"], out["t_chiusura"], g_cal, giorno[inizi], c[fini - 1], t[fini - 1])
    dopo = np.flatnonzero((t % MIN_GIORNO) >= ora * 60)
    scelto = fini - 1
    if dopo.size:
        j = np.searchsorted(dopo, inizi)
        jj = np.minimum(j, dopo.size - 1)
        trovato = (j < dopo.size) & (dopo[jj] < fini)
        scelto = np.where(trovato, dopo[jj], fini - 1)
    _metti(out["esec"], out["t_esec"], g_cal, giorno[inizi], o[scelto], t[scelto])
    return out


# ----------------------------------------------------------------------------- cambio di contratto

def cambi_contratto(tf: np.ndarray, cf: np.ndarray, tr: np.ndarray, cr: np.ndarray) -> pd.DataFrame:
    """Cambi di contratto del CFD sui futures (ore tf, chiusure cf) confrontato con quello a pronti (tr, cr).

    Una riga per cambio: t (minuti dal 1970: prima barra del futures dopo il salto), D (salto in prezzo),
    salto (salto della base, in log).
    """
    vuoto = pd.DataFrame({"t": np.zeros(0, np.int64), "D": np.zeros(0), "salto": np.zeros(0)})
    comuni, i_f, i_r = np.intersect1d(tf, tr, assume_unique=True, return_indices=True)
    if comuni.size < 2 * ROLL_BARRE + 2:
        return vuoto
    b = np.log(cf[i_f]) - np.log(cr[i_r])
    db = np.diff(b)
    valido = np.diff(comuni) <= ROLL_BUCO
    soglia = max(ROLL_SIGMA * sigma_tipica(db[valido]), ROLL_MIN)
    candidati = []
    for k in np.flatnonzero(valido & (np.abs(db) >= soglia)):
        if k + 1 < ROLL_BARRE // 4 or comuni.size - (k + 1) < ROLL_BARRE // 4:
            continue
        resta = np.median(b[k + 1:k + 1 + ROLL_BARRE]) - np.median(b[max(0, k + 1 - ROLL_BARRE):k + 1])
        if resta * db[k] > 0 and abs(resta) >= ROLL_RESTA * abs(db[k]):
            candidati.append(k)
    scelti: list[int] = []
    for k in sorted(candidati, key=lambda k: -abs(db[k])):
        if all(abs(comuni[k + 1] - comuni[j + 1]) >= ROLL_GIORNI * MIN_GIORNO for j in scelti):
            scelti.append(k)
    righe = []
    for k in sorted(scelti):
        a, z = k, k + 1
        D = cf[i_f[z]] - cf[i_f[a]] * cr[i_r[z]] / cr[i_r[a]]
        righe.append((int(tf[i_f[a] + 1]), float(D), float(db[k])))
    return pd.DataFrame(righe, columns=["t", "D", "salto"]) if righe else vuoto


def _barre_per(b: tuple, solo_orarie: bool) -> tuple[np.ndarray, np.ndarray]:
    """Ore e chiusure di uno strumento: tutte, o solo quelle dei giorni con più di una barra."""
    t, _, c = b
    if solo_orarie:
        _, inv, cnt = np.unique(t // MIN_GIORNO, return_inverse=True, return_counts=True)
        m = cnt[inv] > 1
        t, c = t[m], c[m]
    return t, c


def anni_comuni(tf: np.ndarray, tr: np.ndarray) -> float:
    comuni = np.intersect1d(tf, tr, assume_unique=True)
    return (comuni[-1] - comuni[0]) / (365.25 * MIN_GIORNO) if comuni.size > 1 else 0.0


def rapporti(s: Strumento) -> np.ndarray:
    """Chiusura del giorno / chiusura precedente dello stesso strumento, senza i salti del cambio di contratto."""
    c, tc = s.chiusura, s.t_chiusura
    r = np.full(c.size, np.nan)
    k = np.flatnonzero(np.isfinite(c))
    if k.size < 2:
        return r
    a, z = k[:-1], k[1:]
    D = np.zeros(a.size)
    if s.roll_t.size:
        cs = np.r_[0.0, np.cumsum(s.roll_d)]
        D = (cs[np.searchsorted(s.roll_t, tc[z], side="right")]
             - cs[np.searchsorted(s.roll_t, tc[a], side="right")])
    r[z] = (c[z] - D) / c[a]
    return r


def segnale(pezzi: list, cal: pd.DatetimeIndex) -> np.ndarray:
    """Chiusure continue per il segnale: ogni pezzo fino al giorno del passaggio compreso, poi il successivo."""
    n = len(cal)
    rap = np.full(n, np.nan)
    for j, (s, da) in enumerate(pezzi):
        m = (cal >= da) if j == 0 else (cal > da)
        if j + 1 < len(pezzi):
            m &= cal <= pezzi[j + 1][1]
        rap = np.where(m, rapporti(s), rap)
    s0, da0 = pezzi[0]
    k0 = int(cal.get_loc(da0))
    out = np.full(n, np.nan)
    livello = out[k0] = s0.chiusura[k0]
    for i in range(k0 + 1, n):
        if np.isfinite(rap[i]):
            livello *= rap[i]
            out[i] = livello
    return out


# ----------------------------------------------------------------------------- swap e tassi

def swap_annuo(modo: int, v: float, point: float, contratto: float, prezzo: float, conv: float = 1.0) -> float:
    """Swap di una notte del broker come frazione annua del nozionale (+ = si incassa).

    conv: per i modi in denaro (2, 3, 4), quanto vale 1 unità della valuta dello swap nella valuta del profitto.
    """
    if not np.isfinite(v) or v == 0:
        return 0.0
    if modo == 1:                                   # punti per notte
        return v * point * 365.0 / prezzo
    if modo in (2, 3, 4):                           # denaro per lotto per notte
        return v * conv * 365.0 / (prezzo * contratto)
    if modo in (5, 6):                              # interesse annuo sul prezzo (anno di 360 giorni)
        return v / 100.0 * 365.0 / 360.0
    return 0.0


def spostamento(classe: str, futuro: bool, valuta: str, base: str, tassi: pd.DataFrame,
                mesi: pd.PeriodIndex, oggi: pd.Period) -> np.ndarray:
    """Di quanto cambia lo swap dei long (frazione annua) rispetto a oggi, mese per mese (quello degli short: −)."""
    zero = np.zeros(len(mesi))
    if futuro or classe in ESCLUSE:
        return zero
    t = tassi.reindex(pd.period_range(min(tassi.index[0], mesi[0], oggi), max(tassi.index[-1], mesi[-1], oggi),
                                      freq="M")).ffill().bfill()

    def d(v: str) -> np.ndarray | None:
        v = VALUTA_TASSO.get(v, v)
        if v not in t.columns:
            return None
        return (t[v].reindex(mesi).to_numpy(float) - float(t.loc[oggi, v])) / 100.0

    if classe == "valute":
        db, dq = d(base), d(valuta)
        return zero if db is None or dq is None else db - dq
    dv = d(valuta)
    return zero if dv is None else -dv


def swap_cumulati(sl: pd.Series, ss: pd.Series, triplo: int, cal: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray]:
    """Swap accumulati (frazione del nozionale) fino a ogni giorno del calendario, per i long e per gli short.

    sl, ss: swap annuo per mese. Una notte per ogni giorno dal lunedì al venerdì (anche di festa), tre nel giorno
    `triplo`: tra due giorni d0 < d1 del calendario lo swap è cum[d1] − cum[d0] (le notti dei giorni d0 ... d1 − 1).
    """
    tutti = pd.date_range(cal[0], cal[-1], freq="D")
    wd = (tutti.dayofweek.to_numpy() + 1) % 7               # pandas: lunedì = 0; MT5: domenica = 0
    peso = np.where((wd >= 1) & (wd <= 5), np.where(wd == triplo, 3.0, 1.0), 0.0)
    mesi = tutti.to_period("M")
    pos = (cal - cal[0]).days.to_numpy()
    out = []
    for s in (sl, ss):
        notte = peso * s.reindex(mesi).to_numpy(float) / 365.0
        out.append(np.r_[0.0, np.cumsum(notte)[:-1]][pos])
    return out[0], out[1]


def come_futures(p: Strumento, fu: Strumento, nome: str, tassi: pd.DataFrame, mesi: pd.PeriodIndex,
                 cal: pd.DatetimeIndex) -> Strumento:
    """Il CFD sui futures di un indice simulato dal CFD a pronti (modifica b): stessi prezzi; lotti e spread del CFD
    sui futures; chi compra paga il tasso della valuta + 0,5 punti (e incassa i dividendi), chi vende incassa il
    tasso − 0,5 punti (e paga i dividendi); uno spread intero a ogni scadenza."""
    v = VALUTA_TASSO.get(p.valuta, p.valuta)
    t = tassi.reindex(pd.period_range(min(tassi.index[0], mesi[0]), max(tassi.index[-1], mesi[-1]), freq="M"))
    t = t.ffill().bfill()
    r = t[v].reindex(mesi).to_numpy(float) / 100.0 if v in t.columns else np.zeros(len(mesi))
    sl, ss = pd.Series(-(r + FUTURES_RICARICO), index=mesi), pd.Series(r - FUTURES_RICARICO, index=mesi)
    cum = swap_cumulati(sl, ss, 5, cal)
    return replace(p, file=fu.file, futuro=True, contratto=fu.contratto, lotto_min=fu.lotto_min,
                   lotto_passo=fu.lotto_passo, spread=fu.spread * fu.point / p.point, swap_long=float(sl.iloc[-1]),
                   swap_short=float(ss.iloc[-1]), swap_triplo=5, commissione=fu.commissione,
                   scadenze=float(SCADENZE.get(nome, 4)), swap_cum={"spostati": cum, "oggi": cum},
                   roll_t=np.zeros(0, np.int64), roll_d=np.zeros(0))


def cambi_usd(coppie: dict, n: int) -> dict:
    """$ per unità di ogni valuta, giorno per giorno, dalla chiusura del giorno prima delle coppie con il dollaro.

    coppie: {(valuta base, valuta di quotazione): chiusure giornaliere}.
    """
    out = {"USD": np.ones(n), "HKD": np.full(n, 1.0 / HKD_PER_USD)}
    for (a, b), c in coppie.items():
        s = pd.Series(c).ffill().shift(1).bfill().to_numpy(float)
        if b == "USD":
            out[a] = s
        elif a == "USD":
            out[b] = 1.0 / s
    return out


# ----------------------------------------------------------------------------- dati

def leggi_universo(d: Path) -> pd.DataFrame:
    u = pd.read_csv(d / "universo.csv", dtype=str, keep_default_na=False, comment="#", skipinitialspace=True)
    u.columns = [c.strip() for c in u.columns]
    for c in u.columns:
        u[c] = u[c].str.strip()
    if "u1" not in u.columns:
        u["u1"] = "0"
    u["u1"] = u["u1"].replace("", "0").astype(int).astype(bool)
    return u


def calendario(giorni: dict) -> np.ndarray:
    """Giorni (dal 1970) in cui ha una barra almeno metà degli strumenti già quotati e non ancora finiti."""
    tutti = np.unique(np.concatenate(list(giorni.values())))
    conta = np.zeros(tutti.size)
    attivi = np.zeros(tutti.size)
    for g in giorni.values():
        conta[np.searchsorted(tutti, g)] += 1
        attivi[(tutti >= g[0]) & (tutti <= g[-1])] += 1
    return tutti[conta >= CALENDARIO * attivi]


def prepara(d: Path | None = None, cache: Path | None = None) -> Mondo:
    if cache is not None and cache.exists():
        with open(cache, "rb") as f:
            return pickle.load(f)
    d = Path(d or cartella())
    info = leggi_info(d)
    uni = leggi_universo(d)
    sim = info["simboli"].set_index("nostro")
    stt = info["spread_tick"]
    valuta_conto = info["generale"][-1].get("valuta_conto", "USD") if info["generale"] else "USD"
    note: dict = {"universo": uni, "mancanti": [], "strumenti": {}}

    barre = {}
    for f in sorted({f for col in ("pronti", "futuro") for f in uni[col] if f}):
        if f not in sim.index:
            note["mancanti"].append(f)
            continue
        try:
            se = leggi_simbolo(d, f, "H1")
        except FileNotFoundError:
            note["mancanti"].append(f)
            continue
        b = se.barre
        lun_ven = pd.DatetimeIndex(b.index).dayofweek < 5
        b = b[lun_ven & (b["o"] > 0) & (b["c"] > 0)]
        t = b.index.values.astype("datetime64[m]").astype(np.int64)
        o, c = b["o"].to_numpy(float) * se.point, b["c"].to_numpy(float) * se.point
        ok = togli_barre_sbagliate(o, c, t)
        note["strumenti"][f] = {"barre": int(t.size), "tolte": int((~ok).sum())}
        if ok.sum() > 0:
            barre[f] = (t[ok], o[ok], c[ok])
    if not barre:
        raise FileNotFoundError(f"nessun file H1 dell'universo in {d}")
    g_cal = calendario({f: np.unique(v[0] // MIN_GIORNO) for f, v in barre.items()})
    cal = pd.DatetimeIndex(pd.to_datetime(g_cal * MIN_GIORNO * 60, unit="s"))
    n = len(cal)
    tassi = leggi_tassi()
    mesi = pd.period_range(cal[0], cal[-1], freq="M")
    oggi = cal[-1].to_period("M")

    classe_di = {u[col]: u["classe"] for _, u in uni.iterrows() for col in ("pronti", "futuro") if u[col]}
    coppie = {}
    for f, (t, o, c) in barre.items():
        if classe_di.get(f) == "valute":
            r = sim.loc[f]
            coppie[(str(r["valuta_base"]), str(r["valuta_profitto"]))] = giornaliere(t, o, c, 0, g_cal)["chiusura"]
    fx = cambi_usd(coppie, n)

    def per(da: str, a: str) -> float:
        """Quanto vale oggi 1 unità di `da` in `a` (1 se non si sa)."""
        if da == a or da not in fx or a not in fx:
            return 1.0
        return float(fx[da][-1] / fx[a][-1])

    strumenti = {}
    for _, u in uni.iterrows():
        for col in ("pronti", "futuro"):
            f = u[col]
            if not f or f not in barre or f in strumenti:
                continue
            r = sim.loc[f]
            t, o, c = barre[f]
            valuta = str(r["valuta_profitto"])
            if valuta not in fx:
                note["mancanti"].append(f"{f} (manca il cambio {valuta})")
                continue
            futuro = col == "futuro"
            classe = u["classe"]
            try:
                ora, spread = ora_operazioni(stt[stt["simbolo"] == f], t, float(r.get("spread_ora", np.nan)))
            except ValueError:
                note["mancanti"].append(f"{f} (manca lo spread)")
                continue
            modo, prezzo = int(r["swap_modo"]), float(r["bid"])
            if not prezzo > 0:
                prezzo = float(c[-1])
            valuta_swap = {2: str(r["valuta_base"]), 3: str(r["valuta_margine"]), 4: valuta_conto}.get(modo, valuta)
            conv = per(valuta_swap, valuta)
            sl = swap_annuo(modo, float(r["swap_long"]), float(r["point"]), float(r["contratto"]), prezzo, conv)
            ss = swap_annuo(modo, float(r["swap_short"]), float(r["point"]), float(r["contratto"]), prezzo, conv)
            comm = 0.0
            if classe == "titoli":
                cm, lotti = float(r.get("commissioni", np.nan)), float(r.get("lotti_storico", np.nan))
                comm = (cm / lotti * per(valuta_conto, valuta) / (prezzo * float(r["contratto"]))
                        if np.isfinite(cm) and np.isfinite(lotti) and cm > 0 and lotti > 0 else COMMISSIONE_FONDI)
            s = Strumento(file=f, mercato=u["mercato"], classe=classe, futuro=futuro, point=float(r["point"]),
                          contratto=float(r["contratto"]), valuta=valuta, lotto_min=float(r["lotto_min"]),
                          lotto_passo=float(r["lotto_passo"]), ora=ora, spread=spread, swap_long=sl, swap_short=ss,
                          swap_triplo=int(r["swap_triplo"]),
                          dividendo=(DIVIDENDI.get(u["mercato"], 0.0) / 100.0
                                     if classe == "indici" and not futuro else 0.0),
                          cedola=classe == "titoli", commissione=comm)
            gd = giornaliere(t, o, c, ora, g_cal)
            s.chiusura, s.t_chiusura, s.esec, s.t_esec = gd["chiusura"], gd["t_chiusura"], gd["esec"], gd["t_esec"]
            k = np.flatnonzero(np.isfinite(s.chiusura))
            if k.size == 0:
                continue
            s.inizio = cal[k[0]]
            dl = spostamento(classe, futuro, valuta, str(r["valuta_base"]), tassi, mesi, oggi)
            s.swap_cum["spostati"] = swap_cumulati(pd.Series(sl + dl, index=mesi), pd.Series(ss - dl, index=mesi),
                                                   s.swap_triplo, cal)
            s.swap_cum["oggi"] = swap_cumulati(pd.Series(sl, index=mesi), pd.Series(ss, index=mesi),
                                               s.swap_triplo, cal)
            strumenti[f] = s

    mercati = []
    for _, u in uni.iterrows():
        nome, classe = u["mercato"], u["classe"]
        p, fu = strumenti.get(u["pronti"]), strumenti.get(u["futuro"])
        nota: dict = {"classe": classe}
        if p is not None and fu is not None:              # il controllo che ha fatto cadere il punto 3 (modifica b)
            nota["scadenze_vere"] = 12.0 if classe in ESCLUSE else float(SCADENZE.get(nome, 4))
            for k, solo_orarie in (("cambi_tutti", False), ("cambi_orari", True)):
                (tf, cf), (tr, cr) = _barre_per(barre[fu.file], solo_orarie), _barre_per(barre[p.file], solo_orarie)
                durata = anni_comuni(tf, tr)
                nota[k] = len(cambi_contratto(tf, cf, tr, cr)) / durata if durata > 0 else float("nan")
        pezzi = []
        if p is None and fu is None:
            nota["escluso"] = "mancano i dati"
        elif classe in ESCLUSE:
            nota["escluso"] = "il costo di tenerlo dipende dalla curva dei futures, che nel passato non si conosce"
        elif p is None:
            nota["escluso"] = "manca il CFD a pronti"
        elif fu is not None and classe == "indici":
            da_f = max(fu.inizio, p.inizio)
            if da_f > p.inizio:
                pezzi.append((p, p.inizio))
            pezzi.append((come_futures(p, fu, nome, tassi, mesi, cal), da_f))
            nota["futures_da"] = da_f
        else:
            pezzi.append((p, p.inizio))
        if pezzi:
            mercati.append(Mercato(nome, classe, pezzi, p, bool(u["u1"])))
        note[nome] = nota
    ust = tassi["UST20"].reindex(pd.period_range(min(tassi.index[0], mesi[0]), max(tassi.index[-1], mesi[-1]),
                                                 freq="M")).ffill().bfill()
    ust20 = ust.reindex(cal.to_period("M")).to_numpy(float) / 100.0
    mondo = Mondo(cal, mercati, fx, ust20, note)
    if cache is not None:
        with open(cache, "wb") as f:
            pickle.dump(mondo, f)
    return mondo


# ----------------------------------------------------------------------------- il conto con l'EA

def pezzi_di(mk: Mercato, solo_pronti: bool) -> list:
    if solo_pronti and mk.classe == "indici" and mk.pronti is not None:
        return [(mk.pronti, mk.pronti.inizio)]
    return mk.pezzi


def simula(m: Mondo, mercati: list[Mercato], p: Params = Params(), conto: float = CONTO_IDEALE,
           lotti_veri: bool = True, costo_x: float = 1.0, swap: bool = True, sposta: bool = True,
           dividendi: bool = True, solo_pronti: bool = False, carry: np.ndarray | None = None,
           carry_ok: np.ndarray | None = None) -> dict:
    """Il conto con l'EA TrendPortfolio sui mercati scelti: equity giorno per giorno e risultato per mercato.

    carry: carry annuo a favore dei long, giorno per giorno (giorni × mercati), noto il giorno dell'operazione;
    si usa con p.carry_weight > 0 sui mercati con carry_ok (come InpCarryWeight e InpCarryForexOnly dell'EA).
    """
    cal = m.cal
    n_g = len(cal)
    nomi = [mk.nome for mk in mercati]
    pezzi = {mk.nome: pezzi_di(mk, solo_pronti) for mk in mercati}
    n = len(nomi)
    chiusure = pd.DataFrame({nm: segnale(pezzi[nm], cal) for nm in nomi}, index=cal).ffill()
    fine = np.full(n, n_g)                          # dati finiti prima: il mercato esce da quel giorno (punto 4)
    for i, nm in enumerate(nomi):
        k = np.flatnonzero(np.isfinite(pezzi[nm][-1][0].esec))
        if k.size and (cal[-1] - cal[k[-1]]).days > FINITO_GIORNI:
            fine[i] = k[-1]
            chiusure.iloc[k[-1] + 1:, i] = np.nan
    sig = signals(chiusure, p).to_numpy()
    logr = np.log(chiusure / chiusure.shift(1)).to_numpy()
    strum: list[Strumento] = []
    attivo = np.full((n_g, n), -1)
    for i, nm in enumerate(nomi):
        for s, da in pezzi[nm]:
            attivo[cal >= da, i] = len(strum)
            strum.append(s)
    zero = np.zeros(n_g)
    cum = [s.swap_cum["spostati" if sposta else "oggi"] if swap else (zero, zero) for s in strum]
    fx = [m.fx[s.valuta] for s in strum]
    costo_lato = [0.5 * s.spread * s.point * costo_x for s in strum]

    lots = np.zeros(n)
    tiene = np.full(n, -1)
    ult_px, ult_t, ult_g = np.full(n, np.nan), np.zeros(n, np.int64), np.zeros(n, np.int64)
    eq = conto
    curva = np.full(n_g, np.nan)
    parti = {k: np.zeros((n_g, n)) for k in ("prezzo", "swap", "dividendi", "spread", "cambi")}
    in_pos = np.zeros((n_g, n), bool)
    lato = np.zeros((n_g, n), np.int8)
    scambi = 0
    inizio = max(p.lookbacks) + p.vol_days + 2
    for t in range(inizio, n_g):
        # 1) risultato dall'ultima operazione a oggi, al prezzo d'esecuzione di oggi
        for i in range(n):
            k = tiene[i]
            if k < 0:
                continue
            s = strum[k]
            px = s.esec[t]
            if not np.isfinite(px):
                continue
            g0 = int(ult_g[i])
            f = fx[k][t]
            D, nr = s.rolls(int(ult_t[i]), int(s.t_esec[t]))
            v = lots[i] * s.contratto * (px - ult_px[i] - D) * f
            nozionale = ult_px[i] * s.contratto * abs(lots[i]) * f
            cl, cs = cum[k]
            sw = ((cl[t] - cl[g0]) if lots[i] > 0 else (cs[t] - cs[g0])) * nozionale
            giorni = (cal[t] - cal[g0]).days
            dv = 0.0
            if dividendi and s.dividendo > 0:
                dv += math.copysign(s.dividendo, lots[i]) * giorni / 365.0 * nozionale
            if s.cedola:
                dv += math.copysign(m.ust20[g0], lots[i]) * giorni / 365.0 * nozionale
            rc = -(nr + s.scadenze * giorni / 365.0) * abs(lots[i]) * s.contratto * s.spread * s.point * f * costo_x
            parti["prezzo"][t, i] += v
            parti["swap"][t, i] += sw
            parti["dividendi"][t, i] += dv
            parti["cambi"][t, i] += rc
            eq += v + sw + dv + rc
            ult_px[i], ult_t[i], ult_g[i] = px, s.t_esec[t], t
            if attivo[t, i] != k or t >= fine[i]:   # si passa all'altro strumento (o i dati finiscono): si chiude
                c = abs(lots[i]) * s.contratto * (costo_lato[k] + px * s.commissione) * f
                parti["spread"][t, i] -= c
                eq -= c
                lots[i], tiene[i] = 0.0, -1
                scambi += 1
        # 2) ribilancio con i segnali sulle chiusure fino a ieri
        w = target_weights_row(sig[t - 1], logr[t - p.vol_days:t], p,
                               carry=None if carry is None else carry[t], carry_eligible=carry_ok)
        for i in range(n):
            k = attivo[t, i]
            if k < 0 or (tiene[i] >= 0 and tiene[i] != k) or t >= fine[i]:
                continue
            s = strum[k]
            px = s.esec[t]
            if not np.isfinite(px):
                continue
            f = fx[k][t]
            ob = w[i] * eq / (px * s.contratto * f)
            if lotti_veri:
                tgt = lotti_ea(ob, s)
                serve = abs(tgt - lots[i]) > p.rebalance_threshold * max(abs(tgt), s.lotto_min)
            else:
                tgt = ob
                serve = abs(tgt - lots[i]) > p.rebalance_threshold * abs(tgt)
            if tgt == 0.0 and lots[i] != 0.0:
                serve = True
            if serve and tgt != lots[i]:
                c = abs(tgt - lots[i]) * s.contratto * (costo_lato[k] + px * s.commissione) * f
                parti["spread"][t, i] -= c
                eq -= c
                if lots[i] == 0.0:
                    ult_px[i], ult_t[i], ult_g[i] = px, s.t_esec[t], t
                lots[i] = tgt
                tiene[i] = k if tgt != 0.0 else -1
                scambi += 1
        curva[t] = eq
        in_pos[t] = lots != 0.0
        lato[t] = np.sign(lots)
    curva[inizio - 1] = conto
    curva = pd.Series(curva, index=cal).iloc[inizio - 1:]
    parti_df = {k: pd.DataFrame(v, index=cal, columns=nomi).iloc[inizio:] for k, v in parti.items()}
    return {"curva": curva, "parti": parti_df, "contrib": sum(parti_df.values()), "scambi": scambi,
            "mercati": nomi, "in_pos": pd.DataFrame(in_pos, index=cal, columns=nomi).iloc[inizio:],
            "lato": pd.DataFrame(lato, index=cal, columns=nomi).iloc[inizio:],
            "finiti": {nomi[i]: cal[fine[i]] for i in range(n) if fine[i] < n_g}}


# ----------------------------------------------------------------------------- tutte le prove

def scegli(m: Mondo, classi: tuple = CLASSI, solo_u1: bool = False) -> list[Mercato]:
    return [mk for mk in m.mercati if mk.classe in classi and (mk.u1 or not solo_u1)]


def valuta_curva(c: pd.Series, prove: int = PROVE_DSR) -> dict:
    r = c.pct_change().dropna()
    rt = r.loc[INIZIO_TEST:].to_numpy()
    out = {"dev": misure(c, None, FINE_DEV), "test": misure(c, INIZIO_TEST, None), "tot": misure(c),
           "anni": anni(c)}
    if rt.size > 2 and rt.std() > 0:
        sr = sharpe(rt)
        sk, ku = moments(rt)
        out.update(sharpe_test=sr * math.sqrt(252), psr_test=probabilistic_sharpe(sr, rt.size, sk, ku),
                   dsr_test=deflated_sharpe(sr, rt.size, prove, sk, ku)[0])
    else:
        out.update(sharpe_test=float("nan"), psr_test=float("nan"), dsr_test=float("nan"))
    return out


def prova(m: Mondo, mercati: list[Mercato], nome: str, **kw) -> dict:
    r = simula(m, mercati, **kw)
    r.update(valuta_curva(r["curva"]))
    r["nome"] = nome
    return r


PROVE = (
    ("ea", "EA, {n} mercati, rischio 8%", {}, {}),
    ("pronti", "Indici solo con il CFD a pronti", {}, {"solo_pronti": True}),
    ("sedici", "I mercati dello studio di prima ({k})", {"solo_u1": True}, {}),
    ("titoli", "EA + titoli di stato", {"classi": CLASSI + ("titoli",)}, {}),
    ("r4", "EA, rischio 4%", {}, {"p": Params(target_vol=0.04)}),
    ("r12", "EA, rischio 12%", {}, {"p": Params(target_vol=0.12)}),
    ("costi2", "EA, spread doppio", {}, {"costo_x": 2.0}),
    ("swap_oggi", "EA, swap di oggi senza spostarli", {}, {"sposta": False}),
    ("lordo", "EA senza costi né swap", {}, {"costo_x": 0.0, "swap": False}),
)


def analyse(m: Mondo) -> dict:
    ideali = {"lotti_veri": False, "conto": CONTO_IDEALE}
    ea = scegli(m)
    k16 = len(scegli(m, solo_u1=True))
    b = {k: prova(m, scegli(m, **sel), nome.format(n=len(ea), k=k16), **ideali, **kw) for k, nome, sel, kw in PROVE}
    conti = {c: prova(m, ea, f"Lotti veri, conto da {_n(c)} $", conto=c) for c in CONTI}
    rif = b["ea"]["test"]["annuo_pct"]
    giudizio = {
        "funziona": bool(b["ea"]["test"]["annuo_pct"] > 0 and b["ea"]["psr_test"] >= 0.95
                         and b["ea"]["dev"]["annuo_pct"] > 0),
        "futures_convengono": bool(b["ea"]["dev"]["annuo_pct"] > b["pronti"]["dev"]["annuo_pct"]
                                   and b["ea"]["test"]["annuo_pct"] > b["pronti"]["test"]["annuo_pct"]),
        "conto_minimo": next((c for c in CONTI if conti[c]["test"]["annuo_pct"] >= rif - 1.0), None),
    }
    return {"b": b, "conti": conti, "giudizio": giudizio, "mondo": m}


# ----------------------------------------------------------------------------- testo

def _tab_mercati(res: dict) -> list[str]:
    m, ea, ti = res["mondo"], res["b"]["ea"], res["b"]["titoli"]
    curva = ea["curva"]
    anni_dev = max((pd.Timestamp(FINE_DEV) - curva.index[0]).days / 365.25, 1e-9)
    anni_test = max((curva.index[-1] - pd.Timestamp(INIZIO_TEST)).days / 365.25, 1e-9)
    righe = ["| Mercato | Dati da | Come i futures | Scadenze l'anno | Ora (server) | "
             "Fino al 2017, $ l'anno | Dal 2018, $ l'anno |", "|---|---|---|---:|---:|---:|---:|"]
    for mk in scegli(m, CLASSI + ("titoli",)):
        r = ea if mk.nome in ea["mercati"] else ti
        cd, ct = r["contrib"][mk.nome].loc[:FINE_DEV].sum(), r["contrib"][mk.nome].loc[INIZIO_TEST:].sum()
        fut = next(((s, da) for s, da in mk.pezzi if s.futuro), None)
        ore = " / ".join(dict.fromkeys(str(s.ora) for s, _ in mk.pezzi))
        nome = mk.nome + (" (solo nella prova con i titoli)" if r is ti else "")
        righe.append(f"| {nome} | {_d(mk.pezzi[0][1])} | {('dal ' + _d(fut[1])) if fut else 'no'} | "
                     f"{_n(fut[0].scadenze) if fut else '–'} | {ore} | "
                     f"{_n(cd / anni_dev, 0, True)} | {_n(ct / anni_test, 0, True)} |")
    return righe


def report(res: dict) -> str:
    b, conti, g, m = res["b"], res["conti"], res["giudizio"], res["mondo"]
    ea = b["ea"]
    inizio, fine = ea["curva"].index[1], ea["curva"].index[-1]
    x10 = 10_000 * ea["curva"].iloc[-1] / ea["curva"].iloc[0]
    v10 = conti[10_000.0]["curva"].iloc[-1]
    anni_dev = (pd.Timestamp(FINE_DEV) - ea["curva"].index[0]).days / 365.25
    anni_test = (fine - pd.Timestamp(INIZIO_TEST)).days / 365.25

    def _anno(df: pd.DataFrame) -> tuple[float, float]:
        return (df.loc[:FINE_DEV].to_numpy().sum() / anni_dev, df.loc[INIZIO_TEST:].to_numpy().sum() / anni_test)

    L = [f"# L'EA TrendPortfolio su {len(ea['mercati'])} mercati, dal {inizio.year} a oggi, con i costi veri\n"]
    L.append(f"Dati veri del broker: barre da 1 ora dal 2007 al {_d(fine)} (per quasi tutti i CFD, non le "
             "valute, una sola barra al giorno fino al 20/11/2018), salvate in MT5 con lo script "
             "`mt5/EsportaDati.mq5`. Costi veri di oggi: spread dei tick all'ora delle operazioni, swap (spostati "
             "con i tassi del passato), dividendi degli indici; per gli indici il CFD sui futures è simulato (costo "
             "dei futures e uno spread a ogni scadenza). Regole fissate prima di avere i dati, con tre modifiche "
             "decise prima di guardare i risultati: inizio di `research/largo.py`. Conto in dollari.\n")
    L.append("## In breve\n")
    L.append(f"- **L'EA {'funziona' if g['funziona'] else 'non funziona'} secondo la regola decisa prima.** Rischio "
             f"8%, lotti ideali: {_p(ea['dev']['annuo_pct'])} l'anno dal {inizio.year} al 2017 e "
             f"{_p(ea['test']['annuo_pct'])} l'anno dal 2018 a oggi. Probabilità che il guadagno 2018-2026 non sia "
             f"fortuna: {_p(100 * ea['psr_test'], 0, False)} (serve almeno 95%).")
    pr_dev, pr_test = _anno(ea["parti"]["prezzo"])
    costi_test = _anno(ea["contrib"])[1] - pr_test
    L.append(f"- **Dal 2018 la tendenza dei prezzi non rende quasi più:** prima dei costi {_n(pr_test, 0, True)} $ "
             f"l'anno su {_n(CONTO_IDEALE)} $ (fino al 2017: {_n(pr_dev, 0, True)} $). Spread e swap, tolti i "
             f"dividendi, costano {_n(-costi_test, 0)} $ l'anno.")
    L.append(f"- **Quanto si soffre:** calo massimo {_p(-ea['tot']['calo_max_pct'], 0, False)} dal punto più alto, "
             f"mese peggiore {_p(ea['tot']['mese_peggiore_pct'])}, mesi in guadagno "
             f"{_p(ea['tot']['mesi_positivi_pct'], 0, False)}.")
    L.append(f"- **10.000 $ dal {_d(inizio)}:** {_n(x10)} $ con i lotti ideali, {_n(v10)} $ con i lotti veri del "
             "broker.")
    pr = b["pronti"]
    L.append(f"- **Per gli indici il CFD sui futures {'conviene' if g['futures_convengono'] else 'non conviene'}.** "
             f"Solo con il CFD a pronti: {_p(pr['dev']['annuo_pct'])} e {_p(pr['test']['annuo_pct'])} l'anno.")
    cm = g["conto_minimo"]
    if cm:
        solo_se = "" if g["funziona"] else ", ma conta solo se l'EA funziona"
        testo = (f"- **Conto minimo: {_n(cm)} ${solo_se}.** È il più piccolo dei conti provati che, con i lotti veri "
                 "del broker, rende quasi come i lotti ideali (al massimo 1 punto l'anno in meno nel 2018-2026).")
        rc = conti[cm]
        if rc["test"]["annuo_pct"] > ea["test"]["annuo_pct"]:
            testo += (f" Con {_n(cm)} $ va meglio dei lotti ideali perché molti lotti minimi sono troppo grandi e "
                      f"l'EA sta fuori dal mercato più spesso: in posizione il "
                      f"{_p(100 * rc['in_pos'].to_numpy().mean(), 0, False)} dei giorni, contro il "
                      f"{_p(100 * ea['in_pos'].to_numpy().mean(), 0, False)}.")
        L.append(testo + "\n")
    else:
        L.append(f"- **Nessuno dei conti provati (fino a {_n(CONTI[-1])} $) rende quasi come i lotti ideali** con i "
                 "lotti veri del broker (al massimo 1 punto l'anno in meno nel 2018-2026).\n")

    L.append("## Tutte le prove\n")
    L.append(f"Conto da {_n(CONTO_IDEALE)} $ con lotti ideali. \"Probabilità\" = probabilità che il guadagno "
             "2018-2026 non sia fortuna (PSR).\n")
    L.append(f"| Prova | {inizio.year}-2017 l'anno | Calo massimo | 2018-2026 l'anno | Calo massimo | Probabilità |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for k, *_ in PROVE:
        r = b[k]
        L.append(f"| {r['nome']} | {_p(r['dev']['annuo_pct'])} | {_p(r['dev']['calo_max_pct'], 0)} | "
                 f"{_p(r['test']['annuo_pct'])} | {_p(r['test']['calo_max_pct'], 0)} | "
                 f"{_p(100 * r['psr_test'], 0, False)} |")
    L.append(f"\nSharpe 2018-2026 dell'EA: {_n(ea['sharpe_test'], 2)}; probabilità \"sgonfiata\" per le "
             f"{PROVE_DSR} prove (DSR): {_p(100 * ea['dsr_test'], 0, False)}.\n")

    L.append("## Con i lotti veri del broker\n")
    L.append(f"| Conto | {inizio.year}-2017 l'anno | 2018-2026 l'anno | Calo massimo | Giorni in posizione (media dei "
             "mercati) |")
    L.append("|---|---:|---:|---:|---:|")
    for c, r in conti.items():
        L.append(f"| {_n(c)} $ | {_p(r['dev']['annuo_pct'])} | {_p(r['test']['annuo_pct'])} | "
                 f"{_p(r['tot']['calo_max_pct'], 0)} | {_p(100 * r['in_pos'].to_numpy().mean(), 0, False)} |")
    L.append(f"| Lotti ideali | {_p(ea['dev']['annuo_pct'])} | {_p(ea['test']['annuo_pct'])} | "
             f"{_p(ea['tot']['calo_max_pct'], 0)} | {_p(100 * ea['in_pos'].to_numpy().mean(), 0, False)} |\n")

    L.append("## Anno per anno\n")
    tab = pd.DataFrame({b[k]["nome"]: b[k]["anni"] for k in ("ea", "pronti", "sedici", "r12")})
    L.append("| Anno | " + " | ".join(tab.columns) + " |")
    L.append("|---" + "|---:" * len(tab.columns) + "|")
    for y, r in tab.iterrows():
        nota = f" (dal {_d(inizio)})" if y == inizio.year else (f" (fino al {_d(fine)})" if y == fine.year else "")
        L.append(f"| {y}{nota} | " + " | ".join(_p(v) for v in r) + " |")

    L.append("\n## Mercato per mercato\n")
    L.append(f"Lotti ideali, conto da {_n(CONTO_IDEALE)} $: guadagno o perdita di ogni mercato in $ l'anno, costi "
             "compresi. \"Dati da\" = primo giorno con i prezzi.\n")
    L += _tab_mercati(res)
    esclusi = [(k, v["escluso"]) for k, v in m.note.items() if isinstance(v, dict) and "escluso" in v]
    if esclusi:
        L.append("\nFuori: " + "; ".join(f"{k} ({v})" for k, v in esclusi) + ".")
    controllo = [(k, v) for k, v in m.note.items() if isinstance(v, dict) and "scadenze_vere" in v]
    if controllo:
        L.append("\n## Perché i CFD sui futures sono simulati\n")
        L.append("I cambi di contratto riconosciuti con la regola fissata prima (salti del CFD sui futures rispetto a "
                 "quello a pronti) non tornano con le scadenze vere dei contratti: per questo il loro costo si "
                 "simula (modifica b).\n")
        L.append("| Mercato | Scadenze vere l'anno | Cambi trovati l'anno, tutti i dati | Solo barre da 1 ora |")
        L.append("|---|---:|---:|---:|")
        for k, v in controllo:
            L.append(f"| {k} | {_n(v['scadenze_vere'])} | {_n(v['cambi_tutti'], 1)} | {_n(v['cambi_orari'], 1)} |")
    if ea["finiti"]:
        L.append("\nDati finiti prima della fine (posizione chiusa, mercato fuori): "
                 + "; ".join(f"{k} dal {_d(v)}" for k, v in ea["finiti"].items()) + ".")

    L.append("\n## Costi dell'EA\n")
    L.append(f"In media in un anno (conto da {_n(CONTO_IDEALE)} $, lotti ideali):\n")
    L.append(f"| Voce | {inizio.year}-2017, $ l'anno | 2018-2026, $ l'anno |\n|---|---:|---:|")
    for k, nome in (("prezzo", "Movimenti dei prezzi"), ("spread", "Spread delle operazioni"),
                    ("cambi", "Spread alle scadenze dei futures"), ("swap", "Swap e costo dei futures"),
                    ("dividendi", "Dividendi")):
        L.append(f"| {nome} | {' | '.join(_n(x, 0, True) for x in _anno(ea['parti'][k]))} |")
    L.append(f"| **Totale** | {' | '.join(f'**{_n(x, 0, True)}**' for x in _anno(ea['contrib']))} |\n")

    L.append("## Regole e limiti\n")
    L.append("- Regole fissate prima di avere i dati: vedi l'inizio di `research/largo.py`.")
    L.append("- Prezzi bid delle barre da 1 ora; ogni strumento opera una volta al giorno alla sua ora, all'apertura "
             "della barra.")
    L.append("- Spread e swap sono quelli di oggi (gli swap spostati con i tassi del passato): negli anni vecchi gli "
             "spread erano spesso più larghi. La prova con lo spread doppio mostra quanto conta.")
    L.append("- I dividendi degli indici a pronti sono una media di lungo periodo, non quelli veri di ogni anno.")
    L.append("- Fino al 20/11/2018 quasi tutti i CFD (non le valute) hanno una sola barra al giorno: in quegli anni "
             "si opera all'apertura del giorno.")
    L.append("- Il CFD sui futures degli indici è simulato: prezzi del CFD a pronti, tasso d'interesse + 0,5 punti, "
             "dividendi medi, uno spread a ogni scadenza. Il costo vero può essere un po' diverso.")
    L.append(f"- L'EA parte il {_d(inizio)}: servono 250 + 60 giorni di storia.")
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------- grafico

BLU, ARANCIO, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"


def plot(res: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates
    import matplotlib.pyplot as plt
    import matplotlib.ticker

    b = res["b"]
    fig = plt.figure(figsize=(13, 6.6))
    ax1 = fig.add_axes((0.065, 0.13, 0.52, 0.69))
    ax2 = fig.add_axes((0.67, 0.13, 0.29, 0.69))
    linee = (("ea", BLU, 2.2, f"EA, {len(b['ea']['mercati'])} mercati"),
             ("pronti", ARANCIO, 1.4, "Indici solo con il CFD a pronti"), ("sedici", INK, 1.4, b["sedici"]["nome"]))
    fine = {}
    for k, col, lw, lab in linee:
        c = 10_000 * b[k]["curva"] / b[k]["curva"].iloc[0]
        ax1.plot(c.index, c.values, color=col, lw=lw, label=lab, zorder=3 if k == "ea" else 2)
        fine[k] = (c.index[-1], float(c.iloc[-1]))
    ax1.set_yscale("log")
    ax1.axhline(10_000, color=INK2, lw=1, ls="--", zorder=1)
    pos, ultimo = {}, -1e9
    for k in sorted(fine, key=lambda k: fine[k][1]):
        pos[k] = max(math.log(fine[k][1]), ultimo + 0.06)
        ultimo = pos[k]
    for k, (t, v) in fine.items():
        ax1.annotate(f"{_n(v)} \\$", (t, math.exp(pos[k])), xytext=(6, 0), textcoords="offset points",
                     va="center", fontsize=9, color=INK, annotation_clip=False)
    basso, alto = ax1.get_ylim()
    q = alto / basso
    sub = ((1.0, 2.0, 5.0) if q >= 5 else (1.0, 1.5, 2.0, 3.0, 5.0, 7.0) if q >= 2.5 else
           (1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0))
    ax1.yaxis.set_major_locator(matplotlib.ticker.LogLocator(base=10, subs=sub))
    ax1.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax1.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: _n(v)))
    ax1.legend(loc="upper left", frameon=False, fontsize=9, labelcolor=INK2)
    ax1.set_title("10.000 \\$ con l'EA (lotti ideali, rischio 8%, costi veri)", loc="left", fontsize=10.5,
                  color=INK, pad=8)
    c = b["ea"]["curva"]
    dd = 100 * (c / c.cummax() - 1)
    ax2.fill_between(dd.index, dd.values, 0, color=BLU, alpha=0.25, lw=0)
    ax2.plot(dd.index, dd.values, color=BLU, lw=1.2)
    ax2.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: _p(v, 0, False)))
    ax2.set_title("EA: calo dal punto più alto", loc="left", fontsize=10.5, color=INK, pad=8)
    anni_tot = (c.index[-1] - c.index[0]).days / 365.25
    for a, larghezza in ((ax1, 0.52), (ax2, 0.29)):
        passo = next((x for x in (1, 2, 3, 4, 5, 10) if anni_tot / x * 0.5 <= larghezza * 13), 20)
        a.xaxis.set_major_locator(matplotlib.dates.YearLocator(passo))
        a.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%Y"))
        a.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
        for sp in ("top", "right", "left"):
            a.spines[sp].set_visible(False)
        a.spines["bottom"].set_color(GRID)
        a.grid(axis="y", color=GRID, lw=0.8)
        a.set_axisbelow(True)
        a.tick_params(which="both", colors=INK2, labelsize=9, length=0)
    ea = b["ea"]
    fig.suptitle(f"L'EA TrendPortfolio sui mercati del broker: {_p(ea['dev']['annuo_pct'])} l'anno fino al 2017, "
                 f"{_p(ea['test']['annuo_pct'])} dal 2018", color=INK, fontsize=12.5, x=0.065, ha="left", y=0.965)
    fig.text(0.065, 0.05, "Prezzi del broker. Costi di oggi: spread dei tick all'ora delle operazioni, swap spostati "
             "con i tassi del passato, dividendi medi degli indici, costo dei futures degli indici (simulato).\n"
             "Scala dei soldi logaritmica: la stessa distanza in alto è la stessa percentuale.", color=INK2,
             fontsize=8.5, ha="left", va="top")
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main(m: Mondo | None = None, cache: Path | None = None) -> dict:
    m = m or prepara(cache=cache)
    res = analyse(m)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "largo.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "largo.png")
    print((RESULTS / "largo.md").read_text(encoding="utf-8"))
    return res


if __name__ == "__main__":
    c = os.environ.get("LARGO_CACHE")
    main(cache=Path(c) if c else None)
