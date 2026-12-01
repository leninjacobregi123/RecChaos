import pandas as pd

from recsys.baselines.popularity import Popularity
from recsys.models.item_to_item import ItemToItem


def _hist():
    # a and b are always bought together; c is the most popular item overall
    rows = [("u1", "a"), ("u1", "b"), ("u2", "a"), ("u2", "b"), ("u3", "c"), ("u4", "c"), ("u5", "c"), ("u6", "a")]
    df = pd.DataFrame(rows, columns=["user_id", "item_id"])
    df["ts"] = pd.Timestamp("2022-01-01", tz="UTC")
    return df


def test_popularity_ranks_and_excludes_seen():
    m = Popularity().fit(_hist())
    assert m.recommend(["u6"], 2)["u6"] == ["c", "b"]
    assert "c" not in m.recommend(["u3"], 3)["u3"]


def test_item_to_item_uses_co_occurrence():
    m = ItemToItem(neighbours=10).fit(_hist())
    # u6 has only "a"; its co-buy "b" must beat the more popular "c"
    assert m.recommend(["u6"], 2)["u6"] == ["b", "c"]
    # top-n pruning keeps at most n neighbours per item
    assert ItemToItem(neighbours=1).fit(_hist()).S.getnnz(axis=1).max() <= 1


def _taste_hist():
    # 30 users like c+d (the popular cluster), 10 users like a+b; user q has only a.
    rows = [(f"p{n}", x) for n in range(30) for x in ("c", "d")]
    rows += [(f"t{n}", x) for n in range(10) for x in ("a", "b")]
    rows += [("q", "a")]
    df = pd.DataFrame(rows, columns=["user_id", "item_id"])
    df["ts"] = pd.Timestamp("2022-01-01", tz="UTC")
    return df


def test_bpr_learns_taste_not_just_popularity():
    from recsys.models.bpr import BPR
    m = BPR(factors=8, epochs=300, lr=0.1, reg=1e-4, seed=0).fit(_taste_hist())
    recs = m.recommend(["q"], 1)["q"]
    assert recs == ["b"]                      # popularity alone would say c
    assert m.losses[-1] < m.losses[0]          # training reduced the BPR loss
    assert "a" not in m.recommend(["q"], 3)["q"]   # never re-recommends what q has
