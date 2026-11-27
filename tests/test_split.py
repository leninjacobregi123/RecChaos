import pandas as pd

from recsys.split import TEST_END, TRAIN_END, VAL_END, eval_targets, time_split


def _df(rows):
    df = pd.DataFrame(rows, columns=["user_id", "item_id", "ts"])
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    return df


def test_split_boundaries_and_no_leakage():
    df = _df([
        ("u", "a", "2022-09-30 23:59"), ("u", "b", "2022-10-01 00:00"),
        ("u", "c", "2022-11-30 23:59"), ("u", "d", "2022-12-01 00:00"),
        ("u", "e", "2022-12-31 23:59"), ("u", "f", "2023-01-01 00:00"),
    ])
    s = time_split(df)
    assert list(s.train["item_id"]) == ["a"]
    assert list(s.val["item_id"]) == ["b", "c"]
    assert list(s.test["item_id"]) == ["d", "e"]  # 2023 excluded
    assert s.train["ts"].max() < TRAIN_END <= s.val["ts"].min()
    assert s.val["ts"].max() < VAL_END <= s.test["ts"].min()
    assert s.test["ts"].max() < TEST_END


def test_eval_targets_drop_unknown_users_and_items():
    history = _df([("u1", "a", "2022-01-01"), ("u2", "b", "2022-01-01")])
    period = _df([("u1", "b", "2022-12-05"), ("u1", "new_item", "2022-12-05"), ("new_user", "a", "2022-12-05")])
    assert eval_targets(history, period) == {"u1": {"b"}}
