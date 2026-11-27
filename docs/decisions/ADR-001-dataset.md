# ADR-001: Dataset

- **Status:** Accepted
- **Date:** 2026-11-27

## Context
RecChaos needs timestamped user–item interactions to replay day by day, item metadata for cold-start and content features, and a size that trains on one machine in hours, not days.

## Options
1. **Amazon Reviews 2023 (one category)**: timestamps, rich metadata, standard benchmark splits, size chosen by category
2. **MovieLens-25M**: clean and well known, but thin metadata and dated interactions
3. **MIND (news)**: strong for freshness faults, but short item lifetimes complicate the replay

## Decision
Amazon Reviews 2023, one category. **Category: Video_Games.** It has a steady stream of new releases, which suits the cold-start faults (fault 9). The Day 1 stats confirm enough daily traffic to retrain every day; the time windows are in [ADR-002](ADR-002-time-windows.md).

## Day 1 numbers (Video_Games, 5-core)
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

Median daily volume: about 118 interactions per day in 2021–2022, falling to about 32 in 2023.

## Consequences
- Timestamped interactions support the replay clock and daily retraining
- Metadata supports cold-start and item-to-item sources
- Results are comparable with published Amazon 2023 baselines
- Raw data stays out of git (`data/` is ignored); `python -m recsys.data` downloads and builds the 5-core parquet
