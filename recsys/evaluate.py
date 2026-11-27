"""Evaluation harness: fit on the past, recommend, score on the future.

Protocol (ADR-002):
- validation: fit on train (< 2022-10-01), score Oct–Nov 2022. Used to pick settings.
- test:       fit on train + validation (< 2022-12-01), score Dec 2022. Reported once.

Usage:
    python -m recsys.evaluate --all                       # every Week 1 model, val + test
    python -m recsys.evaluate --model item_to_item --neighbours 50 --stage val
"""
from __future__ import annotations

import argparse
import json
import random
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from recsys.baselines.popularity import Popularity
from recsys.metrics import ndcg_at_k, recall_at_k
from recsys.models.item_to_item import ItemToItem
from recsys.split import DEFAULT_PATH, eval_targets, load, time_split

SEED = 42
KS = (10, 50)
RUNS_DIR = Path("artifacts/runs")


def seed_everything(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)


def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def stage_data(df: pd.DataFrame, stage: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    s = time_split(df)
    if stage == "val":
        return s.train, s.val
    if stage == "test":
        return pd.concat([s.train, s.val]), s.test
    raise ValueError(stage)


def evaluate(model, history: pd.DataFrame, period: pd.DataFrame) -> dict:
    targets = eval_targets(history, period)
    users = sorted(targets)
    t0 = time.perf_counter()
    model.fit(history)
    fit_s = time.perf_counter() - t0
    t0 = time.perf_counter()
    recs = model.recommend(users, max(KS))
    rec_s = time.perf_counter() - t0
    m = {f"recall@{k}": float(np.mean([recall_at_k(recs[u], targets[u], k) for u in users])) for k in KS}
    m["ndcg@10"] = float(np.mean([ndcg_at_k(recs[u], targets[u], 10) for u in users]))
    known = set(history["user_id"])
    return {
        "metrics": m,
        "users_scored": len(users),
        "users_in_period": int(period["user_id"].nunique()),
        "users_skipped_no_history": int((~period["user_id"].drop_duplicates().isin(known)).sum()),
        "rows_dropped_unseen_item": int((period["user_id"].isin(known) & ~period["item_id"].isin(set(history["item_id"]))).sum()),
        "fit_seconds": round(fit_s, 2),
        "recommend_seconds": round(rec_s, 2),
    }


def run(model, df: pd.DataFrame, stage: str, data_path: Path) -> dict:
    seed_everything()
    history, period = stage_data(df, stage)
    result = {
        "model": model.name,
        "stage": stage,
        "commit": git_commit(),
        "seed": SEED,
        "data": str(data_path),
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **evaluate(model, history, period),
    }
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    out = RUNS_DIR / f"{result['time'].replace(':', '')}_{stage}_{model.name}.json"
    out.write_text(json.dumps(result, indent=2))
    m = result["metrics"]
    print(f"{stage:<5} {model.name:<28} R@10 {m['recall@10']:.4f}  R@50 {m['recall@50']:.4f}  "
          f"NDCG@10 {m['ndcg@10']:.4f}  users {result['users_scored']:,}  fit {result['fit_seconds']}s")
    return result


def make(name: str, neighbours: int | None = 50, window: int = 30):
    if name == "popularity":
        return Popularity()
    if name == "recent_popularity":
        return Popularity(window_days=window)
    if name == "item_to_item":
        return ItemToItem(neighbours=neighbours)
    raise ValueError(name)


def run_all(df: pd.DataFrame, data_path: Path) -> None:
    """Tune on validation, then score each model's best setting on test once."""
    grid = {
        "popularity": [Popularity()],
        "recent_popularity": [Popularity(window_days=w) for w in (7, 30, 90)],
        "item_to_item": [ItemToItem(neighbours=n) for n in (10, 50, 200, None)],
    }
    print("== validation (fit < 2022-10-01, score Oct–Nov 2022)")
    best = {}
    for family, models in grid.items():
        results = [(run(m, df, "val", data_path), m) for m in models]
        best[family] = max(results, key=lambda r: r[0]["metrics"]["ndcg@10"])[1]
    print("== test (fit < 2022-12-01, score Dec 2022), best validation setting per family")
    for m in best.values():
        run(m, df, "test", data_path)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--all", action="store_true")
    p.add_argument("--model", choices=["popularity", "recent_popularity", "item_to_item"])
    p.add_argument("--neighbours", type=int, default=50, help="0 = keep all neighbours")
    p.add_argument("--window", type=int, default=30, help="days, for recent_popularity")
    p.add_argument("--stage", choices=["val", "test"], default="val")
    p.add_argument("--data", type=Path, default=DEFAULT_PATH)
    a = p.parse_args()
    df = load(a.data)
    if a.all:
        run_all(df, a.data)
    elif a.model:
        run(make(a.model, a.neighbours or None, a.window), df, a.stage, a.data)
    else:
        p.error("pass --all or --model")


if __name__ == "__main__":
    main()
