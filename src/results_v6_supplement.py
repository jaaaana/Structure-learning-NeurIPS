"""Appends three sections to the existing v6 reports that the standard
pipeline doesn't produce on its own:

- a per-test x alpha x constraint adjacency grid for the main settings
  (pc_settings_comparison_v6.md) -- counts a pair as "appearing" if it is
  adjacent at all (directed OR undirected OR other), matching
  pc_learning.edge_recurrence()'s own logic, not a directed-edges-only count
- the orientation-provenance table with its n_adjacent column
  (final_team_deliverable_v6.md)
- a synthesis table combining stability tier, sensitivity count, direction
  source, and predictive usefulness for the 6 main-graph edges
  (final_team_deliverable_v6.md)

Run after pc_learning.py, bootstrap_stability.py and final_graph.py have all
been (re)run for the version in question. Idempotent: re-running replaces
the previously appended block rather than duplicating it.

Usage:
    python src/results_v6_supplement.py --version v6
"""
import argparse
import json
from itertools import combinations, product
from pathlib import Path

from constraints import TIER_0, _base_name
from pc_learning import orientation_provenance, _canon_pair

ROOT = Path(__file__).resolve().parent.parent

MARKER_START = "<!-- BEGIN results_v6_supplement -->"
MARKER_END = "<!-- END results_v6_supplement -->"

TRACKED_PAIRS = [
    ("topic_share_t1", "topic_share_t"), ("year", "connectivity_t1"), ("year", "log1p_median_c2"),
    ("year", "topic_share_t"), ("year", "cross_topic_rate_t1"), ("cross_topic_rate_t1", "log1p_median_c2"),
    ("connectivity_t1", "log1p_median_c2"), ("cross_topic_rate_t1", "topic_share_t"),
    ("topic_share_t1", "log1p_median_c2"), ("year", "modularity_t1"), ("year", "topic_share_t1"),
    ("modularity_t1", "log1p_median_c2"), ("modularity_t1", "topic_share_t"), ("connectivity_t1", "topic_share_t"),
]
REPS_TESTS = [("continuous", "fisherz"), ("discretized", "chisq"), ("continuous", "kci")]
MAIN_GRAPH_EDGES = {
    ("topic_share_t1", "topic_share_t"), ("year", "cross_topic_rate_t1"),
    ("cross_topic_rate_t1", "log1p_median_c2"), ("year", "connectivity_t1"),
    ("year", "topic_share_t"), ("year", "log1p_median_c2"),
}


def _adjacent_pairs(setting: dict) -> set:
    pairs = set(_canon(x, y) for x, y in setting["directed_edges"])
    pairs |= set(_canon(x, y) for x, y in setting.get("undirected_edges", []))
    pairs |= set(_canon(x, y) for x, y in setting.get("other_edges", []))
    return pairs


def _canon(a: str, b: str) -> tuple:
    a, b = _base_name(a), _base_name(b)
    return tuple(sorted((a, b)))


def build_sensitivity_grid_section(version: str) -> str:
    runs = json.loads((ROOT / "reports" / "pc_runs" / f"pc_runs_{version}.json").read_text())
    main_runs = [r for r in runs if r.get("group") == "main"]

    lines = [MARKER_START, "\n## Sensitivity grid (full adjacency, by test x alpha x constraint)\n"]
    lines.append(
        "Counts a pair as present if PC places *any* edge between them "
        "(directed, undirected, or other) at that setting -- same adjacency "
        "definition as `edge_recurrence()`, not a directed-edges-only count. "
        "`X/3` = number of the three alpha levels (0.01/0.05/0.10) at which "
        "the pair is adjacent, for that representation/test/constraint "
        "combination.\n"
    )
    header = f"{'pair':<42} {'FZ-c':<6} {'FZ-u':<6} {'chi-c':<6} {'chi-u':<6} {'KCI-c':<6} {'KCI-u':<6} {'total/18':<9}"
    lines.append("```")
    lines.append(header)
    for a, b in TRACKED_PAIRS:
        tcanon = _canon(a, b)
        cells = []
        total = 0
        for r, t in REPS_TESTS:
            for c in (True, False):
                settings = [s for s in main_runs if s["representation"] == r and s["indep_test"] == t and s["constrained"] == c]
                cnt = sum(1 for s in settings if tcanon in _adjacent_pairs(s))
                cells.append(f"{cnt}/{len(settings)}")
                total += cnt
        label = f"{a} -- {b}"
        lines.append(f"{label:<42} " + " ".join(f"{c:<6}" for c in cells) + f" {total}/18")
    lines.append("```\n")

    lines.append("Predictor-predictor pairs (unconstrained only, forbidden under constraints):\n")
    lines.append("```")
    lines.append(f"{'pair':<42} {'FZ':<6} {'chi':<6} {'KCI':<6} {'total/9':<8}")
    for a, b in combinations(TIER_0, 2):
        tcanon = _canon(a, b)
        cells = []
        total = 0
        for r, t in REPS_TESTS:
            settings = [s for s in main_runs if s["representation"] == r and s["indep_test"] == t and not s["constrained"]]
            cnt = sum(1 for s in settings if tcanon in _adjacent_pairs(s))
            cells.append(f"{cnt}/{len(settings)}")
            total += cnt
        if total == 0:
            continue
        label = f"{a} -- {b}"
        lines.append(f"{label:<42} " + " ".join(f"{c:<6}" for c in cells) + f" {total}/9")
    lines.append("```\n")
    lines.append(MARKER_END)
    return "\n".join(lines)


def build_orientation_and_synthesis_section(version: str) -> str:
    boot = json.loads((ROOT / "reports" / "pc_runs" / f"bootstrap_runs_{version}.json").read_text())
    unc = boot["continuous_unconstrained"]
    prov = orientation_provenance(unc)
    cross = prov["cross_tier"].sort_values("same_direction_rate", ascending=False)

    final = json.loads((ROOT / "reports" / f"final_graph_{version}.json").read_text())
    tiers_by_pair = {}
    for tier, rows in final["tiers"].items():
        for r in rows:
            tiers_by_pair[_canon(r["from"], r["to"])] = (tier, r["mean_rate"])

    lines = [MARKER_START, "\n## Orientation provenance (continuous unconstrained bootstrap)\n"]
    lines.append(
        "`n` = number of the 500 topic-block resamples in which the pair "
        "was adjacent at all (denominator for the three rate columns). Rates "
        "based on small `n` are unreliable regardless of how extreme they "
        "look -- flagged below.\n"
    )
    lines.append("```")
    lines.append(f"{'from':<22} {'to':<22} {'n':<5} {'same':<7} {'reverse':<8} {'undirected':<10}")
    for _, row in cross.iterrows():
        flag = "  [low n]" if row["n_adjacent"] < 30 else ""
        lines.append(
            f"{row['from']:<22} {row['to']:<22} {row['n_adjacent']:<5} "
            f"{row['same_direction_rate']:<7.3f} {row['reverse_direction_rate']:<8.3f} "
            f"{row['undirected_rate']:<10.3f}{flag}"
        )
    lines.append("```\n")

    runs = json.loads((ROOT / "reports" / "pc_runs" / f"pc_runs_{version}.json").read_text())
    main_runs = [r for r in runs if r.get("group") == "main"]

    def sensitivity_total(a, b):
        tcanon = _canon(a, b)
        total = 0
        for r, t in REPS_TESTS:
            for c in (True, False):
                settings = [s for s in main_runs if s["representation"] == r and s["indep_test"] == t and s["constrained"] == c]
                total += sum(1 for s in settings if tcanon in _adjacent_pairs(s))
        return total

    lines.append("## Synthesis: main-graph edges\n")
    lines.append("```")
    lines.append(f"{'edge':<42} {'stability':<11} {'sens./18':<9} {'same':<6} {'reverse':<8} {'direction source':<18}")
    for a, b in MAIN_GRAPH_EDGES:
        tcanon = _canon(a, b)
        tier, mean_rate = tiers_by_pair.get(tcanon, ("?", None))
        sens = sensitivity_total(a, b)
        row = cross[cross.apply(lambda r: _canon(r["from"], r["to"]) == tcanon, axis=1)]
        same = float(row["same_direction_rate"].iloc[0]) if len(row) else None
        reverse = float(row["reverse_direction_rate"].iloc[0]) if len(row) else None
        if same is not None and same >= 0.5:
            source = "data"
        elif reverse is not None and reverse >= 0.5:
            source = "conflict"
        else:
            source = "constraints"
        same_str = f"{same:.3f}" if same is not None else "n/a"
        rev_str = f"{reverse:.3f}" if reverse is not None else "n/a"
        lines.append(f"{a + ' -> ' + b:<42} {tier:<11} {sens}/18     {same_str:<6} {rev_str:<8} {source:<18}")
    lines.append("```\n")
    lines.append(
        "`direction source`: `data` if the unconstrained bootstrap agrees with "
        "the imposed direction in >=50% of adjacent resamples; `conflict` if "
        "it disagrees in >=50%; `constraints` if neither clears 50% (mostly "
        "undirected without the temporal background knowledge).\n"
    )
    lines.append(MARKER_END)
    return "\n".join(lines)


def _replace_or_append(path: Path, new_section: str) -> None:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if MARKER_START in text and MARKER_END in text:
        pre = text.split(MARKER_START)[0]
        post = text.split(MARKER_END)[1]
        text = pre + new_section + post
    else:
        text = text.rstrip("\n") + "\n\n" + new_section + "\n"
    path.write_text(text, encoding="utf-8")


def main(version: str = "v6"):
    settings_path = ROOT / "reports" / f"pc_settings_comparison_{version}.md"
    _replace_or_append(settings_path, build_sensitivity_grid_section(version))
    print(f"Updated {settings_path}")

    deliverable_path = ROOT / "reports" / f"final_team_deliverable_{version}.md"
    _replace_or_append(deliverable_path, build_orientation_and_synthesis_section(version))
    print(f"Updated {deliverable_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="v6")
    args = parser.parse_args()
    main(args.version)
