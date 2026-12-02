from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from casino_quant.progressions import standard_progressions
from casino_quant.rules import Rules
from casino_quant.sessions import blackjack_outcomes, simulate_sessions


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sessions", type=int, default=40_000)
    parser.add_argument("--rounds", type=int, default=300)
    parser.add_argument("--bankroll", type=float, default=100.0)
    parser.add_argument("--target", type=float, default=10.0)
    parser.add_argument("--seed", type=int, default=2025)
    parser.add_argument("--shoe", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("results"))
    return parser.parse_args()


def write_table(rows: list[dict], mu: float, mu_se: float, config: dict, path: Path) -> None:
    lines = [
        "| Strategy | Session win rate | Ruin rate | Mean profit (units) | Mean staked (units) | Return per unit staked (95% CI) |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        ci = 1.96 * r["return_per_unit_staked_se"]
        lines.append(
            f"| {r['strategy']} | {r['win_rate']:.4f} | {r['ruin_rate']:.4f} | "
            f"{r['mean_profit']:.3f} | {r['mean_staked']:.1f} | "
            f"{r['return_per_unit_staked']:.5f} [{r['return_per_unit_staked'] - ci:.5f}, {r['return_per_unit_staked'] + ci:.5f}] |"
        )
    lines.append("")
    lines.append(
        f"Per-round edge of a single unit bet over all {config['sessions'] * config['rounds']:,} simulated rounds: "
        f"{mu:.5f}, 95% CI [{mu - 1.96 * mu_se:.5f}, {mu + 1.96 * mu_se:.5f}]."
    )
    lines.append("")
    lines.append("Configuration: " + json.dumps(config))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def plot(results, mu: float, mu_se: float, path: Path) -> None:
    names = [r.name for r in results]
    x = np.arange(len(names))
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))

    width = 0.38
    axes[0].bar(x - width / 2, [r.win_rate for r in results], width, label="session win rate", color="#3a7d44")
    axes[0].bar(x + width / 2, [r.ruin_rate for r in results], width, label="ruin rate", color="#b23a48")
    axes[0].set_xticks(x, names)
    axes[0].set_ylim(0, 1)
    axes[0].set_ylabel("probability")
    axes[0].set_title("Win rate rises, but so does ruin")
    axes[0].legend(frameon=False)

    values = [r.return_per_unit_staked for r in results]
    errors = [1.96 * r.return_per_unit_staked_se for r in results]
    axes[1].axhspan(mu - 1.96 * mu_se, mu + 1.96 * mu_se, color="#cccccc", alpha=0.6, label="single-bet edge, 95% CI")
    axes[1].axhline(mu, color="#555555", lw=1)
    axes[1].errorbar(x, values, yerr=errors, fmt="o", color="#1f4e79", capsize=5, label="progression, 95% CI")
    axes[1].set_xticks(x, names)
    axes[1].set_ylabel("profit per unit staked")
    axes[1].set_title("Return per unit staked is unchanged")
    axes[1].legend(frameon=False, loc="lower left")

    profits = [r.profit for r in results]
    low = min(p.min() for p in profits)
    high = max(p.max() for p in profits)
    bins = np.linspace(low, high, 60)
    for r in results:
        axes[2].hist(r.profit, bins=bins, histtype="step", lw=1.5, label=r.name)
    axes[2].set_yscale("log")
    axes[2].set_xlabel("session profit (units)")
    axes[2].set_ylabel("sessions")
    axes[2].set_title("Small frequent wins, rare large losses")
    axes[2].legend(frameon=False)

    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    args = parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rules = Rules()
    start = time.perf_counter()
    outcomes = blackjack_outcomes(args.sessions, args.rounds, rules, seed=args.seed, continuous_shuffle=not args.shoe)
    generated = time.perf_counter() - start

    mu = float(outcomes.mean())
    mu_se = float(outcomes.std(ddof=1) / np.sqrt(outcomes.size))

    results = [
        simulate_sessions(outcomes, p, bankroll=args.bankroll, target=args.target)
        for p in standard_progressions()
    ]
    rows = [r.summary() for r in results]

    suffix = "_shoe" if args.shoe else ""
    config = {
        "sessions": args.sessions,
        "rounds": args.rounds,
        "bankroll": args.bankroll,
        "target": args.target,
        "seed": args.seed,
        "shuffle": "six-deck shoe, 75% penetration" if args.shoe else "continuous shuffle",
        "rules": rules.to_dict(),
    }
    with open(args.out / f"betting_progressions{suffix}.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    write_table(rows, mu, mu_se, config, args.out / f"betting_progressions{suffix}.md")
    plot(results, mu, mu_se, args.out / f"betting_progressions{suffix}.png")

    print(f"generated {outcomes.size:,} rounds in {generated:.1f} s")
    print(f"single-bet edge {mu:.5f} +- {1.96 * mu_se:.5f}")
    for r in rows:
        print(
            f"{r['strategy']:<11} win {r['win_rate']:.4f}  ruin {r['ruin_rate']:.4f}  "
            f"profit {r['mean_profit']:+.3f}  staked {r['mean_staked']:.1f}  "
            f"per unit {r['return_per_unit_staked']:+.5f} +- {1.96 * r['return_per_unit_staked_se']:.5f}"
        )


if __name__ == "__main__":
    main()
