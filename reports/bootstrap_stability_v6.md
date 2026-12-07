# Bootstrap Stability Analysis -- Step 4 (v6)

Topic-level block bootstrap (seed=0, requested B=500) at the frozen main-model setting (alpha=0.05, constrained, temporal + exogenous-year background knowledge applied). Each replicate resamples topics (not rows) with replacement and keeps every row of each sampled topic, per the 2026-08-19 correction: rows are repeated topic-year measurements, so plain row-level bootstrap would treat a topic's own yearly observations as independent draws. This is a separate sensitivity axis from `pc_settings_comparison_v6.md`'s alpha/representation grid -- that grid holds the sample fixed and varies settings; this analysis holds settings fixed and varies the sample.

**Orientation-stability caveat**: in every table below, `orientation_rate_given_adjacent` is computed under the constrained (temporal background knowledge) setting. Under this pipeline's tier structure, every edge that can appear at all is between two different tiers, and `causal-learn` forcibly directs any such edge immediately after skeleton discovery -- before its own v-structure or Meek orientation rules ever run. So `orientation_rate_given_adjacent` here is mechanical (it reflects the constraint being applied, not an independent PC finding); `adjacency_rate` -- not orientation rate -- is the actual stability evidence (it is also the only quantity `final_graph.py`'s stable/candidate/ambiguous tiering ever reads). `same_direction_rate` is only informative for same-tier pairs (two predictors or two outcomes, where background knowledge doesn't force a direction either way): it reports whether replicates that did orient the pair agreed on *which* direction, so a pair that's oriented often but flips between A->B and B->A across replicates shows up as high `orientation_rate_given_adjacent` but low `same_direction_rate` -- a materially weaker finding than a consistently-oriented pair. See 'Orientation provenance' below for genuine, unconstrained-derived orientation evidence.

## continuous / Fisher-Z

- Requested: 500 replicates. Succeeded: 500. Skipped (degenerate resample, a node had fewer than 2 distinct values): 0. Failed (PC raised an exception): 0.
- Resampled row count per replicate: min=99, mean=143.6, max=191 (varies because block bootstrap resamples topics, not rows -- a topic drawn twice contributes its rows twice, a topic not drawn contributes none).

`adjacency_rate` = share of successful replicates where PC placed any edge (directed or undirected) between the pair; `orientation_rate_given_adjacent` = of those, share where PC committed to a direction -- see the caveat above: this is mechanical under the constrained setting here, not independent evidence. `same_direction_rate` = of all adjacent replicates, share that agreed on the same direction (only non-trivial for same-tier pairs -- see caveat above). Sorted by adjacency_rate descending -- this table, not the settings-grid recurrence table, is the stability evidence for Step 5 / thesis Chapter 5. No fixed stable/unstable cutoff is applied here; choose and justify a threshold in the writeup.

```
               from                  to  n_settings_adjacent  n_settings_total  adjacency_rate  n_settings_oriented  orientation_rate_given_adjacent  same_direction_rate
     topic_share_t1       topic_share_t                  500               500           1.000                  500                              1.0                  1.0
               year     connectivity_t1                  500               500           1.000                  500                              1.0                  1.0
               year     log1p_median_c2                  500               500           1.000                  500                              1.0                  1.0
               year       topic_share_t                  375               500           0.750                  375                              1.0                  1.0
cross_topic_rate_t1     log1p_median_c2                  320               500           0.640                  320                              1.0                  1.0
               year cross_topic_rate_t1                  242               500           0.484                  242                              1.0                  1.0
      modularity_t1     log1p_median_c2                   93               500           0.186                   93                              1.0                  1.0
               year       modularity_t1                   86               500           0.172                   86                              1.0                  1.0
      modularity_t1       topic_share_t                   46               500           0.092                   46                              1.0                  1.0
    connectivity_t1     log1p_median_c2                   28               500           0.056                   28                              1.0                  1.0
               year      topic_share_t1                   13               500           0.026                   13                              1.0                  1.0
     topic_share_t1     log1p_median_c2                    5               500           0.010                    5                              1.0                  1.0
```

## discretized / chi-square

- Requested: 500 replicates. Succeeded: 500. Skipped (degenerate resample, a node had fewer than 2 distinct values): 0. Failed (PC raised an exception): 0.
- Resampled row count per replicate: min=99, mean=143.6, max=191 (varies because block bootstrap resamples topics, not rows -- a topic drawn twice contributes its rows twice, a topic not drawn contributes none).

`adjacency_rate` = share of successful replicates where PC placed any edge (directed or undirected) between the pair; `orientation_rate_given_adjacent` = of those, share where PC committed to a direction -- see the caveat above: this is mechanical under the constrained setting here, not independent evidence. `same_direction_rate` = of all adjacent replicates, share that agreed on the same direction (only non-trivial for same-tier pairs -- see caveat above). Sorted by adjacency_rate descending -- this table, not the settings-grid recurrence table, is the stability evidence for Step 5 / thesis Chapter 5. No fixed stable/unstable cutoff is applied here; choose and justify a threshold in the writeup.

```
               from                  to  n_settings_adjacent  n_settings_total  adjacency_rate  n_settings_oriented  orientation_rate_given_adjacent  same_direction_rate
     topic_share_t1       topic_share_t                  500               500           1.000                  500                              1.0                  1.0
               year     connectivity_t1                  497               500           0.994                  497                              1.0                  1.0
               year     log1p_median_c2                  496               500           0.992                  496                              1.0                  1.0
    connectivity_t1     log1p_median_c2                  391               500           0.782                  391                              1.0                  1.0
cross_topic_rate_t1       topic_share_t                  390               500           0.780                  390                              1.0                  1.0
      modularity_t1     log1p_median_c2                  266               500           0.532                  266                              1.0                  1.0
     topic_share_t1     log1p_median_c2                  229               500           0.458                  229                              1.0                  1.0
               year      topic_share_t1                  197               500           0.394                  197                              1.0                  1.0
               year cross_topic_rate_t1                  195               500           0.390                  195                              1.0                  1.0
cross_topic_rate_t1     log1p_median_c2                  182               500           0.364                  182                              1.0                  1.0
      modularity_t1       topic_share_t                  164               500           0.328                  164                              1.0                  1.0
               year       modularity_t1                  130               500           0.260                  130                              1.0                  1.0
               year       topic_share_t                  114               500           0.228                  114                              1.0                  1.0
    connectivity_t1       topic_share_t                   53               500           0.106                   53                              1.0                  1.0
```

## Orientation provenance (continuous / Fisher-Z, unconstrained comparison)

Same topic-level resamples as the continuous/Fisher-Z bootstrap above (identical seed), rerun with **no background knowledge at all** -- not just the within-tier restriction, the temporal t-1->t rule too. This is the only way to get independent evidence for a direction the constrained model can only ever assume: if PC's own v-structure/Meek orientation logic, with no help from the temporal assumption, still lands on the same direction most of the time, that is real corroboration; if it does not, the direction rests on the temporal assumption alone.

- Requested: 500 replicates. Succeeded: 500. Skipped (degenerate resample): 0. Failed (PC raised an exception): 0.

`constrained_adjacency_rate` is from the constrained bootstrap above, shown for reference. `same_direction_rate`/`reverse_direction_rate`/`undirected_rate` are shares of unconstrained-adjacent replicates where PC, with no constraint at all, oriented the pair the same way the temporal rule would force, the opposite way, or left it undirected.

```
               from                  to  constrained_adjacency_rate  unconstrained_adjacency_rate  same_direction_rate  reverse_direction_rate  undirected_rate
               year     connectivity_t1                       1.000                         1.000                0.472                   0.524            0.004
               year     log1p_median_c2                       1.000                         1.000                0.122                   0.516            0.362
     topic_share_t1       topic_share_t                       1.000                         1.000                0.016                   0.384            0.600
               year       topic_share_t                       0.750                         0.742                0.116                   0.515            0.369
cross_topic_rate_t1     log1p_median_c2                       0.640                         0.626                0.070                   0.198            0.732
               year cross_topic_rate_t1                       0.484                         0.480                0.200                   0.650            0.150
               year       modularity_t1                       0.172                         0.170                0.565                   0.424            0.012
      modularity_t1     log1p_median_c2                       0.186                         0.158                0.266                   0.329            0.405
      modularity_t1       topic_share_t                       0.092                         0.066                0.303                   0.273            0.424
    connectivity_t1     log1p_median_c2                       0.056                         0.056                0.571                   0.286            0.143
               year      topic_share_t1                       0.026                         0.020                0.400                   0.200            0.400
     topic_share_t1     log1p_median_c2                       0.010                         0.006                0.000                   1.000            0.000
```

### Edges only visible once all constraints are relaxed

Predictor-predictor or outcome-outcome pairs -- banned from the constrained model's skeleton outright (`forbid_within_tier`), so they can never appear in the tables above at any adjacency rate. There is no tier-implied direction here for PC to agree or disagree with (unlike the cross-tier table above), so `same_direction_rate`/`reverse_direction_rate` instead measure *internal* consistency: the share of adjacent replicates that agreed with each other on which of the two (arbitrarily, alphabetically ordered) directions to pick. A pair with high adjacency but a near-even split between the two is not a stable finding either way -- its direction is essentially random noise across replicates, not just unconstrained by assumption.

```
               from                  to  n_adjacent  adjacency_rate  same_direction_rate  reverse_direction_rate  undirected_rate
      modularity_t1      topic_share_t1         392           0.784                0.436                   0.258            0.306
    connectivity_t1       modularity_t1         239           0.478                0.000                   0.992            0.008
cross_topic_rate_t1       modularity_t1         203           0.406                0.236                   0.394            0.369
    connectivity_t1 cross_topic_rate_t1          11           0.022                0.727                   0.182            0.091
    log1p_median_c2       topic_share_t           7           0.014                0.143                   0.143            0.714
    connectivity_t1      topic_share_t1           4           0.008                0.750                   0.250            0.000
cross_topic_rate_t1      topic_share_t1           1           0.002                1.000                   0.000            0.000
```
