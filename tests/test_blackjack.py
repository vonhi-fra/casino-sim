import pytest

from casino_quant.blackjack import Action, BlackjackRound, Outcome
from casino_quant.cards import Shoe, card_code
from casino_quant.rules import Rules


def rigged(*symbols):
    return Shoe(order=[card_code(s) for s in symbols])


def test_dealer_blackjack_is_checked_before_player_acts():
    game = BlackjackRound(rigged("10", "A", "9", "K"), Rules())
    assert game.is_over
    assert game.result.net == -1.0
    assert game.result.outcome is Outcome.LOSE


def test_both_naturals_push():
    game = BlackjackRound(rigged("A", "A", "K", "Q"), Rules())
    assert game.is_over
    assert game.result.net == 0.0
    assert game.result.outcome is Outcome.PUSH


def test_player_natural_pays_three_to_two():
    game = BlackjackRound(rigged("A", "9", "K", "7"), Rules(), bet=10.0)
    assert game.is_over
    assert game.result.net == 15.0
    assert game.result.outcome is Outcome.BLACKJACK


def test_without_peek_double_is_lost_to_dealer_natural():
    game = BlackjackRound(rigged("5", "10", "6", "A", "9"), Rules(dealer_peeks=False))
    assert not game.is_over
    game.act(Action.DOUBLE)
    assert game.result.net == -2.0


def test_bust_on_first_split_hand_still_settles_second_hand():
    game = BlackjackRound(rigged("8", "6", "8", "10", "10", "5", "K", "6"), Rules())
    game.act(Action.SPLIT)
    game.act(Action.HIT)
    assert not game.is_over
    assert game.current == 1
    game.act(Action.STAND)
    outcomes = [h.outcome for h in game.result.hands]
    assert outcomes == [Outcome.LOSE, Outcome.WIN]
    assert game.result.dealer_total == 22
    assert game.result.net == 0.0


def test_double_after_split():
    game = BlackjackRound(rigged("8", "6", "8", "10", "3", "10", "10", "10"), Rules())
    game.act(Action.SPLIT)
    assert Action.DOUBLE in game.legal_actions()
    game.act(Action.DOUBLE)
    game.act(Action.STAND)
    assert [h.bet for h in game.result.hands] == [2.0, 1.0]
    assert game.result.net == 3.0


def test_double_after_split_can_be_disabled():
    game = BlackjackRound(rigged("8", "6", "8", "10", "3", "10"), Rules(double_after_split=False))
    game.act(Action.SPLIT)
    assert Action.DOUBLE not in game.legal_actions()


def test_split_aces_get_one_card_and_twenty_one_is_not_blackjack():
    game = BlackjackRound(rigged("A", "6", "A", "10", "K", "5", "4"), Rules())
    game.act(Action.SPLIT)
    assert game.is_over
    assert [h.outcome for h in game.result.hands] == [Outcome.WIN, Outcome.LOSE]
    assert game.result.net == 0.0


@pytest.mark.parametrize("hits_soft_17, expected_net", [(False, 1.0), (True, -1.0)])
def test_dealer_soft_17_rule(hits_soft_17, expected_net):
    game = BlackjackRound(rigged("10", "6", "8", "A", "3"), Rules(dealer_hits_soft_17=hits_soft_17))
    game.act(Action.STAND)
    assert game.result.net == expected_net


def test_dealer_does_not_draw_when_all_hands_bust():
    game = BlackjackRound(rigged("10", "6", "6", "10", "K"), Rules())
    game.act(Action.HIT)
    assert game.is_over
    assert len(game.result.dealer_cards) == 2


def test_illegal_action_raises():
    game = BlackjackRound(rigged("10", "6", "7", "10"), Rules())
    with pytest.raises(ValueError):
        game.act(Action.SPLIT)


def test_split_limit():
    game = BlackjackRound(rigged("8", "6", "8", "10", "8", "2"), Rules(max_splits=1))
    game.act(Action.SPLIT)
    assert game.current_hand.is_pair
    assert Action.SPLIT not in game.legal_actions()


def test_state_round_trip_continues_identically():
    order = ["8", "6", "8", "10", "10", "5", "K", "6", "9", "9"]
    original = BlackjackRound(rigged(*order), Rules())
    original.act(Action.SPLIT)
    shoe_state = original.shoe.to_state()
    round_state = original.to_state()
    restored = BlackjackRound.from_state(round_state, Shoe.from_state(shoe_state), Rules())
    for game in (original, restored):
        game.act(Action.HIT)
        game.act(Action.STAND)
    assert restored.result == original.result


def test_non_positive_bet_rejected():
    with pytest.raises(ValueError):
        BlackjackRound(rigged("10", "6", "7", "10"), Rules(), bet=0)
