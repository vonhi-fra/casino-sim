| Strategy | Session win rate | Ruin rate | Mean profit (units) | Mean staked (units) | Return per unit staked (95% CI) |
| --- | --- | --- | --- | --- | --- |
| Flat | 0.6258 | 0.0000 | -0.778 | 182.5 | -0.00426 [-0.00510, -0.00343] |
| Martingale | 0.8928 | 0.1071 | -0.163 | 73.8 | -0.00221 [-0.00704, 0.00262] |
| D'Alembert | 0.8931 | 0.1069 | -0.306 | 124.2 | -0.00247 [-0.00522, 0.00029] |
| Fibonacci | 0.8996 | 0.0993 | -0.333 | 105.3 | -0.00316 [-0.00637, 0.00004] |

Per-round edge of a single unit bet over all 12,000,000 simulated rounds: -0.00411, 95% CI [-0.00476, -0.00346].

Configuration: {"sessions": 40000, "rounds": 300, "bankroll": 100.0, "target": 10.0, "seed": 2025, "shuffle": "six-deck shoe, 75% penetration", "rules": {"num_decks": 6, "penetration": 0.75, "dealer_hits_soft_17": false, "blackjack_payout": 1.5, "dealer_peeks": true, "double_after_split": true, "max_splits": 3, "resplit_aces": false, "hit_split_aces": false}}
