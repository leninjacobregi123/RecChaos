# Day 1 (27 Nov 2026)

## Plan
- Create the repo, docs site and project board
- Decide the dataset (ADR-001)
- Write the public "why I'm building this" post

## Done
- Repo, docs site (leninjacobregi.me/RecChaos) and four-colour brand system
- Architecture diagram
- Six-project plan and 11-week roadmap
- Data loader `recsys/data.py`: download, dedupe, 5-core filter, stats; tests in `tests/test_data.py`
- Exploration notebook `notebooks/01_explore_dataset.ipynb`
- Downloaded Video_Games (814 MB) and built the 5-core parquet:

| Stat | Value |
| --- | --- |
| Raw interactions | 4,624,615 |
| Users (5-core) | 94,762 |
| Items (5-core) | 25,612 |
| Interactions (5-core) | 814,586 |
| Density | 0.0336% |
| Date range | 1999-10-22 → 2023-09-02 |
| Median interactions per active day | 55 |
| Median interactions per user | 6 |
| Share of interactions on the top 1% of items | 18.59% |


## Broke
-

## Learned
- The 5-core filter keeps only 18% of raw interactions (814k of 4.6M)
- Traffic is not flat: about 225 interactions per day in 2014–2016, about 118 per day in 2021–2022, and only about 32 per day in 2023. The replay window should sit in 2021–2022, not at the very end of the data
- Popularity is concentrated: the top 1% of items get 18.6% of interactions. That is the baseline popularity collapse (fault 8) will push against

## Next
- Download the chosen Amazon Reviews 2023 category and write the loader
- Popularity and item-to-item baselines
