import gzip
import json

import pandas as pd

from recsys.data import dedupe, k_core, read_reviews, stats


def _write(path, rows):
    with gzip.open(path, "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def test_read_accepts_both_timestamp_names(tmp_path):
    p = tmp_path / "r.jsonl.gz"
    _write(p, [
        {"user_id": "u1", "parent_asin": "i1", "timestamp": 1634275259292, "rating": 5},
        {"user_id": "u2", "parent_asin": "i1", "sort_timestamp": 1634275259292, "rating": 4},
        {"user_id": "", "parent_asin": "i2", "timestamp": 1, "rating": 1},
    ])
    df = read_reviews(p)
    assert len(df) == 2
    assert df["ts"].dt.year.eq(2021).all()


def test_kcore_and_dedupe():
    rows = [(f"u{u}", f"i{i}", u * 10 + i) for u in range(5) for i in range(5)]
    rows += [("lonely", "i0", 999), ("u0", "rare", 1000), ("u0", "i0", 2000)]
    df = pd.DataFrame(rows, columns=["user_id", "item_id", "ts"])
    df["ts"] = pd.to_datetime(df["ts"], unit="s", utc=True)
    out = k_core(dedupe(df), k=5)
    assert set(out["user_id"]) == {f"u{u}" for u in range(5)}
    assert set(out["item_id"]) == {f"i{i}" for i in range(5)}
    assert len(out) == 25
    s = stats(out)
    assert s["users"] == 5 and s["items"] == 5 and s["interactions"] == 25
