"""Evaluation harness: fit on the past, recommend, score on the future.

Protocol (ADR-002):
- validation: fit on train (< 2022-10-01), score Oct–Nov 2022. Used to pick settings.
- test:       fit on train + validation (< 2022-12-01), score Dec 2022. Reported once.

Usage:
    python -m recsys.evaluate --all                       # every model family, val + test
    python -m recsys.evaluate --all --only bpr            # one family (Week 2: P2)
    python -m recsys.evaluate --model item_to_item --neighbours 50 --stage val
    python -m recsys.evaluate --model bpr --factors 64 --epochs 30 --stage val

Each run writes artifacts/runs/<time>_<stage>_<model>.json with the averages and per-user
scores; recsys.compare uses the per-user scores for paired bootstrap confidence intervals.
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
from recsys.models.bpr import BPR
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
    per_user = {u: [recall_at_k(recs[u], targets[u], 10), recall_at_k(recs[u], targets[u], 50),
                    ndcg_at_k(recs[u], targets[u], 10)] for u in users}
    cols = np.array(list(per_user.values()))
    m = {"recall@10": float(cols[:, 0].mean()), "recall@50": float(cols[:, 1].mean()), "ndcg@10": float(cols[:, 2].mean())}
    known = set(history["user_id"])
    return {
        "metrics": m,
        "users_scored": len(users),
        "users_in_period": int(period["user_id"].nunique()),
        "users_skipped_no_history": int((~period["user_id"].drop_duplicates().isin(known)).sum()),
        "rows_dropped_unseen_item": int((period["user_id"].isin(known) & ~period["item_id"].isin(set(history["item_id"]))).sum()),
        "fit_seconds": round(fit_s, 2),
        "recommend_seconds": round(rec_s, 2),
        "per_user_columns": ["recall@10", "recall@50", "ndcg@10"],
        "per_user": per_user,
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


def make(name: str, neighbours: int | None = 50, window: int = 30, **bpr_args):
    if name == "popularity":
        return Popularity()
    if name == "recent_popularity":
        return Popularity(window_days=window)
    if name == "item_to_item":
        return ItemToItem(neighbours=neighbours)
    if name == "bpr":
        return BPR(**bpr_args)
    raise ValueError(name)


BPR_CHECKPOINTS = (25, 50, 100, 150, 200)


def tune_bpr(df: pd.DataFrame, configs: list[dict], checkpoints: tuple[int, ...] = BPR_CHECKPOINTS) -> BPR:
    """Train each BPR setting once for max(BPR_CHECKPOINTS) epochs, scoring validation at each
    checkpoint (early stopping on validation). Returns the best setting, with its epoch count."""
    history, period = stage_data(df, "val")
    targets = eval_targets(history, period)
    users = sorted(targets)
    table = []
    for cfg in configs:
        def score(epoch, model, cfg=cfg):
            if epoch in checkpoints:
                recs = model.recommend(users, max(KS))
                ndcg = float(np.mean([ndcg_at_k(recs[u], targets[u], 10) for u in users]))
                r10 = float(np.mean([recall_at_k(recs[u], targets[u], 10) for u in users]))
                table.append({**cfg, "epochs": epoch, "ndcg@10": ndcg, "recall@10": r10, "loss": model.losses[-1]})
                print(f"  bpr f{cfg['factors']} reg{cfg['reg']} epoch {epoch:>3}: NDCG@10 {ndcg:.4f}  R@10 {r10:.4f}  loss {model.losses[-1]:.3f}")
        seed_everything()
        BPR(**cfg, epochs=max(checkpoints)).fit(history, on_epoch=score)
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds").replace(":", "")
    (RUNS_DIR / f"{stamp}_val_bpr_tuning.json").write_text(json.dumps(
        {"commit": git_commit(), "seed": SEED, "checkpoints": list(checkpoints), "table": table}, indent=2))
    best = max(table, key=lambda r: r["ndcg@10"])
    print(f"  best: factors {best['factors']}, reg {best['reg']}, epochs {best['epochs']} (NDCG@10 {best['ndcg@10']:.4f})")
    return BPR(factors=best["factors"], reg=best["reg"], epochs=best["epochs"])


def run_all(df: pd.DataFrame, data_path: Path, only: list[str] | None = None,
            bpr_grid: list[dict] | None = None, checkpoints: tuple[int, ...] = BPR_CHECKPOINTS) -> None:
    """Tune on validation, then score each model's best setting on test once."""
    grid = {
        "popularity": [Popularity()],
        "recent_popularity": [Popularity(window_days=w) for w in (7, 30, 90)],
        "item_to_item": [ItemToItem(neighbours=n) for n in (10, 50, 200, None)],
        "bpr": None,   # tuned with early stopping, see tune_bpr
    }
    if only:
        grid = {k: v for k, v in grid.items() if k in only}
    print("== validation (fit < 2022-10-01, score Oct–Nov 2022)")
    best = {}
    for family, models in grid.items():
        if family == "bpr":
            grid_cfgs = bpr_grid or [dict(factors=f, reg=r) for f in (32, 64, 128) for r in (1e-4, 1e-3)]
            models = [tune_bpr(df, grid_cfgs, checkpoints)]
        results = [(run(m, df, "val", data_path), m) for m in models]
        best[family] = max(results, key=lambda r: r[0]["metrics"]["ndcg@10"])[1]
    print("== test (fit < 2022-12-01, score Dec 2022), best validation setting per family")
    for m in best.values():
        run(m, df, "test", data_path)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--all", action="store_true")
    p.add_argument("--only", nargs="+", help="with --all: run just these families")
    p.add_argument("--bpr-grid", help="with --all: BPR settings to tune, e.g. 64:0.001,128:0.001 (factors:reg)")
    p.add_argument("--checkpoints", help="with --all: epochs to score BPR at, e.g. 200,300,400")
    p.add_argument("--model", choices=["popularity", "recent_popularity", "item_to_item", "bpr"])
    p.add_argument("--factors", type=int, default=64, help="bpr: embedding size")
    p.add_argument("--epochs", type=int, default=30, help="bpr: passes over the data")
    p.add_argument("--lr", type=float, default=0.05, help="bpr: learning rate")
    p.add_argument("--reg", type=float, default=1e-4, help="bpr: regularisation")
    p.add_argument("--neighbours", type=int, default=50, help="0 = keep all neighbours")
    p.add_argument("--window", type=int, default=30, help="days, for recent_popularity")
    p.add_argument("--stage", choices=["val", "test"], default="val")
    p.add_argument("--data", type=Path, default=DEFAULT_PATH)
    a = p.parse_args()
    df = load(a.data)
    if a.all:
        grid = [dict(factors=int(f), reg=float(r)) for f, r in (c.split(":") for c in a.bpr_grid.split(","))] if a.bpr_grid else None
        cps = tuple(int(x) for x in a.checkpoints.split(",")) if a.checkpoints else BPR_CHECKPOINTS
        run_all(df, a.data, a.only, grid, cps)
    elif a.model:
        bpr_args = dict(factors=a.factors, epochs=a.epochs, lr=a.lr, reg=a.reg) if a.model == "bpr" else {}
        run(make(a.model, a.neighbours or None, a.window, **bpr_args), df, a.stage, a.data)
    else:
        p.error("pass --all or --model")


if __name__ == "__main__":
    main()
