"""Popularity baselines: recommend what most people interacted with.

Every personalised model has to beat this. If it can't, it isn't learning anything useful.
"""
from __future__ import annotations

import pandas as pd


class Popularity:
    """Rank items by interaction count over the whole history, or only the last `window_days`."""

    def __init__(self, window_days: int | None = None):
        self.window_days = window_days
        self.name = "popularity" if window_days is None else f"recent_popularity_{window_days}d"

    def fit(self, history: pd.DataFrame) -> "Popularity":
        h = history
        if self.window_days is not None:
            h = h[h["ts"] >= h["ts"].max() - pd.Timedelta(days=self.window_days)]
        counts = h.groupby("item_id").size().reset_index(name="n")
        # sort by count, then item id so ties always break the same way (reproducible)
        self.ranking = counts.sort_values(["n", "item_id"], ascending=[False, True])["item_id"].tolist()
        self.seen = history.groupby("user_id")["item_id"].agg(set).to_dict()
        return self

    def recommend(self, users: list[str], k: int) -> dict[str, list[str]]:
        out = {}
        for u in users:
            seen = self.seen.get(u, set())
            recs = []
            for item in self.ranking:
                if item not in seen:
                    recs.append(item)
                    if len(recs) == k:
                        break
            out[u] = recs
        return out
