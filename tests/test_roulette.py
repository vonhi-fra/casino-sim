from fractions import Fraction

import numpy as np
import pytest

from casino_quant.roulette import BLACK, RED, Bet, spin_many, standard_bets, straight


def test_every_bet_has_ev_minus_one_over_37():
    bets = list(standard_bets().values()) + [straight(n) for n in range(37)]
    for bet in bets:
        assert bet.expected_value == Fraction(-1, 37)


def test_exact_variances():
    bets = standard_bets()
    assert bets["red"].variance == Fraction(1368, 1369)
    assert bets["dozen_1"].variance == Fraction(2700, 1369)
    assert straight(17).variance == Fraction(46656, 1369)


def test_payouts():
    bets = standard_bets()
    assert bets["red"].payout == 1
    assert bets["column_2"].payout == 2
    assert straight(0).payout == 35


def test_colors_partition_wheel():
    assert RED.isdisjoint(BLACK)
    assert RED | BLACK | {0} == set(range(37))
    assert len(RED) == len(BLACK) == 18


def test_invalid_bet_size():
    with pytest.raises(ValueError):
        Bet("five", frozenset({1, 2, 3, 4, 5}))


def test_vectorised_net_matches_scalar():
    bet = standard_bets()["odd"]
    pockets = np.arange(37)
    assert list(bet.net_many(pockets)) == [bet.net(int(p)) for p in pockets]


def test_monte_carlo_red_within_four_standard_errors():
    rng = np.random.default_rng(12345)
    n = 1_000_000
    bet = standard_bets()["red"]
    mean = bet.net_many(spin_many(rng, n)).mean()
    se = (float(bet.variance) / n) ** 0.5
    assert abs(mean - float(bet.expected_value)) < 4 * se
