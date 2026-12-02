from casino_quant.blackjack import play_round
from casino_quant.cards import Shoe
from casino_quant.rules import Rules
from casino_quant.strategy import basic_strategy

REFERENCE_EV = -0.004


def test_basic_strategy_ev_is_close_to_reference():
    rules = Rules()
    shoe = Shoe(num_decks=rules.num_decks, penetration=rules.penetration, seed=99)
    n = 200_000
    total = 0.0
    total_sq = 0.0
    for _ in range(n):
        net = play_round(shoe, rules, basic_strategy).net
        total += net
        total_sq += net * net
    mean = total / n
    se = ((total_sq / n - mean * mean) / n) ** 0.5
    assert abs(mean - REFERENCE_EV) < 4 * se
