"""Il paniere: tutte le idee che reggono sullo stesso conto, e i modi di gestire il rischio.

Le idee vengono dagli studi precedenti (nessuna idea nuova, nessuna scelta nuova):
- le idee di più giorni che reggono con gli swap del passato (research/giorni.py, punto G): 9;
- l'idea dentro la giornata confermata su 20 anni (research/fabbrica.py): USDJPY, buy alla rottura del massimo della
  notte asiatica (le 2 varianti confermate: fascia 01-10 e fascia 01-09).

Già visto prima di scrivere queste regole (una prova veloce): il paniere con rischio fisso, con e senza i pesi del
punto B. Il resto è fissato PRIMA di guardare i risultati.

A. Operazioni 2007-2026 come negli studi di origine: spread di oggi, swap del passato, le uscite delle varianti scelte.
B. Pesi: le idee con gli R mensili correlati oltre 0,5 fanno un gruppo; un'idea in un gruppo di n rischia 1/n.
C. Gestioni, con rischio a operazione dell'1, 2, 3, 4 e 5% del conto all'ingresso (interesse composto, leva massima
   1:1000, partenza 100 €):
   1. base: rischio fisso;
   2. tetto: il rischio di tutte le operazioni aperte non supera 3 volte quello di un'operazione; un'operazione nuova
      si apre solo per la parte che ci sta;
   3. freno: rischio a metà quando il conto è più del 25% sotto il suo massimo, di nuovo pieno al nuovo massimo.
D. Prove di resistenza:
   1. metà del vantaggio (con le tre gestioni): a ogni operazione si toglie metà del guadagno medio (in R) della sua
      idea nel 2007-2026;
   2. lotto minimo, partendo con 100 € (gestione base): conto standard (lotto minimo e passo dal file info del
      broker, 0,01 lotti = 1.000 unità) e conto cent (lotti 100 volte più piccoli). Il lotto si arrotonda per
      difetto al passo; se il rischio voluto è sotto quello del lotto minimo si apre il lotto minimo (rischio più
      alto). Il profitto è cambiato in euro con EURUSD (e la coppia stessa) del momento.
E. Misure, sul conto da 100 € in ordine vero (2007-2026, e solo 2018-2026): conto finale, calo massimo, anno tipico
   (mediana degli anni), anno peggiore, anni in perdita; partenze vere: 100 € il 1° gennaio di ogni anno e il conto
   5 anni dopo (mediana, peggiore, conti azzerati); percorsi di 15 anni fatti con gli anni del conto vero estratti a
   caso (2.000) e anni per arrivare al conto che rende 2.000 € al mese, come giorni.py punto F (non per il lotto
   minimo, che dipende dalla grandezza del conto).

Aggiunto dopo gli studi research/ore.py e research/giorni_b.py, PRIMA di provare il paniere che ne viene:
F. Il paniere grande: le 11 idee sopra, poi le idee che reggono nello studio delle ore (research/ore.py, la prova
   corretta: 16) e quelle che reggono nello studio dei mercati con una barra al giorno (research/giorni_b.py: 8), in
   quest'ordine e con le operazioni degli studi di origine (le idee della parte B delle ore solo dal 2019). Tutto come
   nei punti A-E (pesi, gestioni, prove, misure), con queste differenze:
   1. rischio a operazione dello 0,25, 0,5, 1, 1,5, 2 e 3% (le operazioni sono molte di più: l'1-5% di prima è
      troppo); le curve del conto con lo 0,5, l'1 e il 2%, gli anni uno per uno con l'1%;
   2. gli anni di verifica sono quelli di ogni idea: dal 2018, ma dal 2023 per le idee della parte B delle ore, che
      sono state scelte sul 2019-2022;
   3. lotto minimo: i mercati in yen (Nikkei, GBPJPY) passano in euro con USDJPY ed EURUSD del momento;
   4. confronto con il paniere delle 11 idee, con gli stessi rischi (rischio fisso, tutti gli anni e solo quelli di
      verifica).

Aggiunto DOPO aver visto i risultati del punto F (il conto cresce moltissimo, e quasi tutto il guadagno viene da
migliaia di operazioni dentro la giornata con un vantaggio piccolo, che dipende da cosa succede dentro le barre da 1
ora e dai costi; può solo peggiorare i numeri):
G. Il paniere prudente: le stesse idee, nello stesso ordine e con gli stessi pesi del punto F, con le operazioni
   rifatte così:
   1. da pessimisti: in ogni barra con l'operazione aperta, se lo stop è tra il minimo e il massimo si esce allo
      stop (come research/ore.py punto D3; le idee di research/giorni_b.py sono già fatte così);
   2. chi vende paga lo spread dell'uscita (research/ore.py punto G);
   3. costi doppi: spread doppio e, per le idee di più giorni, swap a sfavore doppio (come una scivolata di uno spread
      in più a ogni operazione).
   Stesse gestioni e misure; anche solo negli anni di verifica e con metà del guadagno (punto D1, con le medie del
   paniere prudente).
   4. Quale prova sulle barre da 1 ora è più vicina al vero: dove ci sono le barre da 1 minuto (USDJPY, oro e Nikkei,
      dal 2021, gli stessi prezzi delle barre da 1 ora), le idee delle ore rifatte sulle barre da 1 minuto con gli
      stessi costi (lo spread di oggi dell'ora delle barre da 1 ora, una volta sola); per ogni idea la media degli R
      del 2021-2026 sulle barre da 1 minuto, sulle barre da 1 ora come nello studio e da pessimisti.
   5. Aggiunto dopo il punto 4 (sulle barre da 1 minuto le idee delle ore guadagnano quasi come nello studio: la prova
      da pessimisti è troppo severa): il paniere con i costi doppi, cioè le operazioni del punto F con i costi doppi
      del punto 3 (senza il punto 1). È la stima che uso per le conclusioni; il paniere prudente resta come caso
      peggiore. Stesse gestioni e misure, anche solo negli anni di verifica e con metà del guadagno.
H. Solo una descrizione (aggiunta dopo, non cambia nessun numero): da dove viene il guadagno del paniere con i costi
   doppi, mercato per mercato (R per il peso dell'idea), e quanto negli anni in cui quel mercato è salito o sceso.

    MT5_H1=/cartella/1h MT5_DATI=/cartella/1m FABBRICA_CACHE=/cartella/lavoro python -m research.portafoglio [grande]

FABBRICA_CACHE deve contenere i risultati di research.fabbrica (analisi.pkl) e di research.giorni
(giorni_analisi.pkl); per il paniere grande anche quelli di research.ore (ore_analisi.pkl) e di research.giorni_b
(giorni_b_analisi.pkl).
"""
from __future__ import annotations

import math
import os
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from research import fabbrica as fb
from research import giorni as gi

RADICE = Path(__file__).resolve().parents[1]
RESULTS = RADICE / "results"
SOGLIA_GRUPPO = 0.5
RISCHI = (0.01, 0.02, 0.03, 0.04, 0.05)
TETTO = 3.0
FRENO = 0.5
SOGLIA_FRENO = 0.25
ANNI_PARTENZA = 5
CENT = 100.0                    # il conto cent ha lotti 100 volte più piccoli
PRIMO_VERIFICA = 2018
GESTIONI = {"base": (0.0, 1.0), "tetto": (TETTO, 1.0), "freno": (0.0, FRENO)}   # (tetto, freno)
NOMI_GESTIONI = {"base": "rischio fisso", "tetto": "tetto al rischio aperto (3 operazioni)",
                 "freno": "freno (metà rischio sotto il 25% dal massimo)"}
CHIAVI = ("giorno", "anno", "t_in", "t_out", "R", "R2", "E", "sl")
PER_OPERAZIONE = CHIAVI + ("idea", "w", "rmin")
RISCHI_GRANDE = (0.0025, 0.005, 0.01, 0.015, 0.02, 0.03)       # punto F1
CURVE_GRANDE = (0.005, 0.01, 0.02)
RIF_GRANDE = 0.01
TETTO_GRAFICO = 1e12
STUDI = {"giorni": "più giorni, valute", "fabbrica": "dentro la giornata, barre da 1 minuto",
         "ore": "dentro la giornata, barre da 1 ora", "giorni_b": "più giorni, indici, oro e petrolio"}


# ----------------------------------------------------------------------------- idee e pesi

def costi_doppi(op: dict) -> dict:
    """Punto G3: R con i costi doppi (R2 degli studi di origine)."""
    return {**op, "R": op["R2"]}


def idee(cache: Path, d_h1: Path, d_m1: Path | None = None, prudente: bool = False) -> list[dict]:
    """Le idee del paniere: [{nome, simbolo, spec, op}], con op come in giorni.esegui. `prudente`: punto G."""
    pub = gi.nomi_pubblici(d_h1)
    out = []
    ga = pickle.load(open(cache / "giorni_analisi.pkl", "rb"))["storici"]["passate"]
    for _, r in ga[ga["giudizio"] == "regge"].iterrows():
        _, spec = gi.carica(r["simbolo"], d_h1, cache)
        op = gi.operazioni_di(r, d_h1, cache, True, pessimista=prudente, costo_uscita=prudente)
        out.append({"nome": f"{pub.get(r['simbolo'], r['simbolo'])}: {gi.descrivi(r['idea'])}",
                    "simbolo": r["simbolo"], "spec": spec, "op": costi_doppi(op) if prudente else op,
                    "studio": "giorni", "verifica_da": PRIMO_VERIFICA})
    fa = pickle.load(open(cache / "analisi.pkl", "rb"))["passate"]
    for _, r in fa[fa["giudizio"] == "confermata"].iterrows():
        _, spec = gi.carica(r["simbolo"], d_h1, cache)
        dh = fb.carica_h1(r["simbolo"], d_h1, d_m1)
        op = fb.storia_lunga(r, cache, dh, pessimista=prudente, costo_uscita=prudente)
        out.append({"nome": f"{pub.get(r['simbolo'], r['simbolo'])}: {fb.descrivi(r['idea'])}",
                    "simbolo": r["simbolo"], "spec": spec, "op": costi_doppi(op) if prudente else op,
                    "studio": "fabbrica", "verifica_da": PRIMO_VERIFICA})
    return out


def idee_nuove(cache: Path, d_h1: Path, prudente: bool = False) -> list[dict]:
    """Punto F: le idee che reggono negli studi research/ore.py e research/giorni_b.py, con le operazioni salvate da
    quegli studi (ore_analisi.pkl e giorni_b_analisi.pkl), nell'ordine dei loro rapporti. `prudente`: punto G (le
    idee delle ore rifatte da pessimisti; quelle di giorni_b lo sono già)."""
    from research import ore
    pub = gi.nomi_pubblici(d_h1)
    out = []
    for file, studio in (("ore_analisi.pkl", "ore"), ("giorni_b_analisi.pkl", "giorni_b")):
        a = pickle.load(open(cache / file, "rb"))
        p = a["passate"]
        for _, r in p[p["giudizio"] == "regge"].iterrows():
            d, spec = gi.carica(r["simbolo"], d_h1, cache)
            op = a["ops"][r["chiave"]]
            if studio == "ore":
                nome, da = ore.descrivi(r["idea"]), ore.PARTI[r["parte"]]["verifica"][0]
                if prudente:
                    op = ore.operazioni(r, d, pessimista=True)
            else:
                nome, da = gi.descrivi(r["idea"]), gi.FINE_SVILUPPO + 1
            out.append({"nome": f"{pub.get(r['simbolo'], r['simbolo'])}: {nome}", "simbolo": r["simbolo"],
                        "spec": spec, "op": costi_doppi(op) if prudente else op, "studio": studio,
                        "verifica_da": int(da)})
    return out


def r_mensili(ops: list[dict]) -> pd.DataFrame:
    return pd.DataFrame({i: pd.Series(o["R"], index=pd.to_datetime(o["t_out"] * 60, unit="s")).resample("ME").sum()
                         for i, o in enumerate(ops)}).fillna(0.0)


def gruppi(ops: list[dict], soglia: float = SOGLIA_GRUPPO) -> tuple[np.ndarray, np.ndarray]:
    """Gruppo di ogni idea (in ordine: un'idea ancora sola prende con sé quelle ancora sole correlate oltre `soglia`)
    e il suo peso 1/n."""
    c = r_mensili(ops).corr().to_numpy()
    g = np.full(len(ops), -1)
    k = 0
    for i in range(len(ops)):
        if g[i] >= 0:
            continue
        g[i] = k
        for j in range(len(ops)):
            if g[j] < 0 and c[i, j] > soglia:
                g[j] = k
        k += 1
    return g, 1.0 / np.bincount(g)[g]


def cambio_in_euro(simbolo: str, spec, prezzo: np.ndarray, eurusd: np.ndarray,
                   usdjpy: np.ndarray | None = None) -> np.ndarray:
    """Quanti euro vale 1 unità della valuta del profitto (prezzi veri, non in punti). Per i mercati in yen che non
    sono USDJPY o EURJPY (punto F3) serve `usdjpy`."""
    base = simbolo[:3]
    if spec.valuta == "EUR":
        return np.ones_like(prezzo)
    if base == "EUR":
        return 1.0 / prezzo
    if base == "USD":
        return 1.0 / (prezzo * eurusd)
    if spec.valuta == "USD":
        return 1.0 / eurusd
    if spec.valuta == "JPY" and usdjpy is not None:
        return 1.0 / (usdjpy * eurusd)
    raise ValueError(f"cambio in euro non previsto per {simbolo} ({spec.valuta})")


def _prezzo_prima(d: fb.Dati, t: np.ndarray) -> np.ndarray:
    """La chiusura dell'ultima barra di `d` prima di ogni istante `t` (prezzo vero)."""
    k = np.clip(np.searchsorted(d.t, t) - 1, 0, d.t.size - 1)
    return d.c[k] * d.point


def rischio_lotto_minimo(x: dict, d_eurusd: fb.Dati, d_usdjpy: fb.Dati | None = None) -> np.ndarray:
    """Euro persi allo stop con il lotto minimo (conto standard), operazione per operazione."""
    op, spec = x["op"], x["spec"]
    usdjpy = _prezzo_prima(d_usdjpy, op["t_in"]) if d_usdjpy is not None else None
    cambio = cambio_in_euro(x["simbolo"], spec, op["E"] * spec.point, _prezzo_prima(d_eurusd, op["t_in"]), usdjpy)
    return spec.lotto_min * spec.contratto * op["sl"] * spec.point * cambio


def paniere(items: list[dict], rmin: list[np.ndarray] | None = None, pesi: tuple | None = None) -> dict:
    """Tutte le operazioni insieme, in ordine di ingresso, con idea, peso e rischio del lotto minimo. `pesi`: gruppi
    e pesi dati da fuori (punto G: quelli del punto F); di base dagli R mensili delle idee (punto B)."""
    g, w = gruppi([x["op"] for x in items]) if pesi is None else (np.asarray(pesi[0]), np.asarray(pesi[1]))
    parti = []
    for i, x in enumerate(items):
        o = x["op"]
        n = o["R"].size
        parti.append({**{k: o[k] for k in CHIAVI}, "idea": np.full(n, i), "w": np.full(n, w[i]),
                      "rmin": rmin[i] if rmin is not None else np.zeros(n)})
    tutto = {k: np.concatenate([p[k] for p in parti]) for k in parti[0]}
    ordine = np.argsort(tutto["t_in"], kind="stable")
    out = {k: v[ordine] for k, v in tutto.items()}
    out["gruppo"], out["peso"] = g, w
    return out


def medie(op: dict) -> pd.Series:
    return pd.Series(op["R"]).groupby(op["idea"]).mean()


def meta_vantaggio(op: dict, media: pd.Series | None = None) -> dict:
    """Ogni operazione perde metà del guadagno medio (in R) della sua idea (`media`: per idea; di base quella di op)."""
    media = medie(op) if media is None else media
    out = dict(op)
    out["R"] = op["R"] - 0.5 * media.reindex(op["idea"]).to_numpy()
    return out


def scegli_anni(op: dict, da: int, a: int = 9999) -> dict:
    """Le operazioni entrate dall'anno `da` all'anno `a`."""
    m = (op["anno"] >= da) & (op["anno"] <= a)
    return {k: (v[m] if k in PER_OPERAZIONE else v) for k, v in op.items()}


def scegli_verifica(op: dict, da: np.ndarray) -> dict:
    """Le operazioni negli anni di verifica di ogni idea (`da`: il primo anno di verifica, idea per idea; punto F2)."""
    m = op["anno"] >= np.asarray(da)[op["idea"]]
    return {k: (v[m] if k in PER_OPERAZIONE else v) for k, v in op.items()}


def anni_di_verifica(items: list[dict]) -> np.ndarray:
    return np.array([x.get("verifica_da", PRIMO_VERIFICA) for x in items])


# ----------------------------------------------------------------------------- il conto

@njit(cache=True)
def cresci_paniere(t_in, t_out, u, lpf, w, rmin, f, tetto, freno, soglia, leva, partenza, rovina):
    """Come giorni.cresci_insieme, con: peso w di ogni operazione; tetto (0 = nessuno) al rischio di tutte le
    operazioni aperte, in multipli di f; freno (1 = nessuno) sul rischio da quando il conto è più di `soglia` sotto il
    massimo fino al nuovo massimo; rmin (0 = nessuno) = euro persi allo stop con il lotto minimo (il lotto si arrotonda per difetto, almeno
    il minimo). Ritorna il conto dopo ogni uscita (in ordine di uscita), il calo massimo e il rischio vero di ogni
    operazione (frazione del conto all'ingresso)."""
    n = u.size
    oi = np.argsort(t_in, kind="mergesort")
    oo = np.argsort(t_out, kind="mergesort")
    rischio = np.zeros(n)
    quota = np.zeros(n)
    aperto = 0.0
    eq = partenza
    picco = partenza
    frenato = False
    calo = 0.0
    curva = np.empty(n)
    a = 0
    for b in range(n):
        j = oo[b]
        while a < n and t_in[oi[a]] <= t_out[j]:               # anche chi entra ed esce nella stessa barra
            i = oi[a]
            a += 1
            if eq <= 0.0:
                continue
            fi = f * w[i]
            if frenato:
                fi *= freno
            if lpf[i] > 0.0:
                fi = min(fi, leva / lpf[i])
            r = fi * eq
            if tetto > 0.0:
                r = min(r, max(tetto * f * eq - aperto, 0.0))
            if rmin[i] > 0.0 and r > 0.0:
                k = math.floor(r / rmin[i] + 1e-9)
                r = max(k, 1) * rmin[i]
                if r * lpf[i] > leva * eq:                 # margine insufficiente: non si apre
                    r = 0.0
            rischio[i] = r
            quota[i] = r / eq
            aperto += r
        if eq > 0.0:
            eq = eq + rischio[j] * u[j]
            if eq < rovina:
                eq = 0.0
            if eq >= picco:
                picco = eq
                frenato = False
            elif freno < 1.0 and eq < picco * (1.0 - soglia):
                frenato = True
            dd = 1.0 - eq / picco
            if dd > calo:
                calo = dd
        aperto -= rischio[j]
        curva[b] = eq
    return curva, calo, quota


def conto(op: dict, f: float, gestione: str = "base", minimo: float = 0.0) -> tuple[pd.Series, float, np.ndarray]:
    """Il conto da 100 € in ordine vero. `minimo`: 0 = senza lotto minimo, 1 = conto standard, 1/CENT = cent."""
    tetto, freno = GESTIONI[gestione]
    rmin = op["rmin"] * minimo if minimo > 0 else np.zeros_like(op["R"])
    c, calo, quota = cresci_paniere(op["t_in"], op["t_out"], op["R"], op["E"] / op["sl"], op["w"], rmin, f, tetto,
                                    freno, SOGLIA_FRENO, fb.LEVA, fb.PARTENZA, fb.ROVINA)
    ordine = np.argsort(op["t_out"], kind="mergesort")
    return pd.Series(c, index=pd.to_datetime(op["t_out"][ordine] * 60, unit="s")), float(calo), quota


def fattori_del_conto(curva: pd.Series, primo: int, ultimo: int) -> pd.Series:
    """Quante volte cresce il conto vero in ogni anno (0 dopo l'azzeramento)."""
    fine = curva.groupby(curva.index.year).last().reindex(range(primo, ultimo + 1)).ffill().fillna(fb.PARTENZA)
    inizio = fine.shift(1).fillna(fb.PARTENZA)
    return (fine / inizio.where(inizio > 0)).fillna(0.0)


def partenze(op: dict, f: float, gestione: str = "base", minimo: float = 0.0, anni: int = ANNI_PARTENZA) -> pd.Series:
    """100 € il 1° gennaio di ogni anno: il conto `anni` anni dopo (o alla fine dei dati, se l'ultimo anno manca)."""
    primo, ultimo = int(op["anno"].min()), int(op["anno"].max())
    out = {}
    for y in range(primo, ultimo - anni + 2):
        m = scegli_anni(op, y, y + anni - 1)
        c, _, _ = conto(m, f, gestione, minimo)
        out[y] = float(c.iloc[-1]) if c.size else fb.PARTENZA
    return pd.Series(out, dtype=float)


def misura(op: dict, f: float, gestione: str = "base", minimo: float = 0.0, n: int = fb.N_ANNI_SIM,
           anni: int = fb.ANNI_PERCORSO, seme: int = fb.SEME) -> dict:
    primo, ultimo = int(op["anno"].min()), int(op["anno"].max())
    c, calo, quota = conto(op, f, gestione, minimo)
    fa = fattori_del_conto(c, primo, ultimo)
    p = partenze(op, f, gestione, minimo)
    tipico = float(fa.median())
    out = {"rischio": f, "gestione": gestione, "minimo": minimo, "fine": float(c.iloc[-1]), "calo": calo,
           "anno_tipico": tipico, "anno_peggiore": float(fa.min()), "anno_migliore": float(fa.max()),
           "anni_in_perdita": int((fa < 1).sum()), "anni": int(fa.size),
           "partenze_mediana": float(p.median()), "partenze_peggiore": float(p.min()),
           "partenze_azzerate": int((p <= 0).sum()), "partenze": int(p.size),
           "rischio_vero_primo_anno": _mediana(quota[(op["anno"] == primo) & (quota > 0)]),
           "meta": np.nan, "anni_stipendio": np.nan, "quota_stipendio": np.nan, "azzerati": np.nan}
    if minimo == 0:
        k = np.random.default_rng(seme).integers(0, fa.size, (n, anni))
        fine_anno = fb.PARTENZA * np.cumprod(fa.to_numpy()[k], axis=1)
        fine_anno = np.where(np.minimum.accumulate(fine_anno, axis=1) < fb.ROVINA, 0.0, fine_anno)
        out["meta"], out["anni_stipendio"], out["quota_stipendio"] = fb.anni_per_stipendio(fine_anno, tipico)
        out["azzerati"] = float((fine_anno[:, -1] <= 0).mean())
    return out


def _mediana(x: np.ndarray) -> float:
    return float(np.median(x)) if x.size else float("nan")


def tabella(op: dict, gestioni=tuple(GESTIONI), rischi=RISCHI, minimo: float = 0.0) -> pd.DataFrame:
    return pd.DataFrame([misura(op, f, g, minimo) for g in gestioni for f in rischi])


# ----------------------------------------------------------------------------- analisi e rapporto

def descrivi_idee(items: list[dict], op: dict) -> pd.DataFrame:
    righe = []
    for i, x in enumerate(items):
        o = x["op"]
        durata = max((o["t_out"].max() - o["t_in"].min()) / fb.MIN_GIORNO / 365.25, 1.0)
        da = x.get("verifica_da", PRIMO_VERIFICA)
        v = o["anno"] >= da
        righe.append({"idea": x["nome"], "studio": x.get("studio", ""), "verifica_da": da, "n": int(o["R"].size),
                      "per_anno": o["R"].size / durata, "primo_anno": int(o["anno"].min()),
                      "media": float(o["R"].mean()), "t": fb._t(o["R"]), "t_v": fb._t(o["R"][v]),
                      "gruppo": int(op["gruppo"][i]), "peso": float(op["peso"][i]),
                      "rmin_mediano": float(np.median(op["rmin"][op["idea"] == i]))})
    return pd.DataFrame(righe)


def analyse(items: list[dict], rmin: list[np.ndarray], rischi=RISCHI, curve=(0.02, 0.03), rif: float = 0.02,
            pesi: tuple | None = None) -> dict:
    op = paniere(items, rmin, pesi)
    tutto = {"tutto": op, "verifica": scegli_verifica(op, anni_di_verifica(items))}
    res = {"idee": descrivi_idee(items, op), "n": int(op["R"].size), "media": float(op["R"].mean()),
           "t": fb._t(op["R"]), "primo_anno": int(op["anno"].min()), "ultimo_anno": int(op["anno"].max()),
           "corr": r_mensili([x["op"] for x in items]).corr()}
    durata = max((op["t_out"].max() - op["t_in"].min()) / fb.MIN_GIORNO / 365.25, 1.0)
    res["per_anno"] = op["R"].size / durata
    m = medie(op)                                        # la media di ogni idea su tutti gli anni (punto D1)
    for k, o in tutto.items():
        res[k] = tabella(o, rischi=rischi)
        res[k + "_meta"] = tabella(meta_vantaggio(o, m), rischi=rischi)
    res["standard"] = tabella(op, ("base",), rischi, 1.0)
    res["cent"] = tabella(op, ("base",), rischi, 1.0 / CENT)
    res["curve"] = {f: conto(op, f)[0] for f in curve}
    res["rif"] = rif
    res["curve_meta"] = {rif: conto(meta_vantaggio(op, m), rif)[0]}
    res["anni_rif"] = fattori_del_conto(res["curve"][rif], res["primo_anno"], res["ultimo_anno"])
    return res


def confronto(items: list[dict], rmin: list[np.ndarray], rischi=RISCHI_GRANDE) -> dict:
    """Punto F4: il paniere di `items` (le 11 idee) con rischio fisso, tutti gli anni e solo quelli di verifica."""
    op = paniere(items, rmin)
    return {"tutto": tabella(op, ("base",), rischi),
            "verifica": tabella(scegli_verifica(op, anni_di_verifica(items)), ("base",), rischi)}


def _rischio(f: float) -> str:
    """Il rischio a operazione con i decimali che servono: 0,25%, 0,5%, 1%."""
    for dec in (0, 1, 2):
        if abs(f * 100 * 10 ** dec - round(f * 100 * 10 ** dec)) < 1e-6:
            return fb._p(f, dec)
    return fb._p(f, 2)


def _riga(r: pd.Series, stipendio: bool = True) -> str:
    s = (f"| {_rischio(r['rischio'])} | {fb._euro(r['fine'])} | {fb._p(r['calo'])} | {fb._var(r['anno_tipico'])} | "
         f"{fb._var(r['anno_peggiore'])} | {fb._n(r['anni_in_perdita'])} su {fb._n(r['anni'])} | "
         f"{fb._euro(r['partenze_mediana'])} | {fb._euro(r['partenze_peggiore'])} | "
         f"{fb._n(r['partenze_azzerate'])} su {fb._n(r['partenze'])} |")
    if stipendio:
        ok = np.isfinite(r["meta"])
        anni = fb._anni(r["anni_stipendio"]) if ok else "-"
        if ok and r["quota_stipendio"] > 0:
            q = fb._art("il", r["quota_stipendio"]) if r["quota_stipendio"] >= 0.01 else "meno dell'1%"
            anni += f" ({q} dei percorsi)"
        s += f" {fb._euro(r['meta']) if ok else '-'} | {anni} |"
    return s


def _tab(t: pd.DataFrame, stipendio: bool = True, gestione: bool = True) -> list[str]:
    testa = ("| Gestione " if gestione else "") + (
        "| Rischio per operazione | 100 € in ordine vero | Calo massimo | Anno tipico | Anno peggiore | Anni in perdita "
        f"| 100 € messi a inizio anno: dopo {ANNI_PARTENZA} anni (a metà dei casi) | ... nel caso peggiore "
        "| Partenze azzerate |")
    sep = ("|---" if gestione else "") + "|---:|---:|---:|---:|---:|---:|---:|---:|---:|"
    if stipendio:
        testa += f" Conto che rende {fb._n(fb.STIPENDIO)} € al mese | Anni per arrivarci da 100 € |"
        sep += "---:|---:|"
    L = [testa, sep]
    for _, r in t.iterrows():
        riga = _riga(r, stipendio)
        L.append((f"| {NOMI_GESTIONI[r['gestione']]} " if gestione else "") + riga)
    return L


def capitale_standard(ide: pd.DataFrame, f: float) -> float:
    """Il conto che serve su un conto standard perché il lotto minimo non superi il rischio voluto (a metà dei casi)."""
    return float((ide["rmin_mediano"] / (f * ide["peso"])).max())


def report(res: dict) -> str:
    tt, tv, tm = res["tutto"], res["verifica"], res["tutto_meta"]
    base = tt[tt["gestione"] == "base"].set_index("rischio")
    freno = tt[tt["gestione"] == "freno"].set_index("rischio")
    tetto = tt[tt["gestione"] == "tetto"].set_index("rischio")
    ide = res["idee"]
    n_giorni = int((~ide["idea"].str.contains("rottura: notte")).sum())
    n_dentro = len(ide) - n_giorni
    L = ["# Il paniere: tutte le idee che reggono sullo stesso conto\n",
         f"Tutto quello che ha passato le prove degli studi precedenti, sullo stesso conto dal {res['primo_anno']} al "
         f"{res['ultimo_anno']}: {n_giorni} idee di più giorni (studio `giorni`, con gli swap del passato) e "
         f"{n_dentro} varianti dell'idea confermata dentro la giornata (studio `fabbrica`: USDJPY, buy alla rottura "
         "del massimo della notte asiatica). Nessuna idea nuova: qui si prova solo come gestire il rischio. Regole "
         "fissate prima, in testa a `research/portafoglio.py`.\n",
         "## In breve\n",
         f"- **{fb._n(res['n'])} operazioni in {res['ultimo_anno'] - res['primo_anno'] + 1} anni "
         f"({fb._n(res['per_anno'])} l'anno)**, in media {fb._n(res['media'], 2, True)} R a operazione, "
         f"t = {fb._ft(res['t'])}."]

    def frase(r):
        return (f"anno tipico {fb._var(r['anno_tipico'])}, anno peggiore {fb._var(r['anno_peggiore'])}, calo massimo "
                f"{fb._p(r['calo'])}; 100 € messi a inizio anno, dopo {ANNI_PARTENZA} anni: "
                f"{fb._euro(r['partenze_mediana'])} a metà dei casi, {fb._euro(r['partenze_peggiore'])} nel caso "
                f"peggiore; 2.000 € al mese in {fb._anni(r['anni_stipendio'])} anni")

    for f in (0.02, 0.03):
        if f in base.index:
            L.append(f"- **Con il {fb._p(f)} a operazione** (rischio fisso): {frase(base.loc[f])}.")
    if 0.04 in freno.index:
        L.append(f"- **Con il 4% e il freno** (metà rischio quando il conto è più del 25% sotto il massimo): "
                 f"{frase(freno.loc[0.04])}.")
    if 0.02 in tetto.index:
        L.append(f"- **Il tetto al rischio aperto frena troppo**: con il 2% anno tipico "
                 f"{fb._var(tetto.loc[0.02, 'anno_tipico'])}.")
    vb = tv[tv["gestione"] == "base"].set_index("rischio")
    if 0.02 in vb.index:
        r = vb.loc[0.02]
        perdita = (f"{fb._n(r['anni_in_perdita'])} anni in perdita" if r["anni_in_perdita"] else
                   "nessun anno in perdita")
        L.append(f"- **Solo negli anni di verifica ({PRIMO_VERIFICA}-{res['ultimo_anno']})**, con il 2%: anno tipico "
                 f"{fb._var(r['anno_tipico'])}, {perdita} (il peggiore {fb._var(r['anno_peggiore'])}), calo massimo "
                 f"{fb._p(r['calo'])}.")
    mb = tm[tm["gestione"] == "base"].set_index("rischio")
    if 0.02 in mb.index:
        r = mb.loc[0.02]
        q = fb._art("il", r["quota_stipendio"]) if r["quota_stipendio"] >= 0.01 else "meno dell'1%"
        L.append(f"- **Se metà del guadagno fosse fortuna**, con il 2%: anno tipico {fb._var(r['anno_tipico'])}, anno "
                 f"peggiore {fb._var(r['anno_peggiore'])}, calo massimo {fb._p(r['calo'])}; i 2.000 € al mese in 15 "
                 f"anni li raggiunge {q} dei percorsi.")
    st = res["standard"].set_index("rischio")
    if 0.02 in st.index:
        r = st.loc[0.02]
        L.append(f"- **Con 100 € serve un conto cent.** Su un conto standard il lotto minimo (0,01) rischia da "
                 f"{fb._n(ide['rmin_mediano'].min(), 0)} a {fb._n(ide['rmin_mediano'].max(), 0)} € a operazione: "
                 f"partendo con 100 € il conto si azzera in {fb._n(r['partenze_azzerate'])} partenze su "
                 f"{fb._n(r['partenze'])}. Per rischiare il 2% su un conto standard servono circa "
                 f"{fb._euro(capitale_standard(ide, 0.02))}.")
    L.append("- **Una crescita del 70-80% al giorno non c'è**: il meglio che regge è il conto che raddoppia o triplica "
             "in un anno tipico, con cali che possono superare la metà del conto.\n")

    L.append("## 1. Le idee\n")
    L.append("| Idea | Operazioni | L'anno | Media (R) | t 2007-2026 | t 2018-2026 | Gruppo | Peso | Rischio del lotto "
             "minimo (conto standard, a metà dei casi) |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for _, r in ide.iterrows():
        L.append(f"| {r['idea']} | {fb._n(r['n'])} | {fb._n(r['per_anno'])} | {fb._n(r['media'], 2, True)} | "
                 f"{fb._ft(r['t'])} | {fb._ft(r['t_v'])} | {r['gruppo'] + 1} | {fb._n(r['peso'], 2)} | "
                 f"{fb._n(r['rmin_mediano'], 2)} € |")
    L.append("\nGruppo: idee con guadagni mensili simili (correlazione oltre 0,5); ogni idea di un gruppo di n "
             "rischia 1/n. Rischio del lotto minimo: quanti euro si perdono allo stop con 0,01 lotti.\n")

    L.append(f"## 2. Le gestioni, {res['primo_anno']}-{res['ultimo_anno']}\n")
    L += _tab(tt)
    L.append("\nPartenze: 100 € messi il 1° gennaio di ogni anno; il conto 5 anni dopo. Anni per arrivare al conto "
             "che rende 2.000 € al mese: percorsi di 15 anni fatti con gli anni veri estratti a caso (a metà dei "
             "percorsi; tra parentesi quanti ci arrivano).\n")
    L.append(f"## 3. Solo gli anni di verifica, {PRIMO_VERIFICA}-{res['ultimo_anno']}\n")
    L += _tab(tv)
    L.append("\n## 4. Se metà del guadagno fosse fortuna\n")
    L.append("Delle idee che passano una verifica, alcune passano per fortuna (negli studi di origine circa la metà "
             "di quelle che passano). Qui ogni operazione perde metà del guadagno medio della sua idea.\n")
    L += _tab(tm)
    L.append("\n## 5. Il lotto minimo con 100 €\n")
    L.append("Con 100 € il rischio voluto è di pochi euro, ma il lotto minimo di un conto standard (0,01 lotti) con "
             "stop di più giorni rischia di più. Qui si apre il lotto minimo quando serve (il rischio vero sale), "
             "gestione a rischio fisso.\n")
    for nome, t in (("Conto standard (lotto minimo 0,01)", res["standard"]),
                    ("Conto cent (lotti 100 volte più piccoli)", res["cent"])):
        L.append(f"**{nome}**\n")
        L += _tab(t, stipendio=False, gestione=False)
        L.append("")
        L.append("Rischio vero dell'operazione tipica nel primo anno: " + ", ".join(
            f"{fb._p(r['rischio'])} voluto → {fb._p(r['rischio_vero_primo_anno'])}" for _, r in t.iterrows()) + ".\n")
    L.append("## 6. Cosa vuol dire\n")
    L.append("- Il paniere è la cosa più solida trovata finora: tante idee diverse, ognuna verificata su anni che non "
             "erano serviti a sceglierla, e insieme molto più regolari di una sola.")
    L.append("- Non è un colpo grosso al giorno: sono circa 350 operazioni piccole l'anno, e il conto cresce con "
             "l'interesse composto. Più rischio fa crescere di più, ma i cali diventano enormi.")
    L.append("- I numeri del passato sono un massimo: le idee sono state scelte guardando anche gli anni di verifica, "
             "e alcune possono essere fortuna (punto 4).")
    L.append("- Per partire con 100 € serve un conto cent, altrimenti il lotto minimo fa rischiare troppo "
             "all'inizio (punto 5).")
    return "\n".join(L) + "\n"


def _art(prep: str, x: float, dec: int = 0) -> str:
    """Come fabbrica._art, anche per le percentuali sotto l'1 ("lo 0,8%", "dello 0,2%")."""
    v = fb._p(x, dec)
    if v.startswith("0"):
        return {"il": "lo", "del": "dello", "nel": "nello"}[prep] + " " + v
    return fb._art(prep, x, dec)


def _anni_n(n: int) -> str:
    return "1 anno" if n == 1 else f"{n} anni"


def _frase(r: pd.Series) -> str:
    return (f"anno tipico {fb._var(r['anno_tipico'])}, anno peggiore {fb._var(r['anno_peggiore'])}, calo massimo "
            f"{fb._p(r['calo'])}; 100 € messi a inizio anno, dopo {ANNI_PARTENZA} anni: "
            f"{fb._euro(r['partenze_mediana'])} a metà dei casi, {fb._euro(r['partenze_peggiore'])} nel caso peggiore; "
            f"2.000 € al mese in {fb._anni(r['anni_stipendio'])} anni")


def _base(t: pd.DataFrame) -> pd.DataFrame:
    return t[t["gestione"] == "base"].set_index("rischio")


VERSIONI = (("studio", "come negli studi (punto F)"), ("costi_doppi", "con i costi doppi (punto G5)"),
            ("prudente", "prudente: da pessimisti e con i costi doppi (punto G)"))


def report_grande(res: dict) -> str:
    ide, cd, pr = res["idee"], res["costi_doppi"], res["prudente"]
    ver = {"studio": res, "costi_doppi": cd, "prudente": pr}
    conta = ide["studio"].value_counts()
    oggi = float(ide["per_anno"].sum())
    da_b = sorted(set(ide.loc[ide["verifica_da"] > PRIMO_VERIFICA, "verifica_da"]))
    verifica = f"dal {PRIMO_VERIFICA}" + (f"; per le idee di Nikkei e oro delle ore dal {da_b[0]}" if da_b else "")
    a, b = 0.005, 0.01
    L = [f"# Il paniere grande: {len(ide)} idee sullo stesso conto\n",
         f"Le {res['n_piccolo']} idee del [paniere di prima](portafoglio.md), più le {conta.get('ore', 0)} idee dentro "
         f"la giornata che reggono nello [studio delle ore](ore.md) e le {conta.get('giorni_b', 0)} idee di più giorni "
         f"su indici, oro e petrolio dello [studio dei mercati con una barra al giorno](giorni_b.md): tutte sullo "
         f"stesso conto dal {res['primo_anno']} al {res['ultimo_anno']}, con le operazioni dei loro studi. Nessuna "
         "idea nuova e nessuna scelta nuova. Regole fissate prima, in testa a `research/portafoglio.py` (punto F); "
         "le prove dei costi (punto G) le ho aggiunte dopo aver visto i primi risultati, e possono solo peggiorarli.\n",
         "## In breve\n",
         f"- **{fb._n(res['n'])} operazioni in {res['ultimo_anno'] - res['primo_anno'] + 1} anni; oggi, con tutte le "
         f"idee attive, circa {fb._n(round(oggi, -2))} l'anno** (circa "
         f"{fb._n(oggi / 250)} per ogni giorno di borsa). In media {fb._n(res['media'], 3, True)} R a operazione "
         f"(t = {fb._ft(res['t'])}): un vantaggio piccolo, ripetuto migliaia di volte."]
    f0 = _base(res["tutto"])
    L.append(f"- **Come negli studi, il conto cresce moltissimo**: con lo {_rischio(a)} a operazione "
             f"{_frase(f0.loc[a])}.")
    L.append(f"- **Ma il vantaggio è piccolo e dipende dai costi.** Con i costi doppi (uno spread in più a ogni "
             f"operazione, come una scivolata) la media scende a {fb._n(cd['media'], 3, True)} R; rifacendo anche le "
             f"uscite da pessimisti (dentro ogni barra da 1 ora prima lo stop) a {fb._n(pr['media'], 3, True)} R.")
    mi = res["minuto"]
    if len(mi):
        amb = mi[(mi["media_h"] - mi["media_p"]).abs() > 0.01]
        L.append(f"- **Le barre da 1 minuto danno ragione allo studio**: dal {MINUTO_DA}, su USDJPY, oro e Nikkei, le "
                 f"{len(mi)} idee delle ore fanno in media {fb._n(mi['media_m'].mean(), 3, True)} R a operazione "
                 f"sulle barre da 1 minuto, {fb._n(mi['media_h'].mean(), 3, True)} R sulle barre da 1 ora come nello "
                 f"studio e {fb._n(mi['media_p'].mean(), 3, True)} R da pessimisti"
                 + (f" (nelle {len(amb)} idee dove le due prove sono diverse: "
                    f"{fb._n(amb['media_m'].mean(), 3, True)}, {fb._n(amb['media_h'].mean(), 3, True)} e "
                    f"{fb._n(amb['media_p'].mean(), 3, True)})" if len(amb) else "")
                 + ". La prova da pessimisti è troppo severa: per le conclusioni uso i costi doppi.")
    c0, cv, cm = _base(cd["tutto"]), _base(cd["verifica"]), _base(cd["verifica_meta"])
    for f in (a, b):
        L.append(f"- **Con i costi doppi e lo {_rischio(f)} a operazione**: {_frase(c0.loc[f])}."
                 .replace("lo 1%", "l'1%"))
    for f in (a, b):
        r = cv.loc[f]
        perdita = (f"{fb._n(r['anni_in_perdita'])} anno in perdita" if r["anni_in_perdita"] == 1 else
                   f"{fb._n(r['anni_in_perdita'])} anni in perdita" if r["anni_in_perdita"] else
                   "nessun anno in perdita")
        L.append(f"- **Solo negli anni di verifica** ({verifica}), costi doppi, {_rischio(f)}: anno tipico "
                 f"{fb._var(r['anno_tipico'])}, {perdita} (il peggiore {fb._var(r['anno_peggiore'])}), calo "
                 f"massimo {fb._p(r['calo'])}.")
    r = cm.loc[a]
    L.append(f"- **Se in più metà del guadagno fosse fortuna** (anni di verifica, costi doppi, {_rischio(a)}): anno "
             f"tipico {fb._var(r['anno_tipico'])}, anno peggiore {fb._var(r['anno_peggiore'])}, calo massimo "
             f"{fb._p(r['calo'])}. Su tutti gli anni: anno tipico "
             f"{fb._var(_base(cd['tutto_meta']).loc[a, 'anno_tipico'])}, calo massimo "
             f"{fb._p(_base(cd['tutto_meta']).loc[a, 'calo'])}.")
    pv = res["piccolo"]["verifica"].set_index("rischio")
    gv = _base(res["verifica"])
    sotto = gv[gv["calo"] <= pv.loc[0.02, "calo"]]
    if len(sotto):
        r_g = sotto.index.max()
        L.append(f"- **Rispetto al paniere di prima** (costi come negli studi, anni di verifica): le "
                 f"{res['n_piccolo']} idee con il 2% a operazione fanno un anno tipico di "
                 f"{fb._var(pv.loc[0.02, 'anno_tipico'])} con un calo massimo {fb._art('del', pv.loc[0.02, 'calo'])}; "
                 f"il paniere grande con lo {_rischio(r_g)} fa {fb._var(gv.loc[r_g, 'anno_tipico'])} con un calo "
                 f"{fb._art('del', gv.loc[r_g, 'calo'])}.".replace("con lo 1%", "con l'1%"))
    dd = res.get("da_dove")
    if dd is not None and len(dd) >= 3:
        tre = dd.head(3)
        L.append("- **Il guadagno viene soprattutto da pochi mercati**: " + ", ".join(
            f"{r['mercato']} {fb._p(r['quota'])}" for _, r in tre.iterrows()) +
            f" del totale (costi doppi). Molte idee comprano soltanto: le idee su {tre.iloc[0]['mercato']} hanno "
            f"guadagnato {fb._n(tre.iloc[0]['R_su'], 0, True)} R negli anni in cui è salito e "
            f"{fb._n(tre.iloc[0]['R_giu'], 0, True)} R in quelli in cui è sceso. Se questi mercati smettessero di "
            "salire, il conto crescerebbe molto meno.")
    st, ce = res["standard"].set_index("rischio"), res["cent"].set_index("rischio")
    L.append(f"- **Con 100 € serve un conto cent con tutti questi mercati.** Su un conto standard il lotto minimo "
             f"rischia da {fb._n(ide['rmin_mediano'].min(), 0)} a {fb._n(ide['rmin_mediano'].max(), 0)} € a "
             f"operazione: con lo {_rischio(a)} (diviso per i pesi), nel primo anno l'operazione tipica rischia "
             f"{_art('il', st.loc[a, 'rischio_vero_primo_anno'], 1)} del conto invece "
             f"{_art('del', ce.loc[a, 'rischio_vero_primo_anno'], 1)} del conto cent, e "
             f"{fb._n(st.loc[a, 'partenze_azzerate'])} partenze su {fb._n(st.loc[a, 'partenze'])} si azzerano "
             f"(sul conto cent {fb._n(ce.loc[a, 'partenze_azzerate'])}). Per lo {_rischio(a)} su un conto standard "
             f"servono circa {fb._euro(capitale_standard(ide, a))}.")
    L.append(f"- **Una crescita del 70-80% al giorno non c'è**: anche sulla carta, con il 3% a operazione, l'anno "
             f"tipico è {fb._var(f0.loc[0.03, 'anno_tipico'])} con un calo massimo "
             f"{fb._art('del', f0.loc[0.03, 'calo'])}; con i costi doppi {fb._var(c0.loc[0.03, 'anno_tipico'])} e un "
             f"calo {fb._art('del', c0.loc[0.03, 'calo'])}.\n")

    L.append("## 1. Le idee\n")
    L.append("| Idea | Studio | Operazioni | L'anno | Media (R) | ... con i costi doppi | ... prudente | t, tutti gli "
             "anni | t, anni di verifica | Gruppo | Peso | Rischio del lotto minimo (conto standard) |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for i, r in ide.iterrows():
        L.append(f"| {r['idea']} | {STUDI.get(r['studio'], r['studio'])} | {fb._n(r['n'])} | "
                 f"{fb._n(r['per_anno'])} | {fb._n(r['media'], 3, True)} | "
                 f"{fb._n(cd['idee'].loc[i, 'media'], 3, True)} | {fb._n(pr['idee'].loc[i, 'media'], 3, True)} | "
                 f"{fb._ft(r['t'])} | {fb._ft(r['t_v'])} (dal {r['verifica_da']}) | {r['gruppo'] + 1} | "
                 f"{fb._n(r['peso'], 2)} | {fb._n(r['rmin_mediano'], 2)} € |")
    L.append("\nGruppo: idee con guadagni mensili simili (correlazione oltre 0,5); ogni idea di un gruppo di n "
             "rischia 1/n. Le idee delle ore sui mercati che prima del 2019 hanno una sola barra al giorno (oro, "
             "Nikkei) hanno operazioni dal 2019. Rischio del lotto minimo: euro persi allo stop con il lotto minimo "
             "(a metà dei casi).\n")

    L.append(f"## 2. Tre versioni del conto, {res['primo_anno']}-{res['ultimo_anno']} (rischio fisso)\n")
    for k, nome in VERSIONI:
        L.append(f"**{nome[0].upper() + nome[1:]}**\n")
        L += _tab(_base(ver[k]["tutto"]).reset_index(), gestione=False)
        L.append("")
    L.append("Partenze: 100 € messi il 1° gennaio di ogni anno; il conto 5 anni dopo. Anni per arrivare al conto "
             "che rende 2.000 € al mese: percorsi di 15 anni fatti con gli anni veri estratti a caso (a metà dei "
             "percorsi; tra parentesi quanti ci arrivano). Oltre qualche centinaio di migliaia di euro i numeri non "
             "vogliono dire niente: i lotti diventano troppo grandi per questi mercati.\n")
    L.append(f"## 3. Solo gli anni di verifica ({verifica}), rischio fisso\n")
    for k, nome in VERSIONI:
        L.append(f"**{nome[0].upper() + nome[1:]}**\n")
        L += _tab(_base(ver[k]["verifica"]).reset_index(), gestione=False)
        L.append("")
    L.append("## 4. Con i costi doppi: le tre gestioni\n")
    L.append(f"Tutti gli anni, {res['primo_anno']}-{res['ultimo_anno']}:\n")
    L += _tab(cd["tutto"])
    L.append(f"\nSolo gli anni di verifica:\n")
    L += _tab(cd["verifica"])
    L.append("\n## 5. Se metà del guadagno fosse fortuna (costi doppi)\n")
    L.append("Delle idee che passano una verifica, alcune passano per fortuna. Qui ogni operazione perde in più metà "
             "del guadagno medio della sua idea (con i costi doppi).\n")
    L.append(f"Tutti gli anni:\n")
    L += _tab(cd["tutto_meta"])
    L.append(f"\nSolo gli anni di verifica:\n")
    L += _tab(cd["verifica_meta"])
    if len(mi):
        L.append(f"\n## 6. Le barre da 1 minuto ({MINUTO_DA}-{res['ultimo_anno']})\n")
        L.append("Dentro una barra da 1 ora non si sa se il prezzo tocca prima lo stop o il target. Lo studio segue un "
                 "giro fisso (apertura, minimo, massimo, chiusura nelle barre in salita); la prova da pessimisti "
                 "mette sempre prima lo stop. Dove ci sono le barre da 1 minuto (gli stessi prezzi) si vede cosa è "
                 "successo davvero. Media degli R a operazione, stessi costi.\n")
        L.append("| Idea | Operazioni (1 minuto) | Barre da 1 minuto | Barre da 1 ora, come nello studio | "
                 "Barre da 1 ora, da pessimisti |")
        L.append("|---|---:|---:|---:|---:|")
        for _, r in mi.iterrows():
            L.append(f"| {r['idea']} | {fb._n(r['n_m'])} | {fb._n(r['media_m'], 3, True)} (t {fb._ft(r['t_m'])}) | "
                     f"{fb._n(r['media_h'], 3, True)} (t {fb._ft(r['t_h'])}) | "
                     f"{fb._n(r['media_p'], 3, True)} (t {fb._ft(r['t_p'])}) |")
        L.append("")
    L.append(f"## 7. Il paniere di prima con gli stessi rischi (come negli studi)\n")
    for k, nome in (("tutto", f"tutti gli anni, {res['primo_anno']}-{res['ultimo_anno']}"),
                    ("verifica", f"solo gli anni di verifica, dal {PRIMO_VERIFICA}")):
        L.append(f"**Le {res['n_piccolo']} idee di prima, {nome}**\n")
        L += _tab(res["piccolo"][k], gestione=False)
        L.append("")
    L.append("## 8. Il lotto minimo con 100 € (come negli studi)\n")
    L.append("Con 100 € il rischio voluto è di pochi centesimi, ma il lotto minimo di un conto standard rischia "
             "di più. Qui si apre il lotto minimo quando serve (il rischio vero sale), rischio fisso.\n")
    for nome, t in (("Conto standard (lotto minimo 0,01)", res["standard"]),
                    ("Conto cent (lotti 100 volte più piccoli)", res["cent"])):
        L.append(f"**{nome}**\n")
        L += _tab(t, stipendio=False, gestione=False)
        L.append("")
        L.append("Rischio vero dell'operazione tipica nel primo anno: " + ", ".join(
            f"{_rischio(r['rischio'])} voluto → {fb._p(r['rischio_vero_primo_anno'], 1)}" for _, r in t.iterrows())
            + ".\n")
    if dd is not None and len(dd):
        L.append("## 9. Da dove viene il guadagno (costi doppi)\n")
        L.append("Somma degli R di tutte le operazioni, ognuno per il peso della sua idea, mercato per mercato. "
                 "Salito o sceso: il prezzo dalla prima apertura all'ultima chiusura dell'anno.\n")
        L.append("| Mercato | Idee | Parte del guadagno | R | Negli anni in cui è salito | Negli anni in cui è sceso "
                 "| Anni in perdita |")
        L.append("|---|---:|---:|---:|---:|---:|---:|")
        for _, r in dd.iterrows():
            L.append(f"| {r['mercato']} | {r['idee']} | {fb._p(r['quota'])} | {fb._n(r['R'], 0, True)} | "
                     f"{fb._n(r['R_su'], 0, True)} ({_anni_n(r['anni_su'])}) | {fb._n(r['R_giu'], 0, True)} "
                     f"({_anni_n(r['anni_giu'])}) | {r['anni_in_perdita']} su {r['anni']} |")
        L.append("")
    L.append("## 10. Cosa vuol dire\n")
    L.append(f"- È la cosa più forte trovata finora, e regge negli anni di verifica anche con i costi doppi. Ma non è "
             f"un colpo grosso al giorno: sono circa {fb._n(oggi / 250)} operazioni piccole per ogni giorno di borsa, "
             f"su {ide['idea'].str.split(':').str[0].nunique()} mercati, e il conto cresce con l'interesse composto.")
    L.append(f"- Il vantaggio di ogni operazione è piccolo: uno spread in più a ogni operazione toglie "
             f"{fb._art('il', 1 - cd['media'] / res['media'])} del guadagno medio. L'EA deve entrare e uscire "
             "esattamente come nella prova, con un broker dagli spread bassi.")
    L.append("- I cali sono grandi: con l'1% a operazione il conto può perdere più della metà prima di risalire. Lo "
             "0,5% è più tranquillo e cresce comunque molto negli anni buoni.")
    if dd is not None and len(dd):
        r = dd.iloc[0]
        L.append(f"- Il rischio più grande è {r['mercato']}: {_art('il', r['quota'])} del guadagno, quasi tutto negli "
                 "anni in cui è salito. Se per anni scendesse, il paniere crescerebbe molto meno; per questo conviene "
                 "guardare ogni anno come vanno le idee su quel mercato.")
    L.append("- I numeri del passato sono un massimo: alcune idee possono essere fortuna (punto 5) e i mercati "
             "cambiano. Prima si prova in demo, poi con pochi soldi su un conto cent.")
    return "\n".join(L) + "\n"


def plot(res: dict, path: Path, titolo: str | None = None) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 5.2), gridspec_kw={"width_ratios": [1.25, 1]})
    blu = ("#7fb2ec", fb.BLU, "#0b4a91")[-len(res["curve"]):]         # più rischio, blu più scuro
    rif = res["rif"]
    for (f, s), colore in zip(sorted(res["curve"].items()), blu):
        s = s.clip(lower=0.01)
        a1.plot(s.index, s.values, color=colore, lw=1.8, label=f"rischio {_rischio(f)} a operazione")
    s = res["curve_meta"][rif].clip(lower=0.01)
    a1.plot(s.index, s.values, color=fb.ARANCIO, lw=1.6, ls="--",
            label=f"rischio {_rischio(rif)}, metà del guadagno")
    a1.axvline(pd.Timestamp(f"{PRIMO_VERIFICA}-01-01"), color=fb.INK2, lw=0.8)
    a1.text(pd.Timestamp(f"{PRIMO_VERIFICA}-03-01"), 0.03, "anni di verifica →", transform=a1.get_xaxis_transform(),
            color=fb.INK2, fontsize=8, va="bottom", ha="left")
    a1.axhline(fb.PARTENZA, color=fb.INK2, lw=0.8, ls=":")
    a1.set_yscale("log")
    if max(float(c.max()) for c in res["curve"].values()) > TETTO_GRAFICO:     # oltre, i numeri non dicono niente
        a1.set_ylim(top=TETTO_GRAFICO)
        a1.text(0.99, 0.03, "il grafico si ferma a 1.000 miliardi €", transform=a1.transAxes, color=fb.INK2,
                fontsize=8, ha="right", va="bottom")
    a1.yaxis.set_major_formatter(FuncFormatter(
        lambda v, _: f"{fb._n(v / 1e9)} miliardi €" if v >= 1e12 else fb._euro(v).replace(" (conto azzerato)", "")))
    a1.legend(frameon=False, fontsize=8, loc="upper left")
    a1.set_title(f"100 € dal {res['primo_anno']}, tutte le idee insieme", color=fb.INK, fontsize=10.5, loc="left")

    fa = res["anni_rif"]
    v = 100 * (fa - 1)
    a2.bar(fa.index, v.values, color=[fb.BLU if x >= 0 else fb.ARANCIO for x in v.values], width=0.7)
    a2.axhline(0, color=fb.INK2, lw=0.8)
    a2.set_xticks(range(int(fa.index.min()) + 1, int(fa.index.max()) + 1, 3))
    a2.set_ylabel("% nell'anno", color=fb.INK2, fontsize=9)
    a2.set_title(f"Anno per anno, rischio {_rischio(rif)} a operazione", color=fb.INK, fontsize=10.5, loc="left")
    for a in (a1, a2):
        a.grid(axis="y", color=fb.GRID, lw=0.8)
        a.set_axisbelow(True)
        a.spines[["top", "right"]].set_visible(False)
        a.tick_params(colors=fb.INK2, labelsize=8.5)
    if titolo is None:
        n_giorni = int((~res["idee"]["idea"].str.contains("rottura: notte")).sum())
        titolo = (f"Il paniere: {n_giorni} idee di più giorni e 1 dentro la giornata, circa "
                  f"{fb._n(res['per_anno'])} operazioni l'anno")
    fig.suptitle(titolo, color=fb.INK, fontsize=13, x=0.02, ha="left")
    alto = max(float(c.max()) for c in res["curve"].values())
    fig.subplots_adjust(left=0.085 if alto >= 1e9 else 0.06, right=0.985, top=0.86, bottom=0.08, wspace=0.18)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def da_dove(items: list[dict], w: np.ndarray, d_h1: Path, cache: Path) -> pd.DataFrame:
    """Punto H: il guadagno (R per il peso, costi doppi) mercato per mercato: la parte del totale e la somma negli anni
    in cui il mercato è salito o sceso (dalla prima apertura all'ultima chiusura dell'anno)."""
    pub = gi.nomi_pubblici(d_h1)
    per = {}
    for i, x in enumerate(items):
        o = costi_doppi(x["op"])
        per.setdefault(x["simbolo"], []).append(pd.Series(o["R"] * w[i]).groupby(o["anno"]).sum())
    righe = []
    for sym, vs in per.items():
        s = pd.concat(vs, axis=1).fillna(0.0).sum(axis=1)
        mov = fb.movimento_annuo(gi.carica(sym, d_h1, cache)[0])
        su = [y for y in s.index if mov.get(y, 0.0) > 0]
        giu = [y for y in s.index if mov.get(y, 0.0) < 0]
        righe.append({"mercato": pub.get(sym, sym), "idee": len(vs), "R": float(s.sum()),
                      "R_su": float(s[su].sum()), "anni_su": len(su), "R_giu": float(s[giu].sum()),
                      "anni_giu": len(giu), "anni_in_perdita": int((s < 0).sum()), "anni": int(s.size)})
    out = pd.DataFrame(righe).sort_values("R", ascending=False).reset_index(drop=True)
    out["quota"] = out["R"] / out["R"].sum()
    return out


MINUTO_DA = 2021


def prova_al_minuto(cache: Path, d_h1: Path) -> pd.DataFrame:
    """Punto G4: le idee delle ore dove ci sono le barre da 1 minuto (file <simbolo>.npz della fabbrica in `cache`):
    la media degli R dal 2021 sulle barre da 1 minuto, da 1 ora come nello studio e da 1 ora da pessimisti, con gli
    stessi costi (lo spread di oggi dell'ora delle barre da 1 ora, una volta sola)."""
    from research import ore
    pub = gi.nomi_pubblici(d_h1)
    a = pickle.load(open(cache / "ore_analisi.pkl", "rb"))
    p = a["passate"]
    righe = []
    for _, r in p[p["giudizio"] == "regge"].iterrows():
        if not (cache / f"{r['simbolo']}.npz").exists():
            continue
        dh, spec = gi.carica(r["simbolo"], d_h1, cache)
        z = fb.carica(r["simbolo"], cache)
        dm = fb.costruisci(r["simbolo"], z.point, z.t, z.o, z.h, z.l, z.c, spec.spread_ora)
        om = fb.esegui(dm, ore.ingresso(dm, r["idea"]), r["stop"], r["target"], r["durata"], ore.fine_giornata(dm),
                       costo_uscita=True)
        oh = ore.operazioni(r, dh)
        op_ = ore.operazioni(r, dh, pessimista=True)
        fine = dm.t[-1]
        tre = [o["R"][(o["anno"] >= MINUTO_DA) & (o["t_in"] < fine)] for o in (om, oh, op_)]
        righe.append({"idea": f"{pub.get(r['simbolo'], r['simbolo'])}: {ore.descrivi(r['idea'])}",
                      "n_m": tre[0].size, "media_m": float(tre[0].mean()), "t_m": fb._t(tre[0]),
                      "n_h": tre[1].size, "media_h": float(tre[1].mean()), "t_h": fb._t(tre[1]),
                      "media_p": float(tre[2].mean()), "t_p": fb._t(tre[2])})
    return pd.DataFrame(righe)


def calcola_grande(cache: Path, d_h1: Path, d_m1: Path | None = None) -> dict:
    """Punto F: il paniere grande e il confronto con quello delle 11 idee."""
    items = idee(cache, d_h1, d_m1)
    tutti = items + idee_nuove(cache, d_h1)
    d_eu, _ = gi.carica("EURUSD", d_h1, cache)
    d_jp, _ = gi.carica("USDJPY", d_h1, cache)
    rmin = [rischio_lotto_minimo(x, d_eu, d_jp) for x in tutti]
    res = analyse(tutti, rmin, RISCHI_GRANDE, CURVE_GRANDE, RIF_GRANDE)
    res["piccolo"] = confronto(items, rmin[:len(items)])
    res["n_piccolo"] = len(items)
    pesi = (res["idee"]["gruppo"].to_numpy(), res["idee"]["peso"].to_numpy())
    prudenti = idee(cache, d_h1, d_m1, prudente=True) + idee_nuove(cache, d_h1, prudente=True)
    rmin_p = [rischio_lotto_minimo(x, d_eu, d_jp) for x in prudenti]
    res["prudente"] = analyse(prudenti, rmin_p, RISCHI_GRANDE, CURVE_GRANDE, RIF_GRANDE, pesi=pesi)
    res["minuto"] = prova_al_minuto(cache, d_h1)
    doppi = [{**x, "op": costi_doppi(x["op"])} for x in tutti]
    res["costi_doppi"] = analyse(doppi, rmin, RISCHI_GRANDE, CURVE_GRANDE, RIF_GRANDE, pesi=pesi)
    res["da_dove"] = da_dove(tutti, pesi[1], d_h1, cache)
    return res


def plot_grande(res: dict, path: Path) -> None:
    """Il grafico del paniere grande con i costi doppi (punto G5: la stima delle conclusioni)."""
    oggi = float(res["idee"]["per_anno"].sum())
    plot(res["costi_doppi"], path, f"Il paniere grande con i costi doppi: {len(res['idee'])} idee, oggi circa "
                                   f"{fb._n(round(oggi, -2))} operazioni l'anno")


def main(cache: Path | None = None, d_h1: Path | None = None, d_m1: Path | None = None,
         grande: bool = False) -> dict:
    cache = Path(cache or os.environ.get("FABBRICA_CACHE", RADICE / "data" / "raw" / "fabbrica"))
    d_h1 = Path(d_h1 or gi.cartella_h1())
    d_m1 = d_m1 or (Path(os.environ["MT5_DATI"]) if "MT5_DATI" in os.environ else None)
    if grande:
        res = calcola_grande(cache, d_h1, d_m1)
        pickle.dump(res, open(cache / "paniere_grande.pkl", "wb"))
        (RESULTS / "paniere_grande.md").write_text(report_grande(res), encoding="utf-8")
        plot_grande(res, RESULTS / "paniere_grande.png")
        return res
    items = idee(cache, d_h1, d_m1)
    d_eu, _ = gi.carica("EURUSD", d_h1, cache)
    rmin = [rischio_lotto_minimo(x, d_eu) for x in items]
    res = analyse(items, rmin)
    pickle.dump(res, open(cache / "portafoglio.pkl", "wb"))
    (RESULTS / "portafoglio.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "portafoglio.png")
    return res


if __name__ == "__main__":
    import sys
    main(grande="grande" in sys.argv[1:])
