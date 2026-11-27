# Architecture

[![RecChaos system architecture](assets/architecture.png)](assets/architecture.png)

*Click the diagram to open it full size. Red dashed arrows show where each fault is injected; sky-blue arrows are the serving and telemetry flow; black arrows are evaluation.*

??? note "Text version"

    ```text
     public dataset ──► replay/ (day-by-day clock) ──► recsys/ (retrieve → rank → re-rank) ──► served lists
                                                            ▲                                    │
                                        faults/ (inject + ground-truth log)                     ▼
                                                                             telemetry (per stage, per day)
                                                                                             │
                                                                              detectors/ ──► scorer/ ──► report
    ```


| Stage | Component | Replicates |
| --- | --- | --- |
| Candidate sources | Item-to-item CF; MF/BPR; YouTube DNN candidate generation; two-tower with logQ correction + FAISS | R1–R4 |
| Ranking | YouTube DNN ranker, then MMoE multi-task ranker | R3, R5 |
| Re-ranking | MMR / DPP diversity + business rules | R6 |
| Serving | FastAPI, versioned index and model | Week 5 |
| Telemetry | Per-stage counts, score distributions, coverage, freshness | Week 6 |

Each design choice is recorded as an ADR in [Decisions](decisions/index.md).
