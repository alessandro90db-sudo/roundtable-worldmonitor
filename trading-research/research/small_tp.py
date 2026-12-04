"""Target piccolo: ogni operazione chiude con +1 USD netto, test tick per tick con costi reali (oro).

Idea da verificare: il take profit copre spread e commissione piu' 1 dollaro di guadagno netto.
La sua distanza dipende quindi dai lotti, perche' i costi crescono con la dimensione:

    distanza del target (USD/oz) = costo (USD/oz) + 1 USD / once
    0,01 lotti (1 oncia):   costo 0,20 $  -> target a 1,20 $ dal prezzo d'ingresso
    0,10 lotti (10 once):   costo 2 $     -> target a 0,30 $
    1 lotto   (100 once):   costo 20 $    -> target a 0,21 $

Costo di riferimento: 0,20 USD/oz andata e ritorno (spread + commissione), tipico dell'oro sui
conti con spread stretto; il test ripete i conti anche con 0,10 e 0,30.

Dati: XAUUSDT perpetual di Binance, scambi aggregati (tick), settembre -> novembre 2026.
Prezzo = ogni singolo scambio, in acquisto o in vendita: lo spread di Binance (1 centesimo) non si
paga, perche' tutto lo spread e' gia' dentro il costo del broker. Il take profit (ordine limite) e'
eseguito esattamente al suo prezzo; lo stop loss (ordine a mercato) al primo prezzo che lo supera,
con lo slittamento vero. Sono scelte a favore dell'idea: il risultato vero puo' solo essere peggiore.
(Il simulatore accetta anche serie bid e ask separate: e' quello che verificano i test.)

Orari del CFD sull'oro (ora di New York): chiuso dalle 17 alle 18 ogni giorno e dal venerdi' alle
17 alla domenica alle 18. In quelle ore non si aprono operazioni e target e stop non scattano: alla
riapertura si esegue al primo prezzo disponibile (gap compreso).

Ingressi:
  - "ogni ora": un'operazione all'inizio di ogni ora, direzione casuale;
  - "buy + sell": all'inizio di ogni ora un buy e un sell insieme (due pendenti scattati entrambi);
  - "una dopo l'altra": appena un'operazione chiude se ne apre un'altra (scalping continuo).
Stop loss: nessuno, oppure a 1, 5 o 20 USD/oz dal prezzo d'ingresso.

Prop (regole tipo FTMO, conto 100.000): perdita giornaliera massima 5.000 rispetto al saldo di
inizio giornata (mezzanotte di Praga, come negli esempi di FTMO; le perdite delle posizioni aperte
contano), perdita totale massima 10.000, target +10.000. Una challenge parte ogni giorno feriale
dal 1 settembre al 31 ottobre (almeno 30 giorni di dati davanti): negli ingressi a orario contano
solo le operazioni aperte dopo la partenza, nello scalping continuo la sequenza riparte da zero.
Il margine non e' simulato.

Controllo sull'anno intero (dicembre 2025 -> ottobre 2026, candele da 1 minuto) solo per il caso
senza stop, dove le candele bastano: conta solo se e quando il prezzo torna al target.

    python -m research.small_tp
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from data.binance import load_aggtrades, load_klines

RESULTS = Path(__file__).resolve().parents[1] / "results"
COST = 0.20                       # USD/oz andata e ritorno: spread + commissione del broker
COSTS_SENS = (0.10, 0.20, 0.30)
NET = 1.0                         # guadagno netto di un'operazione chiusa al target, USD
LOTS = (("0,01 lotti", 1.0), ("0,10 lotti", 10.0), ("1 lotto", 100.0))   # once per operazione
STOPS = (0.0, 1.0, 5.0, 20.0)     # USD/oz; 0 = nessuno stop
DAILY, TOTAL, TARGET = 5_000.0, 10_000.0, 10_000.0
SEED = 7
MIN = 60_000                      # millisecondi in un minuto
TOL = 1e-9


# ----------------------------------------------------------------------------- simulazione

@njit(cache=True)
def _trade(d, t0, T, S, bt, bp, bo, b_end, at, ap, ao, a_end):
    """Apre al primo tick utile da t0 e chiude al target, allo stop o a fine dati.

    Ritorna (ora d'ingresso, prezzo d'ingresso, ora d'uscita, esito, lordo USD/oz).
    Esito: 1 target, 2 stop, 0 ancora aperta a fine dati, -1 nessun ingresso possibile.
    """
    if d > 0:            # buy: entra all'ask, esce al bid
        e_t, e_p, e_o = at, ap, ao
        x_t, x_p, x_o, x_end = bt, bp, bo, b_end
    else:                # sell: entra al bid, esce all'ask
        e_t, e_p, e_o = bt, bp, bo
        x_t, x_p, x_o, x_end = at, ap, ao, a_end
    n = e_t.size
    j = np.searchsorted(e_t, t0)
    while j < n and not e_o[j]:
        j += 1
    if j >= n:
        return -1, 0.0, -1, -1, 0.0
    et = e_t[j]
    ep = e_p[j]
    m = x_t.size
    k = np.searchsorted(x_t, et + 1)
    if d > 0:
        tp = ep + T - TOL
        sl = ep - S + TOL
        while k < m:
            if x_o[k]:
                px = x_p[k]
                if S > 0.0 and px <= sl:
                    return et, ep, x_t[k], 2, px - ep
                if px >= tp:
                    return et, ep, x_t[k], 1, T
            k += 1
    else:
        tp = ep - T + TOL
        sl = ep + S - TOL
        while k < m:
            if x_o[k]:
                px = x_p[k]
                if S > 0.0 and px >= sl:
                    return et, ep, x_t[k], 2, ep - px
                if px <= tp:
                    return et, ep, x_t[k], 1, T
            k += 1
    return et, ep, x_t[m - 1], 0, d * (x_p[x_end] - ep)


@njit(cache=True)
def run_scheduled(t0s, dirs, T, S, bt, bp, bo, b_end, at, ap, ao, a_end):
    """Un'operazione per ogni orario in t0s, con la direzione data (+1 buy, -1 sell)."""
    m = t0s.size
    et = np.full(m, -1, np.int64)
    ep = np.zeros(m)
    xt = np.full(m, -1, np.int64)
    st = np.full(m, -1, np.int64)
    gr = np.zeros(m)
    for i in range(m):
        r = _trade(dirs[i], t0s[i], T, S, bt, bp, bo, b_end, at, ap, ao, a_end)
        et[i], ep[i], xt[i], st[i], gr[i] = r[0], r[1], r[2], r[3], r[4]
    return et, ep, xt, st, gr


@njit(cache=True)
def run_sequential(t_start, u, T, S, bt, bp, bo, b_end, at, ap, ao, a_end, cap):
    """Scalping continuo: appena un'operazione chiude se ne apre un'altra (direzione da u < 0,5)."""
    et = np.empty(cap, np.int64)
    ep = np.empty(cap)
    xt = np.empty(cap, np.int64)
    st = np.empty(cap, np.int64)
    gr = np.empty(cap)
    dirs = np.empty(cap)
    t = t_start
    n = 0
    while n < cap:
        d = 1.0 if u[n % u.size] < 0.5 else -1.0
        r = _trade(d, t, T, S, bt, bp, bo, b_end, at, ap, ao, a_end)
        if r[3] < 0:
            break
        et[n], ep[n], xt[n], st[n], gr[n], dirs[n] = r[0], r[1], r[2], r[3], r[4], d
        n += 1
        if r[3] == 0:          # bloccata fino a fine dati: non si apre altro
            break
        t = r[2] + 1
    return et[:n], ep[:n], xt[:n], st[:n], gr[:n], dirs[:n]


@njit(cache=True)
def equity_curve(grid, mark_bid, mark_ask, et, ep, xt, st, gr, dirs, cost, lots, i0):
    """Saldo (operazioni chiuse) ed equity (chiuse + aperte ai prezzi correnti) su una griglia.

    Contano solo le operazioni da i0 in poi (in ordine d'ingresso). Il costo del broker pesa
    sull'equity dall'apertura e sul saldo alla chiusura.
    """
    ng = grid.size
    real = np.zeros(ng + 1)
    unreal = np.zeros(ng)
    for i in range(i0, et.size):
        if st[i] < 0:
            continue
        g0 = np.searchsorted(grid, et[i])
        g1 = np.searchsorted(grid, xt[i]) if st[i] != 0 else ng
        for g in range(g0, g1):
            mk = mark_bid[g] if dirs[i] > 0 else mark_ask[g]
            unreal[g] += (dirs[i] * (mk - ep[i]) - cost) * lots
        if st[i] != 0 and g1 < ng:
            real[g1] += (gr[i] - cost) * lots
    balance = np.cumsum(real[:ng])
    return balance, balance + unreal


@njit(cache=True)
def prop_outcome(balance, equity, day, g_start, daily, total, target):
    """Esito di una challenge che parte a g_start: 1 bocciata (giornaliera), 2 bocciata (totale),
    3 passata, 0 nessun esito entro la fine dei dati. Ritorna anche l'indice dell'esito."""
    cur = day[g_start]
    day_balance = 0.0
    for g in range(g_start, equity.size):
        if day[g] != cur:
            cur = day[g]
            day_balance = balance[g - 1] if g > g_start else 0.0
        e = equity[g]
        if e <= -total:
            return 2, g
        if e <= day_balance - daily:
            return 1, g
        if e >= target:
            return 3, g
    return 0, equity.size - 1


# ----------------------------------------------------------------------------- dati

def load_market() -> dict:
    d = load_aggtrades("um", "XAUUSDT")
    t, p = d["t"], d["price"]
    g0 = (int(t[0]) // MIN) * MIN
    ng = int((t[-1] - g0) // MIN) + 1
    grid = g0 + MIN * np.arange(ng, dtype=np.int64)
    idx = pd.DatetimeIndex(pd.to_datetime(grid, unit="ms", utc=True))
    ny = idx.tz_convert("America/New_York")
    dow, hr = ny.dayofweek.to_numpy(), ny.hour.to_numpy()
    closed = (dow == 5) | ((dow == 4) & (hr >= 17)) | ((dow == 6) & (hr < 18)) | (hr == 17)
    open_min = ~closed
    tick_open = open_min[(t - g0) // MIN]
    prague = idx.tz_convert("Europe/Prague")
    day = pd.factorize(prague.date)[0].astype(np.int64)
    # stessa serie per i due lati: tutto lo spread e' nel costo del broker
    bt, bp, bo = t, p, tick_open
    at, ap, ao = t, p, tick_open

    def marks(ts, ps, os_):
        ts_o, ps_o = ts[os_], ps[os_]
        j = np.clip(np.searchsorted(ts_o, grid, side="right") - 1, 0, None)
        return ps_o[j]

    starts = np.flatnonzero(np.r_[False, day[1:] != day[:-1]])
    last_start = pd.Timestamp("2026-11-01", tz="Europe/Prague")
    starts = starts[(prague[starts].dayofweek < 5) & (prague[starts] < last_start)]
    hours = grid[((grid // MIN) % 60 == 0) & open_min]
    return {"grid": grid, "day": day, "open_min": open_min, "starts": starts, "hours": hours,
            "bt": bt, "bp": bp, "bo": bo, "b_end": int(np.flatnonzero(bo)[-1]),
            "at": at, "ap": ap, "ao": ao, "a_end": int(np.flatnonzero(ao)[-1]),
            "mark_bid": marks(bt, bp, bo), "mark_ask": marks(at, ap, ao),
            "first": float(p[0]), "last": float(p[-1]), "low": float(p.min()), "high": float(p.max()),
            "ticks": int(t.size)}


def _side_args(mk: dict) -> tuple:
    return (mk["bt"], mk["bp"], mk["bo"], mk["b_end"], mk["at"], mk["ap"], mk["ao"], mk["a_end"])


SEQUENTIAL = "una dopo l'altra"


def simulate(mk: dict, mode: str, T: float, S: float, t_start: int | None = None) -> dict:
    rng = np.random.default_rng(SEED)
    if mode == "ogni ora":
        t0s = mk["hours"]
        dirs = np.where(rng.random(t0s.size) < 0.5, 1.0, -1.0)
        et, ep, xt, st, gr = run_scheduled(t0s, dirs, T, S, *_side_args(mk))
    elif mode == "buy + sell ogni ora":
        t0s = np.repeat(mk["hours"], 2)
        dirs = np.tile(np.array([1.0, -1.0]), mk["hours"].size)
        et, ep, xt, st, gr = run_scheduled(t0s, dirs, T, S, *_side_args(mk))
    elif mode == SEQUENTIAL:
        if t_start is None:
            t_start = int(mk["grid"][np.flatnonzero(mk["open_min"])[0]])
        u = rng.random(1_000_003)
        et, ep, xt, st, gr, dirs = run_sequential(int(t_start), u, T, S, *_side_args(mk), 8_000_000)
    else:
        raise ValueError(mode)
    order = np.argsort(et, kind="stable")
    return {k: v[order] for k, v in zip(("et", "ep", "xt", "st", "gr", "dirs"), (et, ep, xt, st, gr, dirs))}


def summarize(mk: dict, tr: dict, cost: float, lots: float) -> dict:
    ok = tr["st"] >= 0
    st, gr = tr["st"][ok], tr["gr"][ok]
    net = (gr - cost) * lots
    _, eq = equity_curve(mk["grid"], mk["mark_bid"], mk["mark_ask"], tr["et"], tr["ep"], tr["xt"],
                         tr["st"], tr["gr"], tr["dirs"], cost, lots, 0)
    return {"operazioni": int(ok.sum()), "al_target": float((st == 1).mean()),
            "allo_stop": float((st == 2).mean()), "aperte": float((st == 0).mean()),
            "lordo_medio": float(gr.mean() * lots), "netto_medio": float(net.mean()),
            "netto_totale": float(net.sum()), "peggiore": float(net.min()),
            "minimo_conto": float(min(eq.min(), 0.0))}


def prop_eval(mk: dict, mode: str, tr: dict, T: float, S: float, cost: float, lots: float) -> dict:
    """Una challenge per ogni partenza. Negli ingressi a orario contano le operazioni aperte dopo la
    partenza; nello scalping continuo la sequenza riparte da zero il giorno della partenza."""
    grid = mk["grid"]
    out, days = [], []
    for g in mk["starts"]:
        if mode == SEQUENTIAL:
            c, i0 = simulate(mk, mode, T, S, t_start=int(grid[g])), 0
        else:
            c, i0 = tr, int(np.searchsorted(tr["et"], grid[g]))
        bal, eq = equity_curve(grid, mk["mark_bid"], mk["mark_ask"], c["et"], c["ep"], c["xt"],
                               c["st"], c["gr"], c["dirs"], cost, lots, i0)
        res, gi = prop_outcome(bal, eq, mk["day"], int(g), DAILY, TOTAL, TARGET)
        out.append(res)
        days.append((grid[gi] - grid[g]) / 86_400_000)
    out, days = np.array(out), np.array(days)
    failed = (out == 1) | (out == 2)
    return {"challenge": int(out.size), "passate": float((out == 3).mean()),
            "boc_giorno": float((out == 1).mean()), "boc_totale": float((out == 2).mean()),
            "in_corso": float((out == 0).mean()),
            "giorni_bocciatura": float(np.median(days[failed])) if failed.any() else float("nan")}


# ----------------------------------------------------------------------------- anno intero, senza stop

@njit(cache=True)
def _run_minutes(close, high, low, entry_idx, dirs, tp):
    n = close.size
    m = entry_idx.size
    st = np.zeros(m, dtype=np.int64)
    gr = np.zeros(m)
    for k in range(m):
        i0 = entry_idx[k]
        e = close[i0]
        d = dirs[k]
        for j in range(i0 + 1, n):
            if (d > 0 and high[j] >= e + tp) or (d < 0 and low[j] <= e - tp):
                st[k] = 1
                break
        gr[k] = tp if st[k] == 1 else d * (close[n - 1] - e)
    return st, gr


def full_year_no_stop() -> list[dict]:
    df = load_klines("um", "XAUUSDT", "1m")
    close, high, low = (df[c].to_numpy(np.float64) for c in ("close", "high", "low"))
    ny = df.index.tz_convert("America/New_York")
    dow, hr, mi = ny.dayofweek.to_numpy(), ny.hour.to_numpy(), ny.minute.to_numpy()
    closed = (dow == 5) | ((dow == 4) & (hr >= 17)) | ((dow == 6) & (hr < 18)) | (hr == 17)
    entry = np.flatnonzero((mi == 0) & ~closed)
    entry = entry[entry < close.size - 1]
    dirs = np.where(np.random.default_rng(SEED).random(entry.size) < 0.5, 1.0, -1.0)
    rows = []
    for name, lots in LOTS:
        T = COST + NET / lots
        st, gr = _run_minutes(close, high, low, entry, dirs, T)
        net = (gr - COST) * lots
        rows.append({"lotti": name, "target": T, "operazioni": int(entry.size),
                     "al_target": float((st == 1).mean()), "aperte": float((st == 0).mean()),
                     "netto_medio": float(net.mean()), "netto_totale": float(net.sum()),
                     "peggiore": float(net.min())})
    return rows, float(close[0]), float(close[-1]), float(low.min()), float(high.max())


# ----------------------------------------------------------------------------- report

def _n(x: float, dec: int = 0, sign: bool = True) -> str:
    s = f"{x:+,.{dec}f}" if sign else f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace(".", ",")


def _stop(S: float) -> str:
    return "nessuno" if S == 0 else f"{_n(S, 0, False)} $/oz"


MESI = {9: "settembre", 10: "ottobre", 11: "novembre", 12: "dicembre"}
PERSONAL = (("ogni ora", 0.0), ("ogni ora", 5.0), (SEQUENTIAL, 5.0))


def personal_account(mk: dict, mode: str, S: float, lname: str, lots: float) -> list[dict]:
    """Conto personale, mese per mese: saldo (solo operazioni chiuse) ed equity (con le aperte)."""
    T = COST + NET / lots
    tr = simulate(mk, mode, T, S)
    grid = mk["grid"]
    bal, eq = equity_curve(grid, mk["mark_bid"], mk["mark_ask"], tr["et"], tr["ep"], tr["xt"],
                           tr["st"], tr["gr"], tr["dirs"], COST, lots, 0)
    month = pd.to_datetime(grid, unit="ms", utc=True).month.to_numpy()
    ok = tr["st"] >= 0
    closed = ok & (tr["st"] > 0)
    x_month = pd.to_datetime(np.where(closed, tr["xt"], grid[0]), unit="ms", utc=True).month.to_numpy()
    rows = []
    for m in np.unique(month):
        g = np.flatnonzero(month == m)
        g_end = g[-1]
        in_m = closed & (x_month == m)
        open_end = ok & (tr["et"] <= grid[g_end]) & ((tr["st"] == 0) | (tr["xt"] > grid[g_end]))
        rows.append({"modo": mode, "S": S, "lotti": lname, "mese": MESI.get(int(m), str(m)),
                     "chiuse": int(in_m.sum()), "in_profitto": int((in_m & (tr["st"] == 1)).sum()),
                     "saldo": float(bal[g_end]), "equity": float(eq[g_end]), "minimo": float(eq[g].min()),
                     "aperte": int(open_end.sum())})
    return rows


def fixed_target_method(mk: dict) -> tuple[list[dict], dict]:
    """Metodo con target fisso in prezzo: costi di 0,01 lotti (0,20 $) + 1 $ = 1,20 $ dal prezzo
    d'ingresso, per qualsiasi lotto. Il guadagno cresce con i lotti: 1 $ con 0,01, 2 $ con 0,02,
    10 $ con 0,10; anche le perdite crescono allo stesso modo. Un'operazione ogni ora, nessuno stop.

    Ritorna le operazioni rimaste aperte (con il prezzo migliore toccato dopo l'ingresso) e le
    curve di saldo ed equity con 0,01 lotti."""
    T = COST + NET
    tr = simulate(mk, "ogni ora", T, 0.0)
    bal, eq = equity_curve(mk["grid"], mk["mark_bid"], mk["mark_ask"], tr["et"], tr["ep"], tr["xt"],
                           tr["st"], tr["gr"], tr["dirs"], COST, 1.0, 0)
    last = float(mk["bp"][mk["b_end"]])
    stuck = []
    for i in np.flatnonzero(tr["st"] == 0):
        d = tr["dirs"][i]
        j = int(np.searchsorted(mk["bt"], tr["et"][i] + 1))
        seg = mk["bp"][j:][mk["bo"][j:]]
        stuck.append({"t": int(tr["et"][i]), "tipo": "buy" if d > 0 else "sell", "ingresso": float(tr["ep"][i]),
                      "target": float(tr["ep"][i] + d * T),
                      "migliore": float(seg.max() if d > 0 else seg.min()),
                      "risultato": float(d * (last - tr["ep"][i]) - COST)})
    closed = tr["st"] == 1
    info = {"T": T, "operazioni": int(tr["st"].size), "chiuse": int(closed.sum()),
            "chiuse_in_perdita": int((tr["st"] == 2).sum()), "guadagno_chiuse": float(((tr["gr"][closed] - COST)).sum()),
            "perdita_aperte": float(sum(s["risultato"] for s in stuck)), "equity_finale": float(eq[-1]),
            "minimo": float(eq.min()), "t_minimo": int(mk["grid"][int(np.argmin(eq))]), "ultimo_prezzo": last}
    return stuck, {"saldo": bal, "equity": eq, **info}


def plot_fixed_target(mk: dict, curves: dict, stuck: list[dict], path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    blue, orange, ink, ink2, grid_c, context = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6", "#8c8c8c"
    mesi = {9: "set", 10: "ott", 11: "nov", 12: "dic"}
    step = 60
    t = pd.to_datetime(mk["grid"][::step], unit="ms", utc=True).tz_convert("Europe/Rome").tz_localize(None)
    bal, eq, price = curves["saldo"][::step], curves["equity"][::step], mk["mark_bid"][::step]
    thousands = FuncFormatter(lambda v, _: f"{v:+,.0f}".replace(",", ".") if v else "0")
    plain = FuncFormatter(lambda v, _: f"{v:,.0f}".replace(",", "."))

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 8.2), sharex=True,
                                   gridspec_kw={"height_ratios": [3, 2], "hspace": 0.32})
    fig.patch.set_facecolor("white")
    for ax in (ax1, ax2):
        ax.set_facecolor("white")
        ax.grid(axis="y", color=grid_c, linewidth=0.8)
        ax.tick_params(colors=ink2, labelsize=9, length=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color("#bdbdbd")

    ax1.axhline(0, color="#9e9e9e", linewidth=1)
    ax1.plot(t, bal, color=blue, linewidth=2, label="Saldo: solo le operazioni chiuse (tutte in profitto)")
    ax1.plot(t, eq, color=orange, linewidth=2, label="Equity: quanto vale davvero il conto")
    ax1.yaxis.set_major_formatter(thousands)
    ax1.set_title("Il conto in dollari (0,01 lotti; con 0,10 lotti moltiplica per 10)", loc="left",
                  fontsize=10.5, color=ink, pad=8)
    ax1.set_ylim(min(curves["minimo"] * 1.12, -1000), max(curves["guadagno_chiuse"] * 1.35, 1000))
    end = t[-1]
    ax1.annotate(f"Saldo {_n(curves['guadagno_chiuse'])} \\$", (end, bal[-1]),
                 xytext=(6, 4), textcoords="offset points", fontsize=9.5, color=ink, va="bottom")
    ax1.annotate(f"Equity {_n(curves['equity_finale'])} \\$", (end, eq[-1]),
                 xytext=(6, 0), textcoords="offset points", fontsize=9.5, color=ink, va="center")
    tmin = pd.to_datetime(curves["t_minimo"], unit="ms", utc=True).tz_convert("Europe/Rome").tz_localize(None)
    ax1.annotate(f"momento peggiore: {_n(curves['minimo'])} \\$", (tmin, curves["minimo"]),
                 xytext=(-14, 0), textcoords="offset points", fontsize=9, color=ink, va="center", ha="right")
    ax1.legend(loc="center left", frameon=False, fontsize=9, labelcolor=ink)

    ax2.plot(t, price, color=context, linewidth=1.6, label="Prezzo dell'oro (\\$/oncia)")
    st_t = pd.to_datetime([s["t"] for s in stuck], unit="ms", utc=True).tz_convert("Europe/Rome").tz_localize(None)
    ax2.scatter(st_t, [s["ingresso"] for s in stuck], s=46, marker="^", color=ink, edgecolors="white",
                linewidths=1.2, zorder=3, label=f"Le {len(stuck)} operazioni mai chiuse (buy, target +1,20 \\$)")
    ax2.yaxis.set_major_formatter(plain)
    ax2.set_title("Il prezzo dell'oro: dopo questi ingressi non è più salito di 1,20 \\$", loc="left",
                  fontsize=10.5, color=ink, pad=8)
    ax2.legend(loc="lower left", frameon=False, fontsize=9, labelcolor=ink)
    ticks = pd.date_range(t[0].normalize(), t[-1], freq="SMS")
    ax2.set_xticks(ticks)
    ax2.set_xticklabels([f"{d.day} {mesi.get(d.month, d.month)}" for d in ticks])
    ax2.set_xlim(t[0], t[-1] + pd.Timedelta(days=12))

    fig.suptitle("Target fisso a 1,20 \\$ (0,20 di costi + 1 \\$ di guadagno), un'operazione ogni ora, nessuno stop",
                 x=0.06, y=0.985, ha="left", fontsize=11.5, color=ink, fontweight="bold")
    fig.text(0.06, 0.948, f"Oro, settembre-novembre 2026, tick per tick. {_n(curves['chiuse'], 0, False)} operazioni "
             f"chiuse, tutte in profitto; {len(stuck)} mai chiuse.", ha="left", fontsize=9.5, color=ink2)
    fig.subplots_adjust(left=0.1, right=0.86, top=0.885, bottom=0.06)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    mk = load_market()
    rows, prop_rows, sens = [], [], []
    for mode in ("ogni ora", "buy + sell ogni ora", SEQUENTIAL):
        for lname, lots in LOTS:
            T = COST + NET / lots
            for S in STOPS:
                tr = simulate(mk, mode, T, S)
                s = summarize(mk, tr, COST, lots)
                pr = prop_eval(mk, mode, tr, T, S, COST, lots)
                theo = S / (S + T) if S > 0 else float("nan")
                rows.append({"modo": mode, "lotti": lname, "T": T, "S": S, "teorica": theo, **s})
                prop_rows.append({"modo": mode, "lotti": lname, "T": T, "S": S, **pr})
                print(f"{mode:20s} {lname:10s} stop {S:4.0f}  op {s['operazioni']:>8d}  target {s['al_target']:.3f}  "
                      f"netto medio {s['netto_medio']:+8.2f}  minimo {s['minimo_conto']:+10.0f}  "
                      f"prop passate {pr['passate']:.2f} bocciate {pr['boc_giorno'] + pr['boc_totale']:.2f}", flush=True)
    for cost in COSTS_SENS:
        for S in (0.0, 5.0):
            T = cost + NET / 10.0
            tr = simulate(mk, "ogni ora", T, S)
            s = summarize(mk, tr, cost, 10.0)
            sens.append({"costo": cost, "T": T, "S": S, **s})
    personal = [r for mode, S in PERSONAL for lname, lots in LOTS for r in personal_account(mk, mode, S, lname, lots)]
    year, y0, y1, ylo, yhi = full_year_no_stop()
    stuck, curves = fixed_target_method(mk)
    plot_fixed_target(mk, curves, stuck, RESULTS / "small_tp_metodo.png")
    method = ["## Il metodo con target fisso: 1,20 $ di prezzo, guadagno che cresce con i lotti", "",
              "Target = costi di 0,01 lotti (0,20 $) + 1 $ = 1,20 $ dal prezzo d'ingresso, uguale per ogni lotto: "
              "+1 $ con 0,01 lotti, +2 $ con 0,02, +10 $ con 0,10. Un'operazione ogni ora, direzione casuale, "
              "nessuno stop. Con lotti diversi tutti gli importi si moltiplicano, guadagni e perdite insieme.", "",
              "| Lotti | Operazioni chiuse | Di cui in perdita | Guadagno delle chiuse | Operazioni mai chiuse "
              "| Valore delle mai chiuse al 30 novembre | Equity finale | Momento peggiore |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for lname, k in (("0,01 lotti", 1), ("0,02 lotti", 2), ("0,10 lotti", 10)):
        method.append(f"| {lname} | {_n(curves['chiuse'], 0, False)} | {curves['chiuse_in_perdita']} | "
                      f"{_n(curves['guadagno_chiuse'] * k)} $ | {len(stuck)} | {_n(curves['perdita_aperte'] * k)} $ | "
                      f"{_n(curves['equity_finale'] * k)} $ | {_n(curves['minimo'] * k)} $ |")
    method += ["", "![Saldo ed equity con il target fisso](small_tp_metodo.png)", "",
               "Le operazioni mai chiuse (prezzi di Binance: quelli di un broker CFD possono differire di qualche "
               "dollaro, ma il movimento e' lo stesso). Il **prezzo migliore** e' il piu' alto toccato dopo "
               f"l'ingresso fino al 30 novembre (per i sell il piu' basso); l'ultimo prezzo e' "
               f"{_n(curves['ultimo_prezzo'], 2, False)} $.", "",
               "| Aperta (ora italiana) | Tipo | Ingresso | Target | Prezzo migliore dopo l'ingresso "
               "| Risultato al 30 novembre (0,01 lotti) |",
               "|---|---|---:|---:|---:|---:|"]
    for s_ in stuck:
        when = pd.to_datetime(s_["t"], unit="ms", utc=True).tz_convert("Europe/Rome").strftime("%d/%m/%Y %H:%M")
        method.append(f"| {when} | {s_['tipo']} | {_n(s_['ingresso'], 2, False)} | {_n(s_['target'], 2, False)} | "
                      f"{_n(s_['migliore'], 2, False)} | {_n(s_['risultato'])} $ |")
    method.append("")

    md = ["# Target piccolo con +1 $ netto per operazione: test tick per tick con costi reali (oro)", "",
          "Regole complete nel docstring di `research/small_tp.py`. Dati: XAUUSDT perpetual di Binance, "
          f"{_n(mk['ticks'], 0, False)} scambi dal 1 settembre al 30 novembre 2026. Nel periodo l'oro e' passato "
          f"da {_n(mk['first'], 0, False)} a {_n(mk['last'], 0, False)} $ (minimo {_n(mk['low'], 0, False)}, "
          f"massimo {_n(mk['high'], 0, False)}).", "",
          f"Costo del broker {_n(COST, 2, False)} $/oz andata e ritorno. Target = costo + 1 $ netto: "
          "1,20 $/oz con 0,01 lotti, 0,30 $/oz con 0,10 lotti, 0,21 $/oz con 1 lotto. "
          "Importi in dollari per operazione, alla dimensione indicata.", "",
          "**Lordo medio** = risultato medio prima dei costi del broker (dentro c'e' solo lo slittamento degli "
          "stop). **Vincite teoriche** = la percentuale che darebbe il lancio di una moneta: "
          "stop / (stop + target).", "", *method,
          "## Risultati delle operazioni (guadagno fisso di 1 $ per operazione)", "",
          "Qui il guadagno netto resta 1 $ per ogni lotto, quindi il target in prezzo cambia con i lotti. "
          "Le righe \"0,01 lotti\" sono il metodo con target fisso a 1,20 $ (sopra): con lotti piu' grandi basta "
          "moltiplicare i loro importi.", "",
          "| Ingressi | Lotti | Stop | Operazioni | Al target (+1 $) | Vincite teoriche | Allo stop | Ancora aperte "
          "| Lordo medio | Netto medio | Netto totale | Peggiore operazione | Minimo del conto |",
          "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        theo = "-" if np.isnan(r["teorica"]) else _pct(r["teorica"])
        md.append(f"| {r['modo']} | {r['lotti']} | {_stop(r['S'])} | {_n(r['operazioni'], 0, False)} | "
                  f"{_pct(r['al_target'])} | {theo} | {_pct(r['allo_stop'])} | {_pct(r['aperte'])} | "
                  f"{_n(r['lordo_medio'], 2)} $ | {_n(r['netto_medio'], 2)} $ | {_n(r['netto_totale'])} $ | "
                  f"{_n(r['peggiore'])} $ | {_n(r['minimo_conto'])} $ |")
    md += ["", "## Conto personale, mese per mese", "",
           "Valori cumulati dal 1 settembre. **Saldo** = solo le operazioni chiuse (quello che mostra lo storico). "
           "**Equity** = saldo piu' le operazioni ancora aperte ai prezzi del momento (quello che vale davvero il conto). "
           "**Equity minima**: il capitale che serve per non azzerare il conto (prima ancora delle chiamate di margine).", "",
           "| Ingressi | Lotti | Stop | Mese | Operazioni chiuse | Di cui in profitto | Saldo | Equity | Equity minima nel mese "
           "| Aperte a fine mese |",
           "|---|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in personal:
        md.append(f"| {r['modo']} | {r['lotti']} | {_stop(r['S'])} | {r['mese']} | {_n(r['chiuse'], 0, False)} | "
                  f"{_n(r['in_profitto'], 0, False)} | {_n(r['saldo'])} $ | {_n(r['equity'])} $ | {_n(r['minimo'])} $ | "
                  f"{r['aperte']} |")
    md += ["", "## Per chi usa una prop (regole tipo FTMO: -5.000 al giorno, -10.000 in totale, target +10.000 "
           "su 100.000)", "",
           f"Una challenge per ogni giorno feriale dal 1 settembre al 31 ottobre ({prop_rows[0]['challenge']} partenze).", "",
           "| Ingressi | Lotti | Stop | Passate | Bocciate (limite giornaliero) | Bocciate (limite totale) "
           "| Nessun esito a fine dati | Giorni mediani alla bocciatura |",
           "|---|---|---|---:|---:|---:|---:|---:|"]
    for r in prop_rows:
        gd = "-" if np.isnan(r["giorni_bocciatura"]) else _n(r["giorni_bocciatura"], 1, False)
        md.append(f"| {r['modo']} | {r['lotti']} | {_stop(r['S'])} | {_pct(r['passate'])} | {_pct(r['boc_giorno'])} | "
                  f"{_pct(r['boc_totale'])} | {_pct(r['in_corso'])} | {gd} |")
    md += ["", "## Se i costi sono diversi (ogni ora, 0,10 lotti)", "",
           "| Costo del broker | Target | Stop | Al target | Netto medio | Netto totale |", "|---:|---:|---|---:|---:|---:|"]
    for r in sens:
        md.append(f"| {_n(r['costo'], 2, False)} $/oz ({_n(r['costo'] * 10, 0, False)} $ a operazione) | "
                  f"{_n(r['T'], 2, False)} $/oz | {_stop(r['S'])} | {_pct(r['al_target'])} | "
                  f"{_n(r['netto_medio'], 2)} $ | {_n(r['netto_totale'])} $ |")
    md += ["", "## Anno intero senza stop (dicembre 2025 -> ottobre 2026, candele da 1 minuto)", "",
           f"Un'operazione ogni ora a mercato aperto, direzione casuale, nessuno stop. L'oro e' passato da "
           f"{_n(y0, 0, False)} a {_n(y1, 0, False)} $ (minimo {_n(ylo, 0, False)}, massimo {_n(yhi, 0, False)}).", "",
           "| Lotti | Target | Operazioni | Al target (+1 $) | Ancora aperte | Netto medio | Netto totale | Peggiore operazione |",
           "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in year:
        md.append(f"| {r['lotti']} | {_n(r['target'], 2, False)} $/oz | {_n(r['operazioni'], 0, False)} | "
                  f"{_pct(r['al_target'])} | {_pct(r['aperte'])} | {_n(r['netto_medio'], 2)} $ | "
                  f"{_n(r['netto_totale'])} $ | {_n(r['peggiore'])} $ |")
    (RESULTS / "small_tp.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
