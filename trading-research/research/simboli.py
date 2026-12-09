"""I 16 simboli del broker: il target piccolo funziona su qualche simbolo? E il trend dell'EA TrendPortfolio, con i
costi veri del conto?

Dati: barre da 1 minuto del broker (prezzi bid, ora del server) dal 4/1/2021 al 9/12/2026, salvate in MT5 con
mt5/EsportaDati.mq5 (cartella indicata da MT5_DATI, di default data/raw/mt5: i file non sono nell'archivio pubblico).
Costi dal file info dello stesso script: lo spread medio dei tick degli ultimi 5 giorni, ora per ora, e gli swap di
oggi; nessuna commissione (conto standard). Gli spread salvati nelle barre vecchie non si usano: fino al 2024 sulle
valute sono molto più bassi di quelli che il conto paga oggi (0-3 punti invece di 7-11).

Regole fissate PRIMA di guardare i risultati.

A. Target piccolo, simbolo per simbolo (il metodo degli studi sull'oro)
  - un'operazione all'inizio di ogni ora del server in cui il simbolo scambia e di cui si conosce lo spread;
  - target T = 6 volte lo spread delle 16 (sull'oro 0,96 $, come i 12 pip con 0,20 $ di costi), stop S = 8 T (sull'oro
    7,7 $, come la chiusura dopo circa 100 pip contro); costo di ogni operazione: lo spread di quell'ora;
  - direzione: casuale (media esatta di buy e sell, senza la fortuna dei lanci) oppure solo a favore del trend (segno
    del segnale dell'EA TrendPortfolio, calcolato sulle chiusure giornaliere fino al giorno prima);
  - dentro ogni barra il prezzo fa apertura, minimo, massimo, chiusura (candela in salita) oppure apertura, massimo,
    minimo, chiusura (in discesa), come il tester di MT5 con "1 minute OHLC"; il target è un ordine limite (al suo
    prezzo, o meglio se il prezzo ci salta oltre), lo stop esce al primo prezzo che lo supera;
  - il target piccolo "funziona" su un simbolo solo se guadagna dopo i costi sia nel 2021-2023 sia nel 2024-2026;
  - prova di solidità con T = 3 e 12 volte lo spread (S = 8 T).

B. Trend: l'EA TrendPortfolio sui simboli del broker
  - logica e parametri dell'EA senza cambiarli (research/trend_portfolio.py: segno dei rendimenti a 20, 60, 120 e
    250 giorni, volatilità e correlazioni a 60 giorni, obiettivo 8% annuo, esposizione massima 3 volte il conto, peso
    massimo 0,5, ribilancio solo oltre il 25%, carry spento come nel tester);
  - segnali sulle chiusure giornaliere fino al giorno prima, ribilancio alle 16 del server come l'EA;
  - conto da 10.000 $: lotti veri del broker (arrotondati per difetto al passo, zero sotto il lotto minimo, come
    l'EA) e, per confronto, lotti ideali (qualsiasi frazione);
  - costi: metà dello spread delle 16 per ogni lotto comprato o venduto (andata e ritorno = uno spread); swap di
    oggi a ogni notte (tripli nel giorno indicato dal broker); prove con costi doppi e senza swap;
  - si parte appena ci sono 250 + 60 giorni di storia (metà marzo 2022). Periodi: 2022-2023 e 2024-2026;
  - scelta dei simboli: si tengono solo quelli che hanno guadagnato nel 2022-2023 e si confronta il 2024-2026 con
    tutti i simboli;
  - rischio: obiettivo 4%, 8% e 12% annuo, solo per vedere quanto si guadagna e quanto si perde (non per scegliere);
  - se il NAS100 del broker è un CFD sul future (nome .fs), dal trend resta fuori: ogni tre mesi, al cambio di
    contratto, il prezzo salta di circa l'1% e il trend lo conterebbe come guadagno.

    MT5_DATI=/percorso/dei/file python -m research.simboli
"""
from __future__ import annotations

import math
import os
import pickle
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from research.mt5data import leggi_info, leggi_simbolo
from research.trend_portfolio import Params, signals, target_weights_row

RADICE = Path(__file__).resolve().parents[1]
RESULTS = RADICE / "results"
SIMBOLI = ("XAUUSD", "XAGUSD", "USOIL", "US500", "NAS100", "US30", "GER40", "UK100", "JPN225",
           "EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD")
VOLTE_T = 6                     # target = 6 volte lo spread delle 16
VOLTE_S = 8                     # stop = 8 volte il target
SOLIDITA_T = (3, 12)
LOOKBACKS = (20, 60, 120, 250)
DEV_END = 2023
CONTO = 10_000.0
ORA = 16                        # ora del server del ribilancio (InpRebalanceHour dell'EA)
RISCHI = (0.04, 0.08, 0.12)
MIN_GIORNO = 1440


def cartella() -> Path:
    return Path(os.environ.get("MT5_DATI", RADICE / "data" / "raw" / "mt5"))


# ----------------------------------------------------------------------------- caratteristiche dei simboli

@dataclass
class Spec:
    nome: str
    broker: str
    descrizione: str
    point: float
    contratto: float
    valuta: str                     # valuta del profitto
    lotto_min: float
    lotto_passo: float
    swap_modo: int
    swap_long: float
    swap_short: float
    swap_triplo: int                # giorno della settimana come in MT5 (0 = domenica, 3 = mercoledì, 5 = venerdì)
    spread_ora: np.ndarray = field(repr=False)   # spread medio dei tick (punti) per ora del server, nan se manca
    spread_16: float = 0.0

    @property
    def future(self) -> bool:
        return self.broker.lower().endswith(".fs") or "future" in self.descrizione.lower()


def specifiche(info: dict) -> dict[str, Spec]:
    s = info["simboli"].set_index("nostro")
    st = info["spread_tick"]
    out = {}
    for nome in s.index:
        r = s.loc[nome]
        d = st[st["simbolo"] == nome]
        ore = np.full(24, np.nan)
        ok = d["tick"].fillna(0) > 0
        ore[d.loc[ok, "ora"].astype(int).to_numpy()] = d.loc[ok, "media"].to_numpy(float)
        s16 = d.loc[(d["ora"] == ORA) & ok, "mediana"]
        out[nome] = Spec(nome, str(r["broker"]), str(r["descrizione"]), float(r["point"]), float(r["contratto"]),
                         str(r["valuta_profitto"]), float(r["lotto_min"]), float(r["lotto_passo"]),
                         int(r["swap_modo"]), float(r["swap_long"]), float(r["swap_short"]), int(r["swap_triplo"]),
                         ore, float(s16.iloc[0]) if len(s16) else float(np.nanmedian(ore)))
    return out


# ----------------------------------------------------------------------------- A: target piccolo

@njit(cache=True)
def uscita(o, h, l, c, i, d, T, S):
    """Operazione aperta all'apertura della barra i: d = +1 buy, -1 sell; prezzi in punti interi.

    Ritorna (barra di uscita, guadagno lordo in punti, esito): esito 1 = target, -1 = stop, 0 = ancora aperta alla
    fine dei dati (valutata all'ultima chiusura).
    """
    E = o[i]
    su = E + T if d > 0 else E + S          # sopra: target del buy, stop del sell
    giu = E - S if d > 0 else E - T         # sotto: stop del buy, target del sell
    n = o.size
    for j in range(i, n):
        if j > i:                           # apertura della barra: se salta oltre un livello si esce lì
            p = o[j]
            if p >= su:
                return j, (p - E) * d, 1 if d > 0 else -1
            if p <= giu:
                return j, (p - E) * d, -1 if d > 0 else 1
        if c[j] >= o[j]:                    # candela in salita: prima il minimo, poi il massimo
            if l[j] <= giu:
                return j, (giu - E) * d, -1 if d > 0 else 1
            if h[j] >= su:
                return j, (su - E) * d, 1 if d > 0 else -1
        else:                               # in discesa: prima il massimo, poi il minimo
            if h[j] >= su:
                return j, (su - E) * d, 1 if d > 0 else -1
            if l[j] <= giu:
                return j, (giu - E) * d, -1 if d > 0 else 1
    return n - 1, (c[n - 1] - E) * d, 0


@njit(cache=True)
def tutte(o, h, l, c, ingressi, T, S):
    """Buy e sell a ogni ingresso. Ritorna (uscita, lordo, esito) con forma (n ingressi, 2): colonna 0 buy, 1 sell."""
    m = ingressi.size
    usc = np.empty((m, 2), np.int64)
    lordo = np.empty((m, 2), np.int64)
    esito = np.empty((m, 2), np.int64)
    for k in range(m):
        for col in range(2):
            d = 1 if col == 0 else -1
            j, g, e = uscita(o, h, l, c, ingressi[k], d, T, S)
            usc[k, col] = j
            lordo[k, col] = g
            esito[k, col] = e
    return usc, lordo, esito


def segnale_trend(chiusure: pd.Series) -> pd.Series:
    """Segnale dell'EA TrendPortfolio per giorno (media dei segni dei rendimenti a 20/60/120/250 giorni)."""
    return signals(chiusure.to_frame("x"), Params(lookbacks=LOOKBACKS))["x"]


def inizi_ora(t: np.ndarray) -> np.ndarray:
    ora = t // 60
    return np.flatnonzero(np.r_[True, ora[1:] != ora[:-1]])


def chiusure_giornaliere(t: np.ndarray, c: np.ndarray, point: float) -> pd.Series:
    giorno = t // MIN_GIORNO
    ultimo = np.flatnonzero(np.r_[giorno[1:] != giorno[:-1], True])
    idx = pd.to_datetime(giorno[ultimo] * MIN_GIORNO * 60, unit="s")
    return pd.Series(c[ultimo] * point, index=idx)


def prezzi_ora(t: np.ndarray, o: np.ndarray, point: float, ora: int = ORA) -> pd.Series:
    """Prezzo di apertura della prima barra dalle `ora` in poi, per ogni giorno del server."""
    giorno = t // MIN_GIORNO
    ok = (t % MIN_GIORNO) >= ora * 60
    k = np.flatnonzero(ok)
    g = giorno[k]
    primo = k[np.r_[True, g[1:] != g[:-1]]]
    idx = pd.to_datetime(giorno[primo] * MIN_GIORNO * 60, unit="s")
    return pd.Series(o[primo] * point, index=idx)


def piccole(spec: Spec, t: np.ndarray, o, h, l, c, sig: pd.Series, volte: int) -> pd.DataFrame:
    """Tutte le operazioni del target piccolo per un simbolo: una riga per ingresso, buy e sell."""
    T = int(round(volte * spec.spread_16))
    S = VOLTE_S * T
    ing = inizi_ora(t)
    costo = spec.spread_ora[(t[ing] % MIN_GIORNO) // 60]
    ing, costo = ing[np.isfinite(costo)], costo[np.isfinite(costo)]
    usc, lordo, esito = tutte(o, h, l, c, ing, T, S)
    giorno = pd.to_datetime((t[ing] // MIN_GIORNO) * MIN_GIORNO * 60, unit="s")
    # segnale noto all'ingresso: quello calcolato sulla chiusura dell'ultimo giorno prima di oggi
    s = sig.dropna()
    pos = np.searchsorted(s.index.values, giorno.values, side="left") - 1
    trend = np.where(pos >= 0, np.sign(s.to_numpy()[np.clip(pos, 0, None)]), np.nan)
    return pd.DataFrame({"t": pd.to_datetime(t[ing] * 60, unit="s"), "costo": costo, "T": T, "S": S,
                         "lordo_buy": lordo[:, 0], "lordo_sell": lordo[:, 1],
                         "esito_buy": esito[:, 0], "esito_sell": esito[:, 1],
                         "durata_buy": t[usc[:, 0]] - t[ing], "durata_sell": t[usc[:, 1]] - t[ing], "trend": trend})


def riassunto_piccole(op: pd.DataFrame, valore_punto: float) -> dict:
    """Risultati per periodo e direzione. valore_punto = $ per punto con il lotto minimo."""
    out = {}
    for per, m in (("dev", op["t"].dt.year <= DEV_END), ("test", op["t"].dt.year > DEV_END)):
        x = op[m]
        anni = (x["t"].iloc[-1] - x["t"].iloc[0]).days / 365.25 if len(x) > 1 else np.nan
        for direz in ("casuale", "trend"):
            if direz == "casuale":
                lordo = (x["lordo_buy"] + x["lordo_sell"]) / 2.0
                vinte = ((x["esito_buy"] == 1).astype(float) + (x["esito_sell"] == 1)) / 2.0
                aperte = ((x["esito_buy"] == 0).astype(float) + (x["esito_sell"] == 0)) / 2.0
                costo = x["costo"]
                peso = np.ones(len(x))
            else:
                d = x["trend"].fillna(0.0).to_numpy()
                peso = (d != 0).astype(float)
                lordo = pd.Series(np.where(d > 0, x["lordo_buy"], x["lordo_sell"]), index=x.index)
                vinte = pd.Series(np.where(d > 0, x["esito_buy"] == 1, x["esito_sell"] == 1), index=x.index).astype(float)
                aperte = pd.Series(np.where(d > 0, x["esito_buy"] == 0, x["esito_sell"] == 0), index=x.index).astype(float)
                costo = x["costo"]
            n = peso.sum()
            if n == 0:
                continue
            T, S = float(x["T"].iloc[0]), float(x["S"].iloc[0])
            c_med = float((costo * peso).sum() / n)
            netto = float(((lordo - costo) * peso).sum())
            out[(per, direz)] = {
                "operazioni": int(n), "vinte_pct": 100.0 * float((vinte * peso).sum() / n),
                "servono_pct": 100.0 * (S + c_med) / (T + S), "aperte": float((aperte * peso).sum()),
                "lordo_medio": float((lordo * peso).sum() / n), "costo_medio": c_med,
                "netto_medio": netto / n, "netto_anno_usd": netto * valore_punto / anni if anni else np.nan,
                "T": T, "S": S}
    return out


# ----------------------------------------------------------------------------- lettura di tutto (con cache)

def prepara(cache: Path | None = None) -> dict:
    """Legge i 16 simboli e calcola le operazioni del target piccolo e le serie giornaliere per il trend."""
    if cache is not None and cache.exists():
        with open(cache, "rb") as f:
            return pickle.load(f)
    d = cartella()
    info = leggi_info(d)
    specs = specifiche(info)
    giorni, ore16, piccole_ops = {}, {}, {}
    for nome in SIMBOLI:
        if nome not in specs:
            continue
        se = leggi_simbolo(d, nome)
        b = se.barre
        t = (b.index.values.astype("datetime64[m]").astype(np.int64))
        o, h, l, c = (b[k].to_numpy(np.int64) for k in ("o", "h", "l", "c"))
        ch = chiusure_giornaliere(t, c, se.point)
        giorni[nome] = ch
        ore16[nome] = prezzi_ora(t, o, se.point)
        sig = segnale_trend(ch)
        piccole_ops[nome] = {v: piccole(specs[nome], t, o, h, l, c, sig, v) for v in (VOLTE_T, *SOLIDITA_T)}
    g = {"info": info, "specs": specs, "giorni": giorni, "ore16": ore16, "piccole": piccole_ops}
    if cache is not None:
        with open(cache, "wb") as f:
            pickle.dump(g, f)
    return g


# ----------------------------------------------------------------------------- B: il portafoglio dell'EA

def cambio_usd(ore16: dict, valuta: str) -> pd.Series | float:
    """Quanti $ vale 1 unità di `valuta`, giorno per giorno (prezzi delle 16)."""
    if valuta == "USD":
        return 1.0
    diretti = {"EUR": "EURUSD", "GBP": "GBPUSD", "AUD": "AUDUSD", "NZD": "NZDUSD"}
    inversi = {"JPY": "USDJPY", "CAD": "USDCAD", "CHF": "USDCHF"}
    if valuta in diretti:
        return ore16[diretti[valuta]]
    if valuta in inversi:
        return 1.0 / ore16[inversi[valuta]]
    raise ValueError(f"valuta non gestita: {valuta}")


def notti(da: pd.Timestamp, a: pd.Timestamp, triplo: int) -> int:
    """Swap da pagare tenendo una posizione dalle 16 del giorno `da` alle 16 del giorno `a`.

    Una notte per ogni fine giornata dal lunedì al venerdì (il sabato e la domenica il mercato è chiuso); nel giorno
    `triplo` (come in MT5: 0 = domenica, 3 = mercoledì, 5 = venerdì) la notte conta tre volte.
    """
    n = 0
    for g in pd.date_range(da, a - pd.Timedelta(days=1), freq="D"):
        wd = (g.dayofweek + 1) % 7          # pandas: lunedì = 0; MT5: domenica = 0
        if 1 <= wd <= 5:
            n += 3 if wd == triplo else 1
    return n


def swap_per_lotto(spec: Spec, prezzo: float, lato: float) -> float:
    """Swap di una notte per un lotto (valuta del profitto); lato > 0 buy, < 0 sell."""
    v = spec.swap_long if lato > 0 else spec.swap_short
    if spec.swap_modo == 1:                 # punti
        return v * spec.point * spec.contratto
    if spec.swap_modo in (2, 3, 4):         # denaro per lotto
        return v
    if spec.swap_modo in (5, 6):            # interesse annuo sul prezzo
        return prezzo * spec.contratto * v / 100.0 / 360.0
    return 0.0


def lotti_ea(obiettivo: float, spec: Spec) -> float:
    """Lotti come NormalizeVolume() dell'EA: per difetto al passo, zero sotto il lotto minimo."""
    v = math.floor(abs(obiettivo) / spec.lotto_passo + 1e-9) * spec.lotto_passo
    if v < spec.lotto_min - 1e-12:
        return 0.0
    return math.copysign(round(v, 8), obiettivo)


def portafoglio(g: dict, simboli: list[str], p: Params = Params(), lotti_veri: bool = True, costo_x: float = 1.0,
                swap: bool = True, conto: float = CONTO) -> dict:
    """Il conto con l'EA TrendPortfolio: equity alle 16 di ogni giorno e risultato per simbolo."""
    specs = g["specs"]
    chiusure = pd.DataFrame({s: g["giorni"][s] for s in simboli})
    p16 = pd.DataFrame({s: g["ore16"][s] for s in simboli})
    cal = chiusure.index.union(p16.index)
    cal = cal[(cal.dayofweek < 5) & (chiusure.reindex(cal).notna().sum(axis=1) >= max(1, len(simboli) // 2))]
    chiusure = chiusure.reindex(cal).ffill()
    p16 = p16.reindex(cal)
    segno = p16.ffill()
    fx = pd.DataFrame({s: (lambda v: v.reindex(cal).ffill() if isinstance(v, pd.Series) else pd.Series(v, index=cal))(
        cambio_usd({k: g["ore16"][k] for k in g["ore16"]}, specs[s].valuta)) for s in simboli})
    sig = signals(chiusure, p).to_numpy()
    logr = np.log(chiusure / chiusure.shift(1)).to_numpy()
    P, P16, FX = segno.to_numpy(), p16.to_numpy(), fx.to_numpy()
    n_g, n = P.shape
    lots = np.zeros(n)
    eq = conto
    curva = np.full(n_g, np.nan)
    contrib = np.zeros((n_g, n))
    costi = np.zeros(n)
    swaps = np.zeros(n)
    scambi = 0
    inizio = max(p.lookbacks) + p.vol_days + 2
    for t in range(inizio, n_g):
        # 1) risultato dalle 16 di ieri alle 16 di oggi, con gli swap delle notti in mezzo
        for i in range(n):
            if lots[i] == 0.0 or not np.isfinite(P[t, i]) or not np.isfinite(P[t - 1, i]):
                continue
            s = specs[simboli[i]]
            v = lots[i] * s.contratto * (P[t, i] - P[t - 1, i]) * FX[t, i]
            if swap:
                k = notti(cal[t - 1], cal[t], s.swap_triplo)
                sw = k * swap_per_lotto(s, P[t - 1, i], lots[i]) * abs(lots[i]) * FX[t, i]
                swaps[i] += sw
                v += sw
            contrib[t, i] += v
            eq += v
        # 2) ribilancio alle 16 con i segnali sulle chiusure fino a ieri
        w = target_weights_row(sig[t - 1], logr[t - p.vol_days:t], p)
        for i in range(n):
            if not np.isfinite(P16[t, i]):
                continue                    # mercato chiuso alle 16: si riprova domani
            s = specs[simboli[i]]
            npl = P16[t, i] * s.contratto * FX[t, i]          # $ di nozionale per lotto
            ob = w[i] * eq / npl
            if lotti_veri:
                tgt = lotti_ea(ob, s)
                serve = abs(tgt - lots[i]) > p.rebalance_threshold * max(abs(tgt), s.lotto_min)
            else:
                tgt = ob
                serve = abs(tgt - lots[i]) > p.rebalance_threshold * abs(tgt)
            if tgt == 0.0 and lots[i] != 0.0:
                serve = True
            if serve and tgt != lots[i]:
                c = abs(tgt - lots[i]) * s.contratto * 0.5 * s.spread_16 * s.point * FX[t, i] * costo_x
                costi[i] += c
                contrib[t, i] -= c
                eq -= c
                lots[i] = tgt
                scambi += 1
        curva[t] = eq
    curva[inizio - 1] = conto              # il giorno prima del primo ribilancio: solo il capitale
    curva = pd.Series(curva, index=cal).iloc[inizio - 1:]
    return {"curva": curva, "contrib": pd.DataFrame(contrib, index=cal, columns=simboli).iloc[inizio:],
            "costi": pd.Series(costi, index=simboli), "swap": pd.Series(swaps, index=simboli), "scambi": scambi}


def misure(curva: pd.Series, da: str | None = None, a: str | None = None) -> dict:
    """Risultati del conto tra `da` e `a`, partendo dal valore del giorno prima di `da` (o dal primo giorno)."""
    prima = curva[curva.index < pd.Timestamp(da)] if da is not None else curva.iloc[:0]
    c = curva.loc[da:a]
    base = float(prima.iloc[-1]) if len(prima) else float(c.iloc[0])
    t0 = prima.index[-1] if len(prima) else c.index[0]
    tutto = pd.concat([pd.Series([base], index=[t0]), c]) if len(prima) else c
    r = tutto.pct_change().dropna()
    mesi = c.resample("ME").last()
    prec = mesi.shift(1)
    prec.iloc[0] = base
    mesi_r = mesi / prec - 1
    anni = (c.index[-1] - t0).days / 365.25
    tot = c.iloc[-1] / base - 1
    return {"totale_pct": 100 * tot, "annuo_pct": 100 * ((1 + tot) ** (1 / anni) - 1) if anni > 0 else np.nan,
            "calo_max_pct": 100 * float((tutto / tutto.cummax() - 1).min()),
            "mesi_positivi_pct": 100 * float((mesi_r > 0).mean()), "mese_peggiore_pct": 100 * float(mesi_r.min()),
            "vol_pct": 100 * float(r.std() * math.sqrt(252)), "fine_usd": float(c.iloc[-1]),
            "inizio": t0, "fine": c.index[-1]}


def anni(curva: pd.Series) -> pd.Series:
    fine = curva.resample("YE").last()
    base = pd.concat([pd.Series([curva.iloc[0]]), fine.iloc[:-1]]).to_numpy()
    return pd.Series(100 * (fine.to_numpy() / base - 1), index=fine.index.year)


# ----------------------------------------------------------------------------- tutte le prove

VARIANTI = (
    ("veri", "Lotti veri, come l'EA con 10.000 $", {}),
    ("ideali", "Lotti ideali (qualsiasi frazione)", {"lotti_veri": False}),
    ("senza_swap", "Lotti ideali, senza swap", {"lotti_veri": False, "swap": False}),
    ("lordo", "Lotti ideali, senza costi e senza swap", {"lotti_veri": False, "swap": False, "costo_x": 0.0}),
    ("costi2_veri", "Lotti veri, spread doppio", {"costo_x": 2.0}),
    ("costi2", "Lotti ideali, spread doppio", {"lotti_veri": False, "costo_x": 2.0}),
    ("r4_veri", "Lotti veri, rischio 4%", {"p": Params(target_vol=0.04)}),
    ("r4", "Lotti ideali, rischio 4%", {"lotti_veri": False, "p": Params(target_vol=0.04)}),
    ("r12_veri", "Lotti veri, rischio 12%", {"p": Params(target_vol=0.12)}),
    ("r12", "Lotti ideali, rischio 12%", {"lotti_veri": False, "p": Params(target_vol=0.12)}),
)
CONTI = (25_000.0, 50_000.0, 100_000.0, 250_000.0)
FINE_DEV = "2023-12-31"
INIZIO_TEST = "2024-01-01"


def tabella_piccole(g: dict) -> pd.DataFrame:
    fx = {}
    for s in g["specs"].values():
        v = cambio_usd(g["ore16"], s.valuta)
        fx[s.valuta] = float(v.dropna().iloc[-1]) if isinstance(v, pd.Series) else float(v)
    righe = []
    for volte in (VOLTE_T, *SOLIDITA_T):
        for k, s in g["specs"].items():
            vp = s.point * s.contratto * s.lotto_min * fx[s.valuta]
            for (per, direz), x in riassunto_piccole(g["piccole"][k][volte], vp).items():
                righe.append({"volte": volte, "simbolo": k, "periodo": per, "direzione": direz, **x})
    return pd.DataFrame(righe)


def _prova(g: dict, simboli: list[str], nome: str, **kw) -> dict:
    r = portafoglio(g, simboli, **kw)
    c = r["curva"]
    r.update({"nome": nome, "dev": misure(c, None, FINE_DEV), "test": misure(c, INIZIO_TEST, None),
              "tot": misure(c), "anni": anni(c),
              "in_posizione": 100 * (r["contrib"] != 0).mean()})
    return r


def analyse(g: dict) -> dict:
    tab = tabella_piccole(g)
    tutti = [s for s in SIMBOLI if s in g["specs"] and not g["specs"][s].future]
    esclusi = [s for s in SIMBOLI if s in g["specs"] and g["specs"][s].future]
    b = {k: _prova(g, tutti, nome, **kw) for k, nome, kw in VARIANTI}
    dev = b["ideali"]["contrib"].loc[:FINE_DEV].sum()
    scelti = [s for s in tutti if dev[s] > 0]
    b["scelti"] = _prova(g, scelti, "Solo i simboli in guadagno nel 2022-2023, lotti ideali", lotti_veri=False)
    b["scelti_veri"] = _prova(g, scelti, "Solo i simboli in guadagno nel 2022-2023, lotti veri")
    conti = {c: _prova(g, tutti, f"Lotti veri, conto da {c:,.0f} $", conto=c) for c in CONTI}
    return {"piccole": tab, "tutti": tutti, "esclusi": esclusi, "b": b, "scelti": scelti, "conti": conti,
            "specs": g["specs"]}


# ----------------------------------------------------------------------------- testo

def _n(x: float, dec: int = 0, segno: bool = False) -> str:
    s = f"{x:+,.{dec}f}" if segno else f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


def _p(x: float, dec: int = 1, segno: bool = True) -> str:
    return _n(x, dec, segno) + "%"


def _d(t: pd.Timestamp) -> str:
    return t.strftime("%d/%m/%Y")


def _art(s: str, prep: str) -> str:
    """Preposizione davanti a un numero scritto: il 5% / l'86%, dal 5% / dall'8%, al / all', del / dell'."""
    if s[:1] in ("+", "−", "-"):            # "dal −45%", "al +35%": si legge "meno", "più"
        vocale = False
    else:
        vocale = s.startswith("8") or re.match(r"^(1|11)(?![\d.])", s) is not None
    if prep == "il":
        return ("l'" if vocale else "il ") + s
    return (prep + "ll'" if vocale else prep + "l ") + s


def _tab_piccole(tab: pd.DataFrame, direz: str, dev: str = "2021-2023") -> list[str]:
    x = tab[(tab.volte == VOLTE_T) & (tab.direzione == direz)]
    righe = [f"| Simbolo | Si vince {dev} | Si vince 2024-2026 | Servirebbe | $ l'anno con il lotto minimo, 2024-2026 |",
             "|---|---:|---:|---:|---:|"]
    for s in SIMBOLI:
        z = x[x.simbolo == s].set_index("periodo")
        if "test" not in z.index:
            continue
        dev = _p(z.loc["dev", "vinte_pct"], 1, False) if "dev" in z.index else "–"
        righe.append(f"| {s} | {dev} | {_p(z.loc['test', 'vinte_pct'], 1, False)} | "
                     f"{_p(z.loc['test', 'servono_pct'], 1, False)} | {_n(z.loc['test', 'netto_anno_usd'], 0, True)} |")
    return righe


def report(res: dict) -> str:
    tab, b = res["piccole"], res["b"]
    t6 = tab[tab.volte == VOLTE_T]
    vinte = t6["vinte_pct"]
    servono = t6["servono_pct"]
    positivi = {(v, d): int(((z.pivot(index="simbolo", columns="periodo", values="netto_medio") > 0).all(axis=1)).sum())
                for (v, d), z in tab.groupby(["volte", "direzione"])}
    ve, id_, lordo, ss = b["veri"], b["ideali"], b["lordo"], b["senza_swap"]
    inizio, fine = id_["curva"].index[1], id_["tot"]["fine"]        # primo giorno con operazioni
    anni_tot = (fine - id_["tot"]["inizio"]).days / 365.25
    swap_anno = -float(id_["swap"].sum()) / anni_tot
    oro = ve["in_posizione"]
    mai = [s for s in res["tutti"] if ve["in_posizione"][s] < 1]
    L = []
    L.append("# 16 simboli del broker: target piccolo e trend con i costi veri\n")
    L.append("Dati veri del broker: barre da 1 minuto di 16 simboli dal 4/1/2021 al 9/12/2026, salvate in MT5 con "
             "lo script `mt5/EsportaDati.mq5`. Costi veri del conto di oggi: lo spread medio dei tick ora per ora "
             "(ultimi 5 giorni) e gli swap; nessuna commissione. Regole fissate prima di vedere i risultati.\n")
    L.append("## In breve\n")
    L.append(f"- **Il target piccolo non funziona su nessuno dei 16 simboli.** Si vince "
             f"{_art(_p(vinte.min(), 1, False), 'da')} {_art(_p(vinte.max(), 1, False), 'a')} delle operazioni; per "
             f"stare in pari servirebbe {_art(_p(servono.min(), 1, False), 'da')} "
             f"{_art(_p(servono.max(), 1, False), 'a')}. Vale nel 2021-2023 e nel 2024-2026, "
             "con la direzione casuale e a favore del trend, con il target a 3, 6 o 12 volte lo spread.")
    L.append("- **Perché: prima dei costi il guadagno medio è quasi zero.** Il prezzo non torna indietro abbastanza da "
             "pagare lo spread. Il costo si paga a ogni operazione, il guadagno non arriva.")
    L.append(f"- **Il trend dell'EA TrendPortfolio, prima dei costi, guadagna poco:** conto da 10.000 $, "
             f"{len(res['tutti'])} simboli, dal {_d(inizio)} al {_d(fine)}: {_n(lordo['tot']['fine_usd'])} $ "
             f"({_p(lordo['tot']['totale_pct'])}, circa {_p(lordo['tot']['annuo_pct'])} l'anno).")
    L.append(f"- **Con spread e swap di oggi fa circa zero:** {_n(id_['tot']['fine_usd'])} $ "
             f"({_p(id_['tot']['totale_pct'])}), con un calo massimo "
             f"{_art(_p(-id_['tot']['calo_max_pct'], 0, False), 'de')}. "
             f"Gli swap costano circa {_n(swap_anno)} $ l'anno: tenere aperti i CFD per giorni costa caro. Senza swap "
             f"il conto finirebbe a {_n(ss['tot']['fine_usd'])} $.")
    L.append(f"- **Con 10.000 $ l'EA non riesce a fare quello che deve.** Per molti simboli il lotto minimo è più "
             f"grande della posizione giusta, e l'EA non apre niente: l'oro è stato in posizione solo "
             f"{_art(_p(oro['XAUUSD'], 0, False), 'il')} dei giorni" + (f", {', '.join(mai)} mai" if mai else "") +
             f". Con i lotti veri il conto finisce a {_n(ve['tot']['fine_usd'])} $.")
    sc, tt = b["scelti"], b["ideali"]
    L.append(f"- **Tenere solo i simboli andati bene prima non aiuta:** i {len(res['scelti'])} simboli in guadagno nel "
             f"2022-2023 fanno {_p(sc['test']['totale_pct'])} nel 2024-2026; tutti insieme "
             f"{_p(tt['test']['totale_pct'])}.\n")

    L.append("## 1. Target piccolo, simbolo per simbolo\n")
    L.append(f"Un'operazione all'inizio di ogni ora, target {VOLTE_T} volte lo spread delle 16 (sull'oro 0,96 $, come "
             f"i 12 pip degli studi precedenti), stop a {VOLTE_S} volte il target, costo = spread di quell'ora. "
             "\"Si vince\" = operazioni chiuse al target; \"servirebbe\" = quota di vincite che serve per pareggiare "
             "con questo target, questo stop e questo spread.\n")
    L.append("**Direzione casuale** (media esatta di buy e sell):\n")
    L += _tab_piccole(tab, "casuale")
    L.append("\n**Solo a favore del trend** (segnale dell'EA TrendPortfolio; dal 2022, quando c'è un anno di storia):\n")
    L += _tab_piccole(tab, "trend", "2022-2023")
    L.append("\nSimboli che guadagnano in tutti e due i periodi:\n")
    L.append("| Target | Direzione casuale | A favore del trend |\n|---|---:|---:|")
    for v in (3, VOLTE_T, 12):
        L.append(f"| {v} volte lo spread | {positivi.get((v, 'casuale'), 0)} su 16 | {positivi.get((v, 'trend'), 0)} su 16 |")
    lm = t6[(t6.direzione == "casuale")].groupby("simbolo")[["lordo_medio", "costo_medio"]].mean()
    rap = (lm["lordo_medio"] / lm["costo_medio"])
    pos = [x for x in SIMBOLI if x in rap.index and rap[x] > 0]
    L.append(f"\nPrima dei costi il guadagno medio per operazione va {_art(_p(100 * rap.min(), 0), 'da')} "
             f"{_art(_p(100 * rap.max(), 0), 'a')} dello spread"
             + (f": anche dove è positivo ({', '.join(pos)}) non arriva a pagarlo.\n" if pos else ".\n"))

    L.append("## 2. Trend: l'EA TrendPortfolio sui simboli del broker\n")
    if res["esclusi"]:
        L.append(f"Simboli: {', '.join(res['tutti'])}. Fuori: {', '.join(res['esclusi'])} (il file esportato è il CFD "
                 "sul future: ogni tre mesi, al cambio di contratto, il prezzo salta di circa l'1%).\n")
    L.append("Conto da 10.000 $, stessi parametri dell'EA (rischio 8% l'anno), ribilancio alle 16. Lotti veri = come "
             "l'EA: per difetto al passo del broker, niente sotto il lotto minimo. Lotti ideali = qualsiasi frazione, "
             "come un conto molto grande.\n")
    L.append(f"| Prova | {_d(inizio)}–2023 | 2024-2026 | Conto alla fine | Calo massimo | Mesi in guadagno |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for k in ("lordo", "senza_swap", "ideali", "veri", "costi2", "costi2_veri", "r4", "r4_veri", "r12", "r12_veri",
              "scelti", "scelti_veri"):
        r = b[k]
        L.append(f"| {r['nome']} | {_p(r['dev']['totale_pct'])} | {_p(r['test']['totale_pct'])} | "
                 f"{_n(r['tot']['fine_usd'])} $ | {_p(r['tot']['calo_max_pct'], 1)} | "
                 f"{_p(r['tot']['mesi_positivi_pct'], 0, False)} |")
    L.append("\n**Anno per anno:**\n")
    anni_tab = pd.DataFrame({b[k]["nome"]: b[k]["anni"] for k in ("lordo", "senza_swap", "ideali", "veri")})
    L.append("| Anno | " + " | ".join(anni_tab.columns) + " |")
    L.append("|---" + "|---:" * len(anni_tab.columns) + "|")
    for y, r in anni_tab.iterrows():
        nota = " (da metà marzo)" if y == inizio.year else (" (fino al 9/12)" if y == fine.year else "")
        L.append(f"| {y}{nota} | " + " | ".join(_p(v) for v in r) + " |")
    L.append("\n**Simbolo per simbolo** (lotti ideali, $ guadagnati o persi; swap già compresi):\n")
    L.append("| Simbolo | 2022-2023 | 2024-2026 | di cui swap | Giorni in posizione con 10.000 $ |")
    L.append("|---|---:|---:|---:|---:|")
    cd, ct = id_["contrib"].loc[:FINE_DEV].sum(), id_["contrib"].loc[INIZIO_TEST:].sum()
    for s in res["tutti"]:
        L.append(f"| {s} | {_n(cd[s], 0, True)} | {_n(ct[s], 0, True)} | {_n(id_['swap'][s], 0, True)} | "
                 f"{_p(ve['in_posizione'][s], 0, False)} |")
    L.append(f"| **Totale** | {_n(cd.sum(), 0, True)} | {_n(ct.sum(), 0, True)} | {_n(id_['swap'].sum(), 0, True)} | |")
    L.append("\n**Con più soldi sul conto** (lotti veri; prova aggiunta dopo, solo per capire, non per scegliere):\n")
    L.append("| Conto | In tutto | Calo massimo | Oro in posizione |\n|---|---:|---:|---:|")
    L.append(f"| 10.000 $ | {_p(ve['tot']['totale_pct'])} | {_p(ve['tot']['calo_max_pct'])} | "
             f"{_p(ve['in_posizione']['XAUUSD'], 0, False)} dei giorni |")
    for c, r in res["conti"].items():
        L.append(f"| {_n(c)} $ | {_p(r['tot']['totale_pct'])} | {_p(r['tot']['calo_max_pct'])} | "
                 f"{_p(r['in_posizione']['XAUUSD'], 0, False)} dei giorni |")
    L.append("\nCon conti più grandi l'EA apre tutte le posizioni giuste e il risultato si avvicina a quello con i "
             "lotti ideali. Con 10.000 $ va un po' meglio solo per caso: apre poche posizioni.\n")

    L.append("## 3. Cosa vuol dire\n")
    L.append("- Il target piccolo perde su tutti i simboli per lo stesso motivo dell'oro: si paga lo spread a ogni "
             "operazione e il prezzo non ha una tendenza a tornare indietro che lo ripaghi. Cambiare simbolo non "
             "aiuta.")
    L.append("- Il trend ha un piccolo vantaggio prima dei costi, ma su questo conto i costi per tenere aperte le "
             "posizioni (swap) se lo mangiano. Per tenerlo servono costi di mantenimento più bassi e un conto "
             "abbastanza grande per aprire le posizioni giuste.")
    L.append("- Nessuna delle due strade, così com'è, è un modo per guadagnare con questo conto.\n")

    L.append("## Regole e limiti\n")
    L.append("- Regole fissate prima dei test: vedi l'inizio di `research/simboli.py`.")
    L.append("- Dentro ogni barra da 1 minuto il percorso del prezzo è stimato come nel tester di MT5 (\"1 minute "
             "OHLC\"); le barre sono prezzi bid, lo spread si paga una volta per operazione.")
    L.append("- Spread: la media dei tick degli ultimi 5 giorni, ora per ora. Gli spread salvati nelle barre vecchie "
             "non si usano: fino al 2024 sulle valute sono molto più bassi di quelli che il conto paga oggi.")
    L.append("- Swap: quelli di oggi, usati per tutti gli anni. In passato erano diversi (per esempio con i tassi a "
             "zero nel 2021): è una stima.")
    L.append("- GER40: dati dal 10/01/2022 (il server non ne ha di più vecchi).")
    L.append("- Il trend parte il " + _d(inizio) + ": servono 250 + 60 giorni di storia.")
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------- grafico

BLU, ARANCIO, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"


def plot(res: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    tab = res["piccole"]
    x = tab[(tab.volte == VOLTE_T) & (tab.direzione == "casuale") & (tab.periodo == "test")].set_index("simbolo")
    x = x.reindex([s for s in SIMBOLI if s in x.index])
    x = x.iloc[np.argsort(x["servono_pct"] - x["vinte_pct"])[::-1]]
    fig = plt.figure(figsize=(13, 6.6))
    ax1 = fig.add_axes((0.075, 0.12, 0.33, 0.70))
    ax2 = fig.add_axes((0.50, 0.12, 0.40, 0.70))
    y = np.arange(len(x))
    for i, (s, r) in enumerate(x.iterrows()):
        ax1.plot([r["vinte_pct"], r["servono_pct"]], [i, i], color=GRID, lw=3, zorder=1, solid_capstyle="round")
    ax1.scatter(x["vinte_pct"], y, s=46, color=BLU, zorder=3, edgecolor="white", linewidth=1.5, label="Si vince")
    ax1.scatter(x["servono_pct"], y, s=46, color=INK, zorder=3, edgecolor="white", linewidth=1.5,
                label="Servirebbe per pareggiare")
    ax1.set_yticks(y, x.index)
    ax1.invert_yaxis()
    ax1.set_xlim(85.5, 96.5)
    ax1.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    r0 = x.iloc[0]
    ax1.annotate("si vince", (r0["vinte_pct"], 0), xytext=(0, 9), textcoords="offset points", ha="center",
                 fontsize=9, color=BLU)
    ax1.annotate("servirebbe", (r0["servono_pct"], 0), xytext=(0, 9), textcoords="offset points", ha="center",
                 fontsize=9, color=INK)
    ax1.legend(loc="lower right", frameon=False, fontsize=8.5, labelcolor=INK2)
    ax1.set_title("Target piccolo, 2024-2026: operazioni vinte", loc="left", fontsize=10.5, color=INK, pad=8)

    b = res["b"]
    linee = (("lordo", INK, "Prima di spread e swap (lotti ideali)"), ("ideali", BLU, "Con spread e swap (lotti ideali)"),
             ("veri", ARANCIO, "Con spread e swap, lotti veri dell'EA"))
    fine = {}
    for k, col, lab in linee:
        c = b[k]["curva"]
        ax2.plot(c.index, c.values, color=col, lw=2, label=lab, zorder=3)
        fine[k] = (c.index[-1], c.iloc[-1], col)
    ax2.axhline(CONTO, color=INK2, lw=1, ls="--", zorder=1)
    ys = sorted(fine.items(), key=lambda kv: kv[1][1])
    gap = 0.035 * (max(v[1] for v in fine.values()) - 8_000)
    pos, last = {}, -1e18
    for k, (t, v, col) in ys:
        pos[k] = max(v, last + gap)
        last = pos[k]
    for k, (t, v, col) in fine.items():
        ax2.annotate(f"{_n(v)} \\$", (t, pos[k]), xytext=(8, 0), textcoords="offset points", va="center",
                     fontsize=9, color=INK, annotation_clip=False)
    ax2.legend(loc="upper left", frameon=False, fontsize=8.5, labelcolor=INK2)
    ax2.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: _n(v)))
    ax2.set_title(f"Trend (EA TrendPortfolio, {len(res['tutti'])} simboli): conto da 10.000 \\$", loc="left",
                  fontsize=10.5, color=INK, pad=8)
    for a in (ax1, ax2):
        for sp in ("top", "right", "left"):
            a.spines[sp].set_visible(False)
        a.spines["bottom"].set_color(GRID)
        a.grid(axis="x" if a is ax1 else "y", color=GRID, lw=0.8)
        a.set_axisbelow(True)
        a.tick_params(colors=INK2, labelsize=9, length=0)
    fig.suptitle("16 simboli: il target piccolo non paga lo spread da nessuna parte; il trend, dopo gli swap, fa "
                 "circa zero", color=INK, fontsize=12.5, x=0.075, ha="left", y=0.965)
    fig.text(0.075, 0.045, "Dati del broker a 1 minuto, 2021-2026. Costi di oggi: spread medio dei tick ora per ora, "
             "swap del conto, nessuna commissione.\nTarget piccolo: 6 volte lo spread, stop a 8 volte il target, "
             "un'operazione ogni ora, direzione casuale.", color=INK2, fontsize=8.5, ha="left", va="top")
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main(g: dict | None = None, cache: Path | None = None) -> dict:
    g = g or prepara(cache)
    res = analyse(g)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "simboli.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "simboli.png")
    print((RESULTS / "simboli.md").read_text(encoding="utf-8"))
    return res


if __name__ == "__main__":
    c = os.environ.get("SIMBOLI_CACHE")
    main(cache=Path(c) if c else None)
