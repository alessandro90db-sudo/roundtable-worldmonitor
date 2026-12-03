import math

import numpy as np
import pytest

from propsim.engine import (fair_pass_prob_static, fair_pass_prob_trailing, prob_at_least_one,
                            simulate_firm, simulate_funded, simulate_phase)
from propsim.rules import CFD_2STEP_100K, FundedRules, PhaseRules, with_expectancy, zero_edge

N = 30_000
TOL = 0.015  # ~4 deviazioni standard per p ~ 0.5 con N = 30k


def rng(seed=11):
    return np.random.default_rng(seed)


@pytest.mark.parametrize("risk", [0.005, 0.0125, 0.04])
def test_zero_edge_static_matches_optional_stopping(risk):
    ph = PhaseRules(profit_target=0.10, max_loss=0.10)
    res = simulate_phase(ph, zero_edge(risk_per_trade=risk, trades_per_day=2), N, rng())
    assert abs(res.passed.mean() - fair_pass_prob_static(0.10, 0.10)) < TOL


def test_money_management_does_not_create_edge():
    """Martingala 'mascherata' (vinci spesso poco, perdi raramente tanto) a EV zero."""
    ph = PhaseRules(profit_target=0.08, max_loss=0.10, daily_loss=0.05)
    high_wr = zero_edge(name="90% win rate", reward_risk=1 / 9, risk_per_trade=0.02, trades_per_day=3)
    low_wr = zero_edge(name="10% win rate", reward_risk=9.0, risk_per_trade=0.005, trades_per_day=3)
    allin = zero_edge(name="all-in", use_full_room=True)
    theory = fair_pass_prob_static(0.08, 0.10)
    for s in (high_wr, low_wr, allin):
        p = simulate_phase(ph, s, N, rng()).passed.mean()
        assert abs(p - theory) < TOL, (s.name, p, theory)


def test_costs_reduce_pass_probability_more_with_many_small_trades():
    ph = PhaseRules(profit_target=0.10, max_loss=0.10, daily_loss=0.05)
    small = zero_edge(risk_per_trade=0.0025, trades_per_day=5, cost_r=0.10)
    big = zero_edge(use_full_room=True, cost_r=0.10)
    p_small = simulate_phase(ph, small, N, rng()).passed.mean()
    p_big = simulate_phase(ph, big, N, rng()).passed.mean()
    assert p_small < 0.10
    assert p_big > 0.30 and p_big > 3 * p_small


def test_positive_edge_prefers_many_small_trades():
    ph = PhaseRules(profit_target=0.10, max_loss=0.10, daily_loss=0.05)
    small = with_expectancy("edge", 0.10, risk_per_trade=0.0025, trades_per_day=5)
    big = with_expectancy("edge", 0.10, use_full_room=True)
    assert simulate_phase(ph, small, N, rng()).passed.mean() > 0.95
    assert simulate_phase(ph, big, N, rng()).passed.mean() < 0.65


def test_trailing_drawdown_theory():
    s = zero_edge(risk_per_trade=0.0015, trades_per_day=5)
    no_lock = PhaseRules(profit_target=0.06, max_loss=0.04, trailing="intraday", trail_lock_at_initial=False)
    lock = PhaseRules(profit_target=0.06, max_loss=0.04, trailing="intraday", trail_lock_at_initial=True)
    p1 = simulate_phase(no_lock, s, N, rng()).passed.mean()
    p2 = simulate_phase(lock, s, N, rng()).passed.mean()
    assert abs(p1 - fair_pass_prob_trailing(0.06, 0.04, False)) < TOL
    assert abs(p2 - fair_pass_prob_trailing(0.06, 0.04, True)) < TOL


def test_funded_zero_edge_withdrawals_converge_to_max_loss():
    """A EV zero, il prelievo lordo atteso tende alla perdita massima consentita (D)."""
    rules = FundedRules(max_loss=0.10, daily_loss=None, payout_every_days=10)
    res = simulate_funded(rules, zero_edge(risk_per_trade=0.01, trades_per_day=3), N, rng(), horizon_days=3000)
    assert abs(res.gross_withdrawn.mean() - 0.10) < 0.006
    assert not res.alive_at_end.any()


def test_min_trading_days_and_full_firm_pipeline():
    sim = simulate_firm(CFD_2STEP_100K, zero_edge(use_full_room=True, cost_r=0.0), n=N, seed=3)
    summary = sim.summary()
    # due fasi: 10/(10+10) * 10/(10+5) = 1/3
    assert abs(summary["p_finanziato"] - 1 / 3) < TOL
    assert sim.eval_days[sim.funded].min() >= 8   # 4 giorni minimi per fase
    assert summary["costo_medio_usd"] == pytest.approx(540.0)


def test_helpers():
    assert prob_at_least_one(0.3, 1) == pytest.approx(0.3)
    assert prob_at_least_one(0.3, 5) == pytest.approx(1 - 0.7 ** 5)
    assert fair_pass_prob_trailing(0.06, 0.04, True) == pytest.approx(math.exp(-1) * 0.04 / 0.06)
    s = with_expectancy("x", -0.05, reward_risk=2.0, cost_r=0.05)
    assert s.expectancy_r == pytest.approx(-0.05)


def test_portfolio_guard_creates_no_free_edge():
    """Con rendimenti giornalieri a media zero lo stop dell'EA non deve creare valore atteso."""
    from propsim.portfolio import Guard, block_bootstrap, run_funded, run_phase
    r = np.random.default_rng(3)
    sd = 0.10 / math.sqrt(365)
    base = r.normal(0, sd, 100_000)
    base -= base.mean()
    n = 8000
    paths = block_bootstrap(base, n, 4000, 20, r)
    start = np.zeros(n, dtype=np.int64)
    act = np.ones(n, dtype=bool)
    ph = PhaseRules(profit_target=0.10, max_loss=0.10, daily_loss=0.05)
    passed, _ = run_phase(paths, start, act, ph, Guard(0.8), 3999, sd, np.random.default_rng(1))
    assert abs(passed.mean() - 0.08 / 0.18) < 0.025
    pay, _ = run_funded(paths, start, act, FundedRules(max_loss=0.10, payout_every_days=10), Guard(0.8),
                        3999, sd, np.random.default_rng(2))
    assert abs(pay.mean() - 0.8 * 0.08) < 0.006
