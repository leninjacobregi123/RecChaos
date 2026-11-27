# RecChaos

**A fault-injection benchmark and reference RecSysOps stack for recommender systems.**

Recommender systems rarely crash. They fail *silently*: a stale index, a dropped retrieval source, skewed features, popularity collapse, or new items that never get shown. The system keeps serving results while quality drops. Monitoring tools exist, but there is no public, reproducible way to test which of these failures they actually catch.

RecChaos builds a working multi-stage recommender, breaks it on purpose in recommender-specific ways while recording exactly what broke, and scores how well different monitors detect and diagnose each failure.

## The four parts

| Part | Folder | What it does |
| --- | --- | --- |
| Reference recommender | `recsys/` | Two-tower retrieval + FAISS, item-to-item and trending sources, a multi-task ranker, a diversity re-ranker, served with FastAPI |
| Time replay | `replay/` | Replays a timestamped public dataset day by day, with daily retraining and per-stage telemetry |
| Fault injector | `faults/` | Injects 10 silent-failure types at 3 severities and writes a ground-truth log |
| Detectors + scorer | `detectors/`, `scorer/` | Statistical monitors, behavioural tests, an LLM judge and funnel attribution, scored against ground truth |

## Status

**Week 1: setting up.** Follow along in the [devlog](docs/devlog/index.md) and the [roadmap](docs/roadmap.md).

## Documentation

- [Architecture](docs/architecture.md)
- [Fault catalogue](docs/faults/index.md)
- [Decision records](docs/decisions/index.md)
- [Experiments](docs/experiments/index.md)

Build the docs site locally:

```bash
pip install -r requirements.txt
mkdocs serve
```

## Built in public

Weekly build episodes on YouTube, posts on LinkedIn and deep dives on Medium, all under the series *RecSysOps in Practice*.

## License

MIT, see [LICENSE](LICENSE).
