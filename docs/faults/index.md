# Fault catalogue (v1)

| # | Fault | Stage | What silently goes wrong |
| --- | --- | --- | --- |
| 1 | Stale ANN index | Retrieval | Index not rebuilt, new items unreachable |
| 2 | Source dropout | Retrieval | One candidate source returns nothing |
| 3 | Embedding version mismatch | Retrieval | Query and item towers from different model versions |
| 4 | Feature skew | Ranking | Serving features computed differently from training |
| 5 | Stale online features | Ranking | Feature store stops updating |
| 6 | Calibration drift | Ranking | Scores shift, thresholds misfire |
| 7 | Re-rank rule failure | Re-ranking | Diversity or business rule stops applying |
| 8 | Popularity collapse | End to end | Lists converge to the same head items |
| 9 | Cold-start starvation | End to end | New items never get exposure |
| 10 | Logging bug | Telemetry | Events dropped or duplicated, so metrics lie |

## Lifecycle

<span class="rc-ok">healthy</span> → <span class="rc-fault">injected</span> → <span class="rc-alert">detected</span> → <span class="rc-ok">resolved</span>

Each fault is injected at three severities (low, medium, high) and recorded in a ground-truth log: fault, stage, start, end, severity.

!!! info "Scoring"
    A detector is scored on whether it fires during the fault window, how long it takes, and whether it names the right stage.
