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
