"""Prop firm con una strategia a portafoglio che ribilancia una volta al giorno.

Invece di simulare singoli trade, si ricampionano (bootstrap a blocchi, per conservare la
volatilita' a grappoli) i rendimenti GIORNALIERI di una strategia, li si scala a una
volatilita' obiettivo e si applicano le regole della prop giorno per giorno, con la stessa
protezione automatica dell'EA (chiusura di tutto quando la perdita del giorno o quella totale
arriva a una frazione `guard` del limite della prop).

Domanda a cui risponde: "con un vantaggio VERO ma realistico, a che rischio conviene stare
su una prop, quanto ci si mette a passare e quanto rende?".

    python -m propsim.portfolio        # usa il trend following di research/ -> results/
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .rules import CFD_1STEP_100K, CFD_2STEP_100K, FirmRules, FundedRules, PhaseRules

RESULTS = Path(__file__).resolve().parents[1] / "results"


def block_bootstrap(returns: np.ndarray, n_paths: int, length: int, block: int,
                    rng: np.random.Generator) -> np.ndarray:
    """Percorsi (n_paths x length) ricampionando blocchi contigui (circolari) di rendimenti."""
    r = np.asarray(returns, dtype=float)
    t = r.size
    n_blocks = math.ceil(length / block)
    starts = rng.integers(0, t, size=(n_paths, n_blocks))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % t
    return r[idx.reshape(n_paths, -1)[:, :length]]


@dataclass(frozen=True)
class Guard:
    """Protezione dell'EA: chiude tutto prima dei limiti della prop."""

    fraction: float = 0.8          # interviene all'80% del limite (margine per slittamenti)


def _intraday_min(r: np.ndarray, sigma_d: float, rng: np.random.Generator) -> np.ndarray:
    """Minimo intraday (rendimento) di un ponte browniano da 0 a r con volatilita' sigma_d.

    P(min <= m) = exp(-2 m (m - r) / sigma^2) per m <= min(0, r): inversione esatta. Cosi'
    lo stop dell'EA non crea valore atteso dal nulla (niente "stop gratis" sui giorni che
    scendono e poi recuperano).
    """
    u = rng.random(r.shape)
    return (r - np.sqrt(r * r - 2.0 * sigma_d ** 2 * np.log(u))) / 2.0


def _apply_day(b0, r, low_ret, daily_stop, total_stop):
    """Chiusura del giorno con le due protezioni. Restituisce (saldo, stop_totale_colpito)."""
    stop = np.maximum(daily_stop, total_stop)
    hit = b0 * (1.0 + low_ret) <= stop
    new = np.where(hit, stop, b0 * (1.0 + r))
    dead = hit & (total_stop >= daily_stop)
    return new, dead


def run_phase(paths: np.ndarray, start: np.ndarray, active: np.ndarray, rules: PhaseRules,
              guard: Guard, max_days: int, sigma_d: float, rng: np.random.Generator):
    """Applica una fase di valutazione a partire dal giorno start[i] di ogni percorso."""
    n, length = paths.shape
    bal = np.ones(n)
    hwm = np.ones(n)
    floor = np.full(n, 1.0 - rules.max_loss)
    best = np.zeros(n)
    lock = 1.0 if rules.trail_lock_at_initial else np.inf
    passed = np.zeros(n, dtype=bool)
    end = start.copy()
    live = active.copy()
    for d in range(max_days):
        if not live.any():
            break
        idx = np.flatnonzero(live)
        col = start[idx] + d
        out_of_data = col >= length
        if out_of_data.any():
            live[idx[out_of_data]] = False
            idx, col = idx[~out_of_data], col[~out_of_data]
        r = paths[idx, col]
        b0 = bal[idx]
        daily_stop = b0 - guard.fraction * rules.daily_loss if rules.daily_loss is not None \
            else np.full(b0.shape, -np.inf)
        total_stop = floor[idx] + (1.0 - guard.fraction) * rules.max_loss
        new, stop_total = _apply_day(b0, r, _intraday_min(r, sigma_d, rng), daily_stop, total_stop)
        bal[idx] = new
        best[idx] = np.maximum(best[idx], new - b0)
        if rules.trailing in ("eod", "intraday"):
            hwm[idx] = np.maximum(hwm[idx], new)
            floor[idx] = np.maximum(floor[idx], np.minimum(hwm[idx] - rules.max_loss, lock))
        target = new >= 1.0 + rules.profit_target
        if rules.consistency is not None:
            target &= best[idx] <= rules.consistency * (new - 1.0) + 1e-12
        done = stop_total | target
        passed[idx[target & ~stop_total]] = True
        end[idx[done]] = col[done] + 1
        live[idx[done]] = False
    # chi non ha finito entro max_days: non passato, giorni consumati fino al limite
    end[live] = np.minimum(start[live] + max_days, length)
    return passed, end


def run_funded(paths: np.ndarray, start: np.ndarray, active: np.ndarray, rules: FundedRules,
               guard: Guard, horizon: int, sigma_d: float, rng: np.random.Generator):
    n, length = paths.shape
    bal = np.ones(n)
    hwm = np.ones(n)
    floor = np.full(n, 1.0 - rules.max_loss)
    lock = 1.0 if rules.trail_lock_at_initial else np.inf
    payout = np.zeros(n)
    n_pay = np.zeros(n, dtype=np.int64)
    since = np.zeros(n, dtype=np.int64)
    cyc_start = np.ones(n)
    best = np.zeros(n)
    live = active.copy()
    for d in range(horizon):
        if not live.any():
            break
        idx = np.flatnonzero(live)
        col = start[idx] + d
        ok = col < length
        live[idx[~ok]] = False
        idx, col = idx[ok], col[ok]
        if idx.size == 0:
            break
        b0 = bal[idx]
        r = paths[idx, col]
        daily_stop = b0 - guard.fraction * rules.daily_loss if rules.daily_loss is not None \
            else np.full(b0.shape, -np.inf)
        total_stop = floor[idx] + (1.0 - guard.fraction) * rules.max_loss
        new, dead = _apply_day(b0, r, _intraday_min(r, sigma_d, rng), daily_stop, total_stop)
        bal[idx] = new
        best[idx] = np.maximum(best[idx], new - b0)
        since[idx] += 1
        if rules.trailing in ("eod", "intraday"):
            hwm[idx] = np.maximum(hwm[idx], new)
            floor[idx] = np.maximum(floor[idx], np.minimum(hwm[idx] - rules.max_loss, lock))
        live[idx[dead]] = False
        pay = ~dead & (since[idx] >= rules.payout_every_days) & (new > 1.0 + rules.min_profit_for_payout)
        if rules.consistency is not None:
            pay &= best[idx] <= rules.consistency * np.maximum(new - cyc_start[idx], 0.0) + 1e-12
        if pay.any():
            p = idx[pay]
            amount = (bal[p] - 1.0) * rules.payout_fraction
            if rules.payout_cap is not None:
                amount = np.minimum(amount, rules.payout_cap)
            amount = np.minimum(amount, bal[p] - floor[p] - rules.payout_buffer)
            amount = np.maximum(amount, 0.0)
            payout[p] += amount * rules.profit_split
            n_pay[p] += (amount > 0).astype(np.int64)
            bal[p] -= amount
            cyc_start[p] = bal[p]
            best[p] = 0.0
            since[p] = 0
    return payout, n_pay


def simulate(returns: np.ndarray, firm: FirmRules, target_vol: float, periods_per_year: int = 365,
             n: int = 10_000, block: int = 20, seed: int = 0, guard: Guard = Guard(),
             max_eval_days: int = 3 * 365, funded_days: int = 2 * 365) -> dict:
    """Simula n tentativi completi alla volatilita' annua `target_vol`."""
    rng = np.random.default_rng(seed)
    r = np.asarray(returns, dtype=float)
    scale = target_vol / (r.std(ddof=1) * math.sqrt(periods_per_year))
    length = max_eval_days * len(firm.phases) + funded_days + 5
    paths = block_bootstrap(r * scale, n, length, block, rng)
    sigma_d = target_vol / math.sqrt(periods_per_year)
    start = np.zeros(n, dtype=np.int64)
    alive = np.ones(n, dtype=bool)
    phase_p = []
    fail_dd = np.zeros(n, dtype=bool)
    timeout = np.zeros(n, dtype=bool)
    for ph in firm.phases:
        passed, end = run_phase(paths, start, alive, ph, guard, max_eval_days, sigma_d, rng)
        phase_p.append(float(passed[alive].mean()) if alive.any() else 0.0)
        not_passed = alive & ~passed
        to = not_passed & ((end - start) >= max_eval_days)
        timeout |= to
        fail_dd |= not_passed & ~to
        alive &= passed
        start = np.where(passed, end, start)
    funded = alive
    eval_days = start.astype(float)
    pay, n_pay = run_funded(paths, start, funded, firm.funded, guard, funded_days, sigma_d, rng)
    pay_usd = pay * firm.account_size
    refund = np.where(n_pay > 0, firm.fee, 0.0) if firm.refund_fee_on_first_payout else np.zeros(n)
    months_eval = np.where(funded, eval_days, max_eval_days * len(firm.phases)) / (periods_per_year / 12)
    cost = firm.fee + firm.monthly_fee * np.ceil(months_eval) + np.where(funded, firm.activation_fee, 0.0)
    net = pay_usd + refund - cost
    return {
        "vol_obiettivo": target_vol,
        "p_fasi": phase_p,
        "p_finanziato": float(funded.mean()),
        "p_bocciato_drawdown": float(fail_dd.mean()),
        "p_tempo_scaduto": float(timeout.mean()),
        "mesi_mediani_al_finanziato": float(np.median(eval_days[funded]) / (periods_per_year / 12))
        if funded.any() else float("nan"),
        "p_almeno_un_payout": float((n_pay > 0).mean()),
        "payout_medio_se_finanziato": float(pay_usd[funded].mean()) if funded.any() else 0.0,
        "netto_medio": float(net.mean()),
        "p_netto_positivo": float((net > 0).mean()),
    }


def _usd(x: float) -> str:
    return f"{x:,.0f} $".replace(",", ".")


def historical_starts(returns: np.ndarray, firm: FirmRules, phase_days: int = 365,
                      guard: Guard = Guard(), seed: int = 0) -> dict:
    """Challenge iniziate in OGNI giorno dello storico, sulla sequenza reale dei rendimenti.

    Nessun ricampionamento: i cali veri restano dove sono capitati. Si usano solo le partenze
    che hanno abbastanza dati dopo di se' per completare tutte le fasi.
    """
    r = np.asarray(returns, dtype=float)
    length = phase_days * len(firm.phases)
    if r.size <= length:
        raise ValueError("storico troppo corto")
    paths = np.lib.stride_tricks.sliding_window_view(r, length)[: r.size - length]
    n = paths.shape[0]
    rng = np.random.default_rng(seed)
    sigma_d = float(r.std(ddof=1))
    start = np.zeros(n, dtype=np.int64)
    alive = np.ones(n, dtype=bool)
    fail_dd = np.zeros(n, dtype=bool)
    timeout = np.zeros(n, dtype=bool)
    for ph in firm.phases:
        passed, end = run_phase(paths, start, alive, ph, guard, phase_days, sigma_d, rng)
        not_passed = alive & ~passed
        to = not_passed & ((end - start) >= phase_days)
        timeout |= to
        fail_dd |= not_passed & ~to
        alive &= passed
        start = np.where(passed, end, start)
    return {"partenze": n, "p_passa": float(alive.mean()), "p_bocciato_drawdown": float(fail_dd.mean()),
            "p_tempo_scaduto": float(timeout.mean()),
            "giorni_mediani": float(np.median(start[alive])) if alive.any() else float("nan")}


def edge_variants(returns: np.ndarray, realistic_sharpe: float = 0.6,
                  periods_per_year: int = 365) -> dict[str, np.ndarray]:
    r = np.asarray(returns, dtype=float)
    sd = r.std(ddof=1)
    sr = r.mean() / sd * math.sqrt(periods_per_year)
    target_mean = realistic_sharpe / math.sqrt(periods_per_year) * sd
    return {
        f"Ottimistico (storico, Sharpe {sr:.1f})".replace(".", ","): r,
        f"Realistico (Sharpe {realistic_sharpe:.1f})".replace(".", ","): r - r.mean() + target_mean,
        "Nessun vantaggio (Sharpe 0)": r - r.mean(),
    }


def main() -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd

    from research.trend_following import backtest, ensemble_signal, load_closes

    RESULTS.mkdir(exist_ok=True)
    closes = load_closes()
    port = backtest(closes, ensemble_signal(closes))
    port = port[port.index >= pd.Timestamp("2020-01-01", tz="UTC")].to_numpy()
    vols = [0.04, 0.06, 0.08, 0.10, 0.12, 0.15, 0.20, 0.30]
    firms = {"2-step 100k (statica)": CFD_2STEP_100K, "1-step 100k (trailing, best day 50%)": CFD_1STEP_100K}
    variants = edge_variants(port)
    lines = ["# Prop firm con un vantaggio VERO: trend following a portafoglio", "",
             "Rendimenti giornalieri del trend following (research/trend_following.py, 2020-2026) "
             "ricampionati a blocchi di 20 giorni (10.000 percorsi), scalati alla volatilita' annua "
             "indicata. L'EA chiude tutto all'80% dei limiti giornaliero/totale (minimo intraday "
             "simulato con un ponte browniano). Massimo 3 anni per fase, payout su 2 anni di conto "
             "finanziato. Gap di apertura non modellati: nella realta' lo stop puo' scattare peggio.", ""]
    best_rows = []
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), dpi=130)
    for ax, (fname, firm) in zip(axes, firms.items()):
        lines += [f"## {fname}", "", "| Vantaggio | Volatilita' | P(finanziato) | Mesi mediani | "
                  "P(>=1 payout) | Payout medio se finanziato | Netto medio per tentativo |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        for vname, r in variants.items():
            nets = []
            for v in vols:
                res = simulate(r, firm, v)
                nets.append(res["netto_medio"])
                lines.append(f"| {vname} | {v:.0%} | {res['p_finanziato']:.0%} | "
                             f"{res['mesi_mediani_al_finanziato']:.1f} | {res['p_almeno_un_payout']:.0%} | "
                             f"{_usd(res['payout_medio_se_finanziato'])} | **{_usd(res['netto_medio'])}** |")
            k = int(np.argmax(nets))
            best_rows.append((fname, vname, vols[k], nets[k]))
            ax.plot([v * 100 for v in vols], nets, marker="o", lw=2, label=vname)
        lines.append("")
        ax.axhline(0, color="#777", lw=1)
        ax.set_title(fname, fontsize=10)
        ax.set_xlabel("volatilita' annua del portafoglio (%)")
        ax.set_ylabel("netto medio per tentativo (USD)")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
    fig.suptitle("Trend following su prop: netto atteso per tentativo in funzione del rischio")
    fig.tight_layout()
    fig.savefig(RESULTS / "prop_portfolio.png")
    plt.close(fig)
    lines += ["## Rischio che massimizza il netto atteso", "", "| Prop | Vantaggio | Volatilita' migliore | Netto medio |",
              "|---|---|---:|---:|"]
    for fname, vname, v, net in best_rows:
        lines.append(f"| {fname} | {vname} | {v:.0%} | {_usd(net)} |")
    lines += ["", "![prop portfolio](prop_portfolio.png)"]

    # Verifica sulla sequenza reale: una challenge iniziata in ogni giorno dello storico
    hist = ["", "## Verifica sulla sequenza REALE (piu' affidabile della simulazione)", "",
            "Il ricampionamento a blocchi di 20 giorni mescola i periodi buoni e cattivi e risulta "
            "OTTIMISTA: il trend following guadagna a ondate, con lunghe fasi piatte. Qui invece si fa "
            "partire una 2-step in ogni giorno dello storico e si applicano le regole della prop ai "
            "rendimenti veri che sono seguiti (massimo 2 anni per fase). Riferimento 'pura fortuna' con "
            "stop dell'EA all'80%: circa 27%.", "",
            "| Vantaggio | Volatilita' | Partenze | Passa | Bocciato per drawdown | Non finisce in 2 anni/fase | "
            "Giorni tipici |", "|---|---:|---:|---:|---:|---:|---:|"]
    for vname, r in variants.items():
        if "Nessun" in vname:
            continue
        for v in (0.06, 0.08, 0.10, 0.13, 0.20):
            x = r * (v / (r.std(ddof=1) * math.sqrt(365)))
            h = historical_starts(x, CFD_2STEP_100K, phase_days=730)
            hist.append(f"| {vname} | {v:.0%} | {h['partenze']} | {h['p_passa']:.0%} | "
                        f"{h['p_bocciato_drawdown']:.0%} | {h['p_tempo_scaduto']:.0%} | {h['giorni_mediani']:.0f} |")
    lines = lines[:2] + ["> **Attenzione:** le tabelle di simulazione qui sotto sono ottimiste; vedi la verifica sulla "
                         "sequenza reale in fondo.", ""] + lines[2:] + hist
    (RESULTS / "prop_portfolio.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
