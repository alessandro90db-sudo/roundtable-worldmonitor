"""Le due operatività insieme sullo stesso conto: le piccole operazioni (target 12 pip, senza stop) e una posizione
nella direzione del trend con un lotto più grande. Lotti fissi oppure che crescono con il conto.

Regole fissate PRIMA di guardare i risultati:
  - conto nuovo da 10.000 $ all'inizio di ogni periodo: 2021-2023 (per scegliere), 2024-2026 e XAUUSDT (dal
    15/12/2025) per verificare; leva 1:100, margine sul lato più grande (buy o sell); nessuna nuova apertura se dopo
    l'apertura il conto scende sotto il margine (livello 100%); sotto il 50% il broker chiude tutto: il conto è
    saltato e la prova finisce (con la protezione dal saldo negativo il conto non va sotto zero);
  - piccole: un'operazione a ogni inizio ora, target 12 pip, nessuno stop; direzione casuale (20 sequenze fisse,
    le stesse degli altri studi) o solo a favore del trend; oppure le stesse con la pausa oraria scelta per quella
    direzione nello studio delle fasce (results/fasce.md);
  - trend: posizione nella direzione del segnale dell'EA TrendPortfolio (con il segnale a zero nessuna posizione),
    k volte il lotto delle piccole, k = 2, 5, 10; si aggiorna a ogni inizio giornata (17 di New York);
  - lotti fissi: 0,01 le piccole, k x 0,01 il trend. Lotti che crescono: 0,01 ogni 10.000 $ di conto (per difetto,
    almeno 0,01), ricalcolati a ogni apertura delle piccole e a ogni inizio giornata per il trend;
  - costi 0,20 $ per oncia a ogni apertura (0,01 lotti = 1 oncia); gli swap restano fuori dal risultato e si stimano
    a parte con 0,30 $ per oncia a notte (il triplo il mercoledì);
  - per confronto: solo trend (stessi k e lotti) e solo piccole;
  - per ogni direzione delle piccole si sceglie la combinazione con il conto finale (medio) più alto nel 2021-2023 e
    la si verifica negli altri due periodi. Funziona solo se il conto finisce sopra i 10.000 $ in tutti e tre i
    periodi (direzione casuale: media delle 20 sequenze e nessun conto saltato).

    python -m research.combinata
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from research.allerta import sessions, trend_signal
from research.blocco import DEV_END, N_SEQ, SEED, T_PIP, _n
from research.fasce import in_fascia, ore_italiane
from research.ingressi import hours
from research.recovery import COST, LEV, PIP, SO, SPLICE, load_gold

RESULTS = Path(__file__).resolve().parents[1] / "results"
CONTO = 10_000.0                          # conto iniziale di ogni periodo
PASSO = 10_000.0                          # lotti che crescono: 0,01 ogni 10.000 $ di conto
KS = (2, 5, 10)                           # lotto del trend, in multipli del lotto delle piccole
SWAP = 0.30                               # $ per oncia a notte, solo stima
PAUSA = {"casuale": (23, 1), "trend": (9, 8)}   # scelte sul 2021-2023 nello studio delle fasce (results/fasce.md)
DIREZIONI = {"casuale": "direzione casuale", "trend": "solo a favore del trend"}
PICCOLE = {0: "senza stop", 1: "con la pausa oraria"}
LOTTI = {False: "lotti fissi", True: "lotti che crescono con il conto"}
BLU, ARANCIO, ACQUA, INK, INK2, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e6e6e6"


# ----------------------------------------------------------------------------- simulazione

@njit(cache=True)
def _unita(eq, grow, step):
    """Lotto delle piccole in once (0,01 lotti = 1 oncia)."""
    if not grow:
        return 1.0
    return max(1.0, np.floor(eq / step))


@njit(cache=True)
def _margine(Lb, Ls, Q, P, lev):
    return max(Lb + max(Q, 0.0), Ls + max(-Q, 0.0)) * P / lev


@njit(cache=True)
def combo_sim(px, gap, newday, sig, roll, inband, H, dirs, T, cost, k, grow, bal0, step, lev, so, swap, mese, frac):
    """Piccole e trend sullo stesso conto, dal prezzo H[0] alla fine dei prezzi dati.

    newday: primo prezzo di ogni giornata; sig: segno del trend (-1, 0, 1) a ogni prezzo; roll: moltiplicatore dello
    swap a ogni prezzo (0, 1, 3); inband: pausa oraria delle piccole (non aprono e si chiudono tutte); dirs: direzione
    delle piccole a ogni ora H (0 = nessuna); k: lotto del trend in multipli del lotto delle piccole (0 = niente
    trend); grow: lotti che crescono con il conto. Target eseguito al suo prezzo, nei gap al primo prezzo.
    Prelievi: al primo prezzo di ogni mese (mese) si toglie dal conto la parte frac del guadagno nuovo, cioè di
    quello che il conto ha sopra il livello lasciato dall'ultimo prelievo (all'inizio bal0); frac = 0 nessun
    prelievo, frac = 1 tutto quello che supera bal0. Mai più del saldo (operazioni chiuse) e del margine libero; per
    prelevare il guadagno del trend lo si incassa chiudendo e riaprendo la posizione (costo cost per oncia).
    Restituisce il conto a ogni inizio ora, un vettore di numeri (conto finale, conto minimo, indice in cui il
    conto è saltato (-1 mai), risultato delle piccole, risultato del trend, swap stimati, piccole aperte, piccole
    saltate per margine, massimo di once piccole aperte, massimo di once del trend, prelevato) e il prelevato fino a
    ogni inizio ora. Conto finale + prelevato = bal0 + piccole + trend.
    """
    m = H.size
    eqh = np.full(m, np.nan)
    prh = np.zeros(m)
    ent = np.zeros(m)
    oz = np.zeros(m)
    op = np.empty(m, np.int64)
    n = 0
    Lb = 0.0                    # once dei buy piccoli aperti
    Ls = 0.0                    # once dei sell piccoli aperti
    U = 0.0                     # once piccole con il segno
    S = 0.0                     # somma di once con il segno x prezzo di entrata
    Q = 0.0                     # once del trend con il segno
    E = 0.0                     # once del trend con il segno x prezzo medio di entrata
    rs = 0.0                    # risultato chiuso delle piccole, costi compresi
    rt = 0.0                    # risultato chiuso del trend, costi compresi
    swaps = 0.0
    base = bal0                 # versato meno prelevato
    soglia = bal0               # livello del conto lasciato dall'ultimo prelievo
    W = 0.0                     # prelevato
    lo_buy = np.inf
    hi_sell = -np.inf
    eq_min = bal0
    blown = -1
    aperte = 0
    saltate = 0
    max_small = 0.0
    max_trend = 0.0
    kh = 0
    P = px[H[0]]
    for j in range(H[0], px.size):
        P = px[j]
        g = gap[j]
        if roll[j] > 0:
            swaps += swap * roll[j] * (Lb + Ls + abs(Q))
        # 1) target delle piccole
        if P >= lo_buy or P <= hi_sell:
            q = 0
            while q < n:
                kk = op[q]
                d = dirs[kk]
                e = ent[kk]
                tp = e + d * T
                if (d > 0 and P >= tp) or (d < 0 and P <= tp):
                    fill = P if g else tp
                    rs += d * oz[kk] * (fill - e)
                    U -= d * oz[kk]
                    S -= d * oz[kk] * e
                    if d > 0:
                        Lb -= oz[kk]
                    else:
                        Ls -= oz[kk]
                    op[q] = op[n - 1]
                    n -= 1
                else:
                    q += 1
            lo_buy = np.inf
            hi_sell = -np.inf
            for q in range(n):
                kk = op[q]
                tp = ent[kk] + dirs[kk] * T
                if dirs[kk] > 0:
                    lo_buy = min(lo_buy, tp)
                else:
                    hi_sell = max(hi_sell, tp)
        # 2) pausa oraria: chiude tutte le piccole
        if inband[j] and n > 0:
            rs += U * P - S
            n = 0
            Lb = 0.0
            Ls = 0.0
            U = 0.0
            S = 0.0
            lo_buy = np.inf
            hi_sell = -np.inf
        # 3) chiusura d'ufficio
        eq = base + rs + rt + U * P - S + Q * P - E
        mg = _margine(Lb, Ls, Q, P, lev)
        if eq < eq_min:
            eq_min = eq
        if mg > 0.0 and eq < so * mg:
            rs += U * P - S
            rt += Q * P - E
            n = 0
            Lb = 0.0
            Ls = 0.0
            U = 0.0
            S = 0.0
            Q = 0.0
            E = 0.0
            blown = j
            break
        # 4) prelievo, al primo prezzo di ogni mese
        if frac > 0.0 and mese[j] and eq > soglia:
            liv = soglia + (1.0 - frac) * (eq - soglia)                  # il conto dopo il prelievo
            w = eq - liv
            if w > base + rs + rt and Q * P - E > 0.0:                   # incassa il guadagno del trend
                rt += Q * P - E - cost * abs(Q)
                E = Q * P
            eq = base + rs + rt + U * P - S + Q * P - E
            w = min(w, base + rs + rt, eq - _margine(Lb, Ls, Q, P, lev))
            if w > 0.0:
                base -= w
                W += w
                eq -= w
            soglia = liv
        # 5) trend, a ogni inizio giornata
        if k > 0 and (newday[j] or j == H[0]):
            target = sig[j] * k * _unita(eq, grow, step)
            if Q != 0.0 and (target == 0.0 or target * Q < 0.0):       # chiude tutto
                rt += Q * P - E
                Q = 0.0
                E = 0.0
            if target != 0.0:
                s = 1.0 if target > 0 else -1.0
                diff = abs(target) - abs(Q)
                if diff > 0.0:                                           # aggiunge, se il margine lo permette
                    eq = base + rs + rt + U * P - S + Q * P - E
                    while diff > 0.0 and _margine(Lb, Ls, Q + s * diff, P, lev) > eq - cost * diff:
                        diff -= 1.0
                    if diff > 0.0:
                        Q += s * diff
                        E += s * diff * P
                        rt -= cost * diff
                elif diff < 0.0:                                         # riduce
                    avg = E / Q
                    rt += s * (-diff) * (P - avg)
                    Q -= s * (-diff)
                    E = Q * avg
            if abs(Q) > max_trend:
                max_trend = abs(Q)
        # 6) piccole, a ogni inizio ora
        if kh < m and H[kh] == j:
            d = dirs[kh]
            if (not inband[j]) and d != 0:
                eq = base + rs + rt + U * P - S + Q * P - E
                u = _unita(eq, grow, step)
                if d > 0:
                    mg2 = _margine(Lb + u, Ls, Q, P, lev)
                else:
                    mg2 = _margine(Lb, Ls + u, Q, P, lev)
                if mg2 <= eq - cost * u:
                    op[n] = kh
                    n += 1
                    ent[kh] = P
                    oz[kh] = u
                    rs -= cost * u
                    U += d * u
                    S += d * u * P
                    if d > 0:
                        Lb += u
                        lo_buy = min(lo_buy, P + T)
                    else:
                        Ls += u
                        hi_sell = max(hi_sell, P - T)
                    aperte += 1
                    if Lb + Ls > max_small:
                        max_small = Lb + Ls
                else:
                    saltate += 1
            eqh[kh] = base + rs + rt + U * P - S + Q * P - E
            prh[kh] = W
            kh += 1
    fin = base + rs + rt + U * P - S + Q * P - E
    if blown >= 0:
        fin = max(fin, 0.0)                                              # protezione dal saldo negativo
        eqh[kh:] = fin
        prh[kh:] = W
        if fin < eq_min:
            eq_min = fin
    small = rs + U * P - S
    trend = rt + Q * P - E
    stats = np.array([fin, eq_min, float(blown), small, trend, swaps, float(aperte), float(saltate), max_small,
                      max_trend, W])
    return eqh, stats, prh


STATS = ("conto_fine", "conto_min", "saltato", "piccole", "trend", "swap", "aperte", "saltate", "max_piccole",
         "max_trend", "prelevato")


# ----------------------------------------------------------------------------- analisi

def nome(direzione: str | None, pausa: int | None, k: int, grow: bool) -> str:
    """Nome della prova: direzione e tipo delle piccole (None = niente piccole), k del trend (0 = niente trend)."""
    parti = []
    if direzione is not None:
        parti.append(f"piccole {PICCOLE[pausa]} ({DIREZIONI[direzione]})")
    if k > 0:
        parti.append(f"trend x{k}")
    return " + ".join(parti) + f", {LOTTI[grow]}"


def periodi(g: dict, H: np.ndarray) -> dict[str, tuple[int, int]]:
    """Primo e ultimo prezzo (escluso) di ogni periodo."""
    t = g["t"]
    a24 = int(np.searchsorted(t, pd.Timestamp(f"{DEV_END + 1}-01-01", tz="UTC").value // 1_000_000))
    ax = int(np.searchsorted(t, pd.Timestamp(SPLICE, tz="UTC").value // 1_000_000))
    n = t.size
    return {"dev": (int(H[0]), a24), "test": (a24, n), "xau": (ax, n)}


def primo_del_mese(t_ms: np.ndarray) -> np.ndarray:
    """Vero al primo prezzo di ogni mese (ora UTC)."""
    mese = np.asarray(t_ms).astype("datetime64[ms]").astype("datetime64[M]").astype(np.int64)
    return np.r_[False, np.diff(mese) != 0]


def one_run(g: dict, ctx: dict, per: str, dirs: np.ndarray | None, pausa: tuple[int, int], k: int,
            grow: bool, frac: float = 0.0) -> tuple[np.ndarray, dict, np.ndarray]:
    """Una prova su un periodo: conto a ogni inizio ora, numeri della prova, prelevato fino a ogni inizio ora."""
    a, b = ctx["periodi"][per]
    H = ctx["H"]
    sel = (H >= a) & (H < b)
    Hp = H[sel] - a
    d = np.zeros(Hp.size) if dirs is None else dirs[sel]
    inb = in_fascia(ctx["ora"][a:b], *pausa)
    eqh, st, prh = combo_sim(g["px"][a:b], g["gap"][a:b], ctx["newday"][a:b], ctx["sig"][a:b], g["roll"][a:b], inb,
                             Hp, d, T_PIP * PIP, COST, float(k), grow, CONTO, PASSO, LEV, SO, SWAP, ctx["mese"][a:b],
                             float(frac))
    out = dict(zip(STATS, st))
    out["saltato"] = out["saltato"] >= 0
    out["quando"] = pd.Timestamp(g["t"][a + int(st[2])], unit="ms") if st[2] >= 0 else pd.NaT
    return eqh, out, prh


def contesto(g: dict, n_seq: int = N_SEQ) -> tuple[dict, dict]:
    """Ore di entrata, segnale del trend, giornate, mesi, ore italiane e periodi; direzioni delle piccole."""
    px = g["px"]
    sess, _ = sessions(g["t"])
    st_raw = trend_signal(px, sess)
    H = hours(g)
    H = H[~np.isnan(st_raw[H])]
    sig = np.sign(np.nan_to_num(st_raw, nan=0.0))
    coins = np.random.default_rng(SEED).random((n_seq, H.size)) < 0.5   # le stesse sequenze degli studi precedenti
    ctx = {"H": H, "sig": sig, "newday": np.r_[True, np.diff(sess) != 0], "ora": ore_italiane(g["t"]),
           "mese": primo_del_mese(g["t"]), "periodi": periodi(g, H)}
    dirs = {"casuale": [np.where(c, 1.0, -1.0) for c in coins], "trend": [np.sign(sig[H])]}
    return ctx, dirs


def prove() -> list[tuple[str | None, int | None, int, bool]]:
    """Le prove: (direzione delle piccole, pausa, k del trend, lotti che crescono)."""
    out = []
    for direzione in DIREZIONI:
        for pausa in PICCOLE:
            for k in (0,) + KS:
                for grow in (False, True):
                    out.append((direzione, pausa, k, grow))
    for k in KS:
        for grow in (False, True):
            out.append((None, None, k, grow))
    return out


def analyse(g: dict, n_seq: int = N_SEQ) -> dict:
    px = g["px"]
    ctx, dirs = contesto(g, n_seq)
    H = ctx["H"]
    rows, curves = [], {}
    for direzione, pausa, k, grow in prove():
        name = nome(direzione, pausa, k, grow)
        row = {"prova": name, "direzione": direzione, "pausa": pausa, "k": k, "grow": grow}
        for per in ("dev", "test", "xau"):
            fasce = PAUSA[direzione] if (direzione is not None and pausa == 1) else (0, 0)
            seqs = dirs[direzione] if direzione is not None else [None]
            runs = [one_run(g, ctx, per, d, fasce, k, grow) for d in seqs]
            row[f"n_saltati_{per}"] = int(sum(bool(r[1]["saltato"]) for r in runs))
            row[f"n_prove_{per}"] = len(runs)
            for key in STATS:
                vals = np.array([r[1][key] for r in runs], dtype=float)
                row[f"{key}_{per}"] = float(vals.mean())
                if key == "conto_fine":
                    row[f"fine_min_{per}"] = float(vals.min())
                    row[f"fine_max_{per}"] = float(vals.max())
                    row[f"fine_mediana_{per}"] = float(np.median(vals))
                if key == "conto_min":
                    row[f"conto_min_peggiore_{per}"] = float(vals.min())
            row[f"quando_{per}"] = pd.Series([r[1]["quando"] for r in runs]).dropna().median()
            curves[(name, per)] = np.mean([r[0] for r in runs], axis=0)
        rows.append(row)
    tab = pd.DataFrame(rows).set_index("prova")
    return {"tab": tab, "curves": curves, "scelta": scelta(tab), "n_seq": n_seq, "ctx_periodi": ctx["periodi"],
            "t_ore": {per: pd.to_datetime(g["t"][H[(H >= a) & (H < b)]], unit="ms")
                      for per, (a, b) in ctx["periodi"].items()},
            "prezzi": {per: (float(px[a]), float(px[b - 1])) for per, (a, b) in ctx["periodi"].items()},
            "prezzi_max": float(px[H[0]:].max()),
            "gamma": {per: (float(px[a:b].min()), float(px[a:b].max())) for per, (a, b) in ctx["periodi"].items()}}


def scelta(tab: pd.DataFrame) -> dict:
    """Per ogni direzione delle piccole la combinazione (piccole + trend) con il conto finale più alto nel 2021-2023."""
    c = tab[(tab["k"] > 0) & tab["direzione"].notna()]
    return {d: c[c["direzione"] == d]["conto_fine_dev"].idxmax() for d in DIREZIONI}


# ----------------------------------------------------------------------------- resoconto

PERIODI = {"dev": "2021-2023", "test": "2024-2026", "xau": "XAUUSDT"}


def _conto(r: pd.Series, per: str) -> str:
    """Conto finale, con quanti conti sono saltati."""
    s = f"{_n(r[f'conto_fine_{per}'], sign=False)} $"
    nq, nt = int(r[f"n_saltati_{per}"]), int(r[f"n_prove_{per}"])
    if nt > 1 and nq:
        s += f" ({nq} su {nt} saltati)"
    elif nq:
        s += f" (saltato il {r[f'quando_{per}']:%d/%m/%Y})"
    return s


def _breve(r: pd.Series) -> str:
    """Nome corto di una combinazione, senza la direzione delle piccole."""
    return f"piccole {PICCOLE[int(r['pausa'])]} + trend x{int(r['k'])}, {LOTTI[bool(r['grow'])]}"


def _pct(r: pd.Series, per: str) -> str:
    return f"{_n(100 * (r[f'conto_fine_{per}'] / CONTO - 1))}%"


def promosse(tab: pd.DataFrame) -> pd.DataFrame:
    """Combinazioni (piccole + trend) che finiscono sopra il conto iniziale in tutti e tre i periodi, senza conti
    saltati."""
    c = tab[(tab["k"] > 0) & tab["direzione"].notna()]
    ok = np.ones(len(c), dtype=bool)
    for per in PERIODI:
        ok &= (c[f"conto_fine_{per}"] > CONTO).to_numpy() & (c[f"n_saltati_{per}"] == 0).to_numpy()
    return c[ok]


LINEE = ((nome(None, None, 10, False), BLU, "Solo trend x10, lotti fissi"),
         (nome(None, None, 10, True), ARANCIO, "Solo trend x10, lotti che crescono"),
         (nome("casuale", 0, 10, False), ACQUA, "Piccole senza stop (casuale) + trend x10, lotti fissi"),
         (nome("trend", 0, 10, True), INK, "Piccole senza stop (solo trend) + trend x10, lotti che crescono"))


def plot(res: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    tab = res["tab"]
    fig, axes = plt.subplots(2, 1, figsize=(10, 8.4))
    for ax, per in zip(axes, ("dev", "test")):
        t = res["t_ore"][per]
        for name, col, lab in LINEE:
            y = res["curves"][(name, per)]
            ax.plot(t, y, color=col, lw=2, label=lab)
            r = tab.loc[name]
            if r[f"n_prove_{per}"] == 1 and r[f"n_saltati_{per}"] > 0:
                ax.plot([r[f"quando_{per}"]], [r[f"conto_fine_{per}"]], marker="X", ms=10, color=col,
                        markeredgecolor="white", zorder=4)
        ax.axhline(CONTO, color=INK2, lw=1, ls="--")
        ax.set_title(f"{PERIODI[per]}: conto nuovo da 10.000 \\$", loc="left", fontsize=11, color=INK, pad=6)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _n(v, sign=False)))
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(colors=INK2, labelsize=9, length=0)
        ax.set_ylabel("Conto (\\$)", color=INK2, fontsize=9)
    axes[0].legend(loc="upper left", frameon=False, fontsize=9)
    axes[0].text(0.99, 0.04, "Solo trend: nel 2021-2023 lotti fissi e lotti che crescono coincidono\n"
                             "(il conto non arriva mai a 20.000 \\$)", transform=axes[0].transAxes, ha="right",
                 va="bottom", fontsize=8.5, color=INK2)
    fig.suptitle("Le piccole senza stop fanno saltare il conto; i lotti che crescono ingrandiscono anche le discese",
                 color=INK, fontsize=12.5, x=0.02, ha="left")
    fig.text(0.02, 0.935, "Oro, leva 1:100, il broker chiude tutto sotto il 50% del margine (X = conto saltato). "
                          "Piccole: 0,01 lotti ogni ora, target 12 pip, nessuno stop.\nTrend: posizione nella "
                          "direzione del segnale del TrendPortfolio, 10 volte il lotto delle piccole. Lotti che "
                          "crescono: 0,01 ogni 10.000 \\$ di conto.\nDirezione casuale: media di "
                          f"{res['n_seq']} sequenze. Costo 0,20 \\$ per 0,01 lotti; swap esclusi.",
             color=INK2, fontsize=9, ha="left", va="top")
    fig.subplots_adjust(left=0.1, right=0.97, top=0.84, bottom=0.05, hspace=0.3)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def report(res: dict) -> str:
    tab = res["tab"]
    sc = res["scelta"]
    comb = tab[(tab["k"] > 0) & tab["direzione"].notna()]
    ok = promosse(tab)
    tr = {(k, gr): tab.loc[nome(None, None, k, gr)] for k in KS for gr in (False, True)}
    t10f, t10g = tr[(10, False)], tr[(10, True)]
    curva = res["curves"][(t10g.name, "test")]
    tt = res["t_ore"]["test"]
    ip = int(np.nanargmax(curva))
    dopo = float(np.nanmin(curva[ip:]))
    pc = tab.loc[nome("casuale", 0, 0, False)]
    pt = tab.loc[nome("trend", 0, 0, False)]
    st10f = tab.loc[nome("trend", 0, 10, False)]
    st10g = tab.loc[nome("trend", 0, 10, True)]
    sp10f = tab.loc[nome("trend", 1, 10, False)]
    curva2 = res["curves"][(st10g.name, "test")]
    ip2 = int(np.nanargmax(curva2))
    pmax = res["prezzi_max"]
    g_dev, p_test = res["gamma"]["dev"], res["prezzi"]["test"]
    righe = [(nome(None, None, k, gr), "") for k in KS for gr in (False, True)]
    righe += [(sc["casuale"], " **(scelta sul 2021-2023)**"), (sc["trend"], " **(scelta sul 2021-2023)**")]
    righe += [(nome(d, p, 0, False), "") for d in DIREZIONI for p in PICCOLE]
    righe += [(nome("trend", 0, 10, False), ""), (nome("trend", 0, 10, True), ""), (nome("trend", 1, 10, False), ""),
              (nome("casuale", 0, 10, False), "")]
    lines = [
        "# Piccole senza stop insieme al trend, con lotti che crescono",
        "",
        "L'idea: togliere completamente lo stop alle operazioni piccole (target 12 pip) e unirle all'operatività "
        "che funziona, cioè tenere la posizione nella direzione del trend. Il trend ha un lotto più grande delle "
        "piccole, e in tutte e due i lotti crescono quando cresce il conto.",
        "",
        "Regole fissate prima di guardare i risultati:",
        "",
        "- **conto nuovo da 10.000 $** all'inizio di ogni periodo: 2021-2023 (per scegliere), 2024-2026 e XAUUSDT "
        "(dal 15/12/2025, i dati più realistici) per verificare. Leva 1:100; sotto il 100% del margine non si apre "
        "niente di nuovo; sotto il 50% il broker chiude tutto: il conto è **saltato** e la prova finisce;",
        "- **piccole:** un'operazione all'inizio di ogni ora, target 12 pip, nessuno stop; direzione casuale come "
        f"l'EA ({res['n_seq']} sequenze casuali fisse) oppure solo a favore del trend; in più, le stesse con la "
        "pausa oraria scelta nello studio delle fasce (`results/fasce.md`): dalle 23 alle 24 con la direzione "
        "casuale, dalle 9 alle 17 solo a favore del trend;",
        "- **trend:** posizione nella direzione del segnale dell'EA TrendPortfolio, aggiornata a ogni inizio "
        "giornata, con un lotto **2, 5 o 10 volte** quello delle piccole (x2, x5, x10);",
        "- **lotti fissi** (piccole 0,01, trend x2 = 0,02 e così via) oppure **lotti che crescono con il conto:** "
        "0,01 ogni 10.000 $ di conto (con 25.000 $ le piccole vanno a 0,02 e il trend x10 a 0,20);",
        "- costo 0,20 $ per 0,01 lotti a ogni apertura; gli swap restano fuori (stima a parte con 0,30 $ per 0,01 "
        "lotti a notte);",
        "- per ogni direzione delle piccole si sceglie la combinazione con il conto finale più alto nel 2021-2023 e "
        "la si verifica negli altri due periodi. **Funziona solo se il conto finisce sopra i 10.000 $ in tutti e "
        "tre i periodi, senza conti saltati.**",
        "",
        "Codice: `research/combinata.py`.",
        "",
        "## Risultati: il conto alla fine di ogni periodo",
        "",
        "Si parte ogni volta da 10.000 $. Con la direzione casuale è la media delle 20 sequenze.",
        "",
        "| Prova | 2021-2023 | 2024-2026 | XAUUSDT |",
        "|---|---:|---:|---:|",
    ]
    for name, extra in righe:
        r = tab.loc[name]
        lab = name[0].upper() + name[1:]
        lines.append(f"| {lab}{extra} | {_conto(r, 'dev')} | {_conto(r, 'test')} | {_conto(r, 'xau')} |")
    rc, rt = tab.loc[sc["casuale"]], tab.loc[sc["trend"]]
    lines += [
        "",
        "Quando il conto non arriva a 20.000 $ i lotti che crescono restano uguali a quelli fissi (per esempio con x2).",
        "",
        f"- **Le combinazioni scelte sul 2021-2023 non reggono.** Con la direzione casuale la scelta è «{_breve(rc)}»: "
        f"{_conto(rc, 'dev')} nel 2021-2023, poi {_conto(rc, 'test')} nel 2024-2026 e {_conto(rc, 'xau')} su "
        f"XAUUSDT. Solo a favore del trend è «{_breve(rt)}»: {_conto(rt, 'dev')}, {_conto(rt, 'test')} e "
        f"{_conto(rt, 'xau')}.",
        ("- **Nessuna delle " if ok.empty else f"- **{len(ok)} delle ") + f"{len(comb)} combinazioni** "
        + ("finisce sopra i 10.000 $ in tutti e tre i periodi senza conti saltati." if ok.empty else
           "finiscono sopra i 10.000 $ in tutti e tre i periodi senza conti saltati: " + "; ".join(ok.index) + "."),
        f"- **Le piccole senza stop fanno saltare il conto quando l'oro corre.** Da sole, con la direzione casuale, "
        f"nel 2021-2023 sembravano ottime ({_pct(pc, 'dev')}): l'oro è rimasto tra {_n(g_dev[0], sign=False)} e "
        f"{_n(g_dev[1], sign=False)} $ e le operazioni contro tornavano indietro. Nel 2024-2026 l'oro è salito da "
        f"{_n(p_test[0], sign=False)} fino a {_n(pmax, sign=False)} $: {_conto(pc, 'test')}. Solo a favore del "
        f"trend reggono nel 2024-2026 ({_conto(pt, 'test')}), ma su XAUUSDT il conto salta"
        + (f" il {pt['quando_xau']:%d/%m/%Y}" if pt["n_saltati_xau"] else "") +
        ": l'oro scende dal massimo e i buy restano aperti in alto.",
        f"- **Il trend da solo guadagna nel 2024-2026, ma sull'oro da solo perde nel 2021-2023:** con x10 a lotti "
        f"fissi {_pct(t10f, 'dev')} nel 2021-2023, {_pct(t10f, 'test')} nel 2024-2026 e {_pct(t10f, 'xau')} su "
        "XAUUSDT.",
        f"- **Aggiungere le piccole al trend non aiuta.** Trend x10 a lotti fissi, su XAUUSDT: da solo "
        f"{_conto(t10f, 'xau')}, con le piccole senza stop (solo trend) {_conto(st10f, 'xau')}, con le piccole e la "
        f"pausa oraria {_conto(sp10f, 'xau')}. Nel 2024-2026 le piccole senza stop aggiungono "
        f"{_n(st10f['piccole_test'])} $ in quasi tre anni.",
        "",
        "## I lotti che crescono con il conto",
        "",
        f"- **Ingrandiscono anche le discese.** Solo trend x10 con lotti che crescono, 2024-2026: il conto passa da "
        f"10.000 $ a {_n(curva[ip], sign=False)} $ il {tt[ip]:%d/%m/%Y}, quando l'oro tocca il massimo, poi scende "
        f"fino a {_n(dopo, sign=False)} $ e finisce a {_n(t10g['conto_fine_test'], sign=False)} $. Con i lotti "
        f"fissi finisce a {_n(t10f['conto_fine_test'], sign=False)} $: meglio. I lotti erano al massimo proprio "
        "quando l'oro ha cominciato a scendere.",
        f"- **Con le piccole senza stop è peggio.** Piccole (solo trend) + trend x10 con lotti che crescono, "
        f"2024-2026: il conto arriva a {_n(curva2[ip2], sign=False)} $ il {tt[ip2]:%d/%m/%Y} e poi salta"
        + (f" il {st10g['quando_test']:%d/%m/%Y}" if st10g["n_saltati_test"] else "") +
        f". Con i lotti fissi finisce a {_n(st10f['conto_fine_test'], sign=False)} $.",
        "- Far crescere i lotti con il conto non crea un vantaggio: moltiplica quello che c'è già, guadagni e "
        "perdite. L'EA TrendPortfolio calcola i lotti in un altro modo: li riduce quando il mercato si muove di più "
        "e divide il rischio su molti mercati.",
        "",
        "## Swap",
        "",
        f"Non sono nel risultato. Con una stima di 0,30 $ per 0,01 lotti a notte costerebbero: solo trend x10 a "
        f"lotti fissi {_n(t10f['swap_test'], sign=False)} $ nel 2024-2026; piccole senza stop con la direzione "
        f"casuale {_n(pc['swap_dev'], sign=False)} $ nel 2021-2023, cioè gran parte del guadagno di quel periodo "
        f"({_n(pc['piccole_dev'])} $), perché le operazioni contro restano aperte per mesi.",
        "",
        "## In breve",
        "",
        "Unire le piccole senza stop al trend non funziona: le piccole non aggiungono guadagno e, quando l'oro fa un "
        "movimento lungo, fanno saltare il conto. I lotti che crescono con il conto qui hanno fatto peggio dei lotti "
        "fissi: il conto sale molto di più, ma poi scende molto di più. Quello che guadagna è solo la parte del "
        "trend, e sull'oro da solo non basta: nel 2021-2023 perdeva.",
        "",
        "![combinazione](combinata.png)",
    ]
    return "\n".join(lines) + "\n"


def main(g: dict | None = None) -> dict:
    if g is None:
        g = load_gold()
    res = analyse(g)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "combinata.md").write_text(report(res), encoding="utf-8")
    plot(res, RESULTS / "combinata.png")
    cols = [f"{c}_{p}" for p in PERIODI for c in ("conto_fine", "saltato")]
    with pd.option_context("display.width", 220, "display.max_columns", 20, "display.max_colwidth", 90):
        print(res["tab"][cols].round(2))
    return res


if __name__ == "__main__":
    main()
