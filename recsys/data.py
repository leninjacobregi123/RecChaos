"""Download and prepare Amazon Reviews 2023 interactions for RecChaos.

Usage:
    python -m recsys.data --category Video_Games            # download + build 5-core parquet
    python -m recsys.data --category Video_Games --stats    # print dataset stats only

Output: data/processed/<Category>_<k>core.parquet with columns
    user_id (str), item_id (str, parent_asin), ts (datetime64[ms, UTC]), rating (float32)
"""
from __future__ import annotations

import argparse
import gzip
import json
import urllib.request
from pathlib import Path

import pandas as pd

BASE_URL = "https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/raw"
DATA_DIR = Path("data")
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"


def review_url(category: str) -> str:
    return f"{BASE_URL}/review_categories/{category}.jsonl.gz"


def meta_url(category: str) -> str:
    return f"{BASE_URL}/meta_categories/meta_{category}.jsonl.gz"


def download(url: str, dest: Path) -> Path:
    """Download url to dest unless it already exists (delete the file to re-download)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        print(f"[skip] {dest} already exists")
        return dest
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"[download] {url}")
    with urllib.request.urlopen(url) as resp, open(tmp, "wb") as out:
        total = int(resp.headers.get("Content-Length", 0))
        done = 0
        while chunk := resp.read(1 << 20):
            out.write(chunk)
            done += len(chunk)
            if total:
                print(f"\r  {done / 1e6:,.0f} / {total / 1e6:,.0f} MB", end="", flush=True)
    print()
    tmp.rename(dest)
    return dest


def read_reviews(path: Path) -> pd.DataFrame:
    """Stream the gzipped JSONL and keep only what the recommender needs.

    The dataset docs name the time field both `timestamp` and `sort_timestamp`
    (unix milliseconds), so both are accepted.
    """
    users, items, times, ratings = [], [], [], []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            ts = r.get("timestamp", r.get("sort_timestamp"))
            if ts is None or not r.get("user_id") or not r.get("parent_asin"):
                continue
            users.append(r["user_id"])
            items.append(r["parent_asin"])
            times.append(int(ts))
            ratings.append(float(r.get("rating", 0.0)))
    df = pd.DataFrame({"user_id": users, "item_id": items, "ts": times, "rating": ratings})
    df["ts"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
    df["rating"] = df["rating"].astype("float32")
    return df


def dedupe(df: pd.DataFrame) -> pd.DataFrame:
    """Keep each user's first interaction with an item."""
    return df.sort_values("ts").drop_duplicates(["user_id", "item_id"], keep="first")


def k_core(df: pd.DataFrame, k: int = 5) -> pd.DataFrame:
    """Repeatedly drop users and items with fewer than k interactions until stable."""
    while True:
        n = len(df)
        u = df["user_id"].map(df["user_id"].value_counts())
        i = df["item_id"].map(df["item_id"].value_counts())
        df = df[(u >= k) & (i >= k)]
        if len(df) == n:
            return df.reset_index(drop=True)


def stats(df: pd.DataFrame) -> dict:
    """The numbers that go in the devlog and decide how the replay clock works."""
    n_users, n_items, n_inter = df["user_id"].nunique(), df["item_id"].nunique(), len(df)
    per_day = df.set_index("ts").resample("D").size()
    per_day = per_day[per_day > 0]
    item_counts = df["item_id"].value_counts()
    top1 = max(1, int(round(0.01 * n_items)))
    return {
        "users": n_users,
        "items": n_items,
        "interactions": n_inter,
        "density_pct": float(round(100 * n_inter / (n_users * n_items), 4)),
        "first_day": str(df["ts"].min().date()),
        "last_day": str(df["ts"].max().date()),
        "median_interactions_per_active_day": float(per_day.median()),
        "median_per_user": float(df["user_id"].value_counts().median()),
        "top1pct_items_share_pct": float(round(100 * item_counts.iloc[:top1].sum() / n_inter, 2)),
    }


def build(category: str, k: int = 5, with_meta: bool = True) -> Path:
    raw = download(review_url(category), RAW_DIR / f"{category}.jsonl.gz")
    if with_meta:
        download(meta_url(category), RAW_DIR / f"meta_{category}.jsonl.gz")
    print("[read] parsing reviews (this takes a few minutes for large categories)")
    df = read_reviews(raw)
    print(f"  raw interactions: {len(df):,}")
    df = k_core(dedupe(df), k)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out = PROCESSED_DIR / f"{category}_{k}core.parquet"
    df.to_parquet(out, index=False)
    print(f"[saved] {out}")
    for key, val in stats(df).items():
        print(f"  {key:<38} {val:,}" if isinstance(val, (int, float)) else f"  {key:<38} {val}")
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--category", default="Video_Games")
    p.add_argument("--k", type=int, default=5)
    p.add_argument("--no-meta", action="store_true", help="skip downloading item metadata")
    p.add_argument("--stats", action="store_true", help="only print stats of an existing parquet")
    a = p.parse_args()
    if a.stats:
        df = pd.read_parquet(PROCESSED_DIR / f"{a.category}_{a.k}core.parquet")
        for key, val in stats(df).items():
            print(f"{key:<38} {val}")
    else:
        build(a.category, a.k, with_meta=not a.no_meta)


if __name__ == "__main__":
    main()
