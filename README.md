# casino-sim

Quantitative analysis of casino games. The core is `casino_quant`, a tested Python package with a blackjack engine under configurable rules, a seeded multi-deck shoe, a basic strategy player and a European roulette model with exact expected values and variances. A small Django app in `blackjack_web/` is a playable front end on top of the same engine.

## Layout

| Path | Contents |
| --- | --- |
| `casino_quant/cards.py` | card encoding, seeded shoe with penetration and serialisable state |
| `casino_quant/rules.py` | table rules: decks, S17 or H17, 3:2 payout, peek, DAS, split limits |
| `casino_quant/blackjack.py` | round engine: dealer peek, splits, doubles, settlement |
| `casino_quant/strategy.py` | basic strategy chart with H17 and no-DAS variants |
| `casino_quant/roulette.py` | European roulette bets with exact EV and variance as fractions |
| `tests/` | pytest suite for the engine |
| `blackjack_web/` | Django demo app and its tests |

## Default rules

6 decks, 75% penetration, dealer stands on soft 17, blackjack pays 3:2, dealer peeks, double on any two cards, double after split, split up to 4 hands, split aces receive one card and cannot be resplit, no surrender.

## Results so far

Every European roulette bet has expected value -1/37 per unit. Variance differs by bet: 1368/1369 for red or black, 2700/1369 for a dozen, 46656/1369 for a single number.

A Monte Carlo run of 5,000,000 rounds of basic strategy under the default rules (seed 2026) gives a mean net result of -0.00444 units per round with standard deviation 1.155 and a 95% confidence interval of [-0.00545, -0.00342]. This is in line with published house edges for these rules, which are around 0.4% to 0.5%.

## Usage

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pytest
cd blackjack_web
python manage.py migrate
python manage.py runserver
```

```python
from casino_quant import Rules, Shoe, basic_strategy, play_round

rules = Rules()
shoe = Shoe(num_decks=rules.num_decks, penetration=rules.penetration, seed=1)
result = play_round(shoe, rules, basic_strategy)
print(result.net, result.outcome)
```

The Django settings read `DJANGO_SECRET_KEY`, `DJANGO_DEBUG` and `DJANGO_ALLOWED_HOSTS` from the environment. With `DJANGO_DEBUG=1`, the default, a development key is used.

## Roadmap

1. Exact blackjack EV by dynamic programming and a generated basic strategy chart.
2. Vectorised Monte Carlo with confidence intervals, common random numbers and control variates.
3. Kelly betting, risk of ruin, bold versus timid play.
4. Card counting with Hi-Lo and bet spreads.
5. Statistical tests of the random number generator and shuffle.
