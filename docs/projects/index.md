# Projects

Production systems can't be copied: their data and scale aren't public. What can be rebuilt is each **published method**, on public data. Each one is a self-contained project, judged on whether it reproduces the paper's *trend* (B beats A), not its exact numbers.

| Project | Paper | The "why" it teaches | Week | Status |
| --- | --- | --- | --- | --- |
| P1 | Amazon item-to-item collaborative filtering (Linden et al., 2003) | Why item-based CF scaled when user-based CF didn't | 1 | <span class="rc-ok">done</span> · [note](p1-item-to-item.md) |
| P2 | Matrix factorization / BPR (Netflix Prize era) | Why learned embeddings beat neighbourhood methods | 2 | <span class="rc-ok">done</span> · [note](p2-mf-bpr.md) |
| P3 | Deep Neural Networks for YouTube Recommendations (Covington et al., 2016) | Why recommenders split into stages | 3 | <span class="rc-neutral">planned</span> |
| P4 | Sampling-bias-corrected two-tower retrieval (Yi et al., Google, 2019) + FAISS | Why in-batch negatives are biased and how logQ fixes it | 4 | <span class="rc-neutral">planned</span> |
| P5 | Multi-task ranking with MMoE (Zhao et al., YouTube, 2019) | Why one objective isn't enough | 5 | <span class="rc-neutral">planned</span> |
| P6 | Diversity re-ranking with MMR / DPP (Wilhelm et al., YouTube, 2018) | Why the most accurate list isn't the best list | 5 | <span class="rc-neutral">planned</span> |

After P6 the stack is complete, and RecChaos starts breaking it.

Copy the [template](template.md) for each project write-up.
