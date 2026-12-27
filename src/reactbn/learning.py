import argparse
import hashlib
import json
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from constraints import EXOGENOUS, MAIN_OUTCOMES, MAIN_PREDICTORS, _base_name
from data_prep import DATASETS
from reactbn.llm import DEFAULT_EFFORT, DEFAULT_MODEL, ClaudePolicy
from reactbn.learning_report import render_report
from reactbn.model import (
    BIC,
    CONSTRAINT_MODES,
    MAX_ITER,
    STAND_INS,
    TABU_LENGTH,
    TOP_K,
    InvalidRun,
    forbidden_edges,
    nhd,
    run_reactbn,
    shd,
    temporal_violations,
)

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "reports" / "reactbn"

REPRESENTATIONS = ["discretized", "continuous"]
N_RUNS = 5
MAX_CONSECUTIVE_INVALID = 5


def _suffix(version: str) -> str:
    return "" if version == "v4" else f"_{version}"


def _runs_path(version: str, label: str) -> Path:
    return OUT_DIR / "runs" / f"runs_{label}{_suffix(version)}.json"


def _report_out(version: str) -> Path:
    return OUT_DIR / f"settings_comparison{_suffix(version)}.md"


def load_table(version: str, representation: str) -> pd.DataFrame:
    """Same variables, transforms and rows as the PC main model."""
    names = MAIN_PREDICTORS + EXOGENOUS + MAIN_OUTCOMES
    if representation == "discretized":
        df = pd.read_csv(DATASETS[version]["discretized_out"])
        return df[[f"{n}_bin" for n in names]]
    df = pd.read_csv(DATASETS[version]["continuous_out"])
    df["connectivity_t1_log"] = np.log(df["connectivity_t1"])
    return df[["connectivity_t1_log" if n == "connectivity_t1" else n for n in names]].astype(float)


def load_pc_graph(version: str) -> list:
    path = ROOT / "reports" / f"final_graph{_suffix(version)}.json"
    edges = json.loads(path.read_text(encoding="utf-8"))["main_graph"]["edges"]
    return [(_base_name(e["src"]), _base_name(e["dst"])) for e in edges]


def compare_to_pc(nodes: list, edges: list, pc_edges: list) -> dict:
    names = [_base_name(n) for n in nodes]
    ours = [(_base_name(a), _base_name(b)) for a, b in edges]
    return {
        "shd_to_pc": shd(names, ours, pc_edges),
        "nhd_to_pc": round(nhd(names, ours, pc_edges), 4),
        "n_shared_with_pc": len(set(ours) & set(pc_edges)),
    }


def _fingerprint(version: str) -> str:
    tables = "".join(load_table(version, r).to_csv(index=False) for r in REPRESENTATIONS)
    return hashlib.sha256(tables.encode()).hexdigest()[:16]


def _save(path: Path, results: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(results, indent=1), encoding="utf-8")
    tmp.replace(path)


def run_grid(version: str, config: dict, representations: list, modes: list, n_runs: int,
             client=None, fresh: bool = False) -> dict:
    """Saves after every run. LLM runs cost money, so an interrupted grid
    picks up where it stopped; stand-ins are free and always start over."""
    label = config["label"]
    path = _runs_path(version, label)
    results = {"version": version, "config": config, "runs": [], "invalid": []}
    if client and path.exists() and not fresh:
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved["config"] != config:
            sys.exit(f"{path} holds runs made with other settings or data. "
                     "Pass --fresh to replace them, or move the file first.")
        results = saved

    pc_edges = load_pc_graph(version)
    for representation, mode in product(representations, modes):
        df = load_table(version, representation)
        nodes = list(df.columns)
        discrete = representation == "discretized"
        scorer = BIC(df, discrete)
        forbidden = forbidden_edges(nodes, mode)
        done = {r["run"] for r in results["runs"]
                if (r["representation"], r["constraints"]) == (representation, mode)}
        run, attempt, n_invalid = 0, 0, 0
        while run < n_runs:
            if run in done:
                run += 1
                continue
            rng = np.random.default_rng([config["seed"], run, attempt])
            if client:
                policy = ClaudePolicy(client, config["model"], config["effort"], nodes, discrete, mode, len(df))
            else:
                policy = STAND_INS[label](rng)
            key = {"representation": representation, "constraints": mode, "run": run}
            try:
                init = policy.initial_graph() if config["init"] == "promptbn" else []
                result = run_reactbn(nodes, scorer, policy, forbidden, init, rng,
                                     config["top_k"], config["max_iter"], config["tabu_length"])
            except InvalidRun as e:
                results["invalid"].append(dict(key, reason=str(e), usage=getattr(policy, "usage", None)))
                _save(path, results)
                n_invalid, attempt = n_invalid + 1, attempt + 1
                print(f"[{version}] {label} {representation}/{mode} run {run}: invalid ({e})")
                if n_invalid == MAX_CONSECUTIVE_INVALID:
                    print(f"[{version}] {label} {representation}/{mode}: giving up after {n_invalid} invalid runs")
                    break
                continue
            results["runs"].append({**key, "n_rows": len(df), "nodes": nodes, **result,
                                    "n_temporal_violations": temporal_violations(result["edges"]),
                                    **compare_to_pc(nodes, result["edges"], pc_edges),
                                    "usage": getattr(policy, "usage", None)})
            _save(path, results)
            print(f"[{version}] {label} {representation}/{mode} run {run}: "
                  f"BIC {result['init_bic']:.1f} -> {result['bic']:.1f}, {len(result['edges'])} edges")
            run, attempt, n_invalid = run + 1, 0, 0
    _save(path, results)
    return results


def write_report(version: str) -> Path:
    """One report per version over every policy that has saved runs."""
    saved = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((OUT_DIR / "runs").glob("runs_*.json"))]
    saved = [s for s in saved if s["version"] == version]
    out = _report_out(version)
    out.write_text(render_report(version, saved, load_pc_graph(version)), encoding="utf-8")
    return out


def main(args):
    config = {
        "label": args.policy, "init": "empty", "seed": args.seed, "top_k": args.top_k,
        "max_iter": args.max_iter, "tabu_length": TABU_LENGTH, "data": _fingerprint(args.version),
    }
    client = None
    if args.policy == "claude":
        import anthropic
        client = anthropic.Anthropic(max_retries=5)
        label = args.model if args.init == "promptbn" else f"{args.model}_empty-init"
        config.update(label=label, model=args.model, effort=args.effort, init=args.init)
        try:
            run_grid(args.version, config, args.representation, args.constraints, args.runs, client, args.fresh)
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError, anthropic.NotFoundError) as e:
            sys.exit(f"Claude API refused the request, check the key and the model name: {e}")
        except TypeError as e:
            if "authentication" not in str(e):
                raise
            sys.exit("No Claude API credentials found. Set ANTHROPIC_API_KEY, or use --policy greedy to run without an LLM.")
    else:
        run_grid(args.version, config, args.representation, args.constraints, args.runs)
    print(f"Wrote {_runs_path(args.version, config['label'])}")
    print(f"Wrote {write_report(args.version)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", choices=list(DATASETS.keys()), default="v5")
    parser.add_argument("--policy", choices=["claude", *STAND_INS], default="claude",
                        help="claude is ReActBN; greedy and random are free LLM-free stand-ins")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"], default=DEFAULT_EFFORT)
    parser.add_argument("--init", choices=["promptbn", "empty"], default="promptbn",
                        help="starting graph for --policy claude; stand-ins always start empty")
    parser.add_argument("--representation", nargs="+", choices=REPRESENTATIONS, default=REPRESENTATIONS)
    parser.add_argument("--constraints", nargs="+", choices=CONSTRAINT_MODES, default=CONSTRAINT_MODES)
    parser.add_argument("--runs", type=int, default=N_RUNS)
    parser.add_argument("--top-k", type=int, default=TOP_K)
    parser.add_argument("--max-iter", type=int, default=MAX_ITER)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--fresh", action="store_true", help="discard saved runs for this model instead of resuming")
    main(parser.parse_args())
