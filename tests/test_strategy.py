import pytest

from casino_quant.blackjack import Action
from casino_quant.cards import card_code
from casino_quant.hand import Hand
from casino_quant.rules import Rules
from casino_quant.strategy import UPCARDS, basic_strategy

ALL = [Action.HIT, Action.STAND, Action.DOUBLE, Action.SPLIT]


def decide(cards, upcard, rules=None, legal=None):
    hand = Hand([card_code(s) for s in cards])
    if legal is None:
        legal = ALL if hand.is_pair else ALL[:3]
    return basic_strategy(hand, upcard, legal, rules or Rules())


@pytest.mark.parametrize(
    "cards, upcard, expected",
    [
        (("10", "6"), 10, Action.HIT),
        (("10", "2"), 4, Action.STAND),
        (("10", "2"), 2, Action.HIT),
        (("6", "5"), 1, Action.HIT),
        (("6", "5"), 10, Action.DOUBLE),
        (("A", "7"), 9, Action.HIT),
        (("A", "7"), 2, Action.STAND),
        (("A", "7"), 4, Action.DOUBLE),
        (("9", "9"), 7, Action.STAND),
        (("8", "8"), 1, Action.SPLIT),
        (("10", "K"), 6, Action.STAND),
        (("5", "5"), 9, Action.DOUBLE),
        (("A", "A"), 10, Action.SPLIT),
        (("4", "4"), 5, Action.SPLIT),
    ],
)
def test_chart_cells(cards, upcard, expected):
    assert decide(cards, upcard) is expected


def test_h17_doubles_eleven_against_ace():
    assert decide(("6", "5"), 1, Rules(dealer_hits_soft_17=True)) is Action.DOUBLE


def test_no_das_changes_pair_of_fours():
    assert decide(("4", "4"), 5, Rules(double_after_split=False)) is Action.HIT


def test_double_falls_back_to_hit_or_stand():
    assert decide(("6", "5"), 6, legal=[Action.HIT, Action.STAND]) is Action.HIT
    assert decide(("A", "7"), 4, legal=[Action.HIT, Action.STAND]) is Action.STAND


def test_split_aces_without_hit_option_stand():
    hand = Hand([card_code("A"), card_code("5")], from_split=True)
    assert basic_strategy(hand, 10, [Action.STAND], Rules()) is Action.STAND


def test_every_total_and_upcard_has_a_decision():
    pip = ["2", "3", "4", "5", "6", "7", "8", "9"]
    hands = [(a, b) for a in pip for b in pip] + [("A", p) for p in pip + ["10"]] + [("10", "9"), ("10", "Q")]
    for cards in hands:
        for upcard in UPCARDS:
            assert decide(cards, upcard) in ALL
