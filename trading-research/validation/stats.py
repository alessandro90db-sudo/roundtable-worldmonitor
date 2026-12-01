"""Statistiche per capire se un backtest dimostra davvero qualcosa.

Riferimenti principali:
- Bailey & Lopez de Prado (2012), "The Sharpe Ratio Efficient Frontier" (PSR, MinTRL).
- Bailey & Lopez de Prado (2014), "The Deflated Sharpe Ratio" (DSR).
- Bailey, Borwein, Lopez de Prado, Zhu (2017), "The Probability of Backtest Overfitting" (PBO/CSCV).

Convenzione: lo Sharpe e' sempre "per osservazione" (per giorno se i dati sono giornalieri),
NON annualizzato, salvo dove indicato. Curtosi = curtosi ordinaria (normale = 3).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import combinations
from typing import Optional, Sequence

import numpy as np
from scipy import stats as st

EULER_GAMMA = 0.5772156649015329


def sharpe(x: Sequence[float]) -> float:
    x = np.asarray(x, dtype=float)
    sd = x.std(ddof=1)
    return float(x.mean() / sd) if sd > 0 else float("nan")


def moments(x: Sequence[float]) -> tuple[float, float]:
    """(asimmetria, curtosi ordinaria)."""
    x = np.asarray(x, dtype=float)
    return float(st.skew(x, bias=False)), float(st.kurtosis(x, fisher=False, bias=False))


def _sr_std_term(sr: float, skew: float, kurt: float) -> float:
    v = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr ** 2
    return math.sqrt(max(v, 1e-12))


def probabilistic_sharpe(sr: float, n: int, skew: float = 0.0, kurt: float = 3.0,
                         sr_benchmark: float = 0.0) -> float:
    """PSR: probabilita' che lo Sharpe vero superi `sr_benchmark` dato quello osservato."""
    if n < 2:
        return float("nan")
    z = (sr - sr_benchmark) * math.sqrt(n - 1) / _sr_std_term(sr, skew, kurt)
    return float(st.norm.cdf(z))


def expected_max_sharpe(n_trials: int, sr_variance: float) -> float:
    """Sharpe massimo atteso tra n_trials strategie SENZA edge (solo rumore).

    sr_variance: varianza delle stime di Sharpe tra i tentativi. Se non nota, sotto l'ipotesi
    nulla vale circa 1/(n_osservazioni - 1).
    """
    if n_trials <= 1:
        return 0.0
    a = st.norm.ppf(1.0 - 1.0 / n_trials)
    b = st.norm.ppf(1.0 - 1.0 / (n_trials * math.e))
    return float(math.sqrt(sr_variance) * ((1.0 - EULER_GAMMA) * a + EULER_GAMMA * b))


def deflated_sharpe(sr: float, n: int, n_trials: int, skew: float = 0.0, kurt: float = 3.0,
                    sr_variance: Optional[float] = None) -> tuple[float, float]:
    """DSR: PSR rispetto allo Sharpe massimo che il solo caso produrrebbe con n_trials prove.

    Restituisce (dsr, soglia_sr). DSR < 0.95 => il risultato e' compatibile con la fortuna
    della selezione (data mining).
    """
    if sr_variance is None:
        sr_variance = 1.0 / max(n - 1, 1)
    sr0 = expected_max_sharpe(n_trials, sr_variance)
    return probabilistic_sharpe(sr, n, skew, kurt, sr_benchmark=sr0), sr0


def min_track_record_length(sr: float, skew: float = 0.0, kurt: float = 3.0,
                            sr_benchmark: float = 0.0, confidence: float = 0.95) -> float:
    """Numero minimo di osservazioni per dire (con `confidence`) che SR vero > benchmark."""
    if sr <= sr_benchmark:
        return float("inf")
    z = st.norm.ppf(confidence)
    return float(1.0 + _sr_std_term(sr, skew, kurt) ** 2 * (z / (sr - sr_benchmark)) ** 2)


def t_stat_mean(x: Sequence[float]) -> float:
    x = np.asarray(x, dtype=float)
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(x.size))) if x.size > 1 else float("nan")


def block_bootstrap_mean_ci(x: Sequence[float], block: int = 5, n_boot: int = 5000,
                            alpha: float = 0.05, seed: int = 0) -> tuple[float, float]:
    """Intervallo di confidenza della media con bootstrap a blocchi (tiene conto dell'autocorrelazione)."""
    x = np.asarray(x, dtype=float)
    n = x.size
    rng = np.random.default_rng(seed)
    n_blocks = int(math.ceil(n / block))
    starts = rng.integers(0, max(n - block + 1, 1), size=(n_boot, n_blocks))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(n_boot, -1)[:, :n]
    means = x[np.minimum(idx, n - 1)].mean(axis=1)
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)


def max_drawdown(pnl: Sequence[float]) -> float:
    eq = np.cumsum(np.asarray(pnl, dtype=float))
    peak = np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]
    return float((peak - eq).max()) if eq.size else 0.0


def monte_carlo_drawdown(trade_pnl: Sequence[float], n_sims: int = 5000, seed: int = 0,
                         horizon: Optional[int] = None) -> np.ndarray:
    """Distribuzione del drawdown massimo rimescolando (con reinserimento) i trade."""
    x = np.asarray(trade_pnl, dtype=float)
    h = horizon or x.size
    rng = np.random.default_rng(seed)
    sims = x[rng.integers(0, x.size, size=(n_sims, h))]
    eq = np.cumsum(sims, axis=1)
    peak = np.maximum.accumulate(np.concatenate([np.zeros((n_sims, 1)), eq], axis=1), axis=1)[:, 1:]
    return (peak - eq).max(axis=1)


@dataclass
class PBOResult:
    pbo: float                 # probabilita' che la migliore in-sample finisca sotto la mediana OOS
    logits: np.ndarray
    is_best_oos_rank: np.ndarray
    perf_degradation_slope: float  # pendenza OOS ~ IS (negativa = overfitting)


def pbo_cscv(returns: np.ndarray, n_splits: int = 10, metric=sharpe) -> PBOResult:
    """Probability of Backtest Overfitting con Combinatorially Symmetric Cross-Validation.

    returns: matrice T x N (righe = periodi, colonne = varianti di strategia provate).
    """
    m = np.asarray(returns, dtype=float)
    t, n = m.shape
    if n < 2:
        raise ValueError("servono almeno 2 varianti")
    if n_splits % 2:
        raise ValueError("n_splits deve essere pari")
    blocks = np.array_split(np.arange(t), n_splits)
    logits, ranks, is_perf, oos_perf = [], [], [], []
    for combo in combinations(range(n_splits), n_splits // 2):
        is_idx = np.concatenate([blocks[i] for i in combo])
        oos_idx = np.concatenate([blocks[i] for i in range(n_splits) if i not in combo])
        p_is = np.array([metric(m[is_idx, j]) for j in range(n)])
        p_oos = np.array([metric(m[oos_idx, j]) for j in range(n)])
        best = int(np.nanargmax(p_is))
        rank = (st.rankdata(p_oos)[best]) / (n + 1)
        ranks.append(rank)
        logits.append(math.log(rank / (1 - rank)))
        is_perf.append(p_is[best])
        oos_perf.append(p_oos[best])
    logits = np.array(logits)
    slope = float(np.polyfit(is_perf, oos_perf, 1)[0]) if len(set(is_perf)) > 1 else float("nan")
    return PBOResult(pbo=float((logits <= 0).mean()), logits=logits,
                     is_best_oos_rank=np.array(ranks), perf_degradation_slope=slope)


def required_days(daily_sr: float, confidence: float = 0.95, skew: float = 0.0, kurt: float = 3.0) -> float:
    """Giorni di track record necessari per confermare uno Sharpe giornaliero > 0."""
    return min_track_record_length(daily_sr, skew, kurt, 0.0, confidence)
