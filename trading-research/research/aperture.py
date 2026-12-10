"""Le aperture forti: un titolo americano che apre in forte calo recupera durante il giorno? (idea di un video)

L'idea, da un video: sui 16 titoli qui sotto, quando un titolo apre in calo di oltre il 4% rispetto alla chiusura del
giorno prima, in media durante il giorno recupera un po' (circa +0,4%); quando apre in rialzo di oltre il 4%, si
sgonfia (circa −0,4%). "Il mercato esagera al mattino e si corregge nel pomeriggio." Il video dice di aver guardato 3
anni di aperture. Dice anche che solo chi legge la notizia sa quale crollo rimbalzerà: quella parte qui non si può
provare, perché non c'è un archivio delle notizie com'erano al momento dell'apertura, e sceglierle dopo vorrebbe dire
sapere già com'è finita.

Dati: barre da 1 ora dei CFD del broker sui 16 titoli, salvate con lo script mt5/EsportaDati.mq5, con il file info
(sessioni e spread dei tick). Cartella indicata da MT5_AZIONI. Prima del 20/11/2018 il broker ha di solito una sola
barra al giorno.

REGOLE FISSATE IL 10/12/2026, PRIMA DI AVERE I PREZZI DEI TITOLI: l'esportazione non è ancora arrivata e nessun
prezzo dei titoli è stato guardato.

1. Titoli: AAPL, MSFT, NVDA, AMZN, GOOGL, META, TSLA, AMD, AVGO, NFLX, PLTR, MU, COIN, JPM, LLY, UNH (quelli del
   video). Sono scelti oggi: quasi tutti sono saliti molto e nessuno è fallito. Un risultato buono può essere troppo
   bello.

2. Orari. Il server del broker è 7 ore avanti a New York tutto l'anno: sull'S&P 500 già esportato la barra più
   agitata del mattino è quella delle 16 del server (9-10 di New York) anche nelle settimane in cui l'ora legale
   americana e quella europea non coincidono. La seduta di New York (9:30-16:00) sono le barre dalle 16 alle 22
   del server.
   - giorno = data di New York (ora del server − 7 ore); nei giorni con una sola barra (prima del 20/11/2018) la
     data è quella della barra;
   - apertura = primo prezzo della barra delle 9 di New York, che contiene l'apertura delle 9:30. Se il CFD si
     scambia anche prima delle 9:30, invece, il primo prezzo della barra delle 10: con le barre da 1 ora il prezzo
     delle 9:30 non si conosce. Si scambia prima se la sessione del broker di oggi comincia prima delle 16:30 del
     server, oppure se negli ultimi 20 giorni con le barre da 1 ora (oggi compreso) c'è una barra prima delle 9 di
     New York;
   - chiusura = ultimo prezzo dell'ultima barra del giorno fino a quella delle 15 di New York (nei giorni corti
     quella delle 12);
   - giorni con una sola barra: apertura e chiusura di quella barra;
   - chiusura di ieri = quella dell'ultimo giorno precedente con una chiusura, se è al massimo 5 giorni prima.

3. Segnale e operazioni
   - scarto = apertura / chiusura di ieri − 1;
   - scarto ≤ −4%: si compra all'apertura e si vende alla chiusura dello stesso giorno;
   - scarto ≥ +4%: si vende all'apertura e si ricompra alla chiusura;
   - niente posizioni di notte (niente swap), niente stop, niente target;
   - frazionamenti: se l'apertura è entro il 4% di 1/k o di k volte la chiusura di ieri (k intero da 2 a 50) e lo
     scarto supera il 30%, è un frazionamento delle azioni, non un'apertura: quel giorno non conta.

4. Costi
   - i prezzi delle barre sono bid: chi compra paga lo spread. Lo spread di oggi si prende in percentuale del prezzo
     di oggi, uguale per tutti gli anni (10 anni fa le azioni costavano molto meno: lo spread di oggi in dollari
     sarebbe troppo grande);
   - quando si entra: il 90° percentile dello spread dei tick nell'ora in cui si entra (i primi minuti sono i più
     cari); quando si esce: la mediana nell'ora delle 15 di New York. Senza tick in quell'ora: la mediana dello
     spread delle barre a quell'ora negli ultimi 250 giorni;
   - comprare: si paga lo spread dell'entrata; vendere allo scoperto: si paga quello dell'uscita;
   - commissione: 0 (il broker dice di non chiedere commissioni sui CFD delle azioni: il costo è nello spread).

5. Quanto si mette: ogni operazione vale il 25% del conto (lotti ideali); al massimo il 100% del conto in un giorno:
   con più di 4 operazioni nello stesso giorno, il 100% si divide in parti uguali. Conto da 10.000 $.

6. Periodi
   - "prima del video": dai primi dati al 31/12/2022. È la prova vera: il video è di quest'anno, i suoi 3 anni
     cadono nel 2023-2026 e questi anni non li ha guardati;
   - "anni del video": dal 1/1/2023 alla fine dei dati. Qui si controlla solo se i numeri del video tornano.

7. Prove (10, contano tutte per il DSR)
   - principale: soglia 4%, cali e rialzi;
   - solo i cali (si compra); solo i rialzi (si vende);
   - soglia 2%, 3%, 5%, 6%;
   - spread doppio; commissione di 0,02 $ per azione per lato (quella di altri broker);
   - entrata alle 10 di New York (primo prezzo della barra delle 10, scarto misurato a quel prezzo, solo i giorni
     con le barre da 1 ora): se i primi minuti costano troppo;
   - solo per confronto, non è una prova: comprare all'apertura e vendere alla chiusura tutti i giorni.

8. Giudizio
   - "funziona" se la prova principale, con i costi, guadagna in media per operazione in tutti e due i periodi e,
     prima del video, la probabilità che lo Sharpe vero sia positivo è almeno 95% (PSR sui rendimenti giornalieri
     del conto, giorni senza operazioni compresi);
   - con meno di 100 operazioni prima del video il giudizio è "non si può dire": troppo poche;
   - "i numeri del video tornano" se negli anni del video, prima dei costi, dopo i cali oltre il 4% il titolo sale
     in media dall'apertura alla chiusura e dopo i rialzi oltre il 4% scende.

    MT5_AZIONI=/percorso/dei/file python -m research.aperture
"""
from __future__ import annotations

import math
import os
from pathlib import Path

import numpy as np
import pandas as pd

from research.mt5data import leggi_info, leggi_simbolo, simboli_salvati
from research.simboli import _d, _n, _p, anni, misure
from validation.stats import deflated_sharpe, moments, probabilistic_sharpe, sharpe

RADICE = Path(__file__).resolve().parents[1]
RESULTS = RADICE / "results"

# ticker: nome della società come nei nomi dei file (maiuscole, senza spazi né simboli)
TITOLI = {
    "AAPL": "APPLE", "MSFT": "MICROSOFT", "NVDA": "NVIDIA", "AMZN": "AMAZON", "GOOGL": "ALPHABET", "META": "META",
    "TSLA": "TESLA", "AMD": "AMD", "AVGO": "BROADCOM", "NFLX": "NETFLIX", "PLTR": "PALANTIR", "MU": "MICRON",
    "COIN": "COINBASE", "JPM": "JPMORGAN", "LLY": "ELILILLY", "UNH": "UNITEDHEALTH",
}
ORE_SERVER_MENO_NY = 7
ORA_APERTURA, ORA_DIECI, ORA_ULTIMA = 9, 10, 15       # ore di New York delle barre usate
INIZIO_SEDUTA_SERVER = 16 * 60 + 30                   # 9:30 di New York in minuti del server
GIORNI_PRIMA = 20
MAX_BUCO_GIORNI = 5
SPLIT_SCARTO, SPLIT_TOLLERANZA = 0.30, 0.04
SPLIT_K = np.arange(2, 51)
SOGLIA = 0.04
QUOTA, MASSIMO = 0.25, 1.0
CONTO = 10_000.0
COMMISSIONE_PROVA = 0.02
FINE_PRIMA = "2022-12-31"
INIZIO_VIDEO = "2023-01-01"
MIN_OPERAZIONI = 100
VIDEO_CALI, VIDEO_RIALZI = 0.4, -0.4                   # % dall'apertura alla chiusura, secondo il video
FASCE = (-np.inf, -0.06, -0.04, -0.02, 0.0, 0.02, 0.04, 0.06, np.inf)

PROVE = (
    ("principale", "Soglia 4%, cali e rialzi", {}),
    ("cali", "Solo i cali oltre il 4%: si compra", {"lati": (1,)}),
    ("rialzi", "Solo i rialzi oltre il 4%: si vende", {"lati": (-1,)}),
    ("s2", "Soglia 2%", {"soglia": 0.02}),
    ("s3", "Soglia 3%", {"soglia": 0.03}),
    ("s5", "Soglia 5%", {"soglia": 0.05}),
    ("s6", "Soglia 6%", {"soglia": 0.06}),
    ("spread2", "Soglia 4%, spread doppio", {"spread_x": 2.0}),
    ("commissione", "Soglia 4%, commissione 0,02 $ per azione per lato", {"commissione": COMMISSIONE_PROVA}),
    ("dieci", "Soglia 4%, entrata alle 10 di New York", {"entrata": "apertura10"}),
)
PROVE_DSR = len(PROVE)


# ----------------------------------------------------------------------------- dati

def trova_file(nomi: list[str]) -> dict[str, str]:
    """Ticker -> file dei prezzi (punto 1): stesso nome, oppure uno comincia con l'altro (almeno 3 lettere)."""
    out = {}
    for tk, soc in TITOLI.items():
        uguali = [f for f in nomi if f in (tk, soc)]
        simili = [f for f in nomi if len(f) >= 3 and (f.startswith(soc) or soc.startswith(f))]
        scelti = uguali or simili
        if len(scelti) > 1:
            raise ValueError(f"{tk}: più file possibili {scelti}")
        if scelti:
            out[tk] = scelti[0]
    return out


def apre_prima(sessioni: pd.DataFrame | None, file: str) -> bool:
    """La sessione del broker di oggi comincia prima delle 9:30 di New York (punto 2)?"""
    if sessioni is None or sessioni.empty:
        return False
    s = sessioni[(sessioni["simbolo"] == file) & sessioni["giorno"].between(1, 5)]
    if s.empty:
        return False
    minuti = [int(h) * 60 + int(m) for h, m in (x.split(":")[:2] for x in s["da"])]
    return min(minuti) < INIZIO_SEDUTA_SERVER


def giornate(px: pd.DataFrame, sempre_prima: bool = False) -> pd.DataFrame:
    """Un giorno di New York per riga (punto 2): apertura, apertura delle 10, chiusura, se ha barre da 1 ora e se si
    scambia prima delle 9:30.

    px: barre da 1 ora con open e close, indice all'ora del server."""
    t = px.index
    giorno = t.normalize()
    quante = pd.Series(1, index=t).groupby(giorno).transform("size").to_numpy()
    multi = quante > 1
    giornaliera = (quante == 1) & ((giorno < giorno[multi].min()) if multi.any() else True)
    d = px[giornaliera]
    gg = pd.DataFrame({"apertura": d["open"].to_numpy(), "apertura10": np.nan, "chiusura": d["close"].to_numpy(),
                       "oraria": False, "prima": False}, index=giorno[giornaliera])
    h = px[~giornaliera]
    if h.empty:
        return gg
    ny = h.index - pd.Timedelta(hours=ORE_SERVER_MENO_NY)
    df = pd.DataFrame({"data": ny.normalize(), "ora": ny.hour, "open": h["open"].to_numpy(),
                       "close": h["close"].to_numpy()})
    seduta = df[(df["ora"] >= ORA_APERTURA) & (df["ora"] <= ORA_ULTIMA)]
    out = pd.DataFrame(index=pd.DatetimeIndex(sorted(seduta["data"].unique())))
    out["apertura9"] = df[df["ora"] == ORA_APERTURA].groupby("data")["open"].first()
    out["apertura10"] = df[df["ora"] == ORA_DIECI].groupby("data")["open"].first()
    out["chiusura"] = seduta.groupby("data")["close"].last()
    giorni_ora = pd.DatetimeIndex(sorted(df["data"].unique()))
    presto = df[df["ora"] < ORA_APERTURA].groupby("data").size().reindex(giorni_ora, fill_value=0) > 0
    recente = presto.astype(float).rolling(GIORNI_PRIMA, min_periods=1).max() > 0
    out["prima"] = np.full(len(out), True) if sempre_prima else recente.reindex(out.index).fillna(False).to_numpy(bool)
    out["apertura"] = np.where(out["prima"], out["apertura10"], out["apertura9"])
    out["oraria"] = True
    out = out.drop(columns="apertura9")
    tutte = pd.concat([gg, out[gg.columns]]).sort_index()
    return tutte[~tutte.index.duplicated(keep="last")]


def frazionamento(scarto: np.ndarray) -> np.ndarray:
    """Punto 3: l'apertura è un multiplo (1/k o k) della chiusura di ieri e lo scarto supera il 30%."""
    r = 1.0 + np.asarray(scarto, float)[:, None]
    vicino = (np.abs(r * SPLIT_K - 1) <= SPLIT_TOLLERANZA) | (np.abs(r / SPLIT_K - 1) <= SPLIT_TOLLERANZA)
    return vicino.any(axis=1) & (np.abs(r[:, 0] - 1) > SPLIT_SCARTO)


def scarti(g: pd.DataFrame, entrata: str = "apertura") -> pd.DataFrame:
    """Giorni con la chiusura, con la chiusura di ieri e lo scarto all'entrata (punti 2-3); senza frazionamenti."""
    s = g[np.isfinite(g["chiusura"].to_numpy(float))].copy()
    vicino = s.index.to_series().diff().dt.days.to_numpy() <= MAX_BUCO_GIORNI
    s["ieri"] = np.where(vicino, s["chiusura"].shift(1), np.nan)
    s["entrata"] = s[entrata].astype(float)
    s["scarto"] = s["entrata"] / s["ieri"] - 1
    fr = frazionamento(s["scarto"].fillna(0.0).to_numpy())
    s["frazionamento"] = fr
    s.loc[fr, "scarto"] = np.nan
    return s


def spread_ora(info: dict, file: str, px: pd.DataFrame, ora_server: int, colonna: str, point: float) -> float:
    """Spread in prezzo all'ora del server (punto 4): dai tick, altrimenti dalle barre degli ultimi 250 giorni."""
    st = info.get("spread_tick")
    if st is not None and not st.empty and colonna in st.columns:
        r = st[(st["simbolo"] == file) & (st["ora"] == ora_server)]
        if not r.empty and np.isfinite(r[colonna].iloc[0]) and r[colonna].iloc[0] > 0:
            return float(r[colonna].iloc[0]) * point
    b = px[px.index.hour == ora_server]["spread_px"]
    b = b.iloc[-250:]
    if len(b) and np.isfinite(b.median()) and b.median() > 0:
        return float(b.median())
    return float(px["spread_px"].median())


def costi_di(info: dict, file: str, px: pd.DataFrame, point: float) -> dict:
    """Spread di oggi in frazione del prezzo di oggi (punto 4)."""
    sim = info.get("simboli")
    riga = sim[sim["nostro"] == file] if sim is not None and "nostro" in sim.columns else None
    prezzo = float(riga["bid"].iloc[0]) if riga is not None and not riga.empty and "bid" in riga.columns else np.nan
    if not (np.isfinite(prezzo) and prezzo > 0):
        prezzo = float(px["close"].iloc[-1])
    s = ORE_SERVER_MENO_NY
    return {"apertura9": spread_ora(info, file, px, ORA_APERTURA + s, "p90", point) / prezzo,
            "apertura10": spread_ora(info, file, px, ORA_DIECI + s, "p90", point) / prezzo,
            "chiusura": spread_ora(info, file, px, ORA_ULTIMA + s, "mediana", point) / prezzo,
            "prezzo": prezzo}


def carica(cartella: str | Path) -> dict:
    """Legge i prezzi e i costi dei titoli trovati nella cartella."""
    cartella = Path(cartella)
    info = leggi_info(cartella)
    file = trova_file(simboli_salvati(cartella, "H1"))
    giorni, costi, note = {}, {}, {}
    for tk, f in file.items():
        serie = leggi_simbolo(cartella, f, "H1")
        px = serie.prezzi()
        sempre = apre_prima(info.get("sessioni"), f)
        g = giornate(px, sempre)
        giorni[tk], costi[tk] = g, costi_di(info, f, px, serie.point)
        orarie = g[g["oraria"]]
        note[tk] = {"dal": g.index[0], "orarie_dal": orarie.index[0] if len(orarie) else None,
                    "prima": bool(orarie["prima"].mean() > 0.5) if len(orarie) else False}
    return {"giorni": giorni, "costi": costi, "note": note, "mancanti": [tk for tk in TITOLI if tk not in file]}


# ----------------------------------------------------------------------------- operazioni e conto

COLONNE_OP = ("titolo", "data", "scarto", "lato", "lordo", "netto", "mossa", "oraria")


def operazioni(giorni: dict[str, pd.DataFrame], costi: dict[str, dict], soglia: float = SOGLIA,
               lati: tuple = (1, -1), entrata: str = "apertura", spread_x: float = 1.0,
               commissione: float = 0.0) -> pd.DataFrame:
    """Le operazioni del giorno (punti 3-4). lordo/netto: rendimento dell'operazione; mossa: chiusura/entrata − 1."""
    righe = []
    for tk, g in giorni.items():
        s = scarti(g, entrata)
        c = costi[tk]
        for lato in lati:
            sel = (s["scarto"] <= -soglia) if lato > 0 else (s["scarto"] >= soglia)
            x = s[sel.to_numpy() & np.isfinite(s["chiusura"].to_numpy(float))]
            if x.empty:
                continue
            e, u = x["entrata"].to_numpy(float), x["chiusura"].to_numpy(float)
            dieci = (entrata == "apertura10") | x["prima"].to_numpy(bool)
            if lato > 0:
                sp = np.where(dieci, c["apertura10"], c["apertura9"]) * spread_x
                netto = u / (e * (1 + sp)) - 1
            else:
                netto = 1 - u * (1 + c["chiusura"] * spread_x) / e
            netto = netto - 2 * commissione / c["prezzo"]
            righe.append(pd.DataFrame({"titolo": tk, "data": x.index, "scarto": x["scarto"].to_numpy(),
                                       "lato": lato, "lordo": lato * (u / e - 1), "netto": netto,
                                       "mossa": u / e - 1, "oraria": x["oraria"].to_numpy(bool)}))
    if not righe:
        return pd.DataFrame({k: [] for k in COLONNE_OP})
    return pd.concat(righe, ignore_index=True).sort_values(["data", "titolo"], ignore_index=True)


def calendario(giorni: dict[str, pd.DataFrame]) -> pd.DatetimeIndex:
    tutti = set()
    for g in giorni.values():
        tutti |= set(g.index[np.isfinite(g["chiusura"].to_numpy(float))])
    cal = pd.DatetimeIndex(sorted(tutti))
    return cal[cal.dayofweek < 5]


def curva(ops: pd.DataFrame, cal: pd.DatetimeIndex, quota: float = QUOTA, massimo: float = MASSIMO,
          conto: float = CONTO) -> pd.Series:
    """Conto giorno per giorno (punto 5), dal giorno prima del primo."""
    r = pd.Series(0.0, index=cal)
    if len(ops):
        n = ops.groupby("data")["netto"].transform("size").to_numpy()
        w = np.minimum(quota, massimo / n)
        r = (ops["netto"] * w).groupby(ops["data"]).sum().reindex(cal, fill_value=0.0)
    c = conto * (1 + r).cumprod()
    return pd.concat([pd.Series([conto], index=[cal[0] - pd.Timedelta(days=1)]), c])


def _periodo(df: pd.DataFrame, chiave: str = "data") -> dict[str, pd.DataFrame]:
    t = pd.to_datetime(df[chiave])
    return {"prima": df[t <= pd.Timestamp(FINE_PRIMA)], "video": df[t >= pd.Timestamp(INIZIO_VIDEO)]}


def _media(x) -> float:
    x = np.asarray(x, float)
    return float(x.mean()) if x.size else float("nan")


def _intervallo(x) -> tuple[float, float]:
    x = np.asarray(x, float)
    if x.size < 2:
        return float("nan"), float("nan")
    m, e = x.mean(), 1.96 * x.std(ddof=1) / math.sqrt(x.size)
    return float(m - e), float(m + e)


def valuta(ops: pd.DataFrame, cal: pd.DatetimeIndex) -> dict:
    c = curva(ops, cal)
    out = {"ops": ops, "curva": c, "anni": anni(c), "tot": misure(c)}
    for nome, o in _periodo(ops).items():
        out[nome] = {"n": len(o), "netto": 100 * _media(o["netto"]), "lordo": 100 * _media(o["lordo"]),
                     "positive": 100 * _media(o["netto"] > 0) if len(o) else float("nan")}
    giorni_prima = c.loc[:FINE_PRIMA]
    out["prima"]["conto"] = misure(c, None, FINE_PRIMA) if len(giorni_prima) > 2 else None
    out["video"]["conto"] = misure(c, INIZIO_VIDEO, None) if len(c.loc[INIZIO_VIDEO:]) > 2 else None
    r = giorni_prima.pct_change().dropna().to_numpy()
    if r.size > 2 and r.std() > 0:
        sr = sharpe(r)
        sk, ku = moments(r)
        out.update(sharpe_prima=sr * math.sqrt(252), psr_prima=probabilistic_sharpe(sr, r.size, sk, ku),
                   dsr_prima=deflated_sharpe(sr, r.size, PROVE_DSR, sk, ku)[0])
    else:
        out.update(sharpe_prima=float("nan"), psr_prima=float("nan"), dsr_prima=float("nan"))
    return out


def tutti_i_giorni(giorni: dict[str, pd.DataFrame]) -> dict:
    """Solo per confronto: comprare all'apertura e vendere alla chiusura tutti i giorni (prima dei costi)."""
    righe = [pd.DataFrame({"data": s.index, "mossa": (s["chiusura"] / s["entrata"] - 1).to_numpy()})
             for s in (scarti(g) for g in giorni.values())]
    df = pd.concat(righe, ignore_index=True).dropna()
    return {k: {"n": len(o), "media": 100 * _media(o["mossa"])} for k, o in _periodo(df).items()}


def fasce(giorni: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Mossa media dall'apertura alla chiusura per fascia di scarto all'apertura, nei due periodi."""
    righe = []
    for g in giorni.values():
        s = scarti(g).dropna(subset=["scarto", "entrata"])
        righe.append(pd.DataFrame({"data": s.index, "scarto": s["scarto"].to_numpy(),
                                   "mossa": (s["chiusura"] / s["entrata"] - 1).to_numpy()}))
    df = pd.concat(righe, ignore_index=True)
    df["fascia"] = pd.cut(df["scarto"], FASCE, labels=False)
    out = []
    for per, o in _periodo(df).items():
        for k in range(len(FASCE) - 1):
            x = o.loc[o["fascia"] == k, "mossa"].to_numpy()
            basso, alto = _intervallo(100 * x)
            out.append({"periodo": per, "fascia": k, "n": x.size, "media": 100 * _media(x), "basso": basso,
                        "alto": alto})
    return pd.DataFrame(out)


def analyse(dati: dict) -> dict:
    giorni, costi = dati["giorni"], dati["costi"]
    cal = calendario(giorni)
    b = {k: {"nome": nome, **valuta(operazioni(giorni, costi, **kw), cal)} for k, nome, kw in PROVE}
    pr = b["principale"]
    video = {}
    for per, o in _periodo(pr["ops"]).items():
        cali, rialzi = o[o["lato"] > 0]["mossa"], o[o["lato"] < 0]["mossa"]
        video[per] = {"cali_n": len(cali), "cali": 100 * _media(cali), "cali_int": _intervallo(100 * cali),
                      "rialzi_n": len(rialzi), "rialzi": 100 * _media(rialzi),
                      "rialzi_int": _intervallo(100 * rialzi)}
    n_prima = pr["prima"]["n"]
    giudizio = {
        "non_si_puo_dire": bool(n_prima < MIN_OPERAZIONI),
        "funziona": bool(n_prima >= MIN_OPERAZIONI and pr["prima"]["netto"] > 0 and pr["video"]["netto"] > 0
                         and pr["psr_prima"] >= 0.95),
        "video_torna": bool(video["video"]["cali"] > 0 and video["video"]["rialzi"] < 0),
    }
    spread = {k: float(np.mean([c[k] for c in costi.values()])) for k in ("apertura9", "apertura10", "chiusura")}
    return {"b": b, "video": video, "giudizio": giudizio, "tutti": tutti_i_giorni(giorni), "fasce": fasce(giorni),
            "note": dati["note"], "mancanti": dati["mancanti"], "spread": spread, "cal": cal}


# ----------------------------------------------------------------------------- testo

def _pp(x: float, dec: int = 2) -> str:
    return "–" if x is None or not np.isfinite(x) else _p(x, dec)


def _prob(x: float) -> str:
    return "–" if x is None or not np.isfinite(x) else _p(100 * x, 0, False)


def _int(t: tuple[float, float]) -> str:
    return "–" if not np.isfinite(t[0]) else f"tra {_p(t[0], 2)} e {_p(t[1], 2)}"


def report(res: dict) -> str:
    b, g, v, note = res["b"], res["giudizio"], res["video"], res["note"]
    pr = b["principale"]
    c = pr["curva"]
    inizio = c.index[1]
    L = ["# Le aperture forti: dopo un forte calo all'apertura il titolo recupera? (16 titoli americani)\n",
         "L'idea viene da un video: sui 16 titoli, quando uno apre in calo di oltre il 4% rispetto alla chiusura di "
         "ieri, durante il giorno recupera in media circa +0,4%; quando apre in rialzo di oltre il 4%, scende in media "
         "circa −0,4%. Qui si compra all'apertura dopo i cali e si vende allo scoperto dopo i rialzi, e si chiude "
         "alla chiusura dello stesso giorno, con i prezzi e gli spread veri dei CFD del broker. Regole fissate prima "
         "di avere i dati: inizio di `research/aperture.py`.\n",
         "## In breve\n"]
    if g["non_si_puo_dire"]:
        L.append(f"- **Non si può dire:** prima del 2023 (gli anni che il video non ha guardato) ci sono solo "
                 f"{pr['prima']['n']} operazioni: ne servono almeno {MIN_OPERAZIONI}.")
    elif g["funziona"]:
        L.append("- **La regola funziona secondo il criterio deciso prima.**")
    else:
        L.append("- **La regola non funziona secondo il criterio deciso prima.**")
    if inizio > pd.Timestamp(FINE_PRIMA):
        L.append("- **Prima del 2023 il broker non ha i prezzi:** la prova vera, sugli anni che il video non ha "
                 "guardato, non si può fare.")
    else:
        L.append(f"- **Prima del video (dal {_d(inizio)} al 2022):** {pr['prima']['n']} aperture oltre ±4%. Con i "
                 f"costi, in media {_pp(pr['prima']['netto'])} per operazione (prima dei costi "
                 f"{_pp(pr['prima']['lordo'])}). Probabilità che il guadagno non sia fortuna: "
                 f"{_prob(pr['psr_prima'])} (serve almeno 95%).")
    L.append(f"- **Negli anni del video (dal 2023):** {pr['video']['n']} aperture oltre ±4%. Con i costi, in media "
             f"{_pp(pr['video']['netto'])} per operazione (prima dei costi {_pp(pr['video']['lordo'])}).")
    vv = v["video"]
    L.append(f"- **I numeri del video {'tornano' if g['video_torna'] else 'non tornano'}:** dal 2023, dopo i cali "
             f"oltre il 4% il titolo fa in media {_pp(vv['cali'])} dall'apertura alla chiusura (il video dice "
             f"{_pp(VIDEO_CALI, 1)}), dopo i rialzi oltre il 4% {_pp(vv['rialzi'])} (il video dice "
             f"{_pp(VIDEO_RIALZI, 1)}).")
    L.append(f"- **10.000 $ dal {_d(inizio)}:** {_n(pr['tot']['fine_usd'])} $, con il 25% del conto per operazione. "
             f"Calo massimo {_p(abs(pr['tot']['calo_max_pct']), 0, False)} dal punto più alto.")
    L.append("- **La parte sulle notizie non si può provare:** non c'è un archivio delle notizie com'erano "
             "all'apertura, e sceglierle dopo vorrebbe dire sapere già com'è finita.")

    L.append("\n## Cosa dice il video\n")
    L.append("Quanto si muove in media il titolo dall'apertura alla chiusura dopo un'apertura oltre ±4%, prima dei "
             "costi. L'intervallo è quello in cui la media vera sta con probabilità 95%.\n")
    L.append("| Periodo | Cali oltre il 4% | Media | Intervallo | Rialzi oltre il 4% | Media | Intervallo |")
    L.append("|---|---:|---:|---|---:|---:|---|")
    for per, nome in (("prima", "Prima del video (fino al 2022)"), ("video", "Anni del video (dal 2023)")):
        x = v[per]
        L.append(f"| {nome} | {x['cali_n']} | {_pp(x['cali'])} | {_int(x['cali_int'])} | {x['rialzi_n']} | "
                 f"{_pp(x['rialzi'])} | {_int(x['rialzi_int'])} |")
    L.append(f"| Il video | | {_pp(VIDEO_CALI, 1)} | | | {_pp(VIDEO_RIALZI, 1)} | |")
    t = res["tutti"]
    L.append(f"\nPer confronto, tutti i giorni (comprare all'apertura e vendere alla chiusura): in media "
             f"{_pp(t['prima']['media'])} prima del video e {_pp(t['video']['media'])} dal 2023.")

    L.append("\n## Tutte le prove\n")
    L.append("Con i costi. \"Probabilità\" = probabilità che il guadagno prima del video non sia fortuna (PSR sul "
             "conto giorno per giorno).\n")
    L.append("| Prova | Operazioni fino al 2022 | Media per operazione | Operazioni dal 2023 | Media per operazione "
             "| Probabilità |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for k, _, _ in PROVE:
        x = b[k]
        L.append(f"| {x['nome']} | {x['prima']['n']} | {_pp(x['prima']['netto'])} | {x['video']['n']} | "
                 f"{_pp(x['video']['netto'])} | {_prob(x['psr_prima'])} |")
    L.append(f"\nSharpe prima del video della prova principale: {_n(pr['sharpe_prima'], 2)}; probabilità "
             f"\"sgonfiata\" per le {PROVE_DSR} prove (DSR): {_prob(pr['dsr_prima'])}.")

    L.append("\n## Anno per anno (prova principale)\n")
    L.append("| Anno | Operazioni | Media per operazione, con i costi | Conto |")
    L.append("|---|---:|---:|---:|")
    o = pr["ops"]
    anno_op = pd.to_datetime(o["data"]).dt.year if len(o) else pd.Series(dtype=int)
    for a, r in pr["anni"].items():
        x = o[anno_op == a]
        L.append(f"| {a} | {len(x)} | {_pp(100 * _media(x['netto']))} | {_pp(r, 1)} |")

    L.append("\n## Titolo per titolo (prova principale)\n")
    L.append("| Titolo | Dati dal | Barre da 1 ora dal | Entrata | Cali | Rialzi | Media per operazione, con i costi |")
    L.append("|---|---|---|---|---:|---:|---:|")
    for tk in TITOLI:
        if tk not in note:
            continue
        n = note[tk]
        x = o[o["titolo"] == tk]
        L.append(f"| {tk} | {_d(n['dal'])} | {_d(n['orarie_dal']) if n['orarie_dal'] is not None else '–'} | "
                 f"{'alle 10' if n['prima'] else 'alle 9:30'} | {int((x['lato'] > 0).sum())} | "
                 f"{int((x['lato'] < 0).sum())} | {_pp(100 * _media(x['netto']))} |")
    if res["mancanti"]:
        L.append(f"\nMancano: {', '.join(res['mancanti'])} (nessun file dei prezzi).")

    sp = res["spread"]
    L.append("\n## Regole e limiti\n")
    L.append("- Regole fissate prima di avere i dati: vedi l'inizio di `research/aperture.py`.")
    L.append(f"- Spread di oggi, in media sui titoli: {_p(100 * sp['apertura9'], 3, False)} del prezzo quando si "
             f"entra all'apertura, {_p(100 * sp['chiusura'], 3, False)} alla chiusura. Uguale per tutti gli anni.")
    L.append("- Entrata \"alle 10\": il CFD si scambia anche prima delle 9:30, e con le barre da 1 ora il prezzo delle "
             "9:30 non si conosce.")
    L.append("- I 16 titoli sono scelti oggi: quasi tutti sono saliti molto e nessuno è fallito.")
    L.append("- Prima del 20/11/2018 il broker ha una sola barra al giorno: apertura e chiusura sono quelle della "
             "barra del giorno.")
    L.append("- Lotti ideali: ogni operazione vale il 25% del conto, al massimo il 100% in un giorno.")
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------- grafico

BLU, ARANCIO, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
NOMI_FASCE = ("sotto −6%", "da −6% a −4%", "da −4% a −2%", "da −2% a 0", "da 0 a +2%", "da +2% a +4%",
              "da +4% a +6%", "sopra +6%")


def plot(res: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates
    import matplotlib.pyplot as plt
    import matplotlib.ticker

    fig = plt.figure(figsize=(13, 6.6))
    ax1 = fig.add_axes((0.065, 0.22, 0.47, 0.60))
    ax2 = fig.add_axes((0.62, 0.22, 0.34, 0.60))
    f = res["fasce"]
    x = np.arange(len(NOMI_FASCE))
    larg = 0.38
    serie = (("prima", BLU, "Fino al 2022"), ("video", ARANCIO, "Dal 2023 (anni del video)"))
    for i, (per, col, lab) in enumerate(serie):
        d = f[f["periodo"] == per].sort_values("fascia")
        m = d["media"].to_numpy()
        err = np.vstack([m - d["basso"].to_numpy(), d["alto"].to_numpy() - m])
        ax1.bar(x + (i - 0.5) * larg, m, larg * 0.92, color=col, label=lab, zorder=2)
        ax1.errorbar(x + (i - 0.5) * larg, m, yerr=np.nan_to_num(err), fmt="none", ecolor=INK2, elinewidth=0.9,
                     capsize=2, zorder=3)
    ax1.axhline(0, color=INK2, lw=0.9, zorder=1)
    ax1.set_xticks(x)
    ax1.set_xticklabels(NOMI_FASCE, rotation=30, ha="right", fontsize=8.5)
    ax1.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: _p(v, 1, False)))
    ax1.legend(loc="upper right", frameon=False, fontsize=9, labelcolor=INK2)
    ax1.set_title("Dall'apertura alla chiusura, per scarto all'apertura (media, prima dei costi)", loc="left",
                  fontsize=10.5, color=INK, pad=8)
    c = res["b"]["principale"]["curva"]
    ax2.plot(c.index, c.values, color=BLU, lw=1.6)
    ax2.axhline(CONTO, color=INK2, lw=1, ls="--", zorder=1)
    ax2.axvline(pd.Timestamp(INIZIO_VIDEO), color=INK2, lw=0.8, ls=":")
    ax2.annotate(f"{_n(float(c.iloc[-1]))} \\$", (c.index[-1], float(c.iloc[-1])), xytext=(4, 0),
                 textcoords="offset points", va="center", fontsize=9, color=INK, annotation_clip=False)
    ax2.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: _n(v)))
    ax2.set_title("10.000 \\$ con la regola (soglia 4%, costi veri)", loc="left", fontsize=10.5, color=INK, pad=8)
    anni_tot = max((c.index[-1] - c.index[0]).days / 365.25, 1.0)
    passo = next((p for p in (1, 2, 3, 4, 5, 10) if anni_tot / p <= 6), 20)
    ax2.xaxis.set_major_locator(matplotlib.dates.YearLocator(passo))
    ax2.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%Y"))
    ax2.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    for a in (ax1, ax2):
        for s in ("top", "right", "left"):
            a.spines[s].set_visible(False)
        a.spines["bottom"].set_color(GRID)
        a.grid(axis="y", color=GRID, lw=0.8)
        a.set_axisbelow(True)
        a.tick_params(which="both", colors=INK2, labelsize=9, length=0)
    v = res["video"]["video"]
    fig.suptitle(f"Aperture oltre ±4% sui 16 titoli: dal 2023 dopo i cali {_pp(v['cali'])}, dopo i rialzi "
                 f"{_pp(v['rialzi'])} (il video: +0,4% e −0,4%)", color=INK, fontsize=12.5, x=0.065, ha="left",
                 y=0.965)
    fig.text(0.065, 0.045, "Prezzi dei CFD del broker. Le barre sottili: dove sta la media vera con probabilità 95%."
             "\nLa linea a puntini: inizio degli anni del video.", color=INK2, fontsize=8.5, ha="left", va="top")
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main(cartella: str | Path | None = None) -> dict:
    cartella = cartella or os.environ.get("MT5_AZIONI")
    if not cartella:
        raise SystemExit("Indica la cartella dei file: MT5_AZIONI=/percorso python -m research.aperture")
    res = analyse(carica(cartella))
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "aperture.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "aperture.png")
    print((RESULTS / "aperture.md").read_text(encoding="utf-8"))
    return res


if __name__ == "__main__":
    main()
