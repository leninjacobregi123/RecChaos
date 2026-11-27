"""P1: Amazon item-to-item collaborative filtering (Linden, Smith & York, 2003).

The idea in one line: "people who bought this also bought that".

1. Build a users × items matrix X with a 1 where the user interacted with the item.
2. Two items are similar if the same users interacted with both. Cosine similarity:
       sim(i, j) = (users who had both i and j) / sqrt(users who had i × users who had j)
   The square root stops very popular items from looking similar to everything.
   All co-occurrence counts at once: C = Xᵀ X (an items × items matrix).
3. Keep only each item's top-N most similar items (the paper precomputes this table offline;
   that is why item-to-item scaled when user-to-user didn't: items change slowly, users don't).
4. To recommend for a user: add up the similarity rows of every item in their history,
   remove what they already have, take the top k.

Kept sparse (scipy) so 25k × 25k fits easily in memory.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import scipy.sparse as sp

from recsys.baselines.popularity import Popularity


class ItemToItem:
    def __init__(self, neighbours: int | None = 50, batch_size: int = 512):
        self.neighbours = neighbours
        self.batch_size = batch_size
        self.name = f"item_to_item_n{neighbours or 'all'}"

    def fit(self, history: pd.DataFrame) -> "ItemToItem":
        self.users = pd.Index(history["user_id"].unique())
        self.items = pd.Index(history["item_id"].unique())
        rows = self.users.get_indexer(history["user_id"])
        cols = self.items.get_indexer(history["item_id"])
        X = sp.csr_matrix((np.ones(len(rows), dtype=np.float32), (rows, cols)),
                          shape=(len(self.users), len(self.items)))
        X.data[:] = 1.0  # binary: duplicates (if any) count once
        self.X = X

        C = (X.T @ X).tocsr()          # C[i, j] = users who had both i and j
        C.setdiag(0)                     # an item is not its own neighbour
        C.eliminate_zeros()
        n = np.asarray(X.sum(axis=0)).ravel()   # users per item
        inv = 1.0 / np.sqrt(n)
        S = sp.diags(inv) @ C @ sp.diags(inv)    # cosine similarity
        self.S = self._top_n(S.tocsr(), self.neighbours) if self.neighbours else S.tocsr()

        # Fallback when a user's neighbours give fewer than k items
        self.backfill = Popularity().fit(history)
        return self

    @staticmethod
    def _top_n(S: sp.csr_matrix, n: int) -> sp.csr_matrix:
        """Keep the n largest values in each row (each item's n most similar items)."""
        indptr, indices, data = [0], [], []
        for r in range(S.shape[0]):
            start, end = S.indptr[r], S.indptr[r + 1]
            vals, idx = S.data[start:end], S.indices[start:end]
            if len(vals) > n:
                keep = np.argpartition(-vals, n)[:n]
                vals, idx = vals[keep], idx[keep]
            indices.extend(idx)
            data.extend(vals)
            indptr.append(len(indices))
        return sp.csr_matrix((np.array(data, dtype=np.float32), np.array(indices), np.array(indptr)), shape=S.shape)

    def recommend(self, users: list[str], k: int) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        idx = self.users.get_indexer(users)
        for b in range(0, len(users), self.batch_size):
            bu, bi = users[b:b + self.batch_size], idx[b:b + self.batch_size]
            Xu = self.X[bi]
            scores = (Xu @ self.S).toarray()
            scores[Xu.nonzero()] = -np.inf          # never recommend what they already have
            top = np.argpartition(-scores, k, axis=1)[:, :k]
            for row, u in enumerate(bu):
                cand = top[row]
                cand = cand[np.argsort(-scores[row, cand], kind="stable")]
                recs = [self.items[c] for c in cand if scores[row, c] > 0]
                if len(recs) < k:  # not enough neighbours: fill the rest with popular items
                    have = set(recs)
                    recs += [i for i in self.backfill.recommend([u], k + len(recs))[u] if i not in have][: k - len(recs)]
                out[u] = recs
        return out
