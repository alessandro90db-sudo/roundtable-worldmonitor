"""Test della fabbrica di strategie (research/fabbrica.py)."""
import numpy as np
import pandas as pd
import pytest

from research import fabbrica as fb


def _barre(*righe):
    o, h, l, c = (np.array(x, dtype=float) for x in zip(*righe))
    return o, h, l, c


def _sim(barre, modo=0, d0=1, su=np.inf, giu=-np.inf, sl=2.0, tp=0.0, solo=0, durata=0, i_in=0, i_fine=None,
         i_out=None, out_open=False, t=None):
    o, h, l, c = _barre(*barre)
    n = o.size
    t = np.arange(n, dtype=np.int64) if t is None else np.asarray(t, np.int64)
    a = lambda x, tipo=float: np.array([x], dtype=tipo)       # noqa: E731
    r = fb.simula(t, o, h, l, c, a(i_in, np.int64), a(n if i_fine is None else i_fine, np.int64),
                  a(n - 1 if i_out is None else i_out, np.int64), np.array([out_open]), modo, a(d0, np.int64),
                  a(su), a(giu), a(sl), a(tp), solo, durata)
    d, E, X, ji, jx, es = (x[0] for x in r)
    return int(d), float(E), float(X), int(ji), int(jx), int(es)


# ----------------------------------------------------------------------------- simula

def test_a_mercato_target_preso_nella_barra_dopo():
    d, E, X, ji, jx, es = _sim([(100, 101, 99, 100), (100, 103, 99.5, 102)], sl=2, tp=2.5)
    assert (d, E, X, ji, jx, es) == (1, 100, 102.5, 0, 1, 1)


def test_candela_in_salita_prima_il_minimo_in_discesa_prima_il_massimo():
    assert _sim([(100, 105, 95, 104)], sl=2, tp=2.5)[2:] == (98, 0, 0, -1)       # salita: prima lo stop
    assert _sim([(100, 105, 95, 96)], sl=2, tp=2.5)[2:] == (102.5, 0, 0, 1)      # discesa: prima il target
    assert _sim([(100, 105, 95, 96)], d0=-1, sl=2, tp=2.5)[2:] == (102, 0, 0, -1)  # sell: il massimo prende lo stop


def test_ordini_stop_entrata_e_target_nella_stessa_barra():
    barre = [(100, 101, 99, 100.5), (100.5, 106, 100, 105)]
    assert _sim(barre, modo=1, su=102, giu=98, sl=4, tp=3) == (1, 102, 105, 1, 1, 1)


def test_ordine_stop_superato_da_un_salto_entra_all_apertura():
    barre = [(100, 101, 99, 100.5), (103, 104, 102.5, 103.5)]
    d, E, X, ji, jx, es = _sim(barre, modo=1, su=102, giu=98, sl=4, tp=0)
    assert (d, E, ji, es) == (1, 103, 1, 0) and X == 103.5        # chiusa alla fine dei dati


def test_ordini_limite_contro_la_rottura():
    barre = [(100, 101, 99, 100.5), (100.5, 105, 100, 104.5)]
    assert _sim(barre, modo=2, su=102, giu=98, sl=2, tp=4) == (-1, 102, 104, 1, 1, -1)


def test_solo_buy_ignora_la_rottura_in_basso():
    barre = [(100, 101, 99, 100), (100, 100.5, 95, 96)]
    assert _sim(barre, modo=1, su=102, giu=98, solo=1)[0] == 0
    d, E, X, ji, jx, es = _sim(barre, modo=1, su=102, giu=98, solo=-1, sl=10)
    assert (d, E) == (-1, 98)


def test_ordini_scaduti_nessuna_operazione():
    barre = [(100, 101, 99, 100), (100, 101, 99, 100), (100, 111, 99, 110)]
    assert _sim(barre, modo=1, su=110, giu=90, i_fine=2)[0] == 0
    assert _sim(barre, modo=1, su=110, giu=90, i_fine=3)[0] == 1


def test_chiusura_dopo_la_durata_all_apertura():
    barre = [(100, 101, 99, 100), (101, 102, 100, 101.5), (102, 103, 101, 102), (104, 105, 103, 104)]
    d, E, X, ji, jx, es = _sim(barre, sl=10, durata=2)
    assert (X, jx, es) == (102, 2, 0)


def test_chiusura_d_ufficio_all_apertura_o_alla_chiusura():
    barre = [(100, 101, 99, 100), (101, 102, 100, 101.5), (102, 103, 101, 102.5)]
    assert _sim(barre, sl=10, i_out=2, out_open=True)[2] == 102
    assert _sim(barre, sl=10, i_out=2, out_open=False)[2] == 102.5
    assert _sim(barre, sl=10, i_in=2, i_out=2, out_open=True)[0] == 0         # niente ingresso all'ultima barra


def test_salto_oltre_lo_stop_si_esce_all_apertura():
    assert _sim([(100, 101, 99, 100), (97, 98, 96, 97.5)], sl=2)[2:] == (97, 0, 1, -1)
    assert _sim([(100, 101, 99, 100), (97, 98, 96, 97.5)], d0=-1, sl=2, tp=2)[2:] == (98, 0, 1, 1)


def test_nessuna_operazione_senza_direzione_o_senza_stop():
    assert _sim([(100, 101, 99, 100)], d0=0)[0] == 0
    assert _sim([(100, 101, 99, 100)], sl=0)[0] == 0


# ----------------------------------------------------------------------------- dati e idee

def _giorni(n_giorni, minuti, prezzo=lambda g, m: 100.0, ampiezza=lambda g: 1.0, inizio="2024-01-01"):
    g0 = pd.Timestamp(inizio).value // 60_000_000_000 // fb.MIN_GIORNO
    t, o, h, l, c = [], [], [], [], []
    for g in range(n_giorni):
        for m in minuti:
            p = prezzo(g, m)
            t.append((g0 + g) * fb.MIN_GIORNO + m)
            o.append(p)
            c.append(p)
            h.append(p + ampiezza(g) / 2)
            l.append(p - ampiezza(g) / 2)
    return fb.costruisci("X", 0.01, np.array(t), o, h, l, c, np.full(24, 0.1))


def test_escursione_media_dei_20_giorni_prima():
    d = _giorni(25, [60, 61], ampiezza=lambda g: g + 1.0)
    assert np.isnan(d.V[:20]).all()
    assert d.V[20] == pytest.approx(np.mean(np.arange(1, 21)))
    assert d.V[24] == pytest.approx(np.mean(np.arange(5, 25)))


def test_barra_alle_e_fine_giornata():
    d = _giorni(2, [60, 600, 1000, 1410])
    assert list(fb.barra_alle(d, 601)) == [2, 6]
    assert list(fb.barra_alle(d, 1411)) == [-1, -1]
    assert list(fb.barra_vicina(d, 590, 5)) == [-1, -1]
    i, aperta = fb.fine_giornata(d)
    assert list(i) == [3, 7] and aperta.all()


def test_fascia_e_movimenti_forti():
    h = np.array([1.0, 3, 2, 5])
    l = np.array([0.0, -1, 1, 2])
    hi, lo = fb.fascia(h, l, np.array([0, 2, -1]), np.array([2, 4, 3]))
    assert list(hi[:2]) == [3, 5] and list(lo[:2]) == [-1, 1] and np.isnan(hi[2])
    t = np.arange(10, dtype=np.int64) + 60
    c = np.array([100.0, 100, 100, 101, 100, 107, 108, 100, 99, 100])
    j, s = fb.estremi(t, c, np.array([0]), np.array([9]), np.array([0]), 60, 1380, 2, np.array([6.0]), 4)
    assert (j[0], s[0]) == (5, 1)
    j, s = fb.estremi(t, c, np.array([0]), np.array([9]), np.array([0]), 60, 1380, 2, np.array([8.5]), 4)
    assert (j[0], s[0]) == (8, -1)
    j, s = fb.estremi(t, c, np.array([0]), np.array([9]), np.array([0]), 60, 65, 2, np.array([8.5]), 4)
    assert j[0] == -1                                   # fuori dalla fascia oraria


def test_idee_tutte_descritte_e_uscite():
    tutte = fb.idee()
    assert len(tutte) == len(set(tutte)) == 13 * 12 + 2 * 14 * 3 + 3 * 3 * 3 * 2
    assert all(isinstance(fb.descrivi(i), str) for i in tutte)
    assert len(fb.uscite("orario")) == 4 * 5 * 3 and len(fb.uscite("rottura")) == 6 * 5 * 3


def test_orario_a_favore_del_movimento_dall_apertura():
    # il prezzo sale tutto il giorno nei giorni pari e scende in quelli dispari
    d = _giorni(4, [60, 600, 601, 1410], prezzo=lambda g, m: 100 + (m / 100 if g % 2 == 0 else -m / 100))
    ing = fb.ingresso(d, ("orario", 600, "pro", "apertura"))
    assert list(ing.d0) == [1, -1, 1, -1] and list(ing.i_in) == [1, 5, 9, 13]
    ing = fb.ingresso(d, ("orario", 600, "contro", "apertura"))
    assert list(ing.d0) == [-1, 1, -1, 1]


def test_esegui_costo_e_multipli_del_rischio():
    d = _giorni(22, [60, 600, 601, 1410], prezzo=lambda g, m: 100 + (m >= 601) * 0.5)
    ing = fb.ingresso(d, ("orario", 600, "buy"))
    op = fb.esegui(d, ing, ("V", 1.0), 0, 0)
    assert op["R"].size == 2                            # V esiste dal giorno 21 (20 giorni prima)
    assert op["lordo"] == pytest.approx([0.5, 0.5])     # 100 -> 100,5 alle 23:30
    assert op["sl"] == pytest.approx(1.5)              # escursione del giorno: da 99,5 a 101
    assert op["R"] == pytest.approx((0.5 - 0.1) / 1.5)
    assert op["R2"] == pytest.approx((0.5 - 0.2) / 1.5)


def test_apertura_5_minuti():
    def p(g, m):
        return 100.0 + max(0, min(m, 995) - 990) * 0.4 + (2.0 if m >= 1380 else 0.0)
    d = _giorni(1, list(range(990, 1000)) + [1380, 1381], prezzo=p, ampiezza=lambda g: 0.2)
    op = fb.apertura_5_minuti(d, 990, 1380)
    # prima candela da 5 minuti: da 100 a 101,6 (in salita); minimo 99,9; ingresso alle 16:35 a 102
    assert op["dir"][0] == 1 and op["E"][0] == pytest.approx(102.0)
    assert op["sl"][0] == pytest.approx(102.0 - 99.9)
    assert op["X"][0] == pytest.approx(104.0)
    assert op["R"][0] == pytest.approx((2.0 - 0.1) / 2.1)


# ----------------------------------------------------------------------------- gestione

def test_interesse_composto_leva_massima_e_rovina():
    u = np.array([1.0, -1.0])
    cur, calo = fb.cresci(u, np.ones(2), 0.5, 1000.0, 100.0, 1.0)
    assert list(cur) == [150, 75] and calo == pytest.approx(0.5)
    cur, _ = fb.cresci(u, np.full(2, 4000.0), 0.5, 1000.0, 100.0, 1.0)     # leva 1:1000: al massimo 25% di rischio
    assert list(cur) == [125, 93.75]
    cur, _ = fb.cresci(np.array([-2.0, 1.0]), np.ones(2), 0.5, 1000.0, 100.0, 1.0)
    assert list(cur) == [0, 0]


def test_kelly():
    u = np.r_[np.ones(60), -np.ones(40)]
    assert fb.kelly(u) == pytest.approx(0.2, abs=0.01)
    assert fb.kelly(-u) == 0.0


def test_scelta_della_variante_e_regola_della_verifica():
    base = {"simbolo": "X", "famiglia": "orario", "n_v": 100, "t_v": 2.5, "media2_v": 0.1,
            "r_2024": 1.0, "r_2025": 1.0, "r_2026": 1.0}
    tab = pd.DataFrame([
        {**base, "idea": ("orario", 60, "buy"), "n_s": 100, "t_s": 1.0},
        {**base, "idea": ("orario", 60, "buy"), "n_s": 100, "t_s": 3.0, "r_2025": -1.0},
        {**base, "idea": ("orario", 60, "buy"), "n_s": 10, "t_s": 9.0},
        {**base, "idea": ("orario", 60, "sell"), "n_s": 100, "t_s": 2.0},
    ])
    sc = fb.scegli(tab)
    assert len(sc) == 2
    buy = sc[sc["idea"] == ("orario", 60, "buy")].iloc[0]
    assert buy["t_s"] == 3.0 and not buy["passa"]       # perde nel 2025
    assert sc[sc["idea"] == ("orario", 60, "sell")].iloc[0]["passa"]


def test_idee_rifattibili_con_barre_da_un_ora():
    assert fb.si_puo_in_ore(("orario", 600, "pro", 60))
    assert not fb.si_puo_in_ore(("orario", 600, "pro", 15))
    assert not fb.si_puo_in_ore(("orario", 990, "buy"))
    assert fb.si_puo_in_ore(("rottura", "notte asiatica 01-09", 0))
    assert fb.si_puo_in_ore(("finta", "giorno prima", 1))
    assert not fb.si_puo_in_ore(("rottura", "Europa primi 15 min", 0))
    assert fb.si_puo_in_ore(("estremo", 60, 0.2, (600, 900), 1))
    assert not fb.si_puo_in_ore(("estremo", 15, 0.2, (600, 900), 1))
    assert not fb.si_puo_in_ore(("estremo", 60, 0.2, (930, 1200), 1))


def test_movimento_forte_con_barre_da_un_ora():
    # giorni 0-20 piatti (escursione 1), poi il giorno 21 il prezzo sale di 5 in un'ora alle 11:00
    def p(g, m):
        return 100.0 + (5.0 if (g == 21 and m >= 660) else 0.0)
    d = _giorni(22, list(range(60, 1440, 60)), prezzo=p)
    d = fb.costruisci("X", 0.01, d.t, d.o, d.h, d.l, d.c, np.full(24, 0.1), minuti_barra=60)
    ing = fb.ingresso(d, ("estremo", 60, 0.35, (600, 900), -1))
    k = np.flatnonzero(ing.i_in >= 0)
    assert list(k) == [21]
    assert d.t[ing.i_in[21]] % fb.MIN_GIORNO == 720 and ing.d0[21] == -1     # entra alle 12:00, contro


# ----------------------------------------------------------------------------- controlli sulle idee che passano

def test_una_direzione():
    assert fb.una_direzione(("orario", 60, "buy")) == 1
    assert fb.una_direzione(("orario", 60, "sell")) == -1
    assert fb.una_direzione(("orario", 60, "pro", "ieri")) == 0
    assert fb.una_direzione(("rottura", "giorno prima", 1)) == 1
    assert fb.una_direzione(("finta", "giorno prima", -1)) == -1
    assert fb.una_direzione(("rottura", "giorno prima", 0)) == 0
    assert fb.una_direzione(("estremo", 5, 0.1, (60, 1380), 1)) == 0


def _dati(righe, inizio, minuti_barra=1):
    """righe: per ogni giorno una lista di barre (minuto, o, h, l, c)."""
    g0 = pd.Timestamp(inizio).value // 60_000_000_000 // fb.MIN_GIORNO
    t, o, h, l, c = [], [], [], [], []
    for g, barre in enumerate(righe):
        for m, *ohlc in barre:
            t.append((g0 + g) * fb.MIN_GIORNO + m)
            for lista, x in zip((o, h, l, c), ohlc):
                lista.append(x)
    return fb.costruisci("X", 0.01, np.array(t), o, h, l, c, np.full(24, 0.1), minuti_barra=minuti_barra)


def test_ritardo_scopre_il_primo_prezzo_falso():
    # alle 01:00 il primo prezzo è basso (99), dal minuto dopo il prezzo è 100: comprare alle 01:00 sembra un affare
    giorni = []
    for g in range(40):
        fine = 100.05 if g % 2 else 99.95
        giorni.append([(60, 99.0, 100.05, 99.0, 100.0)] + [(m, 100.0, 100.0, 100.0, 100.0) for m in range(61, 76)]
                      + [(1000, 100.0, 100.05, 99.95, fine)])
    d = _dati(giorni, "2024-01-01")
    riga = pd.Series({"idea": ("orario", 60, "buy"), "stop": ("V", 0.5), "target": 0, "durata": 0})
    t = fb.con_ritardo(riga, d, (0, 5))
    assert t[0] > 5 and t[5] < -2


def test_verifica_passato_anni_contro_il_mercato():
    # 2019: ogni giorno sale; 2020: ogni giorno scende. Barre da 1 ora alle 01:00 e alle 23:00.
    giorni, p = [], 100.0
    for g in pd.date_range("2019-11-01", "2020-03-31"):
        delta = (1.0 if g.day % 2 else 0.5) * (1 if g.year == 2019 else -1)
        giorni.append([(60, p, p + max(delta, 0) / 2 + 0.2, p + min(delta, 0) / 2 - 0.2, p + delta / 2),
                       (1380, p + delta / 2, p + max(delta, 0) + 0.2, p + min(delta, 0) - 0.2, p + delta)])
        p += delta
    d = _dati(giorni, "2019-11-01", minuti_barra=60)
    base = {"stop": ("V", 0.5), "target": 0, "durata": 0}
    buy = fb.verifica_passato(pd.Series({"idea": ("orario", 60, "buy"), **base}), d)
    assert buy["anni_tot_p"] == 2 and buy["anni_contro"] == 1 and buy["anni_contro_positivi"] == 0
    assert buy["r_anni_contro"] < 0 and buy["anni_positivi_p"] == 1
    sell = fb.verifica_passato(pd.Series({"idea": ("orario", 60, "sell"), **base}), d)
    assert sell["anni_contro"] == 1 and sell["r_anni_contro"] < 0
    pro = fb.verifica_passato(pd.Series({"idea": ("orario", 60, "pro", "ieri"), **base}), d)
    assert pro["anni_contro"] == 0 and np.isnan(pro["r_anni_contro"])
    assert np.isnan(buy["t_s_ore"]) and np.isnan(buy["t_v_ore"])         # niente dopo il 2020


def test_giudizio():
    base = {"idea": ("rottura", "giorno prima", 0), "t_s": 2.0, "t_v": 2.5, "t_s_ore": 2.2, "t_v_ore": 2.4,
            "t_p": 2.5, "n_p": 500, "r_anni_contro": np.nan, "ritardo_5": np.nan}
    g = lambda **k: fb.giudizio(pd.Series({**base, **k}))      # noqa: E731
    assert g() == "confermata"
    assert g(ritardo_5=0.5) == "dipende dal primo prezzo"
    assert g(t_p=np.nan) == "non verificabile"
    assert g(n_p=10) == "non verificabile"
    assert g(idea=("rottura", "giorno prima", 1)) == "spinta del mercato"
    assert g(idea=("rottura", "giorno prima", 1), r_anni_contro=-3.0) == "spinta del mercato"
    assert g(idea=("rottura", "giorno prima", 1), r_anni_contro=3.0) == "confermata"
    assert g(t_v_ore=4.0) == "debole"                   # le barre da 1 ora non danno gli stessi numeri
    assert g(t_p=1.5) == "debole"
    assert g(t_p=0.5) == "smentita dal passato"


# ----------------------------------------------------------------------------- gestione sulla storia lunga

def test_anni_per_stipendio():
    meta, anni, quota = fb.anni_per_stipendio(np.array([[100, 1000, 1e6], [100, 1e6, 1e6], [50, 0, 0]]), 2.0)
    assert meta == pytest.approx(2000 / (2 ** (1 / 12) - 1))
    assert anni == 3 and quota == pytest.approx(2 / 3)
    assert fb.anni_per_stipendio(np.ones((2, 3)), 1.0) == (np.inf, np.inf, 0.0)


def test_gestione_lunga():
    n = 600
    giorno = np.repeat(np.arange(n // 2), 2) + 15000          # 300 giorni, due operazioni al giorno
    anno = 2011 + giorno // 100 - 150
    op = {"R": np.tile([2.0, -1.0], n // 2), "anno": anno, "giorno": giorno, "E": np.full(n, 100.0),
          "sl": np.full(n, 1.0), "t_out": giorno * 1440}
    g = fb.gestione_lunga(op, "prova", livelli=(0.05, 0.25), anni=5, n=50)
    tab = g["tab"].set_index("rischio")
    cur, calo = fb.cresci(op["R"], op["E"] / op["sl"], 0.05, fb.LEVA, fb.PARTENZA, fb.ROVINA)
    assert tab.loc[0.05, "fine"] == pytest.approx(cur[-1]) and tab.loc[0.05, "calo"] == pytest.approx(calo)
    assert g["per_anno"] == n                 # storia più corta di un anno: conta come un anno
    assert tab.loc[0.05, "anno_tipico"] > 1 and np.isfinite(tab.loc[0.05, "meta"])
    assert tab.loc[0.05, "anni"] == 3 and tab.loc[0.05, "anni_in_perdita"] == 0
    assert g["kelly"] == pytest.approx(0.25, abs=0.02)
    assert len(g["curve"][0.25]) == n


def test_articoli_davanti_alle_percentuali():
    assert fb._art("il", 0.05) == "il 5%" and fb._art("il", 0.01) == "l'1%" and fb._art("il", 0.11) == "l'11%"
    assert fb._art("del", 0.78) == "del 78%" and fb._art("del", 0.08) == "dell'8%" and fb._art("del", 0.81) == "dell'81%"
    assert fb._art("nel", 0.95) == "nel 95%" and fb._art("nel", 0.10) == "nel 10%"


def test_nome_nelle_ore():
    ore = pd.DataFrame({"nostro": ["AAA", "BBBX"], "broker": ["AAA", "BBB.x"]})
    minuti = pd.DataFrame({"nostro": ["AAA", "BBB"], "broker": ["AAA", "BBB.x"]})
    assert fb.nome_nelle_ore("AAA", ore, minuti) == "AAA"
    assert fb.nome_nelle_ore("BBB", ore, minuti) == "BBBX"
    with pytest.raises(KeyError):
        fb.nome_nelle_ore("BBB", ore, None)
    with pytest.raises(KeyError):
        fb.nome_nelle_ore("CCC", ore, minuti)
