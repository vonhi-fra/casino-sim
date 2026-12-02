from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Rules:
    num_decks: int = 6
    penetration: float = 0.75
    dealer_hits_soft_17: bool = False
    blackjack_payout: float = 1.5
    dealer_peeks: bool = True
    double_after_split: bool = True
    max_splits: int = 3
    resplit_aces: bool = False
    hit_split_aces: bool = False

    def __post_init__(self) -> None:
        if self.num_decks < 1:
            raise ValueError("num_decks must be at least 1")
        if not 0.0 < self.penetration <= 1.0:
            raise ValueError("penetration must lie in (0, 1]")
        if self.max_splits < 0:
            raise ValueError("max_splits must be non-negative")

    def to_dict(self) -> dict:
        return asdict(self)
