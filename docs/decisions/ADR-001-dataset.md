# ADR-001: Dataset

- **Status:** Proposed
- **Date:** 2026-11-27

## Context
RecChaos needs timestamped user–item interactions to replay day by day, item metadata for cold-start and content features, and a size that trains on one machine in hours, not days.

## Options
1. **Amazon Reviews 2023 (one category)**: timestamps, rich metadata, standard benchmark splits, size chosen by category
2. **MovieLens-25M**: clean and well known, but thin metadata and dated interactions
3. **MIND (news)**: strong for freshness faults, but short item lifetimes complicate the replay

## Decision
Amazon Reviews 2023, one category. **Category: Video_Games** (proposed; accept once the Day 1 stats confirm enough daily traffic for the replay).

## Consequences
- Timestamped interactions support the replay clock and daily retraining
- Metadata supports cold-start and item-to-item sources
- Results are comparable with published Amazon 2023 baselines
- Raw data stays out of git (`data/` is ignored); `python -m recsys.data` downloads and builds the 5-core parquet
