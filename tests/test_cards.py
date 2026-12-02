import numpy as np
import pytest

from casino_quant.cards import Shoe, ShoeExhaustedError, card_code, card_label, card_value


@pytest.mark.parametrize("symbol", ["10", "J", "Q", "K"])
def test_ten_valued_cards_are_worth_ten(symbol):
    for suit in range(4):
        assert card_value(card_code(symbol, suit)) == 10


def test_ace_and_pips():
    assert card_value(card_code("A")) == 1
    assert card_value(card_code("7")) == 7


def test_label_of_ten():
    assert card_label(card_code("10", 0)) == "10\u2660"


def test_six_deck_composition():
    shoe = Shoe(num_decks=6, seed=0)
    assert shoe.size == 312
    expected = np.array([24] * 9 + [96])
    assert np.array_equal(shoe.remaining_value_counts(), expected)


def test_seed_reproducibility():
    assert np.array_equal(Shoe(seed=7).cards, Shoe(seed=7).cards)
    assert not np.array_equal(Shoe(seed=7).cards, Shoe(seed=8).cards)


def test_penetration_threshold():
    shoe = Shoe(num_decks=6, penetration=0.75, seed=1)
    for _ in range(233):
        shoe.draw()
    assert not shoe.needs_shuffle()
    shoe.draw()
    assert shoe.needs_shuffle()


def test_exhaustion_raises():
    shoe = Shoe(order=[0])
    shoe.draw()
    with pytest.raises(ShoeExhaustedError):
        shoe.draw()


def test_state_round_trip():
    shoe = Shoe(seed=3)
    for _ in range(10):
        shoe.draw()
    restored = Shoe.from_state(shoe.to_state())
    assert restored.position == 10
    assert [restored.draw() for _ in range(5)] == [shoe.draw() for _ in range(5)]


@pytest.mark.parametrize("bad", [0, -1])
def test_invalid_deck_count(bad):
    with pytest.raises(ValueError):
        Shoe(num_decks=bad)
