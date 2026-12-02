from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from casino_quant.blackjack import play_round
from casino_quant.cards import Shoe
from casino_quant.rules import Rules
from casino_quant.sessions import blackjack_outcomes
from casino_quant.strategy import basic_strategy

Z = 1.96


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["shoe", "frequencies"], default="shoe")
    parser.add_argument("--rounds", type=int, default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--bankroll", type=int, default=100)
    parser.add_argument("--target", type=int, default=10)
    parser.add_argument("--out", type=Path, default=Path("results"))
    return parser.parse_args()


def shoe_house_edge(rounds: int, seed: int) -> dict:
    rules = Rules()
    shoe = Shoe(num_decks=rules.num_decks, penetration=rules.penetration, seed=seed)
    net = np.empty(rounds, dtype=float)
    block = np.empty(rounds, dtype=np.int64)
    current = 0
    for t in range(rounds):
        if shoe.needs_shuffle():
            current += 1
        net[t] = play_round(shoe, rules, basic_strategy).net
        block[t] = current
    shoe_net = np.bincount(block, weights=net)
    shoe_rounds = np.bincount(block).astype(float)
    shoes = len(shoe_rounds)
    mean = shoe_net.sum() / shoe_rounds.sum()
    se = np.std(shoe_net - mean * shoe_rounds, ddof=1) / (np.sqrt(shoes) * shoe_rounds.mean())
    sd = float(net.std())
    return {
        "mode": "six-deck shoe, 75% penetration",
        "rounds": rounds,
        "seed": seed,
        "shoes": shoes,
        "mean": float(mean),
        "sd": sd,
        "se": float(se),
        "se_iid": sd / rounds**0.5,
        "ci_low": float(mean - Z * se),
        "ci_high": float(mean + Z * se),
    }


def round_frequencies(rounds: int, seed: int, bankroll: int, target: int) -> dict:
    x = blackjack_outcomes(1, rounds, seed=seed).ravel()
    win = float(np.mean(x > 0))
    loss = float(np.mean(x < 0))
    q = loss / (win + loss)
    mean = float(x.mean())
    sd = float(x.std())
    se = sd / rounds**0.5
    losses_to_ruin = (bankroll + 1).bit_length()
    cycles = target
    cycle_failure = q**losses_to_ruin
    return {
        "mode": "continuous shuffle",
        "rounds": rounds,
        "seed": seed,
        "win": win,
        "loss": loss,
        "push": float(np.mean(x == 0)),
        "mean": mean,
        "sd": sd,
        "se": se,
        "ci_low": mean - Z * se,
        "ci_high": mean + Z * se,
        "q": q,
        "bankroll": bankroll,
        "target": target,
        "losses_to_ruin": losses_to_ruin,
        "cycles": cycles,
        "cycle_failure": cycle_failure,
        "martingale_win_approx": (1 - cycle_failure) ** cycles,
    }


def main() -> None:
    args = parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.mode == "shoe":
        result = shoe_house_edge(args.rounds or 5_000_000, 2026 if args.seed is None else args.seed)
        path = args.out / "house_edge_shoe.json"
    else:
        result = round_frequencies(
            args.rounds or 1_000_000,
            11 if args.seed is None else args.seed,
            args.bankroll,
            args.target,
        )
        path = args.out / "round_frequencies.json"
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
