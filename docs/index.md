# RecChaos

A fault-injection benchmark and reference RecSysOps stack for recommender systems.

Recommenders rarely crash. They fail silently, and quality drops while the system keeps serving. RecChaos builds a working multi-stage recommender, breaks it on purpose in ten recommender-specific ways, records exactly what broke, and scores how well different monitors detect and diagnose each failure.

- **Reference recommender**: retrieval, ranking and re-ranking, served with FastAPI
- **Time replay**: a public dataset replayed day by day with daily retraining
- **Fault injector**: 10 silent-failure types at 3 severities, with a ground-truth log
- **Detectors and scorer**: four monitor families scored against ground truth

Start with the [architecture](architecture.md) and the [roadmap](roadmap.md), then follow the [devlog](devlog/index.md).
