import pytest

from casino_quant.cards import card_code
from casino_quant.hand import Hand, hand_total


def h(*symbols):
    return [card_code(s) for s in symbols]


@pytest.mark.parametrize(
    "cards, expected",
    [
        (("A", "K"), (21, True)),
        (("A", "A", "9"), (21, True)),
        (("A", "6", "10"), (17, False)),
        (("A", "A"), (12, True)),
        (("10", "6"), (16, False)),
        (("A", "5", "5"), (21, True)),
        (("A", "5", "5", "K"), (21, False)),
        (("K", "Q", "2"), (22, False)),
    ],
)
def test_hand_total(cards, expected):
    assert hand_total(h(*cards)) == expected


def test_ten_valued_pair():
    assert Hand(h("10", "K")).is_pair


def test_split_hand_is_not_blackjack():
    assert Hand(h("A", "K")).is_blackjack
    assert not Hand(h("A", "K"), from_split=True).is_blackjack
