"""Time-based split from ADR-002 (docs/decisions/ADR-002-time-windows.md).

Splitting by time, not at random, means every model is trained only on the past and
scored on what users did next, the way a deployed recommender is.

    train       ts <  2022-10-01
    validation  2022-10-01 <= ts < 2022-12-01
    test        2022-12-01 <= ts < 2023-01-01
    (2023 onward is excluded: the data thins out)
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

TRAIN_END = pd.Timestamp("2022-10-01", tz="UTC")
VAL_END = pd.Timestamp("2022-12-01", tz="UTC")
TEST_END = pd.Timestamp("2023-01-01", tz="UTC")

# Replay windows (used from Week 6)
WARMUP_END = pd.Timestamp("2021-01-01", tz="UTC")
REPLAY_END = TEST_END

DEFAULT_PATH = Path("data/processed/Video_Games_5core.parquet")


@dataclass
class Split:
    train: pd.DataFrame
    val: pd.DataFrame
    test: pd.DataFrame


def load(path: Path = DEFAULT_PATH) -> pd.DataFrame:
    return pd.read_parquet(path)


def time_split(df: pd.DataFrame) -> Split:
    return Split(
        train=df[df["ts"] < TRAIN_END],
        val=df[(df["ts"] >= TRAIN_END) & (df["ts"] < VAL_END)],
        test=df[(df["ts"] >= VAL_END) & (df["ts"] < TEST_END)],
    )


def eval_targets(history: pd.DataFrame, period: pd.DataFrame) -> dict[str, set[str]]:
    """What each user actually interacted with in `period`: the answers we score against.

    Two filters, both because a model that only learns from `history` cannot do anything else:
    - users with no interactions in `history` are skipped (no history = nothing to personalise from)
    - items never seen in `history` are dropped (no model here can recommend an item it never saw)
    Both groups are counted and reported by `evaluate`, so nothing disappears silently.
    """
    known_users = set(history["user_id"])
    known_items = set(history["item_id"])
    p = period[period["user_id"].isin(known_users) & period["item_id"].isin(known_items)]
    return {u: set(items) for u, items in p.groupby("user_id")["item_id"]}
