"""P2: matrix factorization trained with BPR (Rendle, Freudenthaler, Gantner & Schmidt-Thieme, 2009).

The idea in one line: give every user and every item a short list of numbers (an "embedding"),
and learn them so that a user's embedding points towards the items they chose.

Why this replaced neighbourhood methods (P1):
- Item-to-item can only connect two items if the same users touched both. Embeddings place
  items in a shared space, so two games can end up close even with few shared buyers.
- One user vector summarises a whole history; scoring is a single dot product.

How the learning works, step by step:
1. Score of user u for item i:   score(u, i) = P[u] · Q[i] + b[i]
   P[u] = user embedding, Q[i] = item embedding, b[i] = item bias (how popular i is overall).
2. We only see what users DID choose (implicit feedback), never what they disliked.
   BPR's trick: for a user u, an item i they chose should score higher than a random item j
   they didn't. So we train on triples (u, i, j).
3. Loss for one triple: -log(sigmoid(score(u, i) - score(u, j))).
   If i already beats j by a lot, the loss is near 0 and nothing changes.
   If j beats i, the loss is large and gradient descent pushes P[u] towards Q[i], away from Q[j].
4. Repeat for many random triples (stochastic gradient descent), with a small penalty
   (regularisation) that keeps the numbers from growing without limit.

Plain numpy, mini-batches of triples, fixed seed. The item bias is a common addition to the
paper's model; it lets the model learn popularity separately from taste.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from recsys.baselines.popularity import Popularity


class BPR:
    def __init__(self, factors: int = 64, epochs: int = 30, lr: float = 0.05, reg: float = 1e-4,
                 batch_size: int = 4096, seed: int = 42, verbose: bool = False):
        self.factors, self.epochs, self.lr, self.reg = factors, epochs, lr, reg
        self.batch_size, self.seed, self.verbose = batch_size, seed, verbose
        self.name = f"bpr_f{factors}_e{epochs}_lr{lr}_reg{reg}"

    def fit(self, history: pd.DataFrame, on_epoch=None) -> "BPR":
        """Train. on_epoch(epoch, model), if given, runs after every epoch (used to score checkpoints)."""
        rng = np.random.default_rng(self.seed)
        pairs = history[["user_id", "item_id"]].drop_duplicates()
        self.users = pd.Index(pairs["user_id"].unique())
        self.items = pd.Index(pairs["item_id"].unique())
        u = self.users.get_indexer(pairs["user_id"]).astype(np.int64)
        i = self.items.get_indexer(pairs["item_id"]).astype(np.int64)
        n_users, n_items = len(self.users), len(self.items)

        # Sorted keys of every (user, item) pair the user has: lets us check "did u choose j?" fast.
        self._keys = np.sort(u * n_items + i)

        scale = 0.1 / np.sqrt(self.factors)
        P = rng.normal(0, scale, (n_users, self.factors)).astype(np.float32)
        Q = rng.normal(0, scale, (n_items, self.factors)).astype(np.float32)
        b = np.zeros(n_items, dtype=np.float32)
        # The arrays are updated in place, so the model can recommend at any point during training.
        self.P, self.Q, self.b = P, Q, b
        self._seen = pd.Series(i).groupby(u).apply(np.asarray).to_dict()
        self.backfill = Popularity().fit(history)   # for users the model has never seen

        self.losses = []
        for epoch in range(self.epochs):
            order = rng.permutation(len(u))
            total = 0.0
            for start in range(0, len(order), self.batch_size):
                idx = order[start:start + self.batch_size]
                bu, bi = u[idx], i[idx]
                bj = self._sample_negatives(bu, rng, n_items)

                pu, qi, qj = P[bu], Q[bi], Q[bj]
                x = np.einsum("bf,bf->b", pu, qi - qj) + b[bi] - b[bj]   # score(u,i) - score(u,j)
                g = 1.0 / (1.0 + np.exp(x))                               # sigmoid(-x): how wrong we are
                total += float(np.logaddexp(0, -x).sum())                 # -log(sigmoid(x)), the BPR loss

                gu = g[:, None] * (qi - qj) - self.reg * pu
                gi = g[:, None] * pu - self.reg * qi
                gj = -g[:, None] * pu - self.reg * qj
                np.add.at(P, bu, self.lr * gu)       # add.at: a user/item can appear twice in a batch
                np.add.at(Q, bi, self.lr * gi)
                np.add.at(Q, bj, self.lr * gj)
                np.add.at(b, bi, self.lr * (g - self.reg * b[bi]))
                np.add.at(b, bj, self.lr * (-g - self.reg * b[bj]))
            self.losses.append(total / len(u))
            if self.verbose:
                print(f"  epoch {epoch + 1:>3}  loss {self.losses[-1]:.4f}")
            if on_epoch:
                on_epoch(epoch + 1, self)
        return self

    def _sample_negatives(self, bu: np.ndarray, rng: np.random.Generator, n_items: int) -> np.ndarray:
        """Uniform random items, re-drawn while the user already has them (as in the paper)."""
        bj = rng.integers(0, n_items, len(bu))
        for _ in range(10):
            keys = bu * n_items + bj
            pos = np.searchsorted(self._keys, keys)
            hit = (pos < len(self._keys)) & (self._keys[np.minimum(pos, len(self._keys) - 1)] == keys)
            if not hit.any():
                break
            bj[hit] = rng.integers(0, n_items, int(hit.sum()))
        return bj

    def recommend(self, users: list[str], k: int, batch: int = 1024) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        idx = self.users.get_indexer(users)
        for s in range(0, len(users), batch):
            bu, bi = np.asarray(users[s:s + batch]), idx[s:s + batch]
            known = bi >= 0
            if known.any():
                scores = self.P[bi[known]] @ self.Q.T + self.b
                for row, ui in enumerate(bi[known]):
                    scores[row, self._seen[ui]] = -np.inf   # never recommend what they already have
                top = np.argpartition(-scores, k, axis=1)[:, :k]
                for row, u in enumerate(bu[known]):
                    cand = top[row][np.argsort(-scores[row, top[row]], kind="stable")]
                    out[u] = [self.items[c] for c in cand]
            for u in bu[~known]:
                out[u] = self.backfill.recommend([u], k)[u]
        return out
