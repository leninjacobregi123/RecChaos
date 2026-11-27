"""Ranking metrics. Each function scores one user; `evaluate` averages over users.

recommended: the model's ranked list (best first)
relevant:    the set of items the user actually interacted with in the evaluation period
"""
from __future__ import annotations

import math
from collections.abc import Sequence


def recall_at_k(recommended: Sequence[str], relevant: set[str], k: int) -> float:
    """Share of the user's real items that appear in the top k.

    Example: the user bought 4 items, 1 of them is in our top 10 → Recall@10 = 1/4 = 0.25.
    """
    if not relevant:
        return 0.0
    hits = sum(1 for item in recommended[:k] if item in relevant)
    return hits / len(relevant)


def ndcg_at_k(recommended: Sequence[str], relevant: set[str], k: int) -> float:
    """Like recall, but a hit near the top counts more than a hit near the bottom.

    A hit at position p (1 = top) is worth 1 / log2(p + 1): position 1 → 1.0, position 2 → 0.63,
    position 10 → 0.29. The total is divided by the best possible total (all hits at the top),
    so the score is between 0 and 1.
    """
    if not relevant:
        return 0.0
    dcg = sum(1.0 / math.log2(pos + 2) for pos, item in enumerate(recommended[:k]) if item in relevant)
    ideal = sum(1.0 / math.log2(pos + 2) for pos in range(min(len(relevant), k)))
    return dcg / ideal
