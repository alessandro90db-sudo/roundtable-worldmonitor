"""Test dello studio largo (research/largo.py) con dati finti."""
import numpy as np
import pandas as pd
import pytest

from research import largo as lg
from research import simboli as sm
from research.mt5data import codifica

MIN = lg.MIN_GIORNO


def _minuti(giorni: pd.DatetimeIndex, ore) -> np.ndarray:
    """Minuti dal 1970 delle barre da 1 ora dei giorni dati, alle ore indicate."""
    base = giorni.values.astype("datetime64[m]").astype(np.int64)
    return (base[:, None] + 60 * np.asarray(ore)[None, :]).ravel()


# ----------------------------------------------------------------------------- cambio di contratto

def _coppia(salti: dict, giorni=None, rumore=0.0002, seed=1):
    """CFD a pronti (ore 1-21) e CFD sui futures (ore 0-23) con la base che salta all'inizio dei giorni dati."""
    rng = np.random.default_rng(seed)
    giorni = giorni if giorni is not None else pd.bdate_range("2016-01-04", periods=300)
    tf = _minuti(giorni, range(24))
    tr = _minuti(giorni, range(1, 22))
    pf = 1000 * np.exp(np.cumsum(rng.normal(0, 0.002, tf.size)))      # prezzo del mercato a ogni ora
    base = 0.003 + rng.normal(0, rumore, tf.size)
    veri = []
    for g, salto in salti.items():
        k = np.searchsorted(tf, _minuti(giorni[[g]], [0])[0])
        base[k:] += salto
        veri.append((k, salto))
    cf = pf * np.exp(base)
    cr = pf[np.isin(tf, tr)]
    return tf, cf, tr, cr, pf, base, veri


def test_cambi_di_contratto_trovati_con_ora_e_salto():
    salti = {60: -0.006, 123: -0.005, 186: 0.004, 249: -0.007}
    tf, cf, tr, cr, pf, base, veri = _coppia(salti)
    rl = lg.cambi_contratto(tf, cf, tr, cr)
    assert len(rl) == 4
    for (k, salto), (_, r) in zip(veri, rl.iterrows()):
        # ultima barra comune prima del salto: le 21 del giorno prima; il salto vale dalla barra dopo (le 22)
        assert r["t"] == tf[k - 2]
        assert r["salto"] == pytest.approx(salto, abs=0.001)
        vero = cf[k] - cf[k] / np.exp(salto)               # salto in prezzo alla stessa ora
        assert r["D"] == pytest.approx(vero, rel=0.2)


def test_niente_cambi_senza_salti_e_con_un_salto_che_torna():
    tf, cf, tr, cr, *_ = _coppia({})
    assert lg.cambi_contratto(tf, cf, tr, cr).empty
    tf, cf, tr, cr, pf, base, _ = _coppia({})
    k = np.searchsorted(tr, tf[5000])
    cr = cr.copy()
    cr[k] *= 1.01                                           # una barra sbagliata nel prezzo a pronti
    assert lg.cambi_contratto(tf, cf, tr, cr).empty


def test_due_salti_vicini_vale_il_piu_grande():
    tf, cf, tr, cr, *_ = _coppia({100: -0.004, 104: -0.009})
    rl = lg.cambi_contratto(tf, cf, tr, cr)
    assert len(rl) == 1 and rl["salto"].iloc[0] == pytest.approx(-0.009, abs=0.001)


def test_rapporti_tolgono_i_salti_tra_due_chiusure():
    rng = np.random.default_rng(9)
    cal = pd.bdate_range("2020-01-01", periods=400)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(cal))))
    c[rng.choice(len(cal), 40, replace=False)] = np.nan       # giorni senza barre
    s = lg.Strumento("X", "X", "indici", True, 0.01, 1.0, "USD", 0.01, 0.01)
    s.chiusura, s.t_chiusura = c, _minuti(cal, [22])
    s.roll_t = np.sort(rng.choice(s.t_chiusura, 12, replace=False)) - 30
    s.roll_d = rng.normal(0, 2, 12)
    r = lg.rapporti(s)
    k = np.flatnonzero(np.isfinite(c))
    atteso = np.full(len(cal), np.nan)
    for a, z in zip(k[:-1], k[1:]):
        atteso[z] = (c[z] - s.rolls(int(s.t_chiusura[a]), int(s.t_chiusura[z]))[0]) / c[a]
    assert np.array_equal(np.isnan(r), np.isnan(atteso)) and r[k[1:]] == pytest.approx(atteso[k[1:]])


def test_rolls_conta_i_salti_tra_due_operazioni():
    s = lg.Strumento("X", "X", "indici", True, 0.01, 1.0, "USD", 0.01, 0.01)
    s.roll_t, s.roll_d = np.array([100, 200, 300]), np.array([1.0, -2.0, 4.0])
    assert s.rolls(0, 99) == (0.0, 0)
    assert s.rolls(0, 100) == (1.0, 1)                     # alla barra del cambio il prezzo è già nuovo
    assert s.rolls(100, 300) == (2.0, 2)                    # il cambio delle 100 è già contato prima
    assert s.rolls(50, 1000) == (3.0, 3)


# ----------------------------------------------------------------------------- barre, ore, giorni

def test_barre_sbagliate():
    rng = np.random.default_rng(3)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.001, 400)))
    o = np.r_[c[0], c[:-1]]
    c[50] *= 1.05                                           # chiusura sbagliata che torna indietro
    c[200:] *= 1.05                                         # salto vero che resta
    o[200:] = c[200:] / 1.0003
    o[300] *= 0.95                                          # apertura sbagliata: la barra chiude dove doveva
    ok = lg.togli_barre_sbagliate(o, c)
    assert not ok[50] and not ok[300]
    assert ok.sum() == 398


def test_barre_sbagliate_con_barre_giornaliere_prima():
    rng = np.random.default_rng(4)
    giorni = pd.bdate_range("2015-01-01", periods=900)
    t = np.r_[_minuti(giorni[:600], [0]), _minuti(giorni[600:], range(1, 23))]   # prima una barra al giorno
    sig = np.where(np.arange(t.size) < 600, 0.01, 0.001)
    c = 100 * np.exp(np.cumsum(rng.normal(0, sig)))
    c[300] *= 1.035                                         # rimbalzo normale tra due giorni (3,5 volte il tipico)
    c[3000] *= 1.035                                        # tra due ore è una barra sbagliata
    o = np.r_[c[0], c[:-1]]
    assert not lg.togli_barre_sbagliate(o, c)[300]          # con una misura unica la toglierebbe
    ok = lg.togli_barre_sbagliate(o, c, t)
    assert ok[300] and not ok[3000]


def test_ora_delle_operazioni():
    st = pd.DataFrame({"ora": range(24), "tick": [10] * 24, "media": [30.0] * 24})
    st.loc[17, "tick"] = 500                               # la più liquida
    st.loc[3, "media"] = 29.0                              # la più economica, poco liquida ma entro il 5%
    st.loc[23, ["media", "tick"]] = (20.0, 900)             # ancora più economica, ma senza barre
    t = _minuti(pd.bdate_range("2024-01-01", periods=300), range(1, 23))
    assert lg.ora_operazioni(st, t) == (17, 30.0)
    st.loc[5, "media"] = 25.0                              # ora ben più economica: vince lei
    assert lg.ora_operazioni(st, t) == (5, 25.0)


def test_ora_delle_operazioni_senza_tick():
    st = pd.DataFrame({"ora": range(24), "tick": [0] * 24, "media": [np.nan] * 24,
                       "media_barre": [40.0] * 24})
    st.loc[23, "media_barre"] = 10.0                       # la più economica, ma senza barre negli ultimi giorni
    st.loc[[9, 14], "media_barre"] = 30.0                  # pari: vince la prima
    t = _minuti(pd.bdate_range("2024-01-01", periods=300), range(1, 23))
    assert lg.ora_operazioni(st, t) == (9, 30.0)
    assert lg.ora_operazioni(st, t, spread_ora=45.0) == (9, 45.0)      # il più grande dei due
    assert lg.ora_operazioni(st, t, spread_ora=12.0) == (9, 30.0)
    with pytest.raises(ValueError):
        lg.ora_operazioni(st.drop(columns="media_barre"), t, spread_ora=45.0)


def test_chiusure_e_prezzi_d_esecuzione():
    g = pd.bdate_range("2024-03-04", periods=3)
    t = np.r_[_minuti(g[:1], [9, 15, 16, 22]), _minuti(g[1:2], [10, 17]), _minuti(g[2:], [8, 12])]
    o = np.arange(t.size, dtype=float) + 100
    c = o + 0.5
    g_cal = np.r_[g.values.astype("datetime64[D]").astype(np.int64), 30_000]
    out = lg.giornaliere(t, o, c, 16, g_cal)
    assert out["chiusura"][:3].tolist() == [103.5, 105.5, 107.5] and np.isnan(out["chiusura"][3])
    assert out["esec"][:3].tolist() == [102.0, 105.0, 107.0]    # l'ultimo giorno finisce prima delle 16
    assert out["t_esec"][0] == t[2] and out["t_chiusura"][1] == t[5]


def test_calendario_tiene_i_giorni_con_almeno_meta_degli_strumenti():
    giorni = {"A": np.array([1, 2, 3, 4, 5]), "B": np.array([1, 2, 4, 5]), "C": np.array([3, 4, 5]),
              "D": np.array([1, 5])}
    # giorno 2: 2 su 3 già quotati (C non ancora); giorno 3: 2 su 4; giorno 4: 3 su 4
    assert lg.calendario(giorni).tolist() == [1, 2, 3, 4, 5]
    giorni["B"] = np.array([1, 5])
    giorni["A"] = np.array([1, 2, 4, 5])
    assert lg.calendario(giorni).tolist() == [1, 4, 5]     # il 2: 1 su 3; il 3: 1 su 4


def test_cambi_in_dollari_con_la_chiusura_del_giorno_prima():
    fx = lg.cambi_usd({("EUR", "USD"): np.array([1.10, np.nan, 1.20]), ("USD", "JPY"): np.array([100.0, 110, 120])},
                      3)
    assert fx["EUR"].tolist() == [1.10, 1.10, 1.10]
    assert fx["JPY"] == pytest.approx([0.01, 0.01, 1 / 110])
    assert fx["USD"].tolist() == [1, 1, 1] and fx["HKD"][0] == pytest.approx(1 / 7.8)


# ----------------------------------------------------------------------------- swap

def test_swap_annuo_come_quello_di_una_notte():
    oro = sm.Spec("XAUUSD", "XAUUSD", "Gold", 0.01, 100.0, "USD", 0.01, 0.01, 1, -52.8, 33.3, 3, np.zeros(24))
    for lato, v in ((1.0, -52.8), (-1.0, 33.3)):
        notte = lg.swap_annuo(1, v, 0.01, 100.0, 2000.0) * 2000.0 * 100.0 / 365
        assert notte == pytest.approx(sm.swap_per_lotto(oro, 2000.0, lato))
    indice = sm.Spec("US500", "US500", "", 0.01, 1.0, "USD", 0.1, 0.1, 6, -7.0, 1.0, 5, np.zeros(24))
    notte = lg.swap_annuo(6, -7.0, 0.01, 1.0, 6000.0) * 6000.0 / 365
    assert notte == pytest.approx(sm.swap_per_lotto(indice, 6000.0, 1.0))
    assert lg.swap_annuo(2, -1.5, 0.01, 10.0, 50.0, conv=2.0) == pytest.approx(-1.5 * 2 * 365 / 500)
    assert lg.swap_annuo(0, -1.5, 0.01, 10.0, 50.0) == 0.0 and lg.swap_annuo(1, 0.0, 0.01, 1, 1) == 0.0


def test_swap_spostati_con_i_tassi():
    mesi = pd.period_range("2010-01", "2010-12", freq="M")
    tassi = pd.DataFrame({"USD": np.linspace(0.0, 1.1, 12), "EUR": np.linspace(2.0, 0.9, 12), "JPY": 0.1},
                         index=mesi)
    oggi = mesi[-1]
    eurusd = lg.spostamento("valute", False, "USD", "EUR", tassi, mesi, oggi)
    assert eurusd[0] == pytest.approx(((2.0 - 0.9) - (0.0 - 1.1)) / 100)        # a gennaio +2,2 punti ai long
    assert eurusd[-1] == 0.0
    ger = lg.spostamento("indici", False, "EUR", "EUR", tassi, mesi, oggi)
    assert ger[0] == pytest.approx(-(2.0 - 0.9) / 100)                            # tasso più alto: long pagano di più
    hk = lg.spostamento("indici", False, "HKD", "HKD", tassi, mesi, oggi)
    assert hk[0] == pytest.approx(1.1 / 100)                                     # dollaro di Hong Kong = tasso USA
    assert not lg.spostamento("indici", False, "SGD", "SGD", tassi, mesi, oggi).any()
    assert not lg.spostamento("indici", True, "USD", "USD", tassi, mesi, oggi).any()
    assert not lg.spostamento("energia", False, "USD", "USD", tassi, mesi, oggi).any()


def test_swap_cumulati_contano_le_notti_come_l_ea():
    cal = pd.bdate_range("2025-06-02", "2025-07-31")
    mesi = pd.period_range("2025-06", "2025-07", freq="M")
    sl = pd.Series([0.0365, 0.073], index=mesi)
    ss = pd.Series([-0.0365, -0.0365], index=mesi)
    for triplo in (3, 5):
        cl, cs = lg.swap_cumulati(sl, ss, triplo, cal)
        for a, b in ((0, 1), (2, 3), (4, 5), (0, 5), (3, 20)):
            if cal[b] < pd.Timestamp("2025-07-01"):
                assert cl[b] - cl[a] == pytest.approx(0.0001 * sm.notti(cal[a], cal[b], triplo))
            assert cs[b] - cs[a] == pytest.approx(-0.0001 * sm.notti(cal[a], cal[b], triplo))
    cl, _ = lg.swap_cumulati(sl, ss, 3, cal)
    k = cal.get_loc(pd.Timestamp("2025-07-07"))                                  # lunedì di luglio
    assert cl[k + 5] - cl[k] == pytest.approx(7 * 0.073 / 365)                   # una settimana = 7 notti


# ----------------------------------------------------------------------------- il conto

def _strumento(nome, cal, chiusura, esec, futuro=False, spread=0.0, roll_t=(), roll_d=()):
    s = lg.Strumento(nome, nome, "indici", futuro, 0.01, 1.0, "USD", 0.01, 0.01, ora=16, spread=spread)
    s.chiusura, s.esec = np.asarray(chiusura, float), np.asarray(esec, float)
    s.t_chiusura, s.t_esec = _minuti(cal, [23]), _minuti(cal, [16])
    s.inizio = cal[0]
    z = np.zeros(len(cal))
    s.swap_cum = {"spostati": (z, z), "oggi": (z, z)}
    s.roll_t, s.roll_d = np.asarray(roll_t, np.int64), np.asarray(roll_d, float)
    return s


def _prezzi(n, seed=5, deriva=0.0015):
    rng = np.random.default_rng(seed)
    p = 1000 * np.exp(np.cumsum(deriva + rng.normal(0, 0.01, n)))
    e = np.sqrt(np.r_[p[0], p[:-1]] * p)                    # alle 16, tra la chiusura di ieri e quella di oggi
    return p, e


def _mondo(cal, mercati):
    return lg.Mondo(cal, mercati, {"USD": np.ones(len(cal))}, np.zeros(len(cal)))


def _somma_parti(r):
    return r["contrib"].to_numpy().sum()


def test_cambi_di_contratto_non_contano_come_guadagno():
    cal = pd.bdate_range("2016-01-04", periods=800)
    p, e = _prezzi(len(cal))
    rolls = np.arange(63, len(cal), 63)                     # un cambio ogni 3 mesi, a mezzanotte
    k = 0.98 ** np.searchsorted(rolls, np.arange(len(cal)), side="right")   # il futuro scende del 2% a ogni cambio
    roll_t = _minuti(cal[rolls], [0])
    roll_d = (k[rolls] - k[rolls - 1]) * p[rolls]
    pronti = lg.Mercato("A", "indici", [(_strumento("A", cal, p, e), cal[0])])
    fut = lg.Mercato("A", "indici", [(_strumento("AF", cal, k * p, k * e, True, roll_t=roll_t, roll_d=roll_d),
                                      cal[0])])
    ciechi = lg.Mercato("A", "indici", [(_strumento("AF", cal, k * p, k * e, True), cal[0])])
    kw = {"lotti_veri": False, "costo_x": 0.0, "conto": 100_000.0}
    r = {nome: lg.simula(_mondo(cal, [mk]), [mk], **kw) for nome, mk in (("p", pronti), ("f", fut), ("c", ciechi))}
    guadagno = {k_: r[k_]["curva"].iloc[-1] - 100_000.0 for k_ in r}
    assert guadagno["p"] > 10_000                           # il trend guadagna
    assert abs(guadagno["f"] - guadagno["p"]) < 0.05 * guadagno["p"]
    assert guadagno["c"] < guadagno["p"] - 4_000            # senza togliere i salti si perde il 2% ogni 3 mesi
    for x in r.values():
        assert x["curva"].iloc[-1] - x["curva"].iloc[0] == pytest.approx(_somma_parti(x))


def test_passaggio_dal_pronti_al_futuro():
    cal = pd.bdate_range("2016-01-04", periods=700)
    p, e = _prezzi(len(cal), seed=7)
    a, f = _strumento("A", cal, p, e, spread=100.0), _strumento("AF", cal, p, e, True, spread=60.0)
    mk = lg.Mercato("A", "indici", [(a, cal[0]), (f, cal[500])], pronti=a)
    m = _mondo(cal, [mk])
    sc = lg.segnale(mk.pezzi, cal)
    assert sc == pytest.approx(p)                           # il segnale continua senza salti
    r = lg.simula(m, [mk], lotti_veri=False, conto=100_000.0)
    solo = lg.simula(m, [mk], lotti_veri=False, conto=100_000.0, solo_pronti=True)
    assert r["in_pos"]["A"].loc[cal[499]] and r["in_pos"]["A"].loc[cal[500]]
    assert r["scambi"] >= solo["scambi"] + 2
    # il giorno del passaggio: chiusi i lotti del pronti (mezzo spread) e aperti quelli del futuro (mezzo spread)
    giorno = r["parti"]["spread"]["A"].loc[cal[500]]
    assert giorno < 0 and solo["parti"]["spread"]["A"].loc[cal[500]] == 0.0
    assert r["curva"].iloc[-1] - r["curva"].iloc[0] == pytest.approx(_somma_parti(r))
    # dopo il passaggio lo spread è quello del futuro, più basso
    assert r["parti"]["spread"]["A"].loc[cal[501]:].sum() > solo["parti"]["spread"]["A"].loc[cal[501]:].sum()


def test_dati_che_finiscono_prima_chiudono_la_posizione():
    cal = pd.bdate_range("2016-01-04", periods=700)
    p, e = _prezzi(len(cal), seed=13)
    pf, ef = p.copy(), e.copy()
    pf[520:], ef[520:] = np.nan, np.nan                     # i dati finiscono più di 30 giorni prima
    a, b = _strumento("A", cal, p, e, spread=50.0), _strumento("B", cal, pf, ef, spread=50.0)
    mk = [lg.Mercato("A", "indici", [(a, cal[0])]), lg.Mercato("B", "indici", [(b, cal[0])])]
    r = lg.simula(_mondo(cal, mk), mk, lotti_veri=False, conto=100_000.0)
    assert r["finiti"] == {"B": cal[519]}
    assert r["in_pos"]["B"].loc[cal[518]] and not r["in_pos"]["B"].loc[cal[519]:].any()
    assert r["in_pos"]["A"].loc[cal[600]:].any()
    assert r["contrib"]["B"].loc[cal[520]:].abs().sum() == 0
    assert r["curva"].notna().all()
    assert r["curva"].iloc[-1] - r["curva"].iloc[0] == pytest.approx(_somma_parti(r))
    pf[680:] = np.nan                                        # meno di 30 giorni: resta dentro
    pf[520:680], ef[520:680] = p[520:680], e[520:680]
    b.chiusura, b.esec = pf, np.where(np.isfinite(pf), e, np.nan)
    assert lg.simula(_mondo(cal, mk), mk, lotti_veri=False, conto=100_000.0)["finiti"] == {}


def test_indice_come_i_futures():
    cal = pd.bdate_range("2016-01-04", periods=600)
    p, e = _prezzi(len(cal), seed=17)
    a = _strumento("A", cal, p, e, spread=50.0)
    a.valuta, a.dividendo, a.swap_long, a.swap_short = "HKD", 0.03, -0.075, 0.015
    fu = lg.Strumento("AF", "A", "indici", True, 1.0, 50.0, "HKD", 0.01, 0.01, ora=9, spread=8.0)
    mesi = pd.period_range(cal[0], cal[-1], freq="M")
    tassi = pd.DataFrame({"USD": 2.0}, index=mesi)
    f = lg.come_futures(a, fu, "Hang Seng", tassi, mesi, cal)
    assert f.file == "AF" and f.futuro and f.scadenze == 12 and f.contratto == 50.0 and f.lotto_min == 0.01
    assert f.spread == pytest.approx(800.0)                 # 8 punti da 1 = 800 punti da 0,01
    assert f.chiusura is a.chiusura and f.dividendo == 0.03 and f.ora == 16
    assert f.swap_long == pytest.approx(-0.025) and f.swap_short == pytest.approx(0.015)   # tasso USA ± 0,5
    cl, cs = f.swap_cum["spostati"]
    k = cal.get_loc(pd.Timestamp("2016-03-07"))            # lunedì
    assert cl[k + 5] - cl[k] == pytest.approx(-0.025 * 7 / 365)   # ogni giorno della settimana, non solo i feriali
    assert cs[k + 5] - cs[k] == pytest.approx(0.015 * 7 / 365)
    # nel conto: le scadenze costano uno spread intero 12 volte l'anno, giorno per giorno
    mk = lg.Mercato("A", "indici", [(f, cal[0])], pronti=a)
    m = lg.Mondo(cal, [mk], {"USD": np.ones(len(cal)), "HKD": np.full(len(cal), 1 / 7.8)}, np.zeros(len(cal)))
    r = lg.simula(m, [mk], lotti_veri=False, conto=100_000.0)
    assert r["in_pos"]["A"].any() and r["parti"]["cambi"]["A"].sum() < 0
    assert r["curva"].iloc[-1] - r["curva"].iloc[0] == pytest.approx(_somma_parti(r))
    senza = lg.simula(m, [mk], lotti_veri=False, conto=100_000.0, costo_x=0.0)
    assert senza["parti"]["cambi"].to_numpy().sum() == 0


def test_swap_dividendi_e_lotti_veri():
    cal = pd.bdate_range("2016-01-04", periods=600)
    p, e = _prezzi(len(cal), seed=11)
    a = _strumento("A", cal, p, e, spread=50.0)
    a.dividendo = 0.02
    mesi = pd.period_range(cal[0], cal[-1], freq="M")
    a.swap_cum["spostati"] = lg.swap_cumulati(pd.Series(-0.05, index=mesi), pd.Series(0.01, index=mesi), 5, cal)
    mk = lg.Mercato("A", "indici", [(a, cal[0])], pronti=a)
    m = _mondo(cal, [mk])
    r = lg.simula(m, [mk], lotti_veri=False, conto=100_000.0)
    # trend in salita: si sta long, si pagano swap e si incassano dividendi
    assert r["parti"]["swap"]["A"].sum() < 0 and r["parti"]["dividendi"]["A"].sum() > 0
    senza = lg.simula(m, [mk], lotti_veri=False, conto=100_000.0, swap=False, dividendi=False)
    assert senza["parti"]["swap"].to_numpy().sum() == 0 and senza["parti"]["dividendi"].to_numpy().sum() == 0
    a.lotto_min = a.lotto_passo = 100.0                     # lotto minimo enorme: con 10.000 $ non si apre niente
    vero = lg.simula(m, [mk], lotti_veri=True, conto=10_000.0)
    assert not vero["in_pos"].to_numpy().any() and vero["curva"].iloc[-1] == 10_000.0


# ----------------------------------------------------------------------------- tutto, dai file

def _scrivi_h1z(d, nome, t, o, c, point, digits):
    anni = pd.to_datetime(t * 60, unit="s").year.to_numpy()
    with open(d / f"{nome}.h1z", "wb") as f:
        for a in np.unique(anni):
            m = anni == a
            oi, ci = np.round(o[m] / point).astype(np.int64), np.round(c[m] / point).astype(np.int64)
            testo = codifica(nome, int(a), nome, point, digits, t[m], oi, np.maximum(oi, ci), np.minimum(oi, ci), ci,
                             np.zeros(m.sum(), np.int64), periodo="H1")
            f.write(f"P {a} {len(testo)} {len(testo)}\n".encode() + testo)


SIMBOLI = {   # nome: (inizio, ore, prezzo, vol al giorno, point, cifre, contratto, base, profitto, swap, spread)
    "US500": ("2015-01-01", range(1, 23), 2000.0, 0.010, 0.01, 2, 1.0, "USD", "USD", (6, -7.0, 1.0, 5), 50),
    "SPFUT": ("2016-01-04", range(0, 24), 2000.0, 0.010, 0.01, 2, 1.0, "USD", "USD", (2, 0.0, 0.0, 5), 40),
    "GER40": ("2015-01-01", range(9, 23), 10000.0, 0.012, 0.01, 2, 1.0, "EUR", "EUR", (6, -5.5, -0.5, 5), 120),
    "USOIL": ("2015-01-01", range(1, 23), 60.0, 0.02, 0.001, 3, 10.0, "USD", "USD", (1, 7.5, -60.0, 5), 30),
    "WTIFUT": ("2015-06-01", range(1, 23), 60.0, 0.02, 0.001, 3, 100.0, "USD", "USD", (2, 0.0, 0.0, 5), 30),
    "EURUSD": ("2015-01-01", range(0, 24), 1.10, 0.005, 0.00001, 5, 100000.0, "EUR", "USD", (1, -6.38, 2.52, 3), 8),
    "XAUUSD": ("2015-01-01", range(1, 24), 1200.0, 0.01, 0.01, 2, 100.0, "XAU", "USD", (1, -52.8, 33.3, 3), 16),
    "TLTX": ("2016-06-01", range(16, 23), 120.0, 0.008, 0.01, 2, 1.0, "USD", "USD", (6, -7.0, 1.0, 5), 3),
    "COPPERFUT": ("2015-01-01", range(1, 23), 3.0, 0.015, 0.0001, 4, 25000.0, "USD", "USD", (2, 0.0, 0.0, 5), 20),
}
UNIVERSO = """mercato,classe,pronti,futuro,u1
# mercati finti per la prova
S&P 500,indici,US500,SPFUT,1
DAX,indici,GER40,,1
WTI,energia,USOIL,WTIFUT,1
EURUSD,valute,EURUSD,,1
Oro,metalli,XAUUSD,,0
Titoli USA,titoli,TLTX,,0
Rame,metalli,,COPPERFUT,0
Platino,metalli,XPTUSD,,0
"""


@pytest.fixture(scope="module")
def cartella_finta(tmp_path_factory):
    d = tmp_path_factory.mktemp("h1")
    rng = np.random.default_rng(42)
    fine = "2019-06-28"
    giorni = pd.bdate_range("2015-01-01", fine)
    ore_tutte = _minuti(giorni, range(24))
    mercato = {}
    for nome in ("US500", "GER40", "USOIL", "EURUSD", "XAUUSD", "TLTX", "COPPERFUT"):
        vol = SIMBOLI[nome][3] / np.sqrt(24)
        onda = 0.00005 * np.sin(np.arange(ore_tutte.size) / (24 * 120))         # tendenze di qualche mese
        mercato[nome] = SIMBOLI[nome][2] * np.exp(np.cumsum(onda + rng.normal(0, vol, ore_tutte.size)))
    # cambi di contratto: ogni 63 giorni lavorativi l'indice, ogni 21 il petrolio
    mercato["SPFUT"] = mercato["US500"] * np.exp(0.004 - 0.004 * ((np.arange(ore_tutte.size) / (24 * 63)) % 1)
                                                 + rng.normal(0, 0.0001, ore_tutte.size))
    mesi = np.arange(ore_tutte.size) // (24 * 21)
    mercato["WTIFUT"] = mercato["USOIL"] * np.exp(np.where(mesi % 2 == 0, 0.01, -0.005)
                                                  + rng.normal(0, 0.0002, ore_tutte.size))
    righe, spread = [], []
    for nome, (da, ore, _, _, point, cifre, contr, base, prof, (modo, sl, ss, tr), sp) in SIMBOLI.items():
        t = _minuti(pd.bdate_range(da, fine), ore)
        k = np.searchsorted(ore_tutte, t)
        c = mercato[nome][k]
        o = np.r_[c[0], c[:-1]] * (1 + rng.normal(0, 0.0001, c.size))
        _scrivi_h1z(d, nome, t, o, c, point, cifre)
        righe.append(f"{nome},{nome},{point},{contr},{base},{prof},{base},0.01,0.01,{modo},{sl},{ss},{tr},"
                     f"{c[-1]:.5f},,")
        for h in range(24):
            spread.append(f"{nome},{h},{(500 if h == 16 else 50) if h in ore else 0},{float(sp)}")
    (d / "info_20190628_2300.txt").write_text(
        "[generale]\nversione=2.00\nvaluta_conto=USD\nperiodo=H1\n\n[simboli]\n"
        "nostro,broker,point,contratto,valuta_base,valuta_profitto,valuta_margine,lotto_min,lotto_passo,swap_modo,"
        "swap_long,swap_short,swap_triplo,bid,commissioni,lotti_storico\n" + "\n".join(righe) +
        "\n\n[spread_tick]\nsimbolo,ora,tick,media\n" + "\n".join(spread) + "\n", encoding="cp1252")
    (d / "universo.csv").write_text(UNIVERSO, encoding="utf-8")
    return d


def test_studio_intero_dai_file(cartella_finta, tmp_path):
    m = lg.prepara(cartella_finta, cache=tmp_path / "mondo.pkl")
    assert (tmp_path / "mondo.pkl").exists()
    mk = {x.nome: x for x in m.mercati}
    assert set(mk) == {"S&P 500", "DAX", "EURUSD", "Oro", "Titoli USA"}
    assert m.note["Rame"]["escluso"] == "manca il CFD a pronti"
    assert m.note["Platino"]["escluso"] == "mancano i dati" and "XPTUSD" in m.note["mancanti"]
    assert "curva dei futures" in m.note["WTI"]["escluso"]
    sp = mk["S&P 500"]
    assert [(s.file, da) for s, da in sp.pezzi] == [("US500", pd.Timestamp("2015-01-01")),
                                                     ("SPFUT", pd.Timestamp("2016-01-04"))]
    assert 3.5 <= m.note["S&P 500"]["cambi_tutti"] <= 4.5    # uno ogni 63 giorni lavorativi
    assert m.note["S&P 500"]["scadenze_vere"] == 4 and m.note["WTI"]["scadenze_vere"] == 12
    assert 10 <= m.note["WTI"]["cambi_orari"] <= 13
    assert all(s.ora == 16 for x in m.mercati for s, _ in x.pezzi)
    us500, spf = sp.pezzi[0][0], sp.pezzi[1][0]
    assert us500.dividendo == pytest.approx(0.019) and us500.swap_long == pytest.approx(-0.07 * 365 / 360)
    assert spf.futuro and spf.scadenze == 4 and spf.spread == 40.0 and spf.chiusura is us500.chiusura
    assert spf.dividendo == pytest.approx(0.019) and spf.swap_cum["spostati"][0][-1] < 0
    assert mk["Titoli USA"].pezzi[0][0].commissione == lg.COMMISSIONE_FONDI
    assert m.fx["EUR"][0] == pytest.approx(1.10, rel=0.05)
    assert lg.prepara(cartella_finta, cache=tmp_path / "mondo.pkl").cal.equals(m.cal)

    res = lg.analyse(m)
    b = res["b"]
    for r in list(b.values()) + list(res["conti"].values()):
        assert r["curva"].notna().all()
        assert r["curva"].iloc[-1] - r["curva"].iloc[0] == pytest.approx(_somma_parti(r), rel=1e-9, abs=1e-6)
    assert b["ea"]["mercati"] == ["S&P 500", "DAX", "EURUSD", "Oro"]
    assert b["ea"]["nome"] == "EA, 4 mercati, rischio 8%" and not b["ea"]["finiti"]
    assert b["sedici"]["mercati"] == ["S&P 500", "DAX", "EURUSD"]
    assert b["sedici"]["nome"] == "I mercati dello studio di prima (3)"
    assert b["titoli"]["mercati"][-1] == "Titoli USA"
    assert b["ea"]["parti"]["cambi"].to_numpy().sum() < 0 and b["pronti"]["parti"]["cambi"]["S&P 500"].sum() == 0
    assert b["lordo"]["parti"]["spread"].to_numpy().sum() == 0 and b["lordo"]["parti"]["swap"].to_numpy().sum() == 0
    assert set(res["giudizio"]) == {"funziona", "futures_convengono", "conto_minimo"}
    testo = lg.report(res)
    for pezzo in ("## In breve", "## Tutte le prove", "## Mercato per mercato", "S&P 500", "Rame",
                  "## Perché i CFD sui futures sono simulati"):
        assert pezzo in testo
    lg.plot(res, tmp_path / "largo.png")
    assert (tmp_path / "largo.png").stat().st_size > 10_000
