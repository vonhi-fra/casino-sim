from __future__ import annotations

from casino_quant.blackjack import Action, BlackjackRound, Outcome
from casino_quant.cards import Shoe, card_label
from casino_quant.rules import Rules

RESULT_NAMES = {
    Outcome.WIN: "win",
    Outcome.LOSE: "lose",
    Outcome.PUSH: "draw",
    Outcome.BLACKJACK: "blackjack",
}

DEFAULT_RULES = Rules()


class WebBlackjackGame:
    def __init__(self, rules: Rules = DEFAULT_RULES) -> None:
        self.rules = rules
        self.shoe: Shoe | None = None
        self.round: BlackjackRound | None = None

    def start_game(self, bet_amount: float) -> dict:
        self.shoe = Shoe(num_decks=self.rules.num_decks, penetration=self.rules.penetration)
        self.round = BlackjackRound(self.shoe, self.rules, float(bet_amount))
        return self.state()

    def can(self, action: str) -> bool:
        return self.round is not None and Action(action) in self.round.legal_actions()

    def extra_stake(self, action: str) -> float:
        if self.round is None or action not in (Action.DOUBLE.value, Action.SPLIT.value):
            return 0.0
        return self.round.current_hand.bet

    def committed(self) -> float:
        return self.round.committed() if self.round is not None else 0.0

    def apply(self, action: str) -> dict | None:
        if not self.can(action):
            return None
        previous_index = self.round.current
        previous_count = len(self.round.hands)
        drawn_before = self.shoe.position
        self.round.act(Action(action))
        new_card = None
        if self.shoe.position > drawn_before and action in (Action.HIT.value, Action.DOUBLE.value):
            new_card = card_label(int(self.shoe.cards[drawn_before]))
        if action == Action.SPLIT.value and len(self.round.hands) > previous_count:
            status = "split_done"
        elif self.round.current != previous_index:
            status = "next_hand"
        else:
            status = "playing"
        return self.state(status=status, new_card=new_card)

    def hit(self) -> dict | None:
        return self.apply(Action.HIT.value)

    def stand(self) -> dict | None:
        return self.apply(Action.STAND.value)

    def double_down(self) -> dict | None:
        return self.apply(Action.DOUBLE.value)

    def split(self) -> dict | None:
        return self.apply(Action.SPLIT.value)

    def _hands_display(self) -> list[dict]:
        game = self.round
        return [
            {
                "index": i,
                "cards": hand.labels(),
                "total": hand.total,
                "bet": hand.bet,
                "is_current": i == game.current and not game.is_over,
                "is_bust": hand.is_bust,
            }
            for i, hand in enumerate(game.hands)
        ]

    def state(self, status: str = "playing", new_card: str | None = None) -> dict:
        game = self.round
        hand = game.current_hand
        base = {
            "player_total": hand.total,
            "player_cards": hand.labels(),
            "dealer_visible": card_label(game.dealer[0]),
            "all_hands": self._hands_display(),
            "split_mode": len(game.hands) > 1,
            "current_hand": game.current,
            "total_hands": len(game.hands),
            "new_card": new_card,
        }
        if not game.is_over:
            legal = game.legal_actions()
            base.update(
                {
                    "status": status,
                    "can_double": Action.DOUBLE in legal,
                    "can_split": Action.SPLIT in legal,
                    "game_over": False,
                }
            )
            return base
        result = game.result
        hand_results = [
            {
                "hand_index": i,
                "player_total": h.total,
                "result": RESULT_NAMES[h.outcome],
                "cards": h.labels,
                "bet": h.bet,
                "payout": h.bet + h.net,
            }
            for i, h in enumerate(result.hands)
        ]
        main = RESULT_NAMES[result.outcome]
        base.update(
            {
                "status": "blackjack" if main == "blackjack" else "finished",
                "result": main,
                "dealer_cards": [card_label(c) for c in result.dealer_cards],
                "dealer_total": result.dealer_total,
                "hand_results": hand_results,
                "total_bet": result.total_bet,
                "total_payout": result.total_bet + result.net,
                "net": result.net,
                "can_double": False,
                "can_split": False,
                "game_over": True,
            }
        )
        return base

    def to_dict(self) -> dict:
        return {"shoe": self.shoe.to_state(), "round": self.round.to_state()}

    def from_dict(self, data: dict) -> None:
        self.shoe = Shoe.from_state(data["shoe"])
        self.round = BlackjackRound.from_state(data["round"], self.shoe, self.rules)
