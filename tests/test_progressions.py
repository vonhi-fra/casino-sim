import numpy as np
import pytest

from casino_quant.progressions import DAlembert, Fibonacci, Flat, Martingale
from casino_quant.sessions import blackjack_outcomes, simulate_sessions


def run_states(progression, signs):
    state = progression.initial_state(1)
    bets = []
    for s in signs:
        bets.append(float(progression.multiplier(state)[0]))
        state = progression.update(state, np.array([s]), np.array([True]))
    return bets


def test_flat():
    assert run_states(Flat(), [-1, 1, -1, 0]) == [1, 1, 1, 1]


def test_martingale_doubles_and_resets():
    assert run_states(Martingale(), [-1, -1, -1, 1, -1, 0, 1]) == [1, 2, 4, 8, 1, 2, 2]


def test_dalembert_steps_by_one_unit():
    assert run_states(DAlembert(), [-1, -1, 1, 1, 1, -1]) == [1, 2, 3, 2, 1, 1]


def test_fibonacci_forward_one_back_two():
    assert run_states(Fibonacci(), [-1, -1, -1, -1, 1, 1, 1]) == [1, 1, 2, 3, 5, 2, 1]


def test_martingale_session_recovers_losses():
    outcomes = np.array([[-1.0, -1.0, 1.0]])
    result = simulate_sessions(outcomes, Martingale(), bankroll=100)
    assert result.profit[0] == 1.0
    assert result.staked[0] == 7.0
    assert result.rounds[0] == 3


def test_bet_is_capped_by_wealth_and_ruin_stops_session():
    outcomes = np.array([[-1.0, -1.0, 1.0, 1.0]])
    result = simulate_sessions(outcomes, Martingale(), bankroll=3)
    assert result.final_wealth[0] == 0.0
    assert result.rounds[0] == 2
    assert result.ruin_rate == 1.0


def test_target_stops_session():
    outcomes = np.ones((1, 10))
    result = simulate_sessions(outcomes, Flat(), bankroll=100, target=3)
    assert result.profit[0] == 3.0
    assert result.rounds[0] == 3


def test_blackjack_payouts_scale_with_bet():
    outcomes = np.array([[-1.0, 1.5]])
    result = simulate_sessions(outcomes, Martingale(), bankroll=100)
    assert result.profit[0] == 2.0


def test_bankroll_below_minimum_rejected():
    with pytest.raises(ValueError):
        simulate_sessions(np.ones((1, 1)), Flat(), bankroll=0.5)


@pytest.mark.parametrize("progression", [Flat(), Martingale(), DAlembert(), Fibonacci()])
def test_return_per_unit_staked_matches_single_bet_edge(progression):
    rng = np.random.default_rng(2025)
    p = 0.45
    mu = 2 * p - 1
    outcomes = np.where(rng.random((20_000, 200)) < p, 1.0, -1.0)
    result = simulate_sessions(outcomes, progression, bankroll=100, target=10)
    assert abs(result.return_per_unit_staked - mu) < 4 * result.return_per_unit_staked_se


def test_progressions_raise_win_rate_and_risk_ruin():
    rng = np.random.default_rng(7)
    outcomes = np.where(rng.random((20_000, 500)) < 0.48, 1.0, -1.0)
    flat = simulate_sessions(outcomes, Flat(), bankroll=100, target=10)
    martingale = simulate_sessions(outcomes, Martingale(), bankroll=100, target=10)
    assert martingale.win_rate > flat.win_rate
    assert martingale.ruin_rate > 0


def test_blackjack_outcomes_shape_and_seed():
    a = blackjack_outcomes(3, 20, seed=5)
    b = blackjack_outcomes(3, 20, seed=5)
    assert a.shape == (3, 20)
    assert np.array_equal(a, b)
    assert set(np.unique(a)) <= {-8.0, -6.0, -4.0, -3.0, -2.0, -1.0, 0.0, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0}
