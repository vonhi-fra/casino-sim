from __future__ import annotations

from decimal import Decimal

import numpy as np

from casino_quant.roulette import Bet, pocket_color, spin, standard_bets, straight

BET_TYPES = {
    "red": ("Red", "Red numbers", "red"),
    "black": ("Black", "Black numbers", "black"),
    "first_half": ("1-18", "Numbers 1-18", "low"),
    "second_half": ("19-36", "Numbers 19-36", "high"),
    "even": ("Even", "Even numbers", "even"),
    "odd": ("Odd", "Odd numbers", "odd"),
}


class RouletteGame:
    def __init__(self, rng: np.random.Generator | None = None) -> None:
        self.rng = rng if rng is not None else np.random.default_rng()
        self.bets = standard_bets()

    def get_bet_types(self) -> dict:
        types = {
            key: {"name": name, "payout": self.bets[engine_key].payout, "description": description}
            for key, (name, description, engine_key) in BET_TYPES.items()
        }
        types["number"] = {"name": "Single Number", "payout": straight(0).payout, "description": "Specific number (0-36)"}
        return types

    def resolve_bet(self, bet_type: str, bet_number) -> Bet:
        if bet_type == "number":
            return straight(int(bet_number))
        return self.bets[BET_TYPES[bet_type][2]]

    def get_number_color(self, number: int) -> str:
        return pocket_color(number)

    def play_round(self, bets_data: list[dict]) -> dict:
        winning_number = spin(self.rng)
        results = []
        total_payout = Decimal("0")
        for bet in bets_data:
            amount = Decimal(str(bet["amount"]))
            engine_bet = self.resolve_bet(bet["type"], bet.get("number"))
            won = engine_bet.wins(winning_number)
            payout = amount * (engine_bet.payout + 1) if won else Decimal("0")
            results.append(
                {
                    "type": bet["type"],
                    "amount": amount,
                    "number": bet.get("number"),
                    "won": won,
                    "payout": payout,
                }
            )
            total_payout += payout
        return {
            "winning_number": winning_number,
            "winning_color": pocket_color(winning_number),
            "bet_results": results,
            "total_payout": total_payout,
            "total_bet": sum((Decimal(str(b["amount"])) for b in bets_data), Decimal("0")),
        }
