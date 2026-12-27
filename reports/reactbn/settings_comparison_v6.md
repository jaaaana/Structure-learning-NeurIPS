# ReActBN Settings Comparison (v6)

> **No LLM has been run yet. Every number below comes from LLM-free stand-ins, so none of it is a ReActBN result.**

ReActBN (arXiv 2511.00574) improves a graph one edge at a time: the ten add/remove/flip moves with the best BIC change are offered, and an LLM picks one or stops. It uses the PC main model's variables and rows.

- `greedy`: start graph empty, top-10 moves, at most 20 steps, tabu length 100, seed 0.
- `random`: start graph empty, top-10 moves, at most 20 steps, tabu length 100, seed 0.

## Summary

Mean ± standard deviation over runs.

| policy | data | constraints | runs | start BIC | final BIC | edges | moves | same as greedy | SHD to PC | NHD to PC | shared with PC | violations |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| greedy | discretized | main | 5 | -1121.7 ± 0.0 | -1003.7 ± 0.0 | 4.0 ± 0.0 | 4.0 ± 0.0 | 100% | 5.0 ± 0.0 | 0.082 ± 0.000 | 3.0 ± 0.0 | 0.0 ± 0.0 |
| greedy | discretized | temporal | 5 | -1121.7 ± 0.0 | -1003.7 ± 0.0 | 4.0 ± 0.0 | 4.0 ± 0.0 | 100% | 5.0 ± 0.0 | 0.082 ± 0.000 | 3.0 ± 0.0 | 0.0 ± 0.0 |
| greedy | discretized | none | 5 | -1121.7 ± 0.0 | -1003.1 ± 0.5 | 4.0 ± 0.0 | 4.0 ± 0.0 | 100% | 4.4 ± 0.5 | 0.106 ± 0.020 | 2.4 ± 0.5 | 1.2 ± 0.4 |
| greedy | continuous | main | 5 | 516.0 ± 0.0 | 741.4 ± 0.0 | 10.0 ± 0.0 | 10.0 ± 0.0 | 100% | 7.0 ± 0.0 | 0.122 ± 0.000 | 5.0 ± 0.0 | 0.0 ± 0.0 |
| greedy | continuous | temporal | 5 | 516.0 ± 0.0 | 799.8 ± 0.0 | 13.0 ± 0.0 | 13.4 ± 0.5 | 100% | 14.0 ± 0.0 | 0.225 ± 0.000 | 4.0 ± 0.0 | 0.0 ± 0.0 |
| greedy | continuous | none | 5 | 516.0 ± 0.0 | 799.0 ± 1.3 | 11.8 ± 0.4 | 16.2 ± 1.0 | 100% | 11.8 ± 0.4 | 0.257 ± 0.075 | 2.6 ± 1.7 | 4.2 ± 1.9 |
| random | discretized | main | 5 | -1121.7 ± 0.0 | -1104.4 ± 30.4 | 2.4 ± 1.2 | 2.4 ± 1.2 | 12% | 6.0 ± 1.3 | 0.122 ± 0.026 | 1.2 ± 0.7 | 0.0 ± 0.0 |
| random | discretized | temporal | 5 | -1121.7 ± 0.0 | -1085.3 ± 35.7 | 3.0 ± 2.4 | 6.2 ± 7.3 | 14% | 6.2 ± 1.2 | 0.110 ± 0.024 | 1.8 ± 1.7 | 0.0 ± 0.0 |
| random | discretized | none | 5 | -1121.7 ± 0.0 | -1056.1 ± 25.6 | 4.6 ± 2.9 | 7.4 ± 7.0 | 20% | 7.0 ± 2.0 | 0.143 ± 0.045 | 1.8 ± 1.2 | 1.2 ± 1.5 |
| random | continuous | main | 5 | 516.0 ± 0.0 | 568.7 ± 58.3 | 2.4 ± 1.2 | 2.4 ± 1.2 | 12% | 6.4 ± 1.7 | 0.122 ± 0.037 | 1.2 ± 1.0 | 0.0 ± 0.0 |
| random | continuous | temporal | 5 | 516.0 ± 0.0 | 615.5 ± 97.2 | 4.2 ± 3.7 | 6.0 ± 6.9 | 14% | 6.2 ± 0.4 | 0.118 ± 0.008 | 2.2 ± 1.9 | 0.0 ± 0.0 |
| random | continuous | none | 5 | 516.0 ± 0.0 | 668.3 ± 67.2 | 6.0 ± 4.6 | 8.6 ± 7.8 | 9% | 8.2 ± 2.6 | 0.188 ± 0.061 | 1.4 ± 1.0 | 2.2 ± 2.1 |

## How to read this

- **`greedy` and `random` are not ReActBN.** They run the same search with the LLM replaced: `greedy` always takes the best BIC move (plain hill climbing), `random` picks among the candidates by chance. `greedy` is the baseline an LLM run has to differ from for the LLM to have added anything.
- **There is no true graph for this dataset**, so SHD and NHD cannot measure accuracy here. They are distances to the PC main graph (`final_graph*.json`) and measure agreement between two methods. SHD compares CPDAGs and counts a reversal once; NHD is the share of the directed adjacency matrix that differs.
- **`main`** allows only earlier tier -> later tier, like the PC main model. **`temporal`** also allows same-tier edges, like PC's `sensitivity_relaxed_tiers`. **`none`** is unconstrained; `violations` counts edges that point back in time. In `main`, every direction comes from the constraints, not from the data or the LLM.
- BIC values can be compared within a representation, not between them (multinomial vs. linear-Gaussian).
- The spread over runs shows how much the policy varies on the same rows. It is not sampling uncertainty; PC's topic-block bootstrap is what measures that.
- BIC treats the (topic, year) rows as independent, which they are not, so it overstates the evidence for every edge, as PC's tests do.
- Edges touching `modularity_t1` are marked `size`: Step 1 found it is confounded with topic size.

## Edges found

### greedy / discretized / main

| edge | runs | in PC main graph | flag |
|---|---|---|---|
| `topic_share_t1` -> `topic_share_t` | 5/5 | yes |  |
| `year` -> `connectivity_t1` | 5/5 | yes |  |
| `year` -> `log1p_median_c2` | 5/5 | yes |  |
| `year` -> `topic_share_t1` | 5/5 | no |  |

In the PC main graph but never found here: `year` -> `cross_topic_rate_t1`, `cross_topic_rate_t1` -> `log1p_median_c2`, `year` -> `topic_share_t`.

### greedy / discretized / temporal

| edge | runs | in PC main graph | flag |
|---|---|---|---|
| `topic_share_t1` -> `topic_share_t` | 5/5 | yes |  |
| `year` -> `connectivity_t1` | 5/5 | yes |  |
| `year` -> `log1p_median_c2` | 5/5 | yes |  |
| `year` -> `topic_share_t1` | 5/5 | no |  |

In the PC main graph but never found here: `year` -> `cross_topic_rate_t1`, `cross_topic_rate_t1` -> `log1p_median_c2`, `year` -> `topic_share_t`.

### greedy / discretized / none

| edge | runs | in PC main graph | flag |
|---|---|---|---|
| `year` -> `log1p_median_c2` | 5/5 | yes |  |
| `connectivity_t1` -> `year` | 3/5 | reversed |  |
| `topic_share_t1` -> `topic_share_t` | 3/5 | yes |  |
| `topic_share_t` -> `topic_share_t1` | 2/5 | reversed |  |
| `year` -> `connectivity_t1` | 2/5 | yes |  |
| `year` -> `topic_share_t` | 2/5 | yes |  |
| `year` -> `topic_share_t1` | 2/5 | no |  |
| `topic_share_t` -> `year` | 1/5 | reversed |  |

In the PC main graph but never found here: `year` -> `cross_topic_rate_t1`, `cross_topic_rate_t1` -> `log1p_median_c2`.

### greedy / continuous / main

| edge | runs | in PC main graph | flag |
|---|---|---|---|
| `connectivity_t1` -> `log1p_median_c2` | 5/5 | no |  |
| `connectivity_t1` -> `topic_share_t` | 5/5 | no |  |
| `modularity_t1` -> `log1p_median_c2` | 5/5 | no | size |
| `topic_share_t1` -> `log1p_median_c2` | 5/5 | no |  |
| `topic_share_t1` -> `topic_share_t` | 5/5 | yes |  |
| `year` -> `connectivity_t1` | 5/5 | yes |  |
| `year` -> `cross_topic_rate_t1` | 5/5 | yes |  |
| `year` -> `log1p_median_c2` | 5/5 | yes |  |
| `year` -> `topic_share_t` | 5/5 | yes |  |
| `year` -> `topic_share_t1` | 5/5 | no |  |

In the PC main graph but never found here: `cross_topic_rate_t1` -> `log1p_median_c2`.

### greedy / continuous / temporal

| edge | runs | in PC main graph | flag |
|---|---|---|---|
| `connectivity_t1` -> `cross_topic_rate_t1` | 5/5 | no |  |
| `connectivity_t1` -> `log1p_median_c2` | 5/5 | no |  |
| `log1p_median_c2` -> `topic_share_t` | 5/5 | no |  |
| `modularity_t1` -> `connectivity_t1` | 5/5 | no | size |
| `modularity_t1` -> `log1p_median_c2` | 5/5 | no | size |
| `modularity_t1` -> `topic_share_t1` | 5/5 | no | size |
| `topic_share_t1` -> `log1p_median_c2` | 5/5 | no |  |
| `topic_share_t1` -> `topic_share_t` | 5/5 | yes |  |
| `year` -> `connectivity_t1` | 5/5 | yes |  |
| `year` -> `cross_topic_rate_t1` | 5/5 | yes |  |
| `year` -> `log1p_median_c2` | 5/5 | yes |  |
| `year` -> `topic_share_t1` | 5/5 | no |  |
| `connectivity_t1` -> `topic_share_t1` | 3/5 | no |  |
| `topic_share_t1` -> `connectivity_t1` | 2/5 | no |  |

In the PC main graph but never found here: `cross_topic_rate_t1` -> `log1p_median_c2`, `year` -> `topic_share_t`.

### greedy / continuous / none

| edge | runs | in PC main graph | flag |
|---|---|---|---|
| `topic_share_t1` -> `connectivity_t1` | 5/5 | no |  |
| `modularity_t1` -> `topic_share_t` | 4/5 | no | size |
| `modularity_t1` -> `topic_share_t1` | 4/5 | no | size |
| `modularity_t1` -> `year` | 4/5 | no | size |
| `connectivity_t1` -> `cross_topic_rate_t1` | 3/5 | no |  |
| `log1p_median_c2` -> `connectivity_t1` | 3/5 | no |  |
| `modularity_t1` -> `connectivity_t1` | 3/5 | no | size |
| `topic_share_t` -> `year` | 3/5 | reversed |  |
| `topic_share_t1` -> `topic_share_t` | 3/5 | yes |  |
| `year` -> `connectivity_t1` | 3/5 | yes |  |
| `year` -> `cross_topic_rate_t1` | 3/5 | yes |  |
| `year` -> `log1p_median_c2` | 3/5 | yes |  |
| `connectivity_t1` -> `year` | 2/5 | reversed |  |
| `cross_topic_rate_t1` -> `modularity_t1` | 2/5 | no | size |
| `cross_topic_rate_t1` -> `year` | 2/5 | reversed |  |
| `log1p_median_c2` -> `topic_share_t` | 2/5 | no |  |
| `log1p_median_c2` -> `year` | 2/5 | reversed |  |
| `topic_share_t` -> `topic_share_t1` | 2/5 | reversed |  |
| `topic_share_t1` -> `year` | 2/5 | no |  |
| `cross_topic_rate_t1` -> `log1p_median_c2` | 1/5 | yes |  |
| `log1p_median_c2` -> `cross_topic_rate_t1` | 1/5 | reversed |  |
| `topic_share_t1` -> `modularity_t1` | 1/5 | no | size |
| `year` -> `modularity_t1` | 1/5 | no | size |
