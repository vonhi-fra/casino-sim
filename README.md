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
| `casino_quant/progressions.py` | Flat, Martingale, D'Alembert and Fibonacci staking rules, vectorised |
| `casino_quant/sessions.py` | blackjack round generator and session simulator with ruin, profit target, round limit and ratio estimators |
| `experiments/betting_progressions.py` | Monte Carlo study of betting progressions, writes `results/` |
| `docs/betting_progressions.md` | proof via optional stopping, assumptions and results |
| `tests/` | pytest suite for the engine |
| `blackjack_web/` | Django demo app and its tests |

## Default rules

6 decks, 75% penetration, dealer stands on soft 17, blackjack pays 3:2, dealer peeks, double on any two cards, double after split, split up to 4 hands, split aces receive one card and cannot be resplit, no surrender.

## Results so far

Every European roulette bet has expected value -1/37 per unit. Variance differs by bet: 1368/1369 for red or black, 2700/1369 for a dozen, 46656/1369 for a single number.

A Monte Carlo run of 5,000,000 rounds of basic strategy under the default rules (seed 2026) gives a mean net result of -0.00444 units per round with standard deviation 1.155 and a 95% confidence interval of [-0.00544, -0.00343]. Rounds dealt from the same shoe are dependent, so the interval does not treat rounds as independent. It treats the 115,988 shoes as independent blocks, estimates the edge as total net result over total rounds, and takes the standard error of this ratio from the delta method. That gives 0.000513, against 0.000516 if rounds were wrongly treated as independent. This is in line with published house edges for these rules, which are around 0.4% to 0.5%. Reproduce with `python experiments/house_edge.py --mode shoe`, which writes `results/house_edge_shoe.json` (about two minutes).

The repository reports four estimates of the same edge, which differ in the shuffling method and the sample size: -0.00444 (six-deck shoe, 5 million rounds, above), -0.00411 (six-deck shoe, 12 million rounds, betting progression study), -0.00386 (continuous shuffle, 12 million rounds, betting progression study) and -0.00535 (continuous shuffle, 1 million rounds, `results/round_frequencies.json`, standard error 0.00116). They agree within sampling error.

## Betting progressions

A Monte Carlo study of 40,000 blackjack sessions per strategy (bankroll 100 units, stop at +10 units or after 300 rounds, 12 million rounds, the same cards for every strategy). Full write-up with the optional stopping proof: [docs/betting_progressions.md](docs/betting_progressions.md).

| Strategy | Session win rate | Ruin rate | Return per unit staked (95% CI) |
| --- | --- | --- | --- |
| Flat | 0.630 | 0.000 | -0.00383 [-0.00466, -0.00299] |
| Martingale | 0.892 | 0.108 | -0.00289 [-0.00775, 0.00197] |
| D'Alembert | 0.892 | 0.108 | -0.00375 [-0.00653, -0.00098] |
| Fibonacci | 0.901 | 0.098 | -0.00116 [-0.00439, 0.00206] |

Progressions raise the share of winning sessions from 63% to about 90%, but about one session in ten loses the whole bankroll, and every interval for the return per unit staked contains the single-bet edge of -0.00386.

![Betting progressions](results/betting_progressions.png)

## Usage

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pytest
python experiments/betting_progressions.py
python experiments/house_edge.py --mode shoe
python experiments/house_edge.py --mode frequencies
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
