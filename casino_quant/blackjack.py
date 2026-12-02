from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from enum import Enum

from casino_quant.cards import Shoe, card_label, card_value
from casino_quant.hand import Hand, hand_total, is_natural
from casino_quant.rules import Rules


class Action(str, Enum):
    HIT = "hit"
    STAND = "stand"
    DOUBLE = "double"
    SPLIT = "split"


class Outcome(str, Enum):
    WIN = "win"
    LOSE = "lose"
    PUSH = "push"
    BLACKJACK = "blackjack"


@dataclass(frozen=True)
class HandResult:
    cards: tuple[int, ...]
    total: int
    bet: float
    outcome: Outcome
    net: float

    @property
    def labels(self) -> list[str]:
        return [card_label(c) for c in self.cards]


@dataclass(frozen=True)
class RoundResult:
    hands: tuple[HandResult, ...]
    dealer_cards: tuple[int, ...]
    dealer_total: int
    actions: tuple[Action, ...] = field(default_factory=tuple)

    @property
    def net(self) -> float:
        return sum(h.net for h in self.hands)

    @property
    def total_bet(self) -> float:
        return sum(h.bet for h in self.hands)

    @property
    def outcome(self) -> Outcome:
        if len(self.hands) == 1:
            return self.hands[0].outcome
        if self.net > 0:
            return Outcome.WIN
        if self.net < 0:
            return Outcome.LOSE
        return Outcome.PUSH


Strategy = Callable[[Hand, int, Sequence[Action], Rules], Action]


class BlackjackRound:
    def __init__(self, shoe: Shoe, rules: Rules, bet: float = 1.0, deal: bool = True) -> None:
        if bet <= 0:
            raise ValueError("bet must be positive")
        self.shoe = shoe
        self.rules = rules
        self.hands: list[Hand] = []
        self.dealer: list[int] = []
        self.current = 0
        self.split_count = 0
        self.actions: list[Action] = []
        self.result: RoundResult | None = None
        if deal:
            first = shoe.draw()
            up = shoe.draw()
            second = shoe.draw()
            hole = shoe.draw()
            self.hands = [Hand([first, second], bet)]
            self.dealer = [up, hole]
            self._check_naturals()

    @property
    def is_over(self) -> bool:
        return self.result is not None

    @property
    def current_hand(self) -> Hand:
        return self.hands[self.current]

    @property
    def upcard(self) -> int:
        return card_value(self.dealer[0])

    @property
    def dealer_has_blackjack(self) -> bool:
        return is_natural(self.dealer)

    def committed(self) -> float:
        return sum(h.bet for h in self.hands)

    def _check_naturals(self) -> None:
        player_natural = self.hands[0].is_blackjack
        dealer_checked = self.rules.dealer_peeks and self.upcard in (1, 10)
        if player_natural or (dealer_checked and self.dealer_has_blackjack):
            self.hands[0].finished = True
            self._settle()

    def legal_actions(self) -> list[Action]:
        if self.is_over:
            return []
        hand = self.current_hand
        can_split = (
            hand.is_pair
            and self.split_count < self.rules.max_splits
            and (not hand.is_split_aces or self.rules.resplit_aces)
        )
        if hand.is_split_aces and not self.rules.hit_split_aces:
            return [Action.STAND, Action.SPLIT] if can_split else [Action.STAND]
        actions = [Action.HIT, Action.STAND]
        if len(hand.cards) == 2 and (not hand.from_split or self.rules.double_after_split):
            actions.append(Action.DOUBLE)
        if can_split:
            actions.append(Action.SPLIT)
        return actions

    def act(self, action: Action | str) -> None:
        action = Action(action)
        if action not in self.legal_actions():
            raise ValueError(f"illegal action {action.value}")
        self.actions.append(action)
        hand = self.current_hand
        if action is Action.HIT:
            hand.cards.append(self.shoe.draw())
            if hand.total >= 21:
                hand.finished = True
        elif action is Action.STAND:
            hand.finished = True
        elif action is Action.DOUBLE:
            hand.bet *= 2
            hand.doubled = True
            hand.cards.append(self.shoe.draw())
            hand.finished = True
        else:
            self._split(hand)
        self._advance()

    def _split(self, hand: Hand) -> None:
        left = Hand([hand.cards[0], self.shoe.draw()], hand.bet, from_split=True)
        right = Hand([hand.cards[1], self.shoe.draw()], hand.bet, from_split=True)
        self.split_count += 1
        self.hands[self.current : self.current + 1] = [left, right]
        for new_hand in (left, right):
            if new_hand.is_split_aces and not self.rules.hit_split_aces:
                resplittable = (
                    new_hand.is_pair
                    and self.rules.resplit_aces
                    and self.split_count < self.rules.max_splits
                )
                new_hand.finished = not resplittable
            elif new_hand.total == 21:
                new_hand.finished = True

    def _advance(self) -> None:
        while self.current < len(self.hands) and self.hands[self.current].finished:
            self.current += 1
        if self.current >= len(self.hands):
            self.current = len(self.hands) - 1
            self._play_dealer()
            self._settle()

    def _play_dealer(self) -> None:
        if all(h.is_bust for h in self.hands):
            return
        if self.dealer_has_blackjack:
            return
        while True:
            total, soft = hand_total(self.dealer)
            if total < 17 or (total == 17 and soft and self.rules.dealer_hits_soft_17):
                self.dealer.append(self.shoe.draw())
            else:
                return

    def _settle_hand(self, hand: Hand, dealer_total: int, dealer_natural: bool) -> HandResult:
        if hand.is_bust:
            outcome, net = Outcome.LOSE, -hand.bet
        elif hand.is_blackjack:
            if dealer_natural:
                outcome, net = Outcome.PUSH, 0.0
            else:
                outcome, net = Outcome.BLACKJACK, hand.bet * self.rules.blackjack_payout
        elif dealer_natural:
            outcome, net = Outcome.LOSE, -hand.bet
        elif dealer_total > 21 or hand.total > dealer_total:
            outcome, net = Outcome.WIN, hand.bet
        elif hand.total < dealer_total:
            outcome, net = Outcome.LOSE, -hand.bet
        else:
            outcome, net = Outcome.PUSH, 0.0
        return HandResult(tuple(hand.cards), hand.total, hand.bet, outcome, net)

    def _settle(self) -> None:
        dealer_total = hand_total(self.dealer)[0]
        dealer_natural = self.dealer_has_blackjack
        results = tuple(self._settle_hand(h, dealer_total, dealer_natural) for h in self.hands)
        self.result = RoundResult(results, tuple(self.dealer), dealer_total, tuple(self.actions))

    def to_state(self) -> dict:
        return {
            "hands": [h.to_state() for h in self.hands],
            "dealer": list(self.dealer),
            "current": self.current,
            "split_count": self.split_count,
            "actions": [a.value for a in self.actions],
        }

    @classmethod
    def from_state(cls, state: dict, shoe: Shoe, rules: Rules) -> BlackjackRound:
        game = cls(shoe, rules, deal=False)
        game.hands = [Hand.from_state(h) for h in state["hands"]]
        game.dealer = list(state["dealer"])
        game.current = state["current"]
        game.split_count = state["split_count"]
        game.actions = [Action(a) for a in state["actions"]]
        if all(h.finished for h in game.hands):
            game._settle()
        return game


def play_round(shoe: Shoe, rules: Rules, strategy: Strategy, bet: float = 1.0) -> RoundResult:
    if shoe.needs_shuffle():
        shoe.shuffle()
    game = BlackjackRound(shoe, rules, bet)
    while not game.is_over:
        game.act(strategy(game.current_hand, game.upcard, game.legal_actions(), rules))
    return game.result
