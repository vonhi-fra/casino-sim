from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

import numpy as np

POCKETS = 37
RED = frozenset({1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36})
BLACK = frozenset(range(1, 37)) - RED


@dataclass(frozen=True)
class Bet:
    name: str
    numbers: frozenset[int]

    def __post_init__(self) -> None:
        if not self.numbers or not self.numbers <= frozenset(range(POCKETS)):
            raise ValueError("bet must cover pockets between 0 and 36")
        if 36 % len(self.numbers) != 0:
            raise ValueError("bet size must divide 36")

    @property
    def payout(self) -> int:
        return 36 // len(self.numbers) - 1

    @property
    def probability(self) -> Fraction:
        return Fraction(len(self.numbers), POCKETS)

    @property
    def expected_value(self) -> Fraction:
        p = self.probability
        return p * self.payout - (1 - p)

    @property
    def second_moment(self) -> Fraction:
        p = self.probability
        return p * self.payout**2 + (1 - p)

    @property
    def variance(self) -> Fraction:
        return self.second_moment - self.expected_value**2

    def wins(self, pocket: int) -> bool:
        return pocket in self.numbers

    def net(self, pocket: int) -> int:
        return self.payout if self.wins(pocket) else -1

    def net_many(self, pockets: np.ndarray) -> np.ndarray:
        hit = np.isin(pockets, np.fromiter(self.numbers, dtype=np.int64))
        return np.where(hit, self.payout, -1)


def straight(number: int) -> Bet:
    return Bet(f"straight {number}", frozenset({number}))


def standard_bets() -> dict[str, Bet]:
    bets = {
        "red": Bet("red", RED),
        "black": Bet("black", BLACK),
        "low": Bet("1-18", frozenset(range(1, 19))),
        "high": Bet("19-36", frozenset(range(19, 37))),
        "even": Bet("even", frozenset(range(2, 37, 2))),
        "odd": Bet("odd", frozenset(range(1, 37, 2))),
    }
    for k in range(3):
        bets[f"dozen_{k + 1}"] = Bet(f"dozen {k + 1}", frozenset(range(12 * k + 1, 12 * k + 13)))
        bets[f"column_{k + 1}"] = Bet(f"column {k + 1}", frozenset(range(k + 1, 37, 3)))
    return bets


def pocket_color(pocket: int) -> str:
    if pocket == 0:
        return "green"
    return "red" if pocket in RED else "black"


def spin(rng: np.random.Generator) -> int:
    return int(rng.integers(0, POCKETS))


def spin_many(rng: np.random.Generator, n: int) -> np.ndarray:
    return rng.integers(0, POCKETS, size=n)
