"""Run the arena on several random worlds and write the average results to results.md."""
import time

import numpy as np

from arena.game import Arena

SEEDS, ROUNDS = range(5), 8


def main():
    runs, started = [], time.time()
    for seed in SEEDS:
        arena = Arena(seed=seed)
        rounds = [arena.step() for _ in range(ROUNDS)]
        runs.append((arena.start, rounds))
        print(f"world {seed} done ({time.time() - started:.0f}s)", flush=True)

    def mean(side, key):
        return np.mean([r[side][key] for _, rounds in runs for r in rounds[1:]])  # round 1 is identical for both

    lines = [
        f"Simulated data. Average of {len(SEEDS)} random worlds, rounds 2 to {ROUNDS} "
        "(round 1 is the same for both defenders).",
        "",
        f"Known night-time fraud caught at the start: {np.mean([s['caught'] for s, _ in runs]):.0%}",
        "",
        "Against an attacker that has just adapted to the defender:",
        "",
        "| Defender | Attacks blocked at least once | Stolen per victim | Honest payments blocked |",
        "|---|---|---|---|",
    ]
    for side, label in (("fixed", "Never retrained"), ("retraining", "Retrained every round")):
        print(label, "stolen by world:", [round(float(np.mean([r[side]["stolen"] for r in rounds[1:]]))) for _, rounds in runs])
        lines.append(f"| {label} | {mean(side, 'caught'):.0%} | ${mean(side, 'stolen'):,.0f} "
                     f"| {mean(side, 'false_alarms'):.1%} |")
    lines += [
        "",
        f"Retrained model, on the tactics it has just learned: {mean('retraining', 'caught_after'):.0%} caught.",
        f"Retrained model, on the original fraud: {mean('retraining', 'old_fraud_caught'):.0%} caught.",
    ]
    text = "\n".join(lines) + "\n"
    open("results.md", "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
