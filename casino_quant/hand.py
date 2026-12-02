from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from casino_quant.cards import card_label, card_value


def hand_total(cards: Iterable[int]) -> tuple[int, bool]:
    total = 0
    has_ace = False
    for code in cards:
        value = card_value(code)
        total += value
        has_ace = has_ace or value == 1
    if has_ace and total + 10 <= 21:
        return total + 10, True
    return total, False


def is_natural(cards: list[int]) -> bool:
    return len(cards) == 2 and hand_total(cards)[0] == 21


@dataclass
class Hand:
    cards: list[int] = field(default_factory=list)
    bet: float = 1.0
    from_split: bool = False
    doubled: bool = False
    finished: bool = False

    @property
    def total(self) -> int:
        return hand_total(self.cards)[0]

    @property
    def is_soft(self) -> bool:
        return hand_total(self.cards)[1]

    @property
    def is_bust(self) -> bool:
        return self.total > 21

    @property
    def is_blackjack(self) -> bool:
        return not self.from_split and is_natural(self.cards)

    @property
    def is_pair(self) -> bool:
        return len(self.cards) == 2 and card_value(self.cards[0]) == card_value(self.cards[1])

    @property
    def is_split_aces(self) -> bool:
        return self.from_split and card_value(self.cards[0]) == 1

    def labels(self) -> list[str]:
        return [card_label(c) for c in self.cards]

    def to_state(self) -> dict:
        return {
            "cards": list(self.cards),
            "bet": self.bet,
            "from_split": self.from_split,
            "doubled": self.doubled,
            "finished": self.finished,
        }

    @classmethod
    def from_state(cls, state: dict) -> Hand:
        return cls(
            cards=list(state["cards"]),
            bet=state["bet"],
            from_split=state["from_split"],
            doubled=state["doubled"],
            finished=state["finished"],
        )
