# Roadmap (9 weeks, full-time)

| Week | Goal | Build gate |
| --- | --- | --- |
| 1 | Repo, docs site, dataset chosen and loaded, baselines (popularity, item-to-item) | Baseline Recall@K reported |
| 2 | Two-tower retrieval + FAISS index | Beats baselines on Recall@K |
| 3 | Ranker + re-ranker, FastAPI serving | End-to-end request returns a list |
| 4 | Time replay with daily retraining and telemetry | 30 replayed days of telemetry |
| 5 | Fault injector, first 5 faults, ground-truth log | Each fault visibly changes metrics |
| 6 | Remaining 5 faults, 3 severities | 10 × 3 scenarios run |
| 7 | Detectors: statistical, behavioural, LLM judge, funnel attribution | All four emit alerts |
| 8 | Scorer: detection, time-to-detect, diagnosis accuracy | Benchmark table produced |
| 9 | Report, paper-style write-up, release v1.0 | Public release |

## Day 1 checklist

- [ ] Repo created on GitHub and pushed
- [ ] Docs site live on GitHub Pages
- [ ] ADR-001 dataset decision filled in (category chosen)
- [ ] GitHub Projects board with Week 1 tasks
- [ ] Devlog Day 1 entry written
- [ ] First LinkedIn post: "I'm building RecChaos in public"
