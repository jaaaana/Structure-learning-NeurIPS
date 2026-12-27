from collections import Counter

import numpy as np

from constraints import _base_name
from reactbn.model import STAND_INS

SIZE_CONFOUNDED = "modularity_t1"

NOTES = """## How to read this

- **`greedy` and `random` are not ReActBN.** They run the same search with the LLM replaced: `greedy` always takes the best BIC move (plain hill climbing), `random` picks among the candidates by chance. `greedy` is the baseline an LLM run has to differ from for the LLM to have added anything.
- **There is no true graph for this dataset**, so SHD and NHD cannot measure accuracy here. They are distances to the PC main graph (`final_graph*.json`) and measure agreement between two methods. SHD compares CPDAGs and counts a reversal once; NHD is the share of the directed adjacency matrix that differs.
- **`main`** allows only earlier tier -> later tier, like the PC main model. **`temporal`** also allows same-tier edges, like PC's `sensitivity_relaxed_tiers`. **`none`** is unconstrained; `violations` counts edges that point back in time. In `main`, every direction comes from the constraints, not from the data or the LLM.
- BIC values can be compared within a representation, not between them (multinomial vs. linear-Gaussian).
- The spread over runs shows how much the policy varies on the same rows. It is not sampling uncertainty; PC's topic-block bootstrap is what measures that.
- BIC treats the (topic, year) rows as independent, which they are not, so it overstates the evidence for every edge, as PC's tests do.
- Edges touching `modularity_t1` are marked `size`: Step 1 found it is confounded with topic size.
"""


def _spread(values: list, digits: int) -> str:
    return f"{np.mean(values):.{digits}f} ± {np.std(values):.{digits}f}"


def _groups(result: dict) -> dict:
    groups = {}
    for r in result["runs"]:
        groups.setdefault((r["representation"], r["constraints"]), []).append(r)
    return groups


def _greedy_share(runs: list) -> float:
    """Share of steps where the policy did what greedy would have done."""
    steps = [t for r in runs for t in r["trace"]]
    same = [(t["move"]["delta"] == t["best_delta"] and t["best_delta"] > 0) if t["move"]
            else t["best_delta"] <= 0 for t in steps]
    return float(np.mean(same)) if same else 1.0


def _summary_table(results: list) -> list:
    lines = ["| policy | data | constraints | runs | start BIC | final BIC | edges | moves | same as greedy | "
             "SHD to PC | NHD to PC | shared with PC | violations |", "|" + "---|" * 13]
    for result in results:
        for (representation, mode), runs in _groups(result).items():
            lines.append("| " + " | ".join([
                result["config"]["label"], representation, mode, str(len(runs)),
                _spread([r["init_bic"] for r in runs], 1), _spread([r["bic"] for r in runs], 1),
                _spread([len(r["edges"]) for r in runs], 1), _spread([r["n_moves"] for r in runs], 1),
                f"{_greedy_share(runs):.0%}",
                _spread([r["shd_to_pc"] for r in runs], 1), _spread([r["nhd_to_pc"] for r in runs], 3),
                _spread([r["n_shared_with_pc"] for r in runs], 1),
                _spread([r["n_temporal_violations"] for r in runs], 1),
            ]) + " |")
    return lines + [""]


def _edge_table(runs: list, pc_edges: list) -> list:
    counts = Counter((_base_name(a), _base_name(b)) for r in runs for a, b in r["edges"])
    lines = ["| edge | runs | in PC main graph | flag |", "|---|---|---|---|"]
    for (a, b), n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        in_pc = "yes" if (a, b) in pc_edges else "reversed" if (b, a) in pc_edges else "no"
        flag = "size" if SIZE_CONFOUNDED in (a, b) else ""
        lines.append(f"| `{a}` -> `{b}` | {n}/{len(runs)} | {in_pc} | {flag} |")
    missing = [f"`{a}` -> `{b}`" for a, b in pc_edges if (a, b) not in counts and (b, a) not in counts]
    lines.append("")
    if missing:
        lines += [f"In the PC main graph but never found here: {', '.join(missing)}.", ""]
    return lines


def _trace(run: dict) -> list:
    start = ", ".join(f"`{_base_name(a)}` -> `{_base_name(b)}`" for a, b in run["init_edges"]) or "empty graph"
    lines = [f"Reasoning in run {run['run']}, starting from {start}:", ""]
    for t in run["trace"]:
        m = t["move"]
        what = (f"{m['type']} `{_base_name(m['from'])}` -> `{_base_name(m['to'])}` "
                f"(BIC {m['delta']:+.2f}, best offered {t['best_delta']:+.2f})" if m
                else f"stop (best offered {t['best_delta']:+.2f})")
        lines.append(f"{t['step']}. **{what}**, confidence {t['confidence']:.2f}. {' '.join(t['reasoning'].split())}")
    return lines + [""]


def render_report(version: str, results: list, pc_edges: list) -> str:
    llm = [r for r in results if r["config"]["label"] not in STAND_INS]
    results = llm + [r for r in results if r["config"]["label"] in STAND_INS]
    lines = [f"# ReActBN Settings Comparison ({version})\n"]
    if not any(r["runs"] for r in llm):
        lines.append("> **No LLM has been run yet. Every number below comes from LLM-free stand-ins, "
                     "so none of it is a ReActBN result.**\n")
    lines.append("ReActBN (arXiv 2511.00574) improves a graph one edge at a time: the ten add/remove/flip moves "
                 "with the best BIC change are offered, and an LLM picks one or stops. It uses the PC main model's "
                 "variables and rows.\n")
    for r in results:
        c = r["config"]
        model = f"model `{c['model']}`, effort {c['effort']}, " if "model" in c else ""
        lines.append(f"- `{c['label']}`: {model}start graph {c['init']}, top-{c['top_k']} moves, at most "
                     f"{c['max_iter']} steps, tabu length {c['tabu_length']}, seed {c['seed']}.")
        used = [x["usage"] for x in r["runs"] + r["invalid"] if x["usage"]]
        if used:
            total = {k: sum(u[k] for u in used) for k in used[0]}
            lines.append(f"  {total['calls']} API calls, {total['input_tokens']:,} input and "
                         f"{total['output_tokens']:,} output tokens, {len(r['invalid'])} invalid runs discarded.")
    lines += ["", "## Summary\n", "Mean ± standard deviation over runs.\n"]
    lines += _summary_table(results)
    lines += [NOTES, "## Edges found\n"]
    for r in results:
        if r["config"]["label"] == "random":
            continue
        for (representation, mode), runs in _groups(r).items():
            lines.append(f"### {r['config']['label']} / {representation} / {mode}\n")
            lines += _edge_table(runs, pc_edges)
            if r in llm:
                lines += _trace(runs[0])
    return "\n".join(lines)
