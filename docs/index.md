---
hide:
  - navigation
  - toc
---

<div class="rc-hero" markdown>
<span class="rc-eyebrow">RecSysOps benchmark · v0 · in progress</span>

# RecChaos

<p class="rc-tagline">A fault-injection benchmark and reference RecSysOps stack for recommender systems. Break a working recommender on purpose, record exactly what broke, and measure which monitors notice.</p>

<p class="rc-tagline"><em>Rebuild the recommenders that shaped the industry, then break them.</em></p>

[Read the architecture](architecture.md){ .md-button .md-button--primary }
[Follow the devlog](devlog/index.md){ .md-button }
</div>

## Why it exists

Recommenders rarely crash. They **fail silently**: a stale index, a dropped retrieval source, skewed features, popularity collapse. The system keeps serving while quality drops. Monitoring tools exist, but there is no public, reproducible way to test which of these failures they actually catch.

<span class="rc-ok">healthy</span> → <span class="rc-fault">fault injected</span> → <span class="rc-alert">detected</span> → <span class="rc-ok">resolved</span>

## The four parts

<div class="grid cards rc-grid-2" markdown>

-   :material-layers-triple-outline:{ .lg .middle } **Reference recommender**

    ---

    Six landmark papers replicated step by step: item-to-item CF, MF/BPR, YouTube DNN, two-tower + FAISS, MMoE and MMR/DPP. Served with FastAPI.

    [:octicons-arrow-right-24: Replications](replications/index.md) · `recsys/`

-   :material-history:{ .lg .middle } **Time replay**

    ---

    A timestamped public dataset replayed day by day, with daily retraining and per-stage telemetry.

    `replay/`

-   :material-flash-alert-outline:{ .lg .middle } **Fault injector**

    ---

    Ten recommender-specific silent failures at three severities, each written to a ground-truth log.

    [:octicons-arrow-right-24: Fault catalogue](faults/index.md) · `faults/`

-   :material-radar:{ .lg .middle } **Detectors & scorer**

    ---

    Statistical monitors, behavioural tests, an LLM judge and funnel attribution, scored against ground truth.

    `detectors/` · `scorer/`

</div>

## Follow along

<div class="grid cards rc-grid-2" markdown>

-   :material-map-outline: **[Roadmap](roadmap.md)**: eleven weeks, replicate then break
-   :material-notebook-outline: **[Devlog](devlog/index.md)**: Plan / Done / Broke / Learned / Next, daily
-   :material-scale-balance: **[Decisions](decisions/index.md)**: every significant choice as an ADR
-   :material-chart-box-outline: **[Results](experiments/index.md)**: experiments and the v1 benchmark report

</div>
