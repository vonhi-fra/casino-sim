from __future__ import annotations

from collections.abc import Sequence

import numpy as np

RANK_SYMBOLS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
SUIT_SYMBOLS = ("\u2660", "\u2665", "\u2666", "\u2663")
CARDS_PER_DECK = 52


def card_rank(code: int) -> int:
    return int(code) % 13


def card_value(code: int) -> int:
    return min(card_rank(code) + 1, 10)


def card_label(code: int) -> str:
    return RANK_SYMBOLS[card_rank(code)] + SUIT_SYMBOLS[(int(code) // 13) % 4]


def card_code(rank_symbol: str, suit_index: int = 0) -> int:
    return suit_index * 13 + RANK_SYMBOLS.index(rank_symbol)


class ShoeExhaustedError(RuntimeError):
    pass


class Shoe:
    def __init__(
        self,
        num_decks: int = 6,
        penetration: float = 0.75,
        rng: np.random.Generator | None = None,
        seed: int | None = None,
        order: Sequence[int] | None = None,
    ) -> None:
        if num_decks < 1:
            raise ValueError("num_decks must be at least 1")
        if not 0.0 < penetration <= 1.0:
            raise ValueError("penetration must lie in (0, 1]")
        self.num_decks = num_decks
        self.penetration = penetration
        self.rng = rng if rng is not None else np.random.default_rng(seed)
        self.position = 0
        if order is None:
            self.cards = np.empty(0, dtype=np.int16)
            self.shuffle()
        else:
            self.cards = np.asarray(order, dtype=np.int16) % CARDS_PER_DECK

    @property
    def size(self) -> int:
        return self.num_decks * CARDS_PER_DECK

    def shuffle(self) -> None:
        self.cards = (self.rng.permutation(self.size) % CARDS_PER_DECK).astype(np.int16)
        self.position = 0

    def draw(self) -> int:
        if self.position >= len(self.cards):
            raise ShoeExhaustedError("no cards left in the shoe")
        code = int(self.cards[self.position])
        self.position += 1
        return code

    def remaining(self) -> int:
        return len(self.cards) - self.position

    def needs_shuffle(self) -> bool:
        return self.position >= self.penetration * len(self.cards)

    def remaining_value_counts(self) -> np.ndarray:
        values = np.minimum(self.cards[self.position :] % 13 + 1, 10)
        return np.bincount(values - 1, minlength=10)

    def to_state(self) -> dict:
        return {
            "num_decks": self.num_decks,
            "penetration": self.penetration,
            "cards": [int(c) for c in self.cards],
            "position": self.position,
        }

    @classmethod
    def from_state(cls, state: dict, rng: np.random.Generator | None = None) -> Shoe:
        shoe = cls(
            num_decks=state["num_decks"],
            penetration=state["penetration"],
            rng=rng,
            order=state["cards"],
        )
        shoe.position = state["position"]
        return shoe
