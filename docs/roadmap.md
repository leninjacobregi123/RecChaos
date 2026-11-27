# Roadmap (11 weeks, full-time): replicate, then break

**Weeks 1–5** rebuild the landmark recommender papers one by one. Together they become the reference stack.
**Weeks 6–11** replay that stack day by day, break it on purpose, and score the monitors.

| Week | Build goal | Gate |
| --- | --- | --- |
| 1 | Dataset, temporal split, evaluation harness, popularity baseline; **R1 Amazon item-to-item CF** | Item-to-item beats popularity on Recall@K |
| 2 | **R2 matrix factorization / BPR** | MF/BPR beats item-to-item, or the reason is written up |
| 3 | **R3 YouTube deep candidate generation + ranking** | Two-stage pipeline runs end to end |
| 4 | **R4 two-tower + logQ correction + FAISS** | Corrected beats uncorrected; index recall measured |
| 5 | **R5 MMoE ranker + R6 MMR/DPP re-ranker**; FastAPI serving | End-to-end request returns a list; p95 latency measured |
| 6 | Day-by-day replay, daily retraining, per-stage telemetry | 60 simulated days run cleanly |
| 7 | Fault injector + faults 1–5 | Each fault moves a metric at severe level |
| 8 | Faults 6–10, combined faults, ground-truth log; **v0.5** | v0.5 tagged and public |
| 9 | Statistical monitors + behavioural tests + scorer | First detection matrix |
| 10 | LLM judge + funnel attribution; repeat on MovieLens-20M | Full 4 × 10 matrix; findings hold or are explained |
| 11 | Paper draft, v1.0 release, final docs, novelty check | v1.0 public |

See [Replications](replications/index.md) for the six papers.

## Day 1 checklist

- [x] Repo created on GitHub and pushed
- [x] Docs site live on GitHub Pages
- [x] Theme pushed
- [ ] ADR-001 dataset decision accepted (category chosen)
- [ ] GitHub Projects board with Week 1 tasks
- [ ] LinkedIn launch post published and logged
- [ ] Data loader + exploration numbers
- [ ] Devlog Day 1 entry written
