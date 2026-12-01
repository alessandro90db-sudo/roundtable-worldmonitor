"""Motore Monte Carlo per challenge e conti finanziati di prop firm.

Ogni simulazione e' un trader che apre trade in sequenza. Per ogni trade:
  - dimensiona il rischio (frazione del saldo iniziale) senza mai superare lo spazio
    rimasto prima della perdita giornaliera o della perdita massima;
  - (opzionale) riduce l'ultimo trade per toccare esattamente il target;
  - estrae l'esito in multipli di R (modello binario o campioni reali) e paga i costi.

Le regole vengono controllate dopo ogni trade (floor statico, trailing di fine giornata,
trailing intraday che segue anche il massimo profitto non realizzato del trade).

L'idea chiave che il simulatore rende visibile: senza vantaggio statistico (aspettativa
nulla) la probabilita' di passare una fase e' fissata dalle distanze target/perdita
(teorema dell'arresto opzionale), qualunque sia la gestione del denaro. Il money management
cambia QUANDO e COME si passa o si brucia il conto, non la probabilita' media.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .rules import FirmRules, FundedRules, PhaseRules, Strategy

EPS = 1e-12


class _Outcomes:
    """Estrae gli esiti dei trade in R e la massima escursione favorevole (MFE)."""

    def __init__(self, strat: Strategy, rng: np.random.Generator):
        self.rng = rng
        self.strat = strat
        if strat.r_samples is not None:
            self.samples = np.asarray(strat.r_samples, dtype=float)
            if self.samples.size == 0:
                raise ValueError("r_samples vuoto")
            self.max_loss_r = max(1.0, float(-self.samples.min()))
            self.max_win_r = float(max(self.samples.max(), 0.0))
        else:
            self.samples = None
            self.max_loss_r = 1.0
            self.max_win_r = float(strat.reward_risk)

    def sample(self, k: int) -> tuple[np.ndarray, np.ndarray]:
        if self.samples is not None:
            r = self.samples[self.rng.integers(0, self.samples.size, size=k)]
            return r, np.maximum(r, 0.0)
        rr = self.strat.reward_risk
        win = self.rng.random(k) < self.strat.win_prob
        r = np.where(win, rr, -1.0)
        # MFE di un trade perdente per un moto browniano senza drift fermato a -1R:
        # P(MFE >= x | perde) = (RR - x) / (RR (1 + x))  -> inversione esatta.
        u = self.rng.random(k)
        mfe_loss = rr * (1.0 - u) / (1.0 + u * rr)
        mfe = np.where(win, rr, mfe_loss)
        return r, mfe


@dataclass
class PhaseResult:
    passed: np.ndarray        # bool, per simulazione
    days: np.ndarray          # giorni di calendario di trading usati (fino a pass/fail)
    trades: np.ndarray        # numero di trade


@dataclass
class FundedResult:
    gross_withdrawn: np.ndarray   # prelevato lordo (frazione del saldo iniziale)
    trader_payout: np.ndarray     # quota del trader (dopo lo split)
    n_payouts: np.ndarray
    first_payout_day: np.ndarray  # -1 se mai
    survived_days: np.ndarray     # giorni prima della violazione (o orizzonte)
    alive_at_end: np.ndarray


def _target_level(rules: PhaseRules, best_day: np.ndarray, day_pnl: np.ndarray) -> np.ndarray:
    base = 1.0 + rules.profit_target
    if rules.consistency is None:
        return np.full(best_day.shape, base)
    best = np.maximum(best_day, day_pnl)
    return np.maximum(base, 1.0 + best / rules.consistency)


def simulate_phase(rules: PhaseRules, strat: Strategy, n: int, rng: np.random.Generator,
                   sim_max_days: int = 4000) -> PhaseResult:
    """Simula una fase di valutazione per n trader indipendenti."""
    out = _Outcomes(strat, rng)
    loss_per_r = out.max_loss_r + strat.cost_r          # perdita peggiore per unita' di rischio
    gain_per_r = out.max_win_r - strat.cost_r           # guadagno pieno per unita' di rischio
    lock = 1.0 if rules.trail_lock_at_initial else np.inf
    max_days = rules.max_days or sim_max_days
    tol = strat.min_risk * max(gain_per_r, 1.0)

    passed = np.zeros(n, dtype=bool)
    days = np.full(n, max_days, dtype=np.int64)
    trades_out = np.zeros(n, dtype=np.int64)

    ids = np.arange(n)
    bal = np.ones(n)
    hwm = np.ones(n)
    floor = np.full(n, 1.0 - rules.max_loss)
    best_day = np.zeros(n)
    tdays = np.zeros(n, dtype=np.int64)
    ntr = np.zeros(n, dtype=np.int64)

    for day in range(1, max_days + 1):
        if ids.size == 0:
            break
        m = ids.size
        day_start = bal.copy()
        dfloor = day_start - rules.daily_loss if rules.daily_loss is not None else np.full(m, -np.inf)
        alive = np.ones(m, dtype=bool)
        done_pass = np.zeros(m, dtype=bool)
        can_trade = np.ones(m, dtype=bool)
        traded = np.zeros(m, dtype=bool)

        for _ in range(strat.trades_per_day):
            act = np.flatnonzero(can_trade & alive & ~done_pass)
            if act.size == 0:
                break
            b = bal[act]
            room_total = b - floor[act]
            room = np.minimum(room_total, b - dfloor[act])
            max_risk = np.maximum(room, 0.0) / loss_per_r * (1.0 - 1e-9)
            risk = max_risk if strat.use_full_room else np.minimum(strat.risk_per_trade, max_risk)
            tgt = _target_level(rules, best_day[act], b - day_start[act])
            if strat.cap_to_target and gain_per_r > 0:
                risk = np.minimum(risk, (tgt - b) / gain_per_r)

            small = risk < strat.min_risk
            if small.any():
                sm = act[small]
                can_trade[sm] = False
                # se e' esaurito lo spazio TOTALE (non solo quello del giorno) il conto e' perso
                dead = (bal[sm] - floor[sm]) / loss_per_r < strat.min_risk
                alive[sm[dead]] = False
                act, risk = act[~small], risk[~small]
                if act.size == 0:
                    continue

            r, mfe = out.sample(act.size)
            if rules.trailing == "intraday":
                peak = bal[act] + mfe * risk
                hwm[act] = np.maximum(hwm[act], peak)
                floor[act] = np.maximum(floor[act], np.minimum(hwm[act] - rules.max_loss, lock))
            bal[act] += (r - strat.cost_r) * risk
            traded[act] = True
            ntr[act] += 1

            breach = (bal[act] <= floor[act] + EPS) | (bal[act] <= dfloor[act] + EPS)
            exhausted = (bal[act] - floor[act]) / loss_per_r < strat.min_risk
            alive[act[breach | exhausted]] = False

            ok = alive[act]
            tgt_now = _target_level(rules, best_day[act], bal[act] - day_start[act])
            # entro un trade minimo dal target = target raggiunto (evita stalli numerici)
            reached = ok & (bal[act] >= tgt_now - tol)
            done_pass[act[reached]] = True

        # ---- fine giornata ----
        tdays += traded
        best_day = np.maximum(best_day, bal - day_start)
        if rules.trailing == "eod":
            upd = alive & ~done_pass
            hwm[upd] = np.maximum(hwm[upd], bal[upd])
            floor[upd] = np.maximum(floor[upd], np.minimum(hwm[upd] - rules.max_loss, lock))

        finished = ~alive | done_pass
        if finished.any():
            f_ids = ids[finished]
            passed[f_ids] = done_pass[finished] & alive[finished]
            extra = np.maximum(0, rules.min_trading_days - tdays[finished])
            days[f_ids] = np.where(passed[f_ids], day + extra, day)
            trades_out[f_ids] = ntr[finished]
            keep = ~finished
            ids, bal, hwm, floor = ids[keep], bal[keep], hwm[keep], floor[keep]
            best_day, tdays, ntr = best_day[keep], tdays[keep], ntr[keep]

    # chi e' ancora attivo ha esaurito il tempo: fase non superata
    if ids.size:
        trades_out[ids] = ntr
    return PhaseResult(passed=passed, days=days, trades=trades_out)


def simulate_funded(rules: FundedRules, strat: Strategy, n: int, rng: np.random.Generator,
                    horizon_days: int = 250) -> FundedResult:
    """Simula il conto finanziato: trading, violazioni e richieste di payout."""
    out = _Outcomes(strat, rng)
    loss_per_r = out.max_loss_r + strat.cost_r
    gain_per_r = out.max_win_r - strat.cost_r
    lock = 1.0 if rules.trail_lock_at_initial else np.inf
    risk_f = strat.risk_per_trade_funded if strat.risk_per_trade_funded is not None else strat.risk_per_trade
    tol = strat.min_risk * max(gain_per_r, 1.0)

    gross = np.zeros(n)
    trader = np.zeros(n)
    n_pay = np.zeros(n, dtype=np.int64)
    first_day = np.full(n, -1, dtype=np.int64)
    surv = np.full(n, horizon_days, dtype=np.int64)
    alive_end = np.zeros(n, dtype=bool)

    ids = np.arange(n)
    bal = np.ones(n)
    hwm = np.ones(n)
    floor = np.full(n, 1.0 - rules.max_loss)
    cyc_start = np.ones(n)
    cyc_days = np.zeros(n, dtype=np.int64)
    win_days = np.zeros(n, dtype=np.int64)
    best_cyc = np.zeros(n)

    for day in range(1, horizon_days + 1):
        if ids.size == 0:
            break
        m = ids.size
        day_start = bal.copy()
        dfloor = day_start - rules.daily_loss if rules.daily_loss is not None else np.full(m, -np.inf)
        alive = np.ones(m, dtype=bool)
        can_trade = np.ones(m, dtype=bool)
        if strat.funded_stop_at is not None:
            can_trade &= (bal - cyc_start) < strat.funded_stop_at - tol

        for _ in range(strat.trades_per_day):
            act = np.flatnonzero(can_trade & alive)
            if act.size == 0:
                break
            b = bal[act]
            room = np.minimum(b - floor[act], b - dfloor[act])
            max_risk = np.maximum(room, 0.0) / loss_per_r * (1.0 - 1e-9)
            risk = max_risk if strat.use_full_room else np.minimum(risk_f, max_risk)
            if strat.funded_stop_at is not None and strat.cap_to_target and gain_per_r > 0:
                risk = np.minimum(risk, (cyc_start[act] + strat.funded_stop_at - b) / gain_per_r)
            small = risk < strat.min_risk
            if small.any():
                sm = act[small]
                can_trade[sm] = False
                dead = (bal[sm] - floor[sm]) / loss_per_r < strat.min_risk
                alive[sm[dead]] = False
                act, risk = act[~small], risk[~small]
                if act.size == 0:
                    continue
            r, mfe = out.sample(act.size)
            if rules.trailing == "intraday":
                peak = bal[act] + mfe * risk
                hwm[act] = np.maximum(hwm[act], peak)
                floor[act] = np.maximum(floor[act], np.minimum(hwm[act] - rules.max_loss, lock))
            bal[act] += (r - strat.cost_r) * risk
            breach = (bal[act] <= floor[act] + EPS) | (bal[act] <= dfloor[act] + EPS)
            exhausted = (bal[act] - floor[act]) / loss_per_r < strat.min_risk
            alive[act[breach | exhausted]] = False
            if strat.funded_stop_at is not None:
                hit = (bal[act] - cyc_start[act]) >= strat.funded_stop_at - tol
                can_trade[act[hit]] = False

        # ---- fine giornata ----
        day_pnl = bal - day_start
        cyc_days += 1
        win_days += (day_pnl > 0) & (day_pnl >= rules.win_day_threshold)
        best_cyc = np.maximum(best_cyc, day_pnl)
        if rules.trailing == "eod":
            hwm[alive] = np.maximum(hwm[alive], bal[alive])
            floor[alive] = np.maximum(floor[alive], np.minimum(hwm[alive] - rules.max_loss, lock))

        # ---- richiesta di payout ----
        profit = bal - 1.0
        cyc_profit = bal - cyc_start
        elig = alive & (cyc_days >= rules.payout_every_days) & (profit > max(rules.min_profit_for_payout, 0.0))
        elig &= win_days >= rules.min_winning_days
        if rules.consistency is not None:
            elig &= best_cyc <= rules.consistency * np.maximum(cyc_profit, 0.0) + 1e-12
        if elig.any():
            e = np.flatnonzero(elig)
            amount = profit[e] * rules.payout_fraction
            if rules.payout_cap is not None:
                amount = np.minimum(amount, rules.payout_cap)
            amount = np.minimum(amount, bal[e] - floor[e] - rules.payout_buffer)
            pay = amount > 1e-9
            e, amount = e[pay], amount[pay]
            if e.size:
                g_ids = ids[e]
                gross[g_ids] += amount
                trader[g_ids] += amount * rules.profit_split
                first_day[g_ids] = np.where(n_pay[g_ids] == 0, day, first_day[g_ids])
                n_pay[g_ids] += 1
                bal[e] -= amount
                cyc_start[e] = bal[e]
                cyc_days[e] = 0
                win_days[e] = 0
                best_cyc[e] = 0.0

        if not alive.all():
            dead_idx = np.flatnonzero(~alive)
            surv[ids[dead_idx]] = day
            keep = alive
            ids, bal, hwm, floor = ids[keep], bal[keep], hwm[keep], floor[keep]
            cyc_start, cyc_days, win_days, best_cyc = cyc_start[keep], cyc_days[keep], win_days[keep], best_cyc[keep]

    alive_end[ids] = True
    return FundedResult(gross_withdrawn=gross, trader_payout=trader, n_payouts=n_pay,
                        first_payout_day=first_day, survived_days=surv, alive_at_end=alive_end)


@dataclass
class FirmSimulation:
    firm: FirmRules
    strategy: Strategy
    n: int
    phase_pass: list[float]        # probabilita' di superare ciascuna fase (condizionata)
    funded: np.ndarray             # bool: diventato finanziato
    eval_days: np.ndarray
    cost_usd: np.ndarray           # costi sostenuti per tentativo
    payout_usd: np.ndarray         # payout netti al trader (USD) entro l'orizzonte
    refund_usd: np.ndarray
    n_payouts: np.ndarray
    horizon_days: int

    @property
    def net_usd(self) -> np.ndarray:
        return self.payout_usd + self.refund_usd - self.cost_usd

    def summary(self) -> dict:
        funded = self.funded
        any_pay = self.n_payouts > 0
        net = self.net_usd
        days_f = self.eval_days[funded]
        return {
            "firma": self.firm.name,
            "strategia": self.strategy.name,
            "aspettativa_R": round(self.strategy.expectancy_r, 4),
            "p_fasi": [round(p, 4) for p in self.phase_pass],
            "p_finanziato": float(funded.mean()),
            "giorni_mediani_al_finanziato": float(np.median(days_f)) if days_f.size else float("nan"),
            "p_almeno_un_payout": float(any_pay.mean()),
            "payout_medio_se_finanziato_usd": float(self.payout_usd[funded].mean()) if funded.any() else 0.0,
            "costo_medio_usd": float(self.cost_usd.mean()),
            "netto_medio_per_tentativo_usd": float(net.mean()),
            "netto_mediano_per_tentativo_usd": float(np.median(net)),
            "p_netto_positivo": float((net > 0).mean()),
            "roi_sui_costi": float(net.mean() / self.cost_usd.mean()) if self.cost_usd.mean() > 0 else float("nan"),
        }


def simulate_firm(firm: FirmRules, strat: Strategy, n: int = 20_000, seed: int = 7,
                  horizon_days: int = 250, sim_max_days: int = 4000) -> FirmSimulation:
    """Simula n tentativi completi: tutte le fasi di valutazione + conto finanziato."""
    rng = np.random.default_rng(seed)
    alive = np.ones(n, dtype=bool)
    eval_days = np.zeros(n, dtype=np.int64)
    phase_pass = []
    for ph in firm.phases:
        idx = np.flatnonzero(alive)
        if idx.size == 0:
            phase_pass.append(0.0)
            continue
        res = simulate_phase(ph, strat, idx.size, rng, sim_max_days=sim_max_days)
        eval_days[idx] += res.days
        phase_pass.append(float(res.passed.mean()))
        alive[idx[~res.passed]] = False

    funded = alive.copy()
    months = np.ceil(np.maximum(eval_days, 1) / 21.0)
    cost = np.full(n, firm.fee, dtype=float) + firm.monthly_fee * months
    cost += np.where(funded, firm.activation_fee, 0.0)

    payout = np.zeros(n)
    refund = np.zeros(n)
    n_pay = np.zeros(n, dtype=np.int64)
    f_idx = np.flatnonzero(funded)
    if f_idx.size:
        fres = simulate_funded(firm.funded, strat, f_idx.size, rng, horizon_days=horizon_days)
        payout[f_idx] = fres.trader_payout * firm.account_size
        n_pay[f_idx] = fres.n_payouts
        if firm.refund_fee_on_first_payout:
            refund[f_idx] = np.where(fres.n_payouts > 0, firm.fee, 0.0)

    return FirmSimulation(firm=firm, strategy=strat, n=n, phase_pass=phase_pass, funded=funded,
                          eval_days=eval_days, cost_usd=cost, payout_usd=payout, refund_usd=refund,
                          n_payouts=n_pay, horizon_days=horizon_days)


# ---------------------------------------------------------------------------
# Riferimenti teorici (gioco equo, nessun costo, passi piccoli)
# ---------------------------------------------------------------------------

def fair_pass_prob_static(target: float, max_loss: float) -> float:
    """Fase con floor statico: P(+target prima di -max_loss) = D / (D + T)."""
    return max_loss / (max_loss + target)


def fair_pass_prob_trailing(target: float, max_loss: float, lock_at_initial: bool = False) -> float:
    """Fase con drawdown trailing continuo (moto browniano senza drift).

    Senza blocco: P = exp(-T/D).
    Con blocco al saldo iniziale (T > D): prima bisogna salire di D senza subire un
    drawdown D (prob. e^-1); da li' il floor e' fermo al saldo iniziale e serve arrivare
    a +T prima di tornare a 0: prob. D/T. Totale: e^-1 * D/T.
    """
    if not lock_at_initial or target <= max_loss:
        return math.exp(-target / max_loss)
    return math.exp(-1.0) * (max_loss / target)


def prob_at_least_one(p: float, k: int) -> float:
    """Probabilita' che almeno uno su k tentativi indipendenti riesca."""
    return 1.0 - (1.0 - p) ** k
