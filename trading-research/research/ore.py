"""Ore: le idee dentro la giornata sulle barre da 1 ora, con 20 anni di storia dove ci sono.

La fabbrica (research/fabbrica.py) ha provato le idee dentro la giornata sulle barre da 1 minuto, ma solo dal 2021 e
su 16 simboli. Qui le stesse famiglie, sull'ora piena, sulle barre da 1 ora dei mercati a pronti del broker
(mt5/EsportaDati.mq5 con periodo H1, cartella MT5_H1: i file non sono nell'archivio pubblico): per le valute e
l'argento ci sono barre da 1 ora dal 2007, per gli altri mercati dal 2019 (prima il broker ha una sola barra al
giorno). Costi: lo spread medio di oggi dell'ora di ingresso (andata e ritorno), nessuna commissione.

Regole fissate PRIMA di guardare i risultati.

A. Mercati (i mercati a pronti di research/giorni.py). Parte A: quelli con almeno 20 barre da 1 ora al giorno, in
   media, nel 2008-2017 (valute e argento). Parte B: gli altri con almeno 8 barre da 1 ora al giorno nel 2019.
B. Idee (al massimo un'operazione al giorno per variante, chiusura al più tardi alle 23:30 del server):
   1. orario: a ogni ora piena dalle 02:00 alle 22:00 (21 ore; niente 00:00 e 01:00, dove lo spread della riapertura
      falsa il primo prezzo) sempre buy, sempre sell, oppure a favore o contro il movimento dalla chiusura di ieri,
      dall'apertura di oggi, dall'ora prima o dalle 4 ore prima;
   2. rottura (ordini stop) e 3. finta rottura (ordini limite, contro) al massimo e al minimo di una fascia, entrambi
      i lati (il primo che parte cancella l'altro), solo buy o solo sell. Fasce (ordini fino a): notte asiatica 01-09
      (13:00) e 01-10 (14:00), Tokyo 02-05 (10:00), prima ora europea 10-11 (14:00), Europa 10-12 (16:00), New York
      15-17 (21:00), il giorno prima (ordini dalle 02:00 alle 22:00);
   4. movimento forte: alla prima barra da 1 ora che si muove (da chiusura a chiusura) di almeno 0,20, 0,35 o 0,50
      escursioni medie del giorno, con la barra nella fascia 02-22, 10-15 o 15-21, si entra alla barra dopo, a
      favore o contro.
   Uscite: stop a 0,20, 0,35, 0,50 o 1 escursione media giornaliera (massimo meno minimo) dei 20 giorni prima (per
   rottura e finta anche a metà o a tutta l'ampiezza della fascia); target a 1, 2, 3 o 5 volte lo stop, o nessuno;
   chiusura dopo 1 ora, 4 ore o alle 23:30. Si salta il giorno se lo stop è meno di 3 spread. Dentro la barra il
   prezzo fa apertura, minimo, massimo, chiusura (in salita) o apertura, massimo, minimo, chiusura (in discesa), come
   nella fabbrica.
C. Scelta e verifica. Per ogni idea (mercato + regola) l'uscita con la t più alta nel periodo di scelta (almeno 60
   operazioni); poi la stessa variante, senza cambiare nulla, nel periodo di verifica. Parte A: scelta 2007-2017,
   verifica 2018-2026; passa se nella verifica ha almeno 30 operazioni, t ≥ 2, guadagno in almeno 6 anni su 9 e
   guadagno anche con lo spread doppio. Parte B: scelta 2019-2022, verifica 2023-2026, stesse soglie e guadagno in
   almeno 3 anni su 4. Quante idee passerebbero per fortuna: come nella fabbrica.
D. Controlli sulle idee che passano, in quest'ordine (possono solo togliere idee):
   1. spinta del mercato: le idee che comprano o vendono sempre devono guadagnare (somma degli R), negli anni della
      prova, anche in quelli in cui il mercato è andato contro di loro;
   2. scelta: nel periodo di scelta la variante deve avere t ≥ 1;
   3. barre da 1 ora: rifatta da pessimisti (in ogni barra con l'operazione aperta, se lo stop è tra il minimo e il
      massimo, si esce allo stop anche se il target poteva venire prima), nel periodo di verifica deve avere t ≥ 1;
   giudizio: "spinta del mercato", "debole nella scelta", "falsata dalle barre da 1 ora" o "regge".
E. Le idee che reggono, tutte insieme negli anni della loro prova: come giorni.py punto F (rischio fisso con le
   operazioni sovrapposte, percorsi di 15 anni fatti di anni veri). L'aggiunta al paniere (research/portafoglio.py)
   viene dopo.

Correzioni dopo la prima prova (passavano 191 idee e ne reggevano 76, quasi tutte vendite chiuse a fine giornata).
Tutta la prova, scelta e verifica, è rifatta con queste correzioni:
F. Fine giornata: sulle barre da 1 ora non c'è la barra delle 23:30 e si usciva alla chiusura della barra delle 23:00,
   cioè alle 23:59, quando lo spread si allarga per il cambio di giornata: nella barra delle 23:00 il prezzo delle
   barre (il bid) scende in media di 1-3 spread e dopo la mezzanotte risale, in tutti i periodi. Ora si esce
   all'apertura della barra delle 23:00 (se il mercato chiude prima, alla chiusura della sua ultima barra, come prima).
G. Costo delle vendite: chi compra paga lo spread all'ingresso, chi vende quando ricompra (all'ask). Ora le vendite
   pagano lo spread medio di oggi dell'ora di uscita (prima quello dell'ora di ingresso).
H. Riapertura: in alcune valute il bid sale ancora di 1-2 spread nella barra delle 02:00 (al primo prezzo dell'ora lo
   spread è ancora largo). Niente ingressi prima delle 03:00: orari dalle 03:00 alle 22:00 (20 ore), ordini sul giorno
   prima dalle 03:00, movimenti forti nella fascia 03-22 invece di 02-22.
I. Punto E: molte idee sono la stessa scommessa a ore diverse (per esempio sempre sell sullo stesso mercato alle
   10:00, alle 12:00, alle 13:00...) e insieme diventano una puntata sola enorme. Ora insieme con i pesi del paniere
   (research/portafoglio.py punto B): le idee con gli R mensili correlati oltre 0,5 fanno un gruppo e ognuna rischia
   1/n.

    MT5_H1=/cartella/1h FABBRICA_CACHE=/cartella/lavoro python -m research.ore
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
from research import portafoglio as pf
from research.mt5data import leggi_info

RADICE = Path(__file__).resolve().parents[1]
RESULTS = RADICE / "results"
PARTI = {"A": {"scelta": (2007, 2017), "verifica": tuple(range(2018, 2027)), "min_anni": 6},
         "B": {"scelta": (2019, 2022), "verifica": (2023, 2024, 2025, 2026), "min_anni": 3}}
BARRE_A = 20.0
BARRE_B = 8.0
ORE = tuple(range(3 * 60, 22 * 60 + 1, 60))        # punto H: dalle 03:00 (nella prima prova dalle 02:00)
RIFERIMENTI = ("ieri", "apertura", 60, 240)
FASCE = (                                   # nome, inizio, fine, fine degli ordini (minuti del server)
    ("notte asiatica 01-09", 60, 540, 780),
    ("notte asiatica 01-10", 60, 600, 840),
    ("Tokyo 02-05", 120, 300, 600),
    ("prima ora europea 10-11", 600, 660, 840),
    ("Europa 10-12", 600, 720, 960),
    ("New York 15-17", 900, 1020, 1260),
)
IERI = ("giorno prima", 180, -1, 1320)      # massimo e minimo di ieri, ordini dalle 03:00 alle 22:00 (punto H)
ESTREMI_K = (0.20, 0.35, 0.50)
ESTREMI_FASCE = ((180, 1320), (600, 900), (900, 1260))      # punto H: 03-22 (nella prima prova 02-22)
ORA_FINE = 23 * 60                          # punto F: uscita all'apertura della barra delle 23:00
PRIMA_PROVA = {"passano": 191, "reggono": 76}
STOP_V = (0.20, 0.35, 0.50, 1.0)
STOP_F = (0.5, 1.0)
TARGET = (0, 1, 2, 3, 5)
DURATE = (60, 240, 0)
MIN_OP = 60
MIN_OP_VERIFICA = 30
T_PASSA = 2.0
T_SCELTA_MIN = 1.0
T_PESSIMISTA_MIN = 1.0
GIUDIZI = ("regge", "falsata dalle barre da 1 ora", "debole nella scelta", "spinta del mercato")
RISCHI_LUNGA = (0.01, 0.02, 0.03, 0.05, 0.10)


# ----------------------------------------------------------------------------- mercati e idee

def barre_al_giorno(d: fb.Dati) -> pd.Series:
    return pd.Series(d.g_ultimo - d.g_primo + 1).groupby(d.anno).mean()


def fine_giornata(d: fb.Dati) -> tuple[np.ndarray, np.ndarray]:
    """Punto F: uscita all'apertura della barra delle 23:00, prima che lo spread si allarghi per il cambio di
    giornata; se il mercato chiude prima, alla chiusura dell'ultima barra del giorno."""
    i = fb.barra_alle(d, ORA_FINE)
    aperta = i >= 0
    return np.where(aperta, i, d.g_ultimo).astype(np.int64), aperta


ORE_RIAPERTURA = (21, 22, 23, 0, 1, 2, 3)


def riapertura(d: fb.Dati, spread_ora: np.ndarray) -> dict:
    """Quanto sale o scende in media il prezzo delle barre (il bid) dentro le barre intorno al cambio di giornata,
    in spread di oggi (la mediana dello spread delle ore 08-19), dal 2008."""
    ref = float(np.nanmedian(np.asarray(spread_ora, float)[8:20]))
    ora = (d.t % fb.MIN_GIORNO) // 60
    anno = pd.to_datetime(d.t * 60, unit="s").year.to_numpy()
    out = {}
    for h in ORE_RIAPERTURA:
        k = (ora == h) & (anno >= 2008)
        out[h] = float(np.mean(d.c[k] - d.o[k]) / ref) if k.any() and ref > 0 else float("nan")
    return out


def parte_di(d: fb.Dati) -> str | None:
    b = barre_al_giorno(d)
    a = b[(b.index >= 2008) & (b.index <= 2017)]
    if len(a) and a.reindex(range(2008, 2018)).fillna(0.0).mean() >= BARRE_A:
        return "A"
    if b.get(2019, 0.0) >= BARRE_B:
        return "B"
    return None


def idee() -> list[tuple]:
    out = []
    for m in ORE:
        out += [("orario", m, "buy"), ("orario", m, "sell")]
        for r in RIFERIMENTI:
            out += [("orario", m, "pro", r), ("orario", m, "contro", r)]
    for fam in ("rottura", "finta"):
        for fa in (*FASCE, IERI):
            for solo in (0, 1, -1):
                out.append((fam, fa[0], solo))
    for K in ESTREMI_K:
        for w in ESTREMI_FASCE:
            for verso in (1, -1):
                out.append(("estremo", 60, K, w, verso))
    return out


def descrivi(idea: tuple) -> str:
    if idea[0] == "estremo":
        _, N, K, (w0, w1), verso = idea
        return (f"barra da 1 ora che si muove di {K:.2f} escursioni ({w0 // 60:02d}-{w1 // 60:02d}), "
                f"{'a favore' if verso > 0 else 'contro'}").replace(".", ",")
    return fb.descrivi(idea)


def ingresso(d: fb.Dati, idea: tuple) -> fb.Ingresso:
    fam = idea[0]
    if fam in ("orario", "estremo"):
        return fb.ingresso(d, idea)
    nome, solo = idea[1], idea[2]
    n = d.g_primo.size
    fa = next(f for f in (*FASCE, IERI) if f[0] == nome)
    if fa is IERI:
        su = np.r_[np.nan, d.massimo[:-1]]
        giu = np.r_[np.nan, d.minimo[:-1]]
        i_in = fb.barra_alle(d, IERI[1])
    else:
        _, a, b, _ = fa
        i_a = fb.barra_vicina(d, a)
        i_in = fb.barra_vicina(d, b)
        su, giu = fb.fascia(d.h, d.l, i_a, np.where(i_in >= 0, i_in, -1))
        ok = (i_a >= 0) & (i_in > i_a)
        su, giu = np.where(ok, su, np.nan), np.where(ok, giu, np.nan)
    i_fine = fb.barra_alle(d, fa[3])
    i_fine = np.where(i_fine >= 0, i_fine, d.g_ultimo + 1)
    F = su - giu
    i_in = np.where(np.isfinite(F) & (F > 0), i_in, -1).astype(np.int64)
    return fb.Ingresso(1 if fam == "rottura" else 2, i_in, i_fine.astype(np.int64), np.zeros(n, np.int64),
                       np.nan_to_num(su, nan=np.inf), np.nan_to_num(giu, nan=-np.inf), F, solo)


def uscite(fam: str) -> list[tuple]:
    stop = [("V", x) for x in STOP_V]
    if fam in ("rottura", "finta"):
        stop = [("F", x) for x in STOP_F] + stop
    return [(s, tg, du) for s in stop for tg in TARGET for du in DURATE]


# ----------------------------------------------------------------------------- prove

def misure(op: dict, parte: str) -> dict:
    P = PARTI[parte]
    a0, a1 = P["scelta"]
    ver = P["verifica"]
    R, R2, anno = op["R"], op["R2"], op["anno"]
    out = {}
    for per, m in (("s", (anno >= a0) & (anno <= a1)), ("v", (anno >= ver[0]) & (anno <= ver[-1]))):
        x = R[m]
        out[f"n_{per}"] = int(x.size)
        out[f"media_{per}"] = float(x.mean()) if x.size else float("nan")
        out[f"t_{per}"] = fb._t(x)
        out[f"media2_{per}"] = float(R2[m].mean()) if x.size else float("nan")
        out[f"costo_{per}"] = float((op["costo"][m] / op["sl"][m]).mean()) if x.size else float("nan")
    per_anno = pd.Series(R).groupby(anno).sum().reindex(ver).fillna(0.0)
    out["anni_positivi_v"] = int((per_anno > 0).sum())
    return out


def prova_mercato(args) -> pd.DataFrame:
    nome, d_h1, cache = args
    d, _ = gi.carica(nome, d_h1, cache)
    parte = parte_di(d)
    if parte is None:
        return pd.DataFrame()
    fine = fine_giornata(d)
    righe = []
    for idea in idee():
        ing = ingresso(d, idea)
        if (ing.i_in >= 0).sum() < MIN_OP:
            continue
        for stop, tg, du in uscite(idea[0]):
            op = fb.esegui(d, ing, stop, tg, du, fine, costo_uscita=True)
            if op["R"].size == 0:
                continue
            righe.append({"simbolo": nome, "parte": parte, "famiglia": idea[0], "idea": idea, "stop": stop,
                          "target": tg, "durata": du, **misure(op, parte)})
    return pd.DataFrame(righe)


def scegli(tab: pd.DataFrame) -> pd.DataFrame:
    """Per ogni idea la variante con la t più alta nel periodo di scelta (almeno MIN_OP operazioni)."""
    x = tab[tab["n_s"] >= MIN_OP].copy()
    x["chiave"] = x["simbolo"] + "|" + x["idea"].map(repr)
    x = x.sort_values("t_s", ascending=False, kind="stable")
    sc = x.drop_duplicates("chiave").copy()
    sc["passa"] = passa(sc)
    return sc.reset_index(drop=True)


def passa(sc: pd.DataFrame) -> pd.Series:
    min_anni = sc["parte"].map(lambda p: PARTI[p]["min_anni"])
    return ((sc["n_v"] >= MIN_OP_VERIFICA) & (sc["t_v"] >= T_PASSA) & (sc["media2_v"] > 0)
            & (sc["anni_positivi_v"] >= min_anni))


# ----------------------------------------------------------------------------- controlli (punto D)

def operazioni(r: pd.Series, d: fb.Dati, pessimista: bool = False) -> dict:
    """Le operazioni della variante negli anni della sua parte."""
    op = fb.esegui(d, ingresso(d, r["idea"]), r["stop"], r["target"], r["durata"], fine_giornata(d),
                   pessimista=pessimista, costo_uscita=True)
    P = PARTI[r["parte"]]
    m = (op["anno"] >= P["scelta"][0]) & (op["anno"] <= P["verifica"][-1])
    return {k: v[m] for k, v in op.items()}


def controlli(r: pd.Series, d: fb.Dati) -> dict:
    op = operazioni(r, d)
    verso = fb.una_direzione(r["idea"])
    per_anno = pd.Series(op["R"]).groupby(op["anno"]).sum()
    mov = fb.movimento_annuo(d)
    contro = [y for y in per_anno.index if verso != 0 and np.sign(mov.get(y, 0.0)) == -verso]
    pes = operazioni(r, d, pessimista=True)
    ver = PARTI[r["parte"]]["verifica"]
    mv = (pes["anno"] >= ver[0]) & (pes["anno"] <= ver[-1])
    return {"anni_contro": len(contro), "anni_contro_positivi": int((per_anno[contro] > 0).sum()) if contro else 0,
            "r_anni_contro": float(per_anno[contro].sum()) if contro else float("nan"),
            "t_v_pessimista": fb._t(pes["R"][mv]), "media_v_pessimista": float(pes["R"][mv].mean()) if mv.any()
            else float("nan")}


def giudizio(r: pd.Series) -> str:
    if fb.una_direzione(r["idea"]) != 0 and not r.get("r_anni_contro", np.nan) > 0:
        return "spinta del mercato"
    if not r["t_s"] >= T_SCELTA_MIN:
        return "debole nella scelta"
    if not r.get("t_v_pessimista", np.nan) >= T_PESSIMISTA_MIN:
        return "falsata dalle barre da 1 ora"
    return "regge"


# ----------------------------------------------------------------------------- analisi

def per_famiglia(sc: pd.DataFrame) -> pd.DataFrame:
    return sc.groupby(["parte", "famiglia"]).agg(idee=("t_s", "size"), t_s=("t_s", "mean"), t_v=("t_v", "mean"),
                                                 guadagnano=("media_v", lambda x: (x > 0).mean()),
                                                 passano=("passa", "sum"))


def analyse(tab: pd.DataFrame, d_h1: Path, cache: Path) -> dict:
    sc = scegli(tab)
    res = {"n_idee": int(sc["chiave"].nunique()), "n_varianti": int(len(tab)), "scelte": sc,
           "famiglie": per_famiglia(sc), "mercati": sc.groupby("parte")["simbolo"].nunique().to_dict()}
    res["attese"] = {p: fb.attese_per_fortuna(sc[sc["parte"] == p]) for p in PARTI}
    res["belle"] = {p: sc[sc["parte"] == p].sort_values("t_s", ascending=False).head(10) for p in PARTI}
    passate = sc[sc["passa"]].sort_values("t_v", ascending=False).copy()
    dati, extra, ops = {}, [], {}
    for _, r in passate.iterrows():
        if r["simbolo"] not in dati:
            dati[r["simbolo"]] = gi.carica(r["simbolo"], d_h1, cache)[0]
        extra.append(controlli(r, dati[r["simbolo"]]))
    if len(passate):
        passate = pd.concat([passate.reset_index(drop=True), pd.DataFrame(extra)], axis=1)
        passate["giudizio"] = passate.apply(giudizio, axis=1)
    else:
        passate["giudizio"] = pd.Series(dtype=str)
    res["passate"] = passate
    reggono = passate[passate["giudizio"] == "regge"] if len(passate) else passate
    for _, r in reggono.iterrows():
        ops[r["chiave"]] = operazioni(r, dati[r["simbolo"]])
    res["ops"] = ops
    res["lunghe"] = {}
    if ops:
        res["lunghe"]["insieme"], res["n_gruppi"] = insieme(list(ops.values()))
    return res


def insieme(ops: list[dict]) -> tuple[dict, int]:
    """Punto I: le idee insieme con i pesi del paniere (un'idea in un gruppo di n rischia 1/n: R per 1/n, uguale
    finché la leva massima non ferma il lotto)."""
    g, w = pf.gruppi(ops) if len(ops) > 1 else (np.zeros(1, int), np.ones(1))
    pesate = [{**{k: o[k] for k in ("giorno", "anno", "t_in", "t_out", "E", "sl")}, "R": o["R"] * wi,
               "R2": o["R2"] * wi} for o, wi in zip(ops, w)]
    n_g = int(g.max()) + 1
    return gi.gestione_lunga(gi.unisci(pesate), f"le {len(ops)} idee che reggono, insieme, con i pesi del paniere "
                                                f"({n_g} gruppi)", livelli=RISCHI_LUNGA), n_g


# ----------------------------------------------------------------------------- rapporto

def _uscita(r: pd.Series) -> str:
    tg = "nessun target" if r["target"] == 0 else f"target {r['target']} volte lo stop"
    du = {60: "chiusura dopo 1 ora", 240: "chiusura dopo 4 ore", 0: "chiusura alle 23:00"}[r["durata"]]
    return f"stop {fb.nome_stop(r['stop'])}, {tg}, {du}"


def _periodi(p: str) -> tuple[str, str]:
    P = PARTI[p]
    return f"{P['scelta'][0]}-{P['scelta'][1]}", f"{P['verifica'][0]}-{P['verifica'][-1]}"


def report(res: dict, nomi: dict | None = None) -> str:
    nm = (lambda s: nomi.get(s, s)) if nomi else (lambda s: s)
    sc, passate = res["scelte"], res["passate"]
    L = ["# Ore: le idee dentro la giornata con 20 anni di storia\n",
         "Le famiglie della fabbrica (orari fissi, rotture e finte rotture di fasce orarie, movimenti forti) sull'ora "
         "piena, sulle barre da 1 ora del broker. Parte A: valute e argento, scelta sul 2007-2017 e verifica sul "
         "2018-2026. Parte B: indici, oro, petrolio e platino (barre da 1 ora solo dal 2019), scelta sul 2019-2022 e "
         "verifica sul 2023-2026. Costi: spread di oggi (chi compra lo paga all'ingresso, chi vende all'uscita). "
         "Regole fissate prima, in testa a `research/ore.py`, con le correzioni F-I dopo la prima prova.\n",
         "## In breve\n"]
    rp = res.get("riapertura")
    if rp is not None and len(rp):
        L.append(f"- **La prima prova aveva un errore.** Passavano {PRIMA_PROVA['passano']} idee e ne reggevano "
                 f"{PRIMA_PROVA['reggono']}, ma erano quasi tutte vendite chiuse alle 23:59: a quell'ora il broker "
                 f"allarga lo spread per il cambio di giornata e il prezzo delle barre scende per finta (in media "
                 f"{fb._n(-rp[23].mean(), 1)} spread nella barra delle 23:00, in {int((rp[23] < 0).sum())} mercati su "
                 f"{len(rp)}), poi dopo la mezzanotte risale. Una vendita vera chiusa a quell'ora paga di più, non di "
                 f"meno. Corretto (uscita alle 23:00, vendite con lo spread dell'uscita, niente ingressi prima delle "
                 f"03:00, idee simili con i pesi del paniere) e rifatto tutto: i numeri qui sotto sono quelli corretti.")
    L.append(f"- **Provate {fb._n(res['n_idee'])} idee ({fb._n(res['n_varianti'])} varianti)** su "
             f"{res['mercati'].get('A', 0)} mercati della parte A e {res['mercati'].get('B', 0)} della parte B.")
    for p in PARTI:
        s = sc[sc["parte"] == p]
        if not len(s):
            continue
        ps, pv = _periodi(p)
        belle = s[s["t_s"] >= 3]
        n_pass = int(s["passa"].sum())
        L.append(f"- **Parte {p}: nel {ps} sembravano ottime {fb._n(len(belle))} idee** (t di almeno 3); nel {pv} le "
                 f"stesse fanno in media t = {fb._ft(belle['t_v'].mean()) if len(belle) else '-'}. **Passano la "
                 f"verifica {n_pass} idee su {fb._n(len(s))}**; per fortuna ne passerebbero al massimo circa "
                 f"{fb._n(res['attese'][p])}.")
    if len(passate):
        conta = passate["giudizio"].value_counts()
        L.append(f"- **Delle {len(passate)} idee che passano**: " + ", ".join(
            f"{conta.get(g, 0)} {g}" for g in GIUDIZI[::-1] if conta.get(g, 0)) + ".")
    ins = res["lunghe"].get("insieme")
    if ins is not None:
        tab = ins["tab"].set_index("rischio")
        for f in (0.01, 0.02):
            if f in tab.index:
                r = tab.loc[f]
                L.append(f"- **Le idee che reggono, tutte insieme ({fb._n(ins['per_anno'])} operazioni l'anno, "
                         f"{res.get('n_gruppi', '-')} gruppi di idee simili), con {fb._art('il', f)} a operazione "
                         f"(diviso nel gruppo):** anno tipico {fb._var(r['anno_tipico'])}, anno peggiore "
                         f"{fb._var(r['anno_peggiore'])}, calo massimo {fb._p(r['calo'])}.")
    L.append("")
    if rp is not None and len(rp):
        L.append("## 0. Il cambio di giornata\n")
        L.append("Di quanto si muove in media il prezzo delle barre (il bid) dentro la barra di ogni ora, in spread di "
                 f"oggi, nei {len(rp)} mercati della parte A dal 2008. Un movimento vero in media è quasi zero; qui il "
                 "prezzo scende prima della mezzanotte e risale dopo: è lo spread che si allarga, non il mercato.\n")
        L.append("| Barra delle | Movimento medio (spread) | Mercati in discesa |")
        L.append("|---|---:|---:|")
        for h in ORE_RIAPERTURA:
            L.append(f"| {h:02d}:00 | {fb._n(rp[h].mean(), 2, True)} | {int((rp[h] < 0).sum())} su "
                     f"{int(rp[h].notna().sum())} |")
        L.append("")
    L.append("## 1. Per famiglia\n")
    L.append("| Parte | Famiglia | Idee | t media nella scelta | t media nella verifica | Guadagnano nella verifica | "
             "Passano |")
    L.append("|---|---|---:|---:|---:|---:|---:|")
    for (p, f), r in res["famiglie"].iterrows():
        L.append(f"| {p} | {f} | {fb._n(r['idee'])} | {fb._ft(r['t_s'])} | {fb._ft(r['t_v'])} | "
                 f"{fb._p(r['guadagnano'])} | {fb._n(r['passano'])} |")
    for p in PARTI:
        b = res["belle"][p]
        if not len(b):
            continue
        ps, pv = _periodi(p)
        L.append(f"\n## 2{p.lower()}. Parte {p}: le 10 più belle del {ps}\n")
        L.append(f"| Mercato | Idea | Uscita | Operazioni | t {ps} | t {pv} | Media {pv} (R) |")
        L.append("|---|---|---|---:|---:|---:|---:|")
        for _, r in b.iterrows():
            L.append(f"| {nm(r['simbolo'])} | {descrivi(r['idea'])} | {_uscita(r)} | {fb._n(r['n_s'])} + "
                     f"{fb._n(r['n_v'])} | {fb._ft(r['t_s'])} | {fb._ft(r['t_v'])} | {fb._n(r['media_v'], 2, True)} |")
    L.append("\n## 3. Le idee che passano\n")
    if not len(passate):
        L.append("Nessuna.\n")
    else:
        L.append("| Parte | Mercato | Idea | Uscita | Operazioni nella verifica | Media (R) | t nella scelta | t nella "
                 "verifica | Da pessimisti | Anni col mercato contro (R) | Giudizio |")
        L.append("|---|---|---|---|---:|---:|---:|---:|---:|---|---|")
        for _, r in passate.iterrows():
            contro = (f"{r['anni_contro_positivi']} su {r['anni_contro']} ({fb._n(r['r_anni_contro'], 1, True)})"
                      if r["anni_contro"] else "-")
            L.append(f"| {r['parte']} | {nm(r['simbolo'])} | {descrivi(r['idea'])} | {_uscita(r)} | "
                     f"{fb._n(r['n_v'])} | {fb._n(r['media_v'], 2, True)} | {fb._ft(r['t_s'])} | {fb._ft(r['t_v'])} | "
                     f"{fb._ft(r['t_v_pessimista'])} | {contro} | {r['giudizio']} |")
        L.append("\nDa pessimisti: la t della verifica se, quando lo stop è dentro una barra da 1 ora, si esce sempre "
                 "allo stop.\n")
    ins = res["lunghe"].get("insieme")
    if ins is not None:
        L.append("## 4. Le idee che reggono, tutte insieme\n")
        L.append(f"**{ins['nome']}**: {fb._n(ins['n'])} operazioni ({fb._n(ins['per_anno'])} l'anno, dal "
                 f"{ins['primo_anno']}), in media {fb._n(ins['media'], 2, True)} R, t = {fb._ft(ins['t'])}.\n")
        L += fb._tab_lunga(ins)
    return "\n".join(L) + "\n"


def plot(res: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sc = res["scelte"]
    fig, assi = plt.subplots(1, 2, figsize=(15, 5.2))
    bins = np.arange(-6, 8.01, 0.25)
    for a, p in zip(assi, PARTI):
        s = sc[sc["parte"] == p]
        ps, pv = _periodi(p)
        a.hist(s["t_s"].clip(-6, 8), bins=bins, histtype="stepfilled", color=fb.ARANCIO, alpha=0.35, lw=0,
               label=f"{ps} (scelta)")
        a.hist(s["t_v"].clip(-6, 8), bins=bins, histtype="step", color=fb.BLU, lw=2, label=f"{pv} (stesse regole)")
        x = np.linspace(-4, 4, 200)
        a.plot(x, len(s) * 0.25 * np.exp(-x ** 2 / 2) / np.sqrt(2 * np.pi), color=fb.INK2, lw=1.2, ls="--",
               label="solo fortuna")
        a.axvline(T_PASSA, color=fb.INK2, lw=0.8)
        a.set_xlabel("t (sopra 2: guadagno chiaro)", color=fb.INK2, fontsize=9)
        a.set_ylabel("idee", color=fb.INK2, fontsize=9)
        a.legend(frameon=False, fontsize=8, loc="upper left")
        a.set_title(f"Parte {p}: {fb._n(len(s))} idee, {int(s['passa'].sum())} passano", color=fb.INK,
                    fontsize=10.5, loc="left")
        a.grid(axis="y", color=fb.GRID, lw=0.8)
        a.set_axisbelow(True)
        a.spines[["top", "right"]].set_visible(False)
        a.tick_params(colors=fb.INK2, labelsize=8.5)
    fig.suptitle("Le idee dentro la giornata sulle barre da 1 ora: le belle della scelta tornano normali",
                 color=fb.INK, fontsize=13, x=0.02, ha="left")
    fig.subplots_adjust(left=0.05, right=0.985, top=0.85, bottom=0.11, wspace=0.15)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main(cache: Path | None = None, d_h1: Path | None = None, processi: int = 4) -> dict:
    cache = Path(cache or os.environ.get("FABBRICA_CACHE", RADICE / "data" / "raw" / "fabbrica"))
    d_h1 = Path(d_h1 or gi.cartella_h1())
    f = cache / "ore.pkl"
    if f.exists():
        tab = pd.read_pickle(f)
    else:
        nomi = gi.mercati(leggi_info(d_h1))
        for n in nomi:
            gi.carica(n, d_h1, cache)
        with Pool(processi) as p:
            parti = p.map(prova_mercato, [(n, d_h1, cache) for n in nomi], chunksize=1)
        tab = pd.concat([x for x in parti if len(x)], ignore_index=True)
        tab.to_pickle(f)
    res = analyse(tab, d_h1, cache)
    righe = {}
    for n in gi.mercati(leggi_info(d_h1)):
        d, spec = gi.carica(n, d_h1, cache)
        if parte_di(d) == "A":
            righe[n] = riapertura(d, spec.spread_ora)
    res["riapertura"] = pd.DataFrame(righe).T
    with open(cache / "ore_analisi.pkl", "wb") as fh:
        pickle.dump({k: v for k, v in res.items()}, fh)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "ore.md").write_text(report(res, gi.nomi_pubblici(d_h1)), encoding="utf-8")
    plot(res, RESULTS / "ore.png")
    return res


if __name__ == "__main__":
    main()
