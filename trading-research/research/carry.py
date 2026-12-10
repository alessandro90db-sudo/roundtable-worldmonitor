"""Il carry: un EA che tiene le coppie di valute dal lato in cui lo swap si incassa. Fa crescere il conto?

Dati e costi: gli stessi dello studio largo (research/largo.py): barre da 1 ora del broker dal 2007, spread dei tick
all'ora delle operazioni, swap di oggi del broker spostati mese per mese con i tassi del passato (data/tassi.csv,
archivio pubblico FRED). Cartella dei file indicata da MT5_H1, come per lo studio largo.

REGOLE FISSATE PRIMA DI GUARDARE I RISULTATI (10/12/2026). I dati sono quelli dello studio largo: con il carry non si
è ancora simulato niente. Si conoscono già gli swap di oggi (servono come costo) e il risultato del trend.

1. Mercati: le 20 coppie di valute dello studio largo che hanno in data/tassi.csv il tasso del passato di tutte e
   due le valute (yuan offshore = yuan). Fuori USDSGD: manca il tasso di Singapore, il suo carry resterebbe quello
   di oggi per tutti gli anni. Metalli e indici fuori, come nell'EA (InpCarryForexOnly): i loro swap mescolano
   ricarichi del broker, dividendi e prestito del metallo, non solo la differenza dei tassi.

2. Segnale: si tiene solo il lato che incassa lo swap
   - swap del mese PRIMA di quello del giorno (la media del mese si conosce solo alla fine): quelli di oggi del
     broker spostati con la differenza dei tassi di quel mese, come nello studio largo (punto 6);
   - se lo swap long è positivo: carry = swap long (si compra); se lo è lo swap short: carry = −swap short (si
     vende); se tutti e due si pagano: carry = 0 (niente posizione);
   - segnale = carry / volatilità a 60 giorni × 3, tra −1 e +1 (come InpCarryScale dell'EA); pesi come l'EA:
     volatilità obiettivo 8% l'anno, esposizione massima 3 volte il conto, peso massimo 0,5 per coppia,
     ribilancio solo oltre il 25%. È l'EA TrendPortfolio con il peso del carry = 1 (solo carry) e il carry
     "netto" (lo swap del lato tenuto) al posto della differenza dei tassi;
   - una coppia entra quando ha 250 giorni di storia (come l'EA).

3. Operazioni, costi, lotti e conti: come lo studio largo (punti 4-7, con le modifiche a, b, c). Ogni coppia alla
   sua ora più economica, metà spread dei tick per ogni lotto comprato o venduto, ogni notte lo swap vero del lato
   tenuto (tre notti nel giorno del broker), conto in dollari.

4. Prove
   - Carry (principale): le 19 coppie, rischio 8%, lotti ideali, conto da 100.000 $;
   - carry con rischio 4% e 12% (solo per vedere, non per scegliere);
   - carry con lo spread doppio;
   - carry senza swap né spread (solo i prezzi): dice se le valute che pagano di più perdono valore abbastanza da
     mangiarsi lo swap;
   - l'EA come gira dal vivo: trend 70% + carry 30% sulle valute (InpCarryWeight = 0,3; carry = differenza dei
     tassi, (swap long − swap short) / 2, con gli swap del mese prima), sui 38 mercati dello studio largo, rischio
     8%. Il carry solo sulle coppie del punto 1 (USDSGD resta a trend pieno);
   - lotti veri: conti da 10.000, 25.000, 50.000 e 100.000 $.

5. Periodi e giudizio (come lo studio largo)
   - sviluppo fino al 31/12/2017; prova dal 1/1/2018 alla fine dei dati;
   - il carry "funziona" se, con lotti ideali e rischio 8%, nel 2018-2026 guadagna con probabilità almeno 95% che
     lo Sharpe vero sia positivo (PSR sui rendimenti giornalieri), e guadagna anche nel 2008-2017. Sharpe
     "sgonfiato" (DSR) per 16 prove: le 12 dello studio largo, il carry con 3 rischi e l'EA con trend e carry;
   - il carry "aiuta l'EA" se trend 70% + carry 30% guadagna più dell'EA senza carry in tutti e due i periodi;
   - conto minimo: il più piccolo dei quattro conti che nel 2018-2026 rende al massimo 1 punto l'anno meno dei
     lotti ideali.

    MT5_H1=/percorso/dei/file python -m research.carry
"""
from __future__ import annotations

import math
import os
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from data.fred import leggi as leggi_tassi
from research import largo as lg
from research.simboli import _d, _n, _p
from research.trend_portfolio import Params

RESULTS = lg.RESULTS
PROVE_DSR = 16
SCALA = 3.0                     # InpCarryScale dell'EA
PESO_EA = 0.3                   # InpCarryWeight dell'EA dal vivo

BLU, ARANCIO, INK, INK2, GRID = lg.BLU, lg.ARANCIO, lg.INK, lg.INK2, lg.GRID


# ----------------------------------------------------------------------------- segnale

def base_di(mk: lg.Mercato) -> str:
    return mk.nome[:3]


def ha_tassi(mk: lg.Mercato, tassi: pd.DataFrame) -> bool:
    """Punto 1: la coppia ha il tasso del passato di tutte e due le valute."""
    s = mk.pezzi[0][0]
    return (mk.classe == "valute" and len(mk.nome) == 6
            and all(lg.VALUTA_TASSO.get(v, v) in tassi.columns for v in (base_di(mk), s.valuta)))


def coppie(m: lg.Mondo, tassi: pd.DataFrame | None = None) -> list[lg.Mercato]:
    tassi = leggi_tassi() if tassi is None else tassi
    return [mk for mk in lg.scegli(m, ("valute",)) if ha_tassi(mk, tassi)]


def swap_mesi(s: lg.Strumento, base: str, tassi: pd.DataFrame, mesi: pd.PeriodIndex,
              oggi: pd.Period) -> tuple[np.ndarray, np.ndarray]:
    """Swap annui (frazione del nozionale, + = si incassa) di long e short, mese per mese, spostati con i tassi."""
    dl = lg.spostamento("valute", False, s.valuta, base, tassi, mesi, oggi)
    return s.swap_long + dl, s.swap_short - dl


def carry_giorni(m: lg.Mondo, mercati: list[lg.Mercato], netto: bool = True,
                 tassi: pd.DataFrame | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Carry annuo a favore dei long per ogni giorno e mercato, con gli swap del mese prima (punto 2).

    netto=True: lo swap del lato che lo incassa (0 se si paga da tutti e due i lati);
    netto=False: (swap long − swap short) / 2, come CarryAnnual dell'EA.
    Ritorna anche quali mercati hanno il carry (gli altri restano a trend pieno)."""
    tassi = leggi_tassi() if tassi is None else tassi
    oggi = m.cal[-1].to_period("M")
    prima = m.cal.to_period("M") - 1
    mesi = pd.period_range(prima[0], oggi, freq="M")
    out = np.zeros((len(m.cal), len(mercati)))
    ok = np.zeros(len(mercati), bool)
    for j, mk in enumerate(mercati):
        if not ha_tassi(mk, tassi):
            continue
        sl, ss = swap_mesi(mk.pezzi[0][0], base_di(mk), tassi, mesi, oggi)
        k = mesi.get_indexer(prima)
        sl, ss = sl[k], ss[k]
        out[:, j] = np.where(sl > 0, sl, np.where(ss > 0, -ss, 0.0)) if netto else (sl - ss) / 2.0
        ok[j] = True
    return out, ok


# ----------------------------------------------------------------------------- prove

def prova(m: lg.Mondo, mercati: list[lg.Mercato], nome: str, peso: float, netto: bool = True,
          p: Params = Params(), tassi: pd.DataFrame | None = None, **kw) -> dict:
    carry, ok = carry_giorni(m, mercati, netto, tassi)
    p = replace(p, carry_weight=peso, carry_scale=SCALA)
    r = lg.simula(m, mercati, p=p, carry=carry if peso > 0 else None, carry_ok=ok, **kw)
    r.update(lg.valuta_curva(r["curva"], PROVE_DSR))
    r["nome"], r["carry"] = nome, carry
    return r


PROVE = (
    ("carry", "Carry, {n} coppie, rischio 8%", "coppie", {"peso": 1.0}),
    ("r4", "Carry, rischio 4%", "coppie", {"peso": 1.0, "p": Params(target_vol=0.04)}),
    ("r12", "Carry, rischio 12%", "coppie", {"peso": 1.0, "p": Params(target_vol=0.12)}),
    ("spread2", "Carry, spread doppio", "coppie", {"peso": 1.0, "costo_x": 2.0}),
    ("prezzi", "Carry senza swap né spread (solo i prezzi)", "coppie", {"peso": 1.0, "costo_x": 0.0, "swap": False}),
    ("ea_carry", "EA come dal vivo: trend 70% + carry 30% sulle valute", "tutti", {"peso": PESO_EA, "netto": False}),
    ("ea", "EA senza carry (studio largo)", "tutti", {"peso": 0.0}),
)


def analyse(m: lg.Mondo, tassi: pd.DataFrame | None = None) -> dict:
    tassi = leggi_tassi() if tassi is None else tassi
    cp, tutti = coppie(m, tassi), lg.scegli(m)
    ideali = {"lotti_veri": False, "conto": lg.CONTO_IDEALE}
    b = {k: prova(m, cp if dove == "coppie" else tutti, nome.format(n=len(cp)), tassi=tassi, **ideali, **kw)
         for k, nome, dove, kw in PROVE}
    conti = {c: prova(m, cp, f"Lotti veri, conto da {_n(c)} $", 1.0, tassi=tassi, conto=c) for c in lg.CONTI}
    rif = b["carry"]["test"]["annuo_pct"]
    ea, eac = b["ea"], b["ea_carry"]
    giudizio = {
        "funziona": bool(b["carry"]["test"]["annuo_pct"] > 0 and b["carry"]["psr_test"] >= 0.95
                         and b["carry"]["dev"]["annuo_pct"] > 0),
        "aiuta_ea": bool(eac["dev"]["annuo_pct"] > ea["dev"]["annuo_pct"]
                         and eac["test"]["annuo_pct"] > ea["test"]["annuo_pct"]),
        "conto_minimo": next((c for c in lg.CONTI if conti[c]["test"]["annuo_pct"] >= rif - 1.0), None),
    }
    fuori = [mk.nome for mk in lg.scegli(m, ("valute",)) if not ha_tassi(mk, tassi)]
    return {"b": b, "conti": conti, "giudizio": giudizio, "mondo": m, "fuori": fuori}


# ----------------------------------------------------------------------------- testo

def _anni(c: pd.Series, fine: pd.Timestamp) -> tuple[float, float]:
    return ((pd.Timestamp(lg.FINE_DEV) - c.index[0]).days / 365.25, (fine - pd.Timestamp(lg.INIZIO_TEST)).days / 365.25)


def _con_prezzo(m: lg.Mondo, nome: str) -> np.ndarray:
    mk = next(x for x in lg.scegli(m) if x.nome == nome)
    ok = np.zeros(len(m.cal), bool)
    for s, _ in lg.pezzi_di(mk, False):
        ok |= np.isfinite(s.esec)
    return ok


def _giorni_con_prezzo(m: lg.Mondo, nome: str) -> int:
    return int(_con_prezzo(m, nome).sum())


def _primo_prezzo(m: lg.Mondo, nome: str) -> pd.Timestamp:
    return m.cal[np.flatnonzero(_con_prezzo(m, nome))[0]]


def _per_periodo(df: pd.DataFrame, anni: tuple[float, float]) -> tuple[float, float]:
    return (df.loc[:lg.FINE_DEV].to_numpy().sum() / max(anni[0], 1e-9),
            df.loc[lg.INIZIO_TEST:].to_numpy().sum() / max(anni[1], 1e-9))


def report(res: dict) -> str:
    b, conti, g = res["b"], res["conti"], res["giudizio"]
    ca, ea, eac = b["carry"], b["ea"], b["ea_carry"]
    curva = ca["curva"]
    inizio, fine = curva.index[1], curva.index[-1]
    anni = _anni(curva, fine)
    x10 = 10_000 * curva.iloc[-1] / curva.iloc[0]
    v10 = conti[10_000.0]["curva"].iloc[-1]
    L = [f"# Il carry: l'EA tiene le valute dal lato in cui lo swap si incassa ({len(ca['mercati'])} coppie, dal "
         f"{inizio.year} a oggi)\n"]
    L.append(f"Stessi dati e costi dello studio largo ([`largo.md`](largo.md)): barre da 1 ora del broker fino al "
             f"{_d(fine)}, spread dei tick all'ora delle operazioni, swap di oggi spostati mese per mese con i tassi "
             "del passato. L'EA compra o vende una coppia solo se lo swap di quel lato si incassa, con più peso dove "
             "si incassa di più rispetto alla volatilità. Regole fissate prima di guardare i risultati: inizio di "
             "`research/carry.py`. Conto in dollari.\n")
    L.append("## In breve\n")
    L.append(f"- **Il carry {'funziona' if g['funziona'] else 'non funziona'} secondo la regola decisa prima.** "
             f"Rischio 8%, lotti ideali: {_p(ca['dev']['annuo_pct'])} l'anno dal {inizio.year} al 2017 e "
             f"{_p(ca['test']['annuo_pct'])} l'anno dal 2018 a oggi. Probabilità che il guadagno 2018-2026 non sia "
             f"fortuna: {_p(100 * ca['psr_test'], 0, False)} (serve almeno 95%).")
    sw = _per_periodo(ca["parti"]["swap"], anni)
    pr = _per_periodo(ca["parti"]["prezzo"], anni)
    spd = _per_periodo(ca["parti"]["spread"], anni)
    L.append(f"- **Da dove vengono i soldi (2018-2026, su {_n(lg.CONTO_IDEALE)} $ l'anno):** swap incassati "
             f"{_n(sw[1], 0, True)} $, movimenti dei prezzi {_n(pr[1], 0, True)} $, spread {_n(spd[1], 0, True)} $. "
             f"Fino al 2017: swap {_n(sw[0], 0, True)} $, prezzi {_n(pr[0], 0, True)} $, spread "
             f"{_n(spd[0], 0, True)} $.")
    L.append(f"- **Quanto si soffre:** calo massimo {_p(-ca['tot']['calo_max_pct'], 0, False)} dal punto più alto, "
             f"mese peggiore {_p(ca['tot']['mese_peggiore_pct'])}, mesi in guadagno "
             f"{_p(ca['tot']['mesi_positivi_pct'], 0, False)}.")
    L.append(f"- **10.000 $ dal {_d(inizio)}:** {_n(x10)} $ con i lotti ideali, {_n(v10)} $ con i lotti veri del "
             "broker.")
    L.append(f"- **L'EA come gira dal vivo (trend 70% + carry 30% sulle valute):** {_p(eac['dev']['annuo_pct'])} e "
             f"{_p(eac['test']['annuo_pct'])} l'anno, contro {_p(ea['dev']['annuo_pct'])} e "
             f"{_p(ea['test']['annuo_pct'])} senza carry: il carry {'aiuta' if g['aiuta_ea'] else 'non aiuta'} "
             "l'EA.")
    cm = g["conto_minimo"]
    if cm:
        solo_se = "" if g["funziona"] else ", ma conta solo se il carry funziona"
        L.append(f"- **Conto minimo: {_n(cm)} ${solo_se}.** È il più piccolo dei conti provati che, con i lotti veri "
                 "del broker, rende quasi come i lotti ideali (al massimo 1 punto l'anno in meno nel 2018-2026).\n")
    else:
        L.append(f"- **Nessuno dei conti provati (fino a {_n(lg.CONTI[-1])} $) rende quasi come i lotti ideali** con "
                 "i lotti veri del broker (al massimo 1 punto l'anno in meno nel 2018-2026).\n")

    L.append("## Tutte le prove\n")
    L.append(f"Conto da {_n(lg.CONTO_IDEALE)} $ con lotti ideali. \"Probabilità\" = probabilità che il guadagno "
             "2018-2026 non sia fortuna (PSR).\n")
    L.append(f"| Prova | {inizio.year}-2017 l'anno | Calo massimo | 2018-2026 l'anno | Calo massimo | Probabilità |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for k, *_ in PROVE:
        r = b[k]
        L.append(f"| {r['nome']} | {_p(r['dev']['annuo_pct'])} | {_p(r['dev']['calo_max_pct'], 0)} | "
                 f"{_p(r['test']['annuo_pct'])} | {_p(r['test']['calo_max_pct'], 0)} | "
                 f"{_p(100 * r['psr_test'], 0, False)} |")
    L.append(f"\nSharpe 2018-2026 del carry: {ca['sharpe_test']:.2f}".replace(".", ",") +
             f"; probabilità \"sgonfiata\" per le {PROVE_DSR} prove (DSR): {_p(100 * ca['dsr_test'], 0, False)}.\n")

    L.append("## Con i lotti veri del broker\n")
    L.append(f"| Conto | {inizio.year}-2017 l'anno | 2018-2026 l'anno | Calo massimo | Giorni in posizione (media delle "
             "coppie) |")
    L.append("|---|---:|---:|---:|---:|")
    for c, r in conti.items():
        L.append(f"| {_n(c)} $ | {_p(r['dev']['annuo_pct'])} | {_p(r['test']['annuo_pct'])} | "
                 f"{_p(r['tot']['calo_max_pct'], 0)} | {_p(100 * r['in_pos'].to_numpy().mean(), 0, False)} |")
    L.append(f"| Lotti ideali | {_p(ca['dev']['annuo_pct'])} | {_p(ca['test']['annuo_pct'])} | "
             f"{_p(ca['tot']['calo_max_pct'], 0)} | {_p(100 * ca['in_pos'].to_numpy().mean(), 0, False)} |\n")

    L.append("## Anno per anno\n")
    chiavi = ("carry", "prezzi", "ea_carry", "ea")
    L.append("| Anno | " + " | ".join(b[k]["nome"] for k in chiavi) + " |")
    L.append("|---|" + "---:|" * len(chiavi))
    for a, v in ca["anni"].items():
        etichetta = str(a)
        if a == inizio.year and inizio.month > 1:
            etichetta += f" (dal {_d(inizio)})"
        if a == fine.year:
            etichetta += f" (fino al {_d(fine)})"
        L.append(f"| {etichetta} | " + " | ".join(_p(b[k]["anni"].get(a, float("nan"))) for k in chiavi) + " |")

    L.append("\n## Coppia per coppia\n")
    L.append(f"Lotti ideali, conto da {_n(lg.CONTO_IDEALE)} $: guadagno o perdita di ogni coppia in $ l'anno, costi "
             "compresi, e quanti giorni l'EA l'ha tenuta comprata o venduta.\n")
    L.append("| Coppia | Fino al 2017, $ l'anno | Dal 2018, $ l'anno | Di cui swap dal 2018 | Comprata | Venduta |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for nm in ca["mercati"]:
        d, t = _per_periodo(ca["contrib"][[nm]], anni)
        s_t = _per_periodo(ca["parti"]["swap"][[nm]], anni)[1]
        lato = ca["lato"][nm].to_numpy()
        L.append(f"| {nm} | {_n(d, 0, True)} | {_n(t, 0, True)} | {_n(s_t, 0, True)} | "
                 f"{_p(100 * (lato > 0).mean(), 0, False)} | {_p(100 * (lato < 0).mean(), 0, False)} |")
    if res["fuori"]:
        L.append(f"\nFuori: {', '.join(res['fuori'])} (manca il tasso del passato di una delle due valute).")
    mai = [nm for nm in ca["mercati"] if not ca["lato"][nm].to_numpy().any()]
    if mai:
        L.append("\nMai in posizione: " + "; ".join(
            f"{nm} (il broker ha i prezzi di soli {_giorni_con_prezzo(res['mondo'], nm)} giorni, dal "
            f"{_d(_primo_prezzo(res['mondo'], nm))})" for nm in mai)
                 + ": non arriva ai 250 giorni di storia che servono per entrare.")

    L.append("\n## Soldi del carry\n")
    L.append(f"In media in un anno (conto da {_n(lg.CONTO_IDEALE)} $, lotti ideali):\n")
    L.append(f"| Voce | {inizio.year}-2017, $ l'anno | 2018-2026, $ l'anno |\n|---|---:|---:|")
    for k, nome in (("prezzo", "Movimenti dei prezzi"), ("swap", "Swap"), ("spread", "Spread delle operazioni")):
        L.append(f"| {nome} | {' | '.join(_n(x, 0, True) for x in _per_periodo(ca['parti'][k], anni))} |")
    L.append(f"| **Totale** | {' | '.join(f'**{_n(x, 0, True)}**' for x in _per_periodo(ca['contrib'], anni))} |\n")

    L.append("## Regole e limiti\n")
    L.append("- Regole fissate prima di guardare i risultati: vedi l'inizio di `research/carry.py`.")
    L.append("- Gli swap del passato sono quelli di oggi spostati con la differenza dei tassi a 3 mesi di ogni mese: "
             "il ricarico del broker si suppone uguale a quello di oggi.")
    L.append("- Il segnale usa gli swap del mese prima; dal vivo l'EA legge quelli del giorno.")
    L.append("- Spread di oggi per tutti gli anni (negli anni vecchi erano spesso più larghi): la prova con lo spread "
             "doppio mostra quanto conta.")
    L.append(f"- L'EA parte il {_d(inizio)}: servono 250 + 60 giorni di storia.")
    return "\n".join(L) + "\n"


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
    linee = (("carry", BLU, 2.2, f"Carry, {len(b['carry']['mercati'])} coppie"),
             ("ea_carry", ARANCIO, 1.4, "EA trend 70% + carry 30%"), ("ea", INK, 1.4, "EA senza carry"))
    fine = {}
    for k, col, lw, lab in linee:
        c = 10_000 * b[k]["curva"] / b[k]["curva"].iloc[0]
        ax1.plot(c.index, c.values, color=col, lw=lw, label=lab, zorder=3 if k == "carry" else 2)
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
    ax1.set_title("10.000 \\$ (lotti ideali, rischio 8%, costi veri)", loc="left", fontsize=10.5, color=INK, pad=8)
    c = b["carry"]["curva"]
    dd = 100 * (c / c.cummax() - 1)
    ax2.fill_between(dd.index, dd.values, 0, color=BLU, alpha=0.25, lw=0)
    ax2.plot(dd.index, dd.values, color=BLU, lw=1.2)
    ax2.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: _p(v, 0, False)))
    ax2.set_title("Carry: calo dal punto più alto", loc="left", fontsize=10.5, color=INK, pad=8)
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
    ca = b["carry"]
    fig.suptitle(f"L'EA sul carry delle valute: {_p(ca['dev']['annuo_pct'])} l'anno fino al 2017, "
                 f"{_p(ca['test']['annuo_pct'])} dal 2018", color=INK, fontsize=12.5, x=0.065, ha="left", y=0.965)
    fig.text(0.065, 0.05, "Prezzi del broker. Costi di oggi: spread dei tick all'ora delle operazioni, swap spostati "
             "con i tassi del passato.\nScala dei soldi logaritmica: la stessa distanza in alto è la stessa "
             "percentuale.", color=INK2, fontsize=8.5, ha="left", va="top")
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main(m: lg.Mondo | None = None, cache: Path | None = None) -> dict:
    m = m or lg.prepara(cache=cache)
    res = analyse(m)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "carry.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "carry.png")
    print((RESULTS / "carry.md").read_text(encoding="utf-8"))
    return res


if __name__ == "__main__":
    c = os.environ.get("LARGO_CACHE")
    main(cache=Path(c) if c else None)
