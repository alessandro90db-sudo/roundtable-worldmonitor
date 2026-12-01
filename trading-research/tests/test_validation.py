import math

import numpy as np
import pandas as pd
import pytest

from validation.analyze import load_trades, verdict
from validation.stats import (deflated_sharpe, expected_max_sharpe, min_track_record_length, pbo_cscv,
                              probabilistic_sharpe, sharpe)


def test_psr_is_half_at_benchmark_and_monotonic():
    assert probabilistic_sharpe(0.1, 100, sr_benchmark=0.1) == pytest.approx(0.5)
    assert probabilistic_sharpe(0.2, 100) > probabilistic_sharpe(0.1, 100) > 0.5


def test_expected_max_sharpe_matches_simulation():
    rng = np.random.default_rng(0)
    t, trials = 250, 200
    maxes = []
    for _ in range(200):
        r = rng.standard_normal((t, trials))
        srs = r.mean(0) / r.std(0, ddof=1)
        maxes.append(srs.max())
    theory = expected_max_sharpe(trials, 1.0 / (t - 1))
    assert abs(np.mean(maxes) - theory) / theory < 0.05


def test_dsr_penalizes_many_trials():
    d1, _ = deflated_sharpe(0.15, 250, 1)
    d100, thr = deflated_sharpe(0.15, 250, 100)
    assert d1 > 0.95 and d100 < d1 and thr > 0.15


def test_min_trl():
    # Sharpe giornaliero 0.1 (annualizzato ~1.6): servono ~270 giorni per il 95%
    n = min_track_record_length(0.1)
    assert 260 < n < 285
    assert math.isinf(min_track_record_length(0.0))


def test_pbo_detects_pure_noise_vs_real_edge():
    rng = np.random.default_rng(1)
    noise = rng.standard_normal((1000, 40)) * 0.01
    res_noise = pbo_cscv(noise, n_splits=10)
    assert 0.3 < res_noise.pbo < 0.7  # selezione dal rumore: ~50% sotto la mediana OOS
    edge = noise.copy()
    edge[:, 0] += 0.004  # una variante con vero vantaggio
    res_edge = pbo_cscv(edge, n_splits=10)
    assert res_edge.pbo < 0.05


def test_verdict_on_noise_and_on_mt5_deals(tmp_path):
    rng = np.random.default_rng(3)
    times = pd.date_range("2025-01-01", periods=600, freq="4h", tz="UTC")
    df = pd.DataFrame({"time": times, "profit": rng.normal(0, 10, 600)})
    p = tmp_path / "t.csv"
    df.to_csv(p, index=False)
    out = verdict(load_trades(str(p)), n_trials=500)
    assert "DSR" in out and "Verdetto" in out

    deals = pd.DataFrame({
        "Time": ["2025.01.02 10:00", "2025.01.02 11:00", "2025.01.03 10:00", "2025.01.03 12:00"],
        "Direction": ["in", "out", "in", "out"],
        "Profit": [0, 12.5, 0, -7.0],
        "Commission": [-1, -1, -1, -1],
        "Swap": [0, 0, 0, -0.5],
    })
    p2 = tmp_path / "deals.csv"
    deals.to_csv(p2, index=False)
    tr = load_trades(str(p2))
    assert list(tr["pnl"]) == [11.5, -8.5]


def test_sharpe_basic():
    assert sharpe([1, 1, 1, 1]) != sharpe([1, 2, 3, 4])


def test_sprt_boundaries_and_error_rates():
    from validation.oos_monitor import SPRT, simulate_sprt
    t = SPRT(mu1=2.0, sigma=20.0, alpha=0.05, beta=0.20)
    assert t.upper_intercept > 0 > t.lower_intercept
    assert t.decide(t.upper_intercept + 1, 0) == "PROMUOVI"
    assert t.decide(t.lower_intercept - 1, 0) == "FERMA"
    assert t.decide(0.0, 10) == "ASPETTA"
    p0, _ = simulate_sprt(t, 0.0, n_sims=3000, max_days=4000)
    p1, _ = simulate_sprt(t, 2.0, n_sims=3000, max_days=4000)
    assert p0 < 0.07          # ~alpha (il test discreto e' leggermente conservativo)
    assert p1 > 0.75          # ~1 - beta
