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


| Stage | Component | v1 choice |
| --- | --- | --- |
| Candidate sources | Two-tower retrieval with logQ correction + FAISS; item-to-item co-occurrence; trending | to build |
| Ranking | Multi-task ranker (click / purchase heads) | to build |
| Re-ranking | Diversity (MMR) and business rules | to build |
| Serving | FastAPI, versioned index and model | to build |
| Telemetry | Per-stage counts, score distributions, coverage, freshness | to build |

Each design choice is recorded as an ADR in [Decisions](decisions/index.md).
