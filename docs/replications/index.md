# Replications

Production systems can't be copied: their data and scale aren't public. What can be replicated is each **published method**, on public data. Each replication is judged on whether it reproduces the paper's *trend* (B beats A), not its exact numbers.

| Step | Paper | The "why" it teaches | Week | Status |
| --- | --- | --- | --- | --- |
| R1 | Amazon item-to-item collaborative filtering (Linden et al., 2003) | Why item-based CF scaled when user-based CF didn't | 1 | <span class="rc-ok">in progress</span> |
| R2 | Matrix factorization / BPR (Netflix Prize era) | Why learned embeddings beat neighbourhood methods | 2 | <span class="rc-neutral">planned</span> |
| R3 | Deep Neural Networks for YouTube Recommendations (Covington et al., 2016) | Why recommenders split into stages | 3 | <span class="rc-neutral">planned</span> |
| R4 | Sampling-bias-corrected two-tower retrieval (Yi et al., Google, 2019) + FAISS | Why in-batch negatives are biased and how logQ fixes it | 4 | <span class="rc-neutral">planned</span> |
| R5 | Multi-task ranking with MMoE (Zhao et al., YouTube, 2019) | Why one objective isn't enough | 5 | <span class="rc-neutral">planned</span> |
| R6 | Diversity re-ranking with MMR / DPP (Wilhelm et al., YouTube, 2018) | Why the most accurate list isn't the best list | 5 | <span class="rc-neutral">planned</span> |

After R6 the stack is complete, and RecChaos starts breaking it.

Copy the [template](template.md) for each replication note.
