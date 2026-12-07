# Data Quality Report -- NeurIPS Topic-Year Panel (v6)

Source: `data/raw/nips-panel-v6.csv`

## Citation-window finding (resolved)

`median_cites_2yr` / `hit_rate_2yr` show a rising zero-citation rate in recent years (see the Citation-window check below). This panel incorporates a second round of OpenAlex ghost-row re-matching (re-searching by title for the papers that still had no resolved `oa_work_id` after v5), raising matched coverage from v5's ~92% to **98.54%** (20,030 / 20,326 papers).

**Manual audit** (per supervisor request, before adopting the expanded dataset): every accepted title match was sorted ascending by its stored `oa_title_sim` score (difflib `SequenceMatcher` ratio, `src/refresh_citations.py` `title_sim()`), and the lowest-similarity matches were spot-checked by hand for wrong titles/years, duplicate rows, and multiple papers resolved to the same OpenAlex ID. This surfaced 6 bad matches out of 20,020 (0.03%): two pairs of papers that had been matched to the same OpenAlex ID (the lower-similarity paper in each pair had actually been matched to an ID belonging to a different, exact-title-match paper), plus 4 papers matched to the wrong OpenAlex record entirely -- a companion Docker-image page, a companion dataset page, an explainer blog post, and a different paper with a similar name. All 6 were re-searched without the original year-window restriction and resolved to their correct record (similarity 1.0 in every case). Two of the six ('Generative Adversarial Nets', 'Attention is All You Need') have messy `publication_year` metadata on OpenAlex itself (a known OpenAlex data-quality quirk for heavily-recrawled, highly-cited papers) -- verified not to affect this pipeline, since the citation-window computation (`compute_c2_c3`) uses this panel's own ground-truth `year` column, not OpenAlex's `publication_year` field, to index into the per-year `counts_by_year` breakdown.

After these fixes, the final panel has 174 topic-year rows across 30 topics (v5: 161 rows, 28 topics).

The likely remaining explanation is OpenAlex's own citation-indexing lag for recent literature -- independently confirmed by a teammate who built the citation-enrichment step: *'OpenAlex gives significantly smaller values... it seems difficult to get citations up to year t.'* This is a substantive limitation worth discussing in the thesis, but **not** grounds to truncate or exclude recent-year rows -- there's no reason to treat those rows as less valid than earlier years.

**Corroborating evidence**: `median_cites_3yr` (a 3-year citation window, computed the same way but with one more year for citations to be indexed) shows a much milder version of the same pattern -- zero-citation rate by year, 2yr window -> 3yr window: 2021: 21% -> 0%; 2022: 38% -> 0%; 2023: 45% -> 21%. (2024 excluded from this comparison -- their 3-year window hasn't closed yet, so median_cites_3yr is entirely missing for that year, not zero.) Giving citations one more year to be indexed sharply reduces the effect, which is exactly what an indexing-lag explanation predicts and a genuine decline in citation impact would not produce.

## Overview

- Rows: 174
- Unique topics: 30
- Years covered: 2013-2024
- Topics with only 1 row: 2
- Rows with no same-topic row at year-1 in this panel (but with populated `_t1` predictors anyway): 34
  - This means the panel is **filtered** (e.g. a minimum paper/author count per topic-year), not every topic-year combination -- the `_t1` features are computed from the full underlying corpus regardless of whether the prior year cleared the panel's inclusion threshold.

## Topic taxonomy

v6 has 30 unique topics after merging (v5 had 28). Same `merge_topics()` mechanics as v4/v5 -- the shift comes from the ghost-fix recovery and audit corrections changing which papers (and therefore which raw `primary_topic` labels) enter the clustering input, not from any change to the merge algorithm.

### Rows per year

```
year
2013     4
2014     4
2015     6
2016     8
2017     9
2018    13
2019    15
2020    19
2021    24
2022    24
2023    29
2024    19
```

## Missing values

```
median_cites_3yr    19
```

## Distribution summary (core variables)

```
                     count   mean    std    min    50%     max   skew
topic_share_t1       174.0  0.039  0.027  0.004  0.033   0.122  0.759
cross_topic_rate_t1  174.0  0.267  0.058  0.117  0.262   0.456  0.253
connectivity_t1      174.0  3.998  1.475  2.000  3.724  13.893  2.433
modularity_t1        174.0  0.919  0.053  0.615  0.931   0.988 -1.973
topic_growth         174.0 -0.007  0.389 -1.601 -0.003   1.489 -0.382
median_cites_2yr     174.0  2.805  3.052  0.000  2.000  19.000  2.169
log1p_median_c2      174.0  1.080  0.711  0.000  1.099   2.996  0.173
hit_rate_2yr         174.0  0.112  0.107  0.000  0.090   0.486  1.105
topic_share          174.0  0.038  0.027  0.006  0.031   0.122  0.794
```

## Correlation analysis (Pearson, core variables)

```
                     topic_share_t1  cross_topic_rate_t1  connectivity_t1  modularity_t1  topic_growth  median_cites_2yr  log1p_median_c2  hit_rate_2yr  topic_share
topic_share_t1                 1.00                -0.12            -0.18           0.41         -0.24              0.08             0.14         -0.17         0.89
cross_topic_rate_t1           -0.12                 1.00            -0.08           0.17         -0.13             -0.14            -0.28         -0.19        -0.18
connectivity_t1               -0.18                -0.08             1.00          -0.21          0.00             -0.07            -0.07          0.41        -0.18
modularity_t1                  0.41                 0.17            -0.21           1.00         -0.37             -0.16            -0.17         -0.13         0.27
topic_growth                  -0.24                -0.13             0.00          -0.37          1.00              0.22             0.24          0.26         0.16
median_cites_2yr               0.08                -0.14            -0.07          -0.16          0.22              1.00             0.90          0.57         0.22
log1p_median_c2                0.14                -0.28            -0.07          -0.17          0.24              0.90             1.00          0.56         0.28
hit_rate_2yr                  -0.17                -0.19             0.41          -0.13          0.26              0.57             0.56          1.00        -0.04
topic_share                    0.89                -0.18            -0.18           0.27          0.16              0.22             0.28         -0.04         1.00
```

## Outliers and heavy tails (IQR method)

```
                     n_outliers_iqr  kurtosis    min     max
variable                                                    
topic_share_t1                    1    -0.141  0.004   0.122
cross_topic_rate_t1               2     0.237  0.117   0.456
connectivity_t1                   7    11.615  2.000  13.893
modularity_t1                     6     6.927  0.615   0.988
topic_growth                      9     2.892 -1.601   1.489
median_cites_2yr                  9     6.404  0.000  19.000
log1p_median_c2                   1    -0.472  0.000   2.996
hit_rate_2yr                      3     0.819  0.000   0.486
topic_share                       0    -0.153  0.006   0.122
```

## Redundancy check (|Pearson r| > 0.5)

- `median_cites_2yr` <-> `log1p_median_c2`: r=0.90
- `topic_share_t1` <-> `topic_share`: r=0.89
- `median_cites_2yr` <-> `hit_rate_2yr`: r=0.57
- `log1p_median_c2` <-> `hit_rate_2yr`: r=0.56

## Small-graph instability check (modularity_t1 / bridge_concentration_t1 by t-1 topic-size (n_papers_t1) quartile)

```
               n_papers_t1_mean  modularity_t1_mean  modularity_t1_std  bridge_concentration_t1_mean  bridge_concentration_t1_std
size_quartile                                                                                                                    
Q1                       17.426               0.870              0.057                         0.605                        0.483
Q2                       29.854               0.915              0.030                         0.947                        0.217
Q3                       49.333               0.941              0.026                         0.996                        0.009
Q4                      140.409               0.955              0.044                         0.995                        0.008
```

## Citation-window check (median_cites_2yr / hit_rate_2yr by year)

```
      n_rows  median_cites_2yr_mean  pct_zero_cites_2yr  hit_rate_2yr_mean  median_cites_3yr_mean  pct_zero_cites_3yr  n_valid_3yr
year                                                                                                                              
2013       4                  2.750               0.000              0.063                  6.500               0.000            4
2014       4                  2.750               0.000              0.035                  5.625               0.000            4
2015       6                  2.917               0.000              0.075                  6.417               0.000            6
2016       8                  4.500               0.000              0.107                 10.812               0.000            8
2017       9                  6.833               0.000              0.164                 16.222               0.000            9
2018      13                  6.538               0.000              0.113                 15.808               0.000           13
2019      15                  5.033               0.000              0.103                 11.867               0.000           15
2020      19                  4.053               0.000              0.111                  7.263               0.000           19
2021      24                  1.167               0.208              0.129                  3.458               0.000           24
2022      24                  1.688               0.375              0.118                  3.917               0.000           24
2023      29                  0.948               0.448              0.103                  1.897               0.207           29
2024      19                  0.921               0.211              0.119                    NaN                 NaN            0
```

## Flagged variables

- `bridge_concentration_t1` was considered as a measure of brokerage concentration -- per the recovered pipeline (`nips_pipeline_v4_clean.ipynb`), the share of total betweenness centrality held by the top 10% of authors in the topic's co-authorship graph -- but is **excluded from the main model and every sensitivity setting**, for two independent reasons. First, insufficient variability: 11% of rows sit at/near 0 and 87% sit at/near 1, leaving very few rows in between -- on small author counts, a handful of authors mechanically dominate betweenness, which explains the near-degeneracy directly rather than just describing it. Second, problematic stability in how it is computed: `refresh_citations.py`'s `graph_metrics()` calls `nx.betweenness_centrality(G, weight="weight")` with `weight` set to raw co-authorship frequency, but NetworkX treats `weight` as a shortest-path distance/cost, not a connection strength -- so heavier collaboration is currently treated as a *longer*, less-preferred path, the reverse of the intended interpretation. The theoretically correct fix is `distance = 1/weight`, not applied here since the near-degeneracy above already makes the variable untrustworthy regardless -- left as future work rather than fixed now. The raw `bridge_concentration_t1` column remains in the panel for that future work; it is dropped from both model-ready tables.
- `modularity_t1` has low variance (compressed into [0.61, 0.99]) and correlates with topic size (corr with n_papers_t1 = 0.50): bigger topics tend to show higher modularity. Any edge involving modularity_t1 should be checked against topic size as a possible confound, and treated cautiously on small topics where a handful of authors can make the collaboration graph trivially "modular".
- `median_cites_2yr` is right-skewed (skew=2.17); its log-transformed twin `log1p_median_c2` is close to symmetric (skew=0.17) and is the better choice for continuous Fisher-Z tests.
- `hit_rate_2yr` is a bounded proportion (range [0.00, 0.49]) and right-skewed (skew=1.11), not a raw count -- keep this in mind for the predictive-usefulness models in the evaluation framework later.
- Rows are (topic, year) pairs, and the same topic contributes multiple rows across years. Standard CI tests used by PC assume i.i.d. samples, which repeated observations of the same topic technically violate. This isn't fixed at the data-prep stage; the bootstrap/subsampling stability analysis in Step 4 is the empirical check against it. A within-topic-demeaned version is also worth adding as a Step 4 sensitivity setting, since pooling topics conflates between-topic differences with the within-topic t-1->t dynamic the model is actually meant to capture.
- `connectivity_t1` is heavily right-tailed (kurtosis far above every other variable, a handful of very high values) -- a log transform or winsorizing before the continuous Fisher-Z run would reduce the chance that a few extreme topic-years dominate the partial-correlation estimates.
- `median_cites_2yr` / `hit_rate_2yr` show a rising zero-citation rate in recent years -- see the 'Citation-window finding' section above for the full explanation (OpenAlex citation-indexing lag, not a stale-extraction artifact) and the Citation-window check table below for the exact per-year numbers.

## t-1 minimum-graph-size filter (2026-08-19 correction)

Network predictors (`topic_share_t1`, `cross_topic_rate_t1`, `connectivity_t1`, `modularity_t1`) are measured on the topic's **t-1** collaboration graph, not the t graph -- so the minimum-graph-size condition has to be checked against `n_papers_t1`, not `n_papers`. Both continuous and discretized output tables below have this filter already applied (rows with `n_papers_t1 < 20`, or no recoverable t-1 size at all, are dropped): **32 row(s) dropped**, 142 remain for the main model. The raw panel and every other section of this report still describe the full, unfiltered data -- only the two model-ready output tables are filtered.

## Recommendation for the first PC model

Per the 2026-08-19 correction, the **main model** outcome is `topic_share_t` (not `topic_growth` -- topic_growth is computed as log(topic_share_t) - log(topic_share_t1), so its dependence on topic_share_t1 is partly mechanical) plus `log1p_median_c2`; `topic_growth` and `hit_rate_2yr` are sensitivity-only outcomes. `bridge_concentration_t1` is excluded from PC modeling entirely -- the main model and every sensitivity setting, not produced in either output table below -- near-degenerate and with a known issue in its underlying computation, see flags above; `year` is included as an exogenous context variable with no edges allowed pointing into it (see constraints.py).

- Use the **continuous** table (`data/processed/topic_year_continuous_v6.csv`) with Fisher-Z for the primary run: predictors `topic_share_t1`, `cross_topic_rate_t1`, `connectivity_t1` (log-transformed), `modularity_t1`, plus `year`; outcomes `topic_share_t`, `log1p_median_c2`.
- Use the **discretized** table (`data/processed/topic_year_discretized_v6.csv`) with chi-square/G-test as the sensitivity comparison. `bridge_concentration_t1`/`_bin` is not produced in either output table -- excluded entirely, see flags above.
- Carry `modularity_t1` in both versions, but flag any edge touching it during interpretation (Step 5 / thesis D4) as possibly confounded with topic size.
- `n_papers`/`n_authors` (t) are not part of the causal model but are kept as context columns for small-topic sanity checks; `n_papers_t1`/`n_authors_t1` are kept the same way, and are also what the minimum-graph-size filter above is computed from.
