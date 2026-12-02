| Strategy | Session win rate | Ruin rate | Mean profit (units) | Mean staked (units) | Return per unit staked (95% CI) |
| --- | --- | --- | --- | --- | --- |
| Flat | 0.6297 | 0.0000 | -0.696 | 181.9 | -0.00383 [-0.00466, -0.00299] |
| Martingale | 0.8923 | 0.1077 | -0.213 | 73.6 | -0.00289 [-0.00775, 0.00197] |
| D'Alembert | 0.8917 | 0.1083 | -0.466 | 124.2 | -0.00375 [-0.00653, -0.00098] |
| Fibonacci | 0.9014 | 0.0976 | -0.121 | 104.3 | -0.00116 [-0.00439, 0.00206] |

Per-round edge of a single unit bet over all 12,000,000 simulated rounds: -0.00386, 95% CI [-0.00451, -0.00321].

Configuration: {"sessions": 40000, "rounds": 300, "bankroll": 100.0, "target": 10.0, "seed": 2025, "shuffle": "continuous shuffle", "rules": {"num_decks": 6, "penetration": 0.75, "dealer_hits_soft_17": false, "blackjack_payout": 1.5, "dealer_peeks": true, "double_after_split": true, "max_splits": 3, "resplit_aces": false, "hit_split_aces": false}}
