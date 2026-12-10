"""Test dello studio sulle aperture forti (research/aperture.py) con dati finti."""
import numpy as np
import pandas as pd
import pytest

from research import aperture as ap
from tests.test_largo import _scrivi_h1z


def _barre(righe):
    """righe: (ora del server, open, close) -> barre come Serie.prezzi()."""
    t = pd.DatetimeIndex([pd.Timestamp(r[0]) for r in righe])
    o = np.array([r[1] for r in righe], float)
    c = np.array([r[2] for r in righe], float)
    return pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c,
                         "spread_px": 0.0}, index=t)


def _seduta(giorno, o, c, ore=range(16, 23)):
    ore = list(ore)
    return [(f"{giorno} {h:02d}:00", o + (c - o) * i / len(ore), o + (c - o) * (i + 1) / len(ore))
            for i, h in enumerate(ore)]


def test_giornate_orari_giorni_corti_e_barre_giornaliere():
    righe = [("2018-11-15 00:00", 10.0, 11.0), ("2018-11-16 00:00", 11.5, 12.0), ("2018-11-19 00:00", 12.0, 12.5)]
    righe += _seduta("2018-11-20", 100.0, 101.0)
    righe += [("2018-11-21 00:00", 101.0, 101.2)]               # dopo la chiusura del 20 (17 di New York)
    righe += _seduta("2018-11-21", 102.0, 103.0)
    righe += _seduta("2018-11-23", 103.0, 102.0, range(16, 20))  # giorno corto: chiude alle 13 di New York
    righe += [("2018-11-26 15:00", 104.0, 104.5)] + _seduta("2018-11-26", 105.0, 106.0)   # si scambia prima
    righe += _seduta("2018-11-27", 106.0, 107.0) + [("2018-11-27 23:00", 107.0, 108.0)]
    g = ap.giornate(_barre(righe))
    assert list(g.index.strftime("%m-%d")) == ["11-15", "11-16", "11-19", "11-20", "11-21", "11-23", "11-26",
                                               "11-27"]
    assert g.loc["2018-11-16", "apertura"] == 11.5 and g.loc["2018-11-16", "chiusura"] == 12.0
    assert not g.loc["2018-11-16", "oraria"] and np.isnan(g.loc["2018-11-16", "apertura10"])
    d = g.loc["2018-11-20"]
    assert d["oraria"] and not d["prima"] and d["apertura"] == 100.0 and d["chiusura"] == 101.0
    assert d["apertura10"] == pytest.approx(100.0 + 1.0 / 7)
    assert g.loc["2018-11-21", "chiusura"] == 103.0                         # la barra dopo la chiusura non conta
    assert g.loc["2018-11-23", "chiusura"] == 102.0
    d = g.loc["2018-11-26"]
    assert d["prima"] and d["apertura"] == pytest.approx(105.0 + 1.0 / 7)   # entrata alle 10 di New York
    d = g.loc["2018-11-27"]
    assert d["prima"] and d["chiusura"] == 107.0                            # 20 giorni di memoria
    assert ap.giornate(_barre(righe), sempre_prima=True).loc["2018-11-20", "apertura"] == pytest.approx(100 + 1 / 7)


def test_scarti_chiusura_di_ieri_e_frazionamenti():
    giorni = pd.DatetimeIndex(["2020-01-02", "2020-01-03", "2020-01-06", "2020-01-20", "2020-01-21",
                               "2020-01-22", "2020-01-23"])
    g = pd.DataFrame({"apertura": [100, 95, 97, 90, 9.2, 5.6, 6.3], "apertura10": np.nan,
                      "chiusura": [100, 96, 98, 91, 9.0, 6.2, np.nan], "oraria": True, "prima": False},
                     index=giorni)
    s = ap.scarti(g)
    assert np.isnan(s["scarto"].iloc[0])
    assert s.loc["2020-01-03", "scarto"] == pytest.approx(-0.05)
    assert s.loc["2020-01-06", "ieri"] == 96
    assert np.isnan(s.loc["2020-01-20", "scarto"])                          # 14 giorni dopo: niente chiusura di ieri
    assert s.loc["2020-01-21", "frazionamento"] and np.isnan(s.loc["2020-01-21", "scarto"])   # 10 a 1
    assert s.loc["2020-01-22", "scarto"] == pytest.approx(5.6 / 9.0 - 1)    # −38%, non è un multiplo: conta
    assert pd.Timestamp("2020-01-23") not in s.index                         # senza chiusura
    assert list(ap.frazionamento(np.array([-0.5, -0.49, 1.0, 2.0, -0.35, 0.1]))) == [True, True, True, True, False,
                                                                               False]


def test_operazioni_costi_bid_ask_e_commissione():
    giorni = pd.DatetimeIndex(["2020-01-02", "2020-01-03", "2020-01-06", "2020-01-07", "2020-01-08"])
    g = pd.DataFrame({"apertura": [100.0, 95.0, 101.85, 100.0, 94.0], "apertura10": [np.nan, 95.9, 101, 100, 94],
                      "chiusura": [100.0, 97.0, 100.0, 98.0, 95.0], "oraria": True,
                      "prima": [False, False, False, False, True]}, index=giorni)
    costi = {"X": {"apertura9": 0.002, "apertura10": 0.001, "chiusura": 0.0005, "prezzo": 50.0}}
    o = ap.operazioni({"X": g}, costi)
    assert list(o["lato"]) == [1, -1, 1]
    lungo, corto, dieci = o.iloc[0], o.iloc[1], o.iloc[2]
    assert lungo["netto"] == pytest.approx(97 / (95 * 1.002) - 1) and lungo["lordo"] == pytest.approx(97 / 95 - 1)
    assert corto["netto"] == pytest.approx(1 - 100 * 1.0005 / 101.85)
    assert corto["mossa"] == pytest.approx(100 / 101.85 - 1) and corto["lordo"] == pytest.approx(-corto["mossa"])
    assert dieci["netto"] == pytest.approx(95 / (94 * 1.001) - 1)          # si scambia prima: spread delle 10
    o2 = ap.operazioni({"X": g}, costi, spread_x=2.0, commissione=0.02)
    assert o2["netto"].iloc[0] == pytest.approx(97 / (95 * 1.004) - 1 - 0.04 / 50)
    assert list(ap.operazioni({"X": g}, costi, lati=(-1,))["lato"]) == [-1]
    assert len(ap.operazioni({"X": g}, costi, soglia=0.045)) == 2            # il −4,1% dell'8/1 no
    dieci = ap.operazioni({"X": g}, costi, entrata="apertura10")
    assert list(dieci["data"].dt.day) == [3, 6, 8]                           # scarti alle 10: −4,1%, +4,1%, −4,1%
    assert dieci["netto"].iloc[0] == pytest.approx(97 / (95.9 * 1.001) - 1)


def test_curva_quota_e_massimo():
    cal = pd.bdate_range("2021-03-01", periods=3)
    ops = pd.DataFrame({"titolo": ["A", "B"] + list("CDEFGH"), "data": [cal[0]] * 2 + [cal[2]] * 6,
                        "netto": [0.04, -0.02] + [0.01] * 6})
    c = ap.curva(ops, cal)
    assert c.iloc[0] == ap.CONTO and c.index[0] == cal[0] - pd.Timedelta(days=1)
    assert c.iloc[1] == pytest.approx(10_000 * (1 + 0.25 * 0.02))
    assert c.iloc[2] == pytest.approx(c.iloc[1])
    assert c.iloc[3] == pytest.approx(c.iloc[2] * 1.01)                      # 6 operazioni: 1/6 del conto l'una


def test_trova_file_e_sessioni():
    nomi = ["APPLE", "MICROSOFT", "MICRONTECHNOLOGY", "ALPHABETCLASSA", "UNITEDH", "AMD", "META", "US500"]
    assert ap.trova_file(nomi) == {"AAPL": "APPLE", "MSFT": "MICROSOFT", "MU": "MICRONTECHNOLOGY",
                                   "GOOGL": "ALPHABETCLASSA", "UNH": "UNITEDH", "AMD": "AMD", "META": "META"}
    with pytest.raises(ValueError):
        ap.trova_file(["NETFLIXA", "NETFLIXB"])
    s = pd.DataFrame({"simbolo": ["A", "A", "B", "B"], "giorno": [1, 2, 1, 6], "da": ["16:30", "16:30", "16:30",
                                                                                         "10:00"],
                      "a": ["23:00"] * 4})
    assert not ap.apre_prima(s, "A") and not ap.apre_prima(s, "B")          # il sabato non conta
    s.loc[1, "da"] = "11:00"
    assert ap.apre_prima(s, "A") and not ap.apre_prima(s, "C") and not ap.apre_prima(None, "A")


# ----------------------------------------------------------------------------- studio intero

def _titolo(rng, giorni, prezzo, prima=False, split=None):
    """Prezzi finti: aperture forti nel 10% dei giorni, e dopo l'apertura forte il prezzo torna indietro dell'1%."""
    t, o, c = [], [], []
    ieri = prezzo
    for d in giorni:
        grande = rng.random() < 0.10 and d != split
        scarto = rng.choice([-1, 1]) * rng.uniform(0.045, 0.08) if grande else rng.normal(0, 0.01)
        a = ieri * (1 + scarto)
        ch = a * (1 + (-np.sign(scarto) * 0.01 if grande else 0.0) + rng.normal(0, 0.005))
        if d == split:                                       # frazionamento 10 a 1
            a, ch = a / 10, ch / 10
        base = d.value // 60_000_000_000
        if d < pd.Timestamp("2018-11-20"):                   # una sola barra al giorno, alle 00:00 del server
            t.append(base)
            o.append(a)
            c.append(ch)
        else:
            for h in (range(11, 23) if prima else range(16, 23)):
                if h < 16:                                   # prima delle 9 di New York
                    po, pc = ieri + (a - ieri) * (h - 11) / 5, ieri + (a - ieri) * (h - 10) / 5
                else:
                    po, pc = a * (ch / a) ** ((h - 16) / 7), a * (ch / a) ** ((h - 15) / 7)
                t.append(base + 60 * h)
                o.append(po)
                c.append(pc)
        ieri = ch
    return np.array(t, np.int64), np.array(o), np.array(c)


@pytest.fixture(scope="module")
def cartella_azioni(tmp_path_factory):
    d = tmp_path_factory.mktemp("azioni")
    rng = np.random.default_rng(7)
    giorni = pd.bdate_range("2015-01-02", "2024-12-31")
    nomi = {"APPLE": dict(prezzo=100.0), "MICRONTECHNOLOGY": dict(prezzo=80.0, prima=True),
            "UNITEDH": dict(prezzo=200.0, split=pd.Timestamp("2021-06-01"))}
    sim, ses, spr = [], [], []
    for nome, kw in nomi.items():
        t, o, c = _titolo(rng, giorni, **kw)
        _scrivi_h1z(d, nome, t, o, c, 0.01, 2)
        sim.append(f"{nome},{nome},0.01,{c[-1]:.2f}")
        for g in range(1, 6):
            ses.append(f"{nome},{g},{'11:00' if kw.get('prima') else '16:30'},23:00")
        for h, med, p90 in ((16, 6, 10), (17, 4, 6), (22, 4, 5)):
            spr.append(f"{nome},{h},1000,{med},{med},{p90}")
    (d / "info_20241231_2300.txt").write_text(
        "[generale]\nversione=2\nperiodo=H1\n\n[simboli]\nnostro,broker,point,bid\n" + "\n".join(sim) +
        "\n\n[sessioni]\nsimbolo,giorno,da,a\n" + "\n".join(ses) +
        "\n\n[spread_tick]\nsimbolo,ora,tick,media,mediana,p90\n" + "\n".join(spr) + "\n", encoding="cp1252")
    return d


def test_studio_intero_dai_file(cartella_azioni, tmp_path):
    dati = ap.carica(cartella_azioni)
    assert set(dati["giorni"]) == {"AAPL", "MU", "UNH"} and "NVDA" in dati["mancanti"]
    assert dati["note"]["MU"]["prima"] and not dati["note"]["AAPL"]["prima"]
    assert dati["note"]["AAPL"]["orarie_dal"] == pd.Timestamp("2018-11-20")
    c = dati["costi"]["AAPL"]
    prezzo = c["prezzo"]
    assert c["apertura9"] == pytest.approx(0.10 / prezzo) and c["chiusura"] == pytest.approx(0.04 / prezzo)
    g = dati["giorni"]["UNH"]
    s = ap.scarti(g)
    assert s.loc["2021-06-01", "frazionamento"]

    res = ap.analyse(dati)
    b = res["b"]
    pr = b["principale"]
    assert pr["prima"]["n"] >= ap.MIN_OPERAZIONI and pr["video"]["n"] > 30
    assert (pr["ops"]["scarto"].abs() < 0.3).all()                            # il frazionamento non è un'operazione
    assert pr["prima"]["lordo"] > 0.7 and pr["prima"]["netto"] < pr["prima"]["lordo"]
    assert res["giudizio"] == {"non_si_puo_dire": False, "funziona": True, "video_torna": True}
    assert res["video"]["video"]["cali"] > 0.7 and res["video"]["video"]["rialzi"] < -0.7
    assert b["dieci"]["prima"]["n"] < pr["prima"]["n"]                         # solo i giorni con le barre da 1 ora
    assert b["cali"]["prima"]["n"] + b["rialzi"]["prima"]["n"] == pr["prima"]["n"]
    assert b["spread2"]["prima"]["netto"] < pr["prima"]["netto"]
    assert b["s2"]["prima"]["n"] > pr["prima"]["n"] > b["s6"]["prima"]["n"]
    mu = pr["ops"][(pr["ops"]["titolo"] == "MU") & pr["ops"]["oraria"]].iloc[0]
    gm = dati["giorni"]["MU"].loc[mu["data"]]
    assert mu["mossa"] == pytest.approx(gm["chiusura"] / gm["apertura10"] - 1)  # entrata alle 10
    assert abs(res["tutti"]["prima"]["media"]) < 0.2
    f = res["fasce"]
    assert len(f) == 2 * (len(ap.FASCE) - 1)
    assert f[(f["periodo"] == "prima") & (f["fascia"] == 0)]["media"].iloc[0] > 0.5

    testo = ap.report(res)
    assert "La regola funziona" in testo and "I numeri del video tornano" in testo
    assert "| MU |" in testo and "alle 10" in testo and "Mancano: MSFT" in testo
    ap.plot(res, tmp_path / "aperture.png")
    assert (tmp_path / "aperture.png").stat().st_size > 10_000


def test_senza_prezzi_prima_del_2023():
    giorni = pd.bdate_range("2023-03-01", "2024-06-28")
    rng = np.random.default_rng(3)
    g = {}
    for tk in ("AAPL", "TSLA"):
        c = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, giorni.size)))
        a = np.r_[100, c[:-1]] * (1 + rng.normal(0, 0.03, giorni.size))
        g[tk] = pd.DataFrame({"apertura": a, "apertura10": np.nan, "chiusura": c, "oraria": True, "prima": False},
                             index=giorni)
    costi = {tk: {"apertura9": 0.001, "apertura10": 0.001, "chiusura": 0.001, "prezzo": 100.0} for tk in g}
    note = {tk: {"dal": giorni[0], "orarie_dal": giorni[0], "prima": False} for tk in g}
    res = ap.analyse({"giorni": g, "costi": costi, "note": note, "mancanti": []})
    assert res["giudizio"]["non_si_puo_dire"] and not res["giudizio"]["funziona"]
    assert res["b"]["principale"]["prima"]["n"] == 0 and res["b"]["principale"]["video"]["n"] > 0
    testo = ap.report(res)
    assert "Non si può dire" in testo and "Prima del 2023 il broker non ha i prezzi" in testo
