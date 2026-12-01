"""Regole delle challenge prop e parametri della strategia simulata.

Tutti i livelli sono espressi come frazione del saldo iniziale (1.0 = saldo iniziale).
I preset qui sotto sono APPROSSIMAZIONI di regolamenti tipici del 2025-2026: le regole
cambiano spesso e differiscono tra i prodotti. Prima di usare un risultato per decidere,
copia le regole attuali dal sito ufficiale della prop firm nei dataclass.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Optional, Sequence

import numpy as np


@dataclass(frozen=True)
class PhaseRules:
    """Una fase di valutazione (challenge / verification / combine)."""

    profit_target: float                 # es. 0.10 = +10% del saldo iniziale
    max_loss: float                      # es. 0.10 = il saldo non puo' scendere sotto il 90%
    daily_loss: Optional[float] = None   # perdita max giornaliera (frazione del saldo iniziale)
    trailing: str = "static"             # "static" | "eod" (fine giornata) | "intraday"
    trail_lock_at_initial: bool = True   # il floor trailing si ferma al saldo iniziale
    min_trading_days: int = 0
    max_days: Optional[int] = None       # None = tempo illimitato
    consistency: Optional[float] = None  # miglior giorno <= consistency * profitto totale


@dataclass(frozen=True)
class FundedRules:
    """Regole del conto finanziato (fase in cui si chiedono i payout)."""

    max_loss: float
    daily_loss: Optional[float] = None
    trailing: str = "static"
    trail_lock_at_initial: bool = True
    profit_split: float = 0.80
    payout_every_days: int = 14          # giorni di trading tra due richieste
    min_profit_for_payout: float = 0.0   # profitto minimo (frazione) per poter chiedere
    payout_fraction: float = 1.0         # quota del profitto prelevabile per richiesta
    payout_cap: Optional[float] = None   # massimo per richiesta (frazione del saldo iniziale)
    consistency: Optional[float] = None  # miglior giorno <= c * profitto del ciclo
    min_winning_days: int = 0            # es. 5 giorni con profitto >= win_day_threshold
    win_day_threshold: float = 0.0
    payout_buffer: float = 0.0           # il saldo dopo il prelievo deve restare >= floor + buffer


@dataclass(frozen=True)
class FirmRules:
    name: str
    account_size: float                  # USD
    phases: tuple[PhaseRules, ...]
    funded: FundedRules
    fee: float                           # costo una tantum della valutazione (USD)
    monthly_fee: float = 0.0             # abbonamento mensile durante la valutazione (USD)
    activation_fee: float = 0.0          # costo di attivazione del conto finanziato (USD)
    refund_fee_on_first_payout: bool = False
    note: str = ""

    def with_(self, **kwargs) -> "FirmRules":
        return replace(self, **kwargs)


@dataclass(frozen=True)
class Strategy:
    """Strategia astratta: distribuzione degli esiti in multipli di R e dimensionamento.

    Il modello base e' binario: vinci `reward_risk` R con probabilita' `win_prob`,
    altrimenti perdi 1 R. `cost_r` e' il costo per trade (spread+commissioni+slippage)
    espresso in R: con stop stretti il costo in R e' grande, con stop larghi e' piccolo.
    In alternativa `r_samples` permette di ricampionare gli R reali di un sistema.
    """

    name: str
    risk_per_trade: float = 0.005        # frazione del saldo iniziale rischiata per trade
    reward_risk: float = 1.0
    win_prob: float = 0.5
    cost_r: float = 0.0
    trades_per_day: int = 1
    use_full_room: bool = False          # "all-in": rischia tutto lo spazio rimasto (giorno/totale)
    cap_to_target: bool = True           # l'ultimo trade e' dimensionato per toccare il target
    risk_per_trade_funded: Optional[float] = None
    funded_stop_at: Optional[float] = None  # nel conto finanziato smette di rischiare oltre +X
    r_samples: Optional[Sequence[float]] = None
    min_risk: float = 1e-4               # sotto questo rischio non si apre il trade

    @property
    def expectancy_r(self) -> float:
        """Aspettativa per trade in R, al netto dei costi."""
        if self.r_samples is not None:
            return float(np.mean(self.r_samples)) - self.cost_r
        return self.win_prob * self.reward_risk - (1 - self.win_prob) - self.cost_r

    def with_(self, **kwargs) -> "Strategy":
        return replace(self, **kwargs)


def zero_edge(name: str = "zero edge", reward_risk: float = 1.0, **kw) -> Strategy:
    """Strategia 'moneta': aspettativa lorda nulla (p = 1 / (1 + RR))."""
    return Strategy(name=name, reward_risk=reward_risk, win_prob=1.0 / (1.0 + reward_risk), **kw)


def with_expectancy(name: str, expectancy_r: float, reward_risk: float = 1.0, cost_r: float = 0.0,
                    **kw) -> Strategy:
    """Strategia con aspettativa netta data (in R per trade) e rapporto RR dato."""
    # E = p*RR - (1-p) - cost  =>  p = (E + 1 + cost) / (RR + 1)
    p = (expectancy_r + 1.0 + cost_r) / (reward_risk + 1.0)
    if not 0.0 < p < 1.0:
        raise ValueError("combinazione aspettativa/RR impossibile")
    return Strategy(name=name, reward_risk=reward_risk, win_prob=p, cost_r=cost_r, **kw)


# ---------------------------------------------------------------------------
# Preset (approssimazioni: verificare sempre le regole correnti)
# ---------------------------------------------------------------------------

CFD_2STEP_100K = FirmRules(
    name="CFD 2-step 100k (stile FTMO)",
    account_size=100_000,
    phases=(
        PhaseRules(profit_target=0.10, max_loss=0.10, daily_loss=0.05, min_trading_days=4),
        PhaseRules(profit_target=0.05, max_loss=0.10, daily_loss=0.05, min_trading_days=4),
    ),
    funded=FundedRules(max_loss=0.10, daily_loss=0.05, profit_split=0.80, payout_every_days=10),
    fee=540.0,
    refund_fee_on_first_payout=True,
    note="Target 10%/5%, perdita max 10% statica, giornaliera 5%, split 80%, fee rimborsata al 1o payout.",
)

CFD_1STEP_100K = FirmRules(
    name="CFD 1-step 100k (trailing EOD, best day 50%)",
    account_size=100_000,
    phases=(
        PhaseRules(profit_target=0.10, max_loss=0.10, daily_loss=0.03, trailing="eod",
                   trail_lock_at_initial=True, consistency=0.50),
    ),
    funded=FundedRules(max_loss=0.10, daily_loss=0.03, trailing="eod", trail_lock_at_initial=True,
                       profit_split=0.80, payout_every_days=10, consistency=0.50),
    fee=499.0,
    refund_fee_on_first_payout=True,
    note="Target 10%, perdita max 10% trailing a fine giornata, giornaliera 3%, best day <= 50%.",
)

FUTURES_50K_TRAILING = FirmRules(
    name="Futures 50k trailing (stile Topstep)",
    account_size=50_000,
    phases=(
        PhaseRules(profit_target=0.06, max_loss=0.04, daily_loss=None, trailing="eod",
                   trail_lock_at_initial=True, consistency=0.50),
    ),
    funded=FundedRules(max_loss=0.04, daily_loss=None, trailing="eod", trail_lock_at_initial=True,
                       profit_split=0.90, payout_every_days=5, min_winning_days=5,
                       win_day_threshold=0.003, payout_fraction=0.5, payout_cap=0.10),
    fee=0.0,
    monthly_fee=49.0,
    activation_fee=149.0,
    note="Target $3k, MLL $2k trailing EOD (si blocca al saldo iniziale), consistency 50%, "
         "abbonamento mensile; payout: 5 giorni vincenti >= $150, max 50% del profitto.",
)

FUTURES_50K_INTRADAY = FUTURES_50K_TRAILING.with_(
    name="Futures 50k trailing INTRADAY (stile Apex)",
    phases=(
        PhaseRules(profit_target=0.06, max_loss=0.05, daily_loss=None, trailing="intraday",
                   trail_lock_at_initial=True),
    ),
    funded=FundedRules(max_loss=0.05, daily_loss=None, trailing="intraday", trail_lock_at_initial=True,
                       profit_split=0.90, payout_every_days=8, min_profit_for_payout=0.01,
                       payout_cap=0.04, payout_buffer=0.002, consistency=0.30),
    monthly_fee=0.0,
    fee=170.0,
    activation_fee=140.0,
    note="Target $3k, soglia trailing $2.5k intraday (segue anche i profitti non realizzati).",
)

PRESETS = {
    "cfd_2step": CFD_2STEP_100K,
    "cfd_1step": CFD_1STEP_100K,
    "futures_eod": FUTURES_50K_TRAILING,
    "futures_intraday": FUTURES_50K_INTRADAY,
}
