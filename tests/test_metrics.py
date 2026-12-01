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


def test_paired_bootstrap_detects_a_real_gap_and_not_a_fake_one():
    import numpy as np
    from recsys.compare import paired_bootstrap
    rng = np.random.default_rng(0)
    b = rng.random(500)
    gap, lo, hi = paired_bootstrap(b + 0.1, b)      # A is always exactly 0.1 better
    assert abs(gap - 0.1) < 1e-9 and lo > 0
    gap, lo, hi = paired_bootstrap(rng.random(500), rng.random(500))   # no real difference
    assert lo < 0 < hi
