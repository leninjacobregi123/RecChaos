import math

from recsys.metrics import ndcg_at_k, recall_at_k


def test_recall():
    assert recall_at_k(["a", "b", "c"], {"a", "x", "y", "z"}, 3) == 0.25
    assert recall_at_k(["a", "b", "c"], {"c"}, 2) == 0.0
    assert recall_at_k(["a"], set(), 10) == 0.0


def test_ndcg():
    assert ndcg_at_k(["a", "b"], {"a"}, 10) == 1.0  # hit at the top = perfect
    assert math.isclose(ndcg_at_k(["x", "a"], {"a"}, 10), 1 / math.log2(3))  # hit at position 2
    # two relevant, one hit at position 1: dcg 1, ideal 1 + 1/log2(3)
    assert math.isclose(ndcg_at_k(["a", "x"], {"a", "b"}, 10), 1 / (1 + 1 / math.log2(3)))
