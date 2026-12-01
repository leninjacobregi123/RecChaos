"""Is model A really better than model B, or is the gap just luck? Paired bootstrap over users.

How it works, step by step:
1. Both runs scored the same users, so for each user we have A's score and B's score.
2. Take the per-user difference (A minus B) and its mean: that is the observed gap.
3. Resample the users with replacement 2,000 times and recompute the mean gap each time.
   The middle 95% of those 2,000 gaps is the 95% confidence interval.
4. If the interval does not cross zero, the gap is unlikely to be chance for this test period.

Usage:
    python -m recsys.compare item_to_item_nall bpr_f64_e30_lr0.05_reg0.0001 --stage test
    python -m recsys.compare artifacts/runs/A.json artifacts/runs/B.json
A name means "the latest run of that model at that stage" in artifacts/runs.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

RUNS_DIR = Path("artifacts/runs")


def load_run(ref: str, stage: str) -> dict:
    path = Path(ref)
    if not path.exists():
        matches = sorted(RUNS_DIR.glob(f"*_{stage}_{ref}.json"))
        if not matches:
            raise SystemExit(f"no {stage} run found for {ref!r} in {RUNS_DIR}")
        path = matches[-1]
    run = json.loads(path.read_text())
    if "per_user" not in run:
        raise SystemExit(f"{path} has no per-user scores; rerun it with the current recsys.evaluate")
    run["_path"] = str(path)
    return run


def paired_bootstrap(a: np.ndarray, b: np.ndarray, n: int = 2000, seed: int = 42) -> tuple[float, float, float]:
    diff = a - b
    rng = np.random.default_rng(seed)
    means = diff[rng.integers(0, len(diff), (n, len(diff)))].mean(axis=1)
    return float(diff.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def compare(run_a: dict, run_b: dict, n: int = 2000) -> dict:
    users = sorted(set(run_a["per_user"]) & set(run_b["per_user"]))
    if len(users) != len(run_a["per_user"]) or len(users) != len(run_b["per_user"]):
        raise SystemExit("the two runs scored different users; compare runs from the same stage")
    cols = run_a["per_user_columns"]
    A = np.array([run_a["per_user"][u] for u in users])
    B = np.array([run_b["per_user"][u] for u in users])
    return {c: paired_bootstrap(A[:, j], B[:, j], n) for j, c in enumerate(cols)}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--stage", choices=["val", "test"], default="test")
    p.add_argument("--n", type=int, default=2000, help="bootstrap resamples")
    args = p.parse_args()
    ra, rb = load_run(args.a, args.stage), load_run(args.b, args.stage)
    print(f"A = {ra['model']}  ({ra['_path']})\nB = {rb['model']}  ({rb['_path']})\n"
          f"users = {len(ra['per_user']):,}, resamples = {args.n}")
    for metric, (gap, lo, hi) in compare(ra, rb, args.n).items():
        verdict = "A better" if lo > 0 else "B better" if hi < 0 else "no clear difference"
        print(f"  {metric:<10} A−B {gap:+.4f}   95% CI [{lo:+.4f}, {hi:+.4f}]   {verdict}")


if __name__ == "__main__":
    main()
