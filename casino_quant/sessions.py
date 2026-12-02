from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from casino_quant.blackjack import play_round
from casino_quant.cards import Shoe
from casino_quant.progressions import Progression
from casino_quant.rules import Rules
from casino_quant.strategy import basic_strategy


def blackjack_outcomes(
    n_sessions: int,
    n_rounds: int,
    rules: Rules | None = None,
    seed: int | None = None,
    continuous_shuffle: bool = True,
) -> np.ndarray:
    rules = rules or Rules()
    rng = np.random.default_rng(seed)
    outcomes = np.empty((n_sessions, n_rounds), dtype=float)
    shoe = Shoe(num_decks=rules.num_decks, penetration=rules.penetration, rng=rng)
    for s in range(n_sessions):
        shoe.shuffle()
        for t in range(n_rounds):
            if continuous_shuffle:
                shoe.shuffle()
            outcomes[s, t] = play_round(shoe, rules, basic_strategy).net
    return outcomes


@dataclass(frozen=True)
class SessionResults:
    name: str
    bankroll: float
    min_bet: float
    final_wealth: np.ndarray
    staked: np.ndarray
    rounds: np.ndarray

    @property
    def profit(self) -> np.ndarray:
        return self.final_wealth - self.bankroll

    @property
    def n(self) -> int:
        return len(self.final_wealth)

    @property
    def win_rate(self) -> float:
        return float(np.mean(self.profit > 0))

    @property
    def win_rate_se(self) -> float:
        p = self.win_rate
        return float(np.sqrt(p * (1 - p) / self.n))

    @property
    def ruin_rate(self) -> float:
        return float(np.mean(self.final_wealth < self.min_bet))

    @property
    def ruin_rate_se(self) -> float:
        p = self.ruin_rate
        return float(np.sqrt(p * (1 - p) / self.n))

    @property
    def return_per_unit_staked(self) -> float:
        return float(self.profit.sum() / self.staked.sum())

    @property
    def return_per_unit_staked_se(self) -> float:
        y = self.profit
        z = self.staked
        ratio = y.mean() / z.mean()
        residual = y - ratio * z
        return float(residual.std(ddof=1) / (np.sqrt(self.n) * z.mean()))

    def summary(self) -> dict:
        return {
            "strategy": self.name,
            "sessions": self.n,
            "win_rate": self.win_rate,
            "win_rate_se": self.win_rate_se,
            "ruin_rate": self.ruin_rate,
            "ruin_rate_se": self.ruin_rate_se,
            "mean_profit": float(self.profit.mean()),
            "mean_profit_se": float(self.profit.std(ddof=1) / np.sqrt(self.n)),
            "mean_staked": float(self.staked.mean()),
            "mean_rounds": float(self.rounds.mean()),
            "return_per_unit_staked": self.return_per_unit_staked,
            "return_per_unit_staked_se": self.return_per_unit_staked_se,
        }


def simulate_sessions(
    outcomes: np.ndarray,
    progression: Progression,
    bankroll: float,
    target: float | None = None,
    min_bet: float = 1.0,
    max_bet: float | None = None,
) -> SessionResults:
    if bankroll < min_bet:
        raise ValueError("bankroll must cover the minimum bet")
    n, horizon = outcomes.shape
    wealth = np.full(n, float(bankroll))
    staked = np.zeros(n)
    rounds = np.zeros(n, dtype=np.int64)
    state = progression.initial_state(n)
    active = np.ones(n, dtype=bool)
    for t in range(horizon):
        active &= wealth >= min_bet
        if target is not None:
            active &= wealth - bankroll < target
        if not active.any():
            break
        bet = np.minimum(progression.multiplier(state) * min_bet, wealth)
        if max_bet is not None:
            bet = np.minimum(bet, max_bet)
        bet = np.where(active, bet, 0.0)
        x = outcomes[:, t]
        wealth += bet * x
        staked += bet
        rounds += active
        state = progression.update(state, np.sign(x), active)
    return SessionResults(progression.name, float(bankroll), float(min_bet), wealth, staked, rounds)
