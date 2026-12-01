<p align="center">
  <img src="docs/assets/logo.svg" width="72" alt="RecChaos logo">
</p>

<h1 align="center">RecChaos</h1>

<p align="center"><b>A fault-injection benchmark and reference RecSysOps stack for recommender systems.</b><br><i>Rebuild the recommenders that shaped the industry, then break them.</i></p>

<p align="center">
  <a href="https://leninjacobregi.me/RecChaos/"><img alt="Docs" src="https://img.shields.io/badge/docs-live-0EA5E9?style=flat-square"></a>
  <a href="https://github.com/leninjacobregi123/RecChaos/actions/workflows/docs.yml"><img alt="Docs build" src="https://img.shields.io/github/actions/workflow/status/leninjacobregi123/RecChaos/docs.yml?branch=main&style=flat-square&label=build"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-0A0E17?style=flat-square"></a>
</p>

<p align="center"><a href="https://leninjacobregi.me/RecChaos/"><b>Documentation</b></a> · <a href="https://leninjacobregi.me/RecChaos/roadmap/">Roadmap</a> · <a href="https://leninjacobregi.me/RecChaos/projects/">Projects</a> · <a href="https://leninjacobregi.me/RecChaos/devlog/">Devlog</a> · <a href="https://leninjacobregi.me/RecChaos/brand/">Brand</a></p>

---

Recommender systems rarely crash. They fail *silently*: a stale index, a dropped retrieval source, skewed features, popularity collapse, or new items that never get shown. The system keeps serving results while quality drops. Monitoring tools exist, but there is no public, reproducible way to test which of these failures they actually catch.

RecChaos builds a working multi-stage recommender, breaks it on purpose in recommender-specific ways while recording exactly what broke, and scores how well different monitors detect and diagnose each failure.

<p align="center"><img src="docs/assets/architecture.png" alt="RecChaos system architecture" width="900"></p>

## The four parts

| Part | Folder | What it does |
| --- | --- | --- |
| Reference recommender | `recsys/` | Built as six projects, each rebuilding a landmark paper: Amazon item-to-item CF, MF/BPR, YouTube DNN, two-tower with logQ correction + FAISS, MMoE ranking, MMR/DPP re-ranking. Served with FastAPI |
| Time replay | `replay/` | Replays a timestamped public dataset day by day, with daily retraining and per-stage telemetry |
| Fault injector | `faults/` | Injects 10 silent-failure types at 3 severities and writes a ground-truth log |
| Detectors + scorer | `detectors/`, `scorer/` | Statistical monitors, behavioural tests, an LLM judge and funnel attribution, scored against ground truth |

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m recsys.data --category Video_Games   # download + build the 5-core parquet
pytest
```

Raw and processed data land in `data/`, which is never committed.

## Status

**Week 2 of 11.** P1 (item-to-item CF) and P2 (matrix factorization with BPR) are rebuilt and tested. Under a time split, both lose to a 30-day popularity list ([EXP-001](docs/experiments/exp-001-week1-baselines.md), [EXP-002](docs/experiments/exp-002-week2-bpr.md)). Follow along in the [devlog](docs/devlog/index.md) and the [roadmap](docs/roadmap.md).

## Documentation

The full docs site is at **[leninjacobregi.me/RecChaos](https://leninjacobregi.me/RecChaos/)**.

- [Architecture](docs/architecture.md)
- [Projects](docs/projects/index.md)
- [Fault catalogue](docs/faults/index.md)
- [Decision records](docs/decisions/index.md)
- [Experiments](docs/experiments/index.md)

Build the docs site locally:

```bash
pip install -r requirements-docs.txt
mkdocs serve
```

## Built in public

Weekly build episodes on YouTube, posts on LinkedIn and deep dives on Medium, all under the series *RecSysOps in Practice*.

## License

MIT, see [LICENSE](LICENSE).
