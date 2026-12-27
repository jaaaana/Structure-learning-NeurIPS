"""ReActBN search: BIC-scored edge moves, one of which a policy picks per step.

Follows Algorithm 2 of "Bayesian Network Structure Discovery Using Large
Language Models" (arXiv 2511.00574). The policy is the LLM in a real run
(llm.py) or one of the LLM-free stand-ins at the bottom of this file.
"""
from itertools import permutations

import networkx as nx
import numpy as np
import pandas as pd
from causallearn.graph.Dag import Dag
from causallearn.graph.GraphNode import GraphNode
from causallearn.utils.DAG2CPDAG import dag2cpdag

from constraints import EXOGENOUS, TIER_0, TIER_1, TIER_1_LOG_VARIANT, _base_name

TOP_K = 10
MAX_ITER = 20
TABU_LENGTH = 100
STOP = -1

CONSTRAINT_MODES = ["main", "temporal", "none"]


class InvalidRun(Exception):
    """The policy gave no usable answer; the run is discarded, not scored."""


def tier(name: str) -> int:
    base = _base_name(name)
    if base in EXOGENOUS:
        return 0
    if base in TIER_0:
        return 1
    if base in TIER_1 or base == TIER_1_LOG_VARIANT:
        return 2
    raise ValueError(f"{name} has no temporal tier in constraints.py")


def forbidden_edges(nodes: list, mode: str) -> set:
    """main: Step 2's main-model rule (earlier tier -> later tier only).
    temporal: only the hard rule (nothing points back in time, nothing into
    year), so same-tier edges are allowed. none: unconstrained."""
    if mode == "main":
        return {(a, b) for a, b in permutations(nodes, 2) if tier(a) >= tier(b)}
    if mode == "temporal":
        return {(a, b) for a, b in permutations(nodes, 2) if tier(a) > tier(b)}
    if mode == "none":
        return set()
    raise ValueError(f"Unknown constraint mode: {mode}")


def temporal_violations(edges: list) -> int:
    return sum(tier(a) > tier(b) for a, b in edges)


class BIC:
    """Decomposable BIC, higher is better: multinomial for the discretized
    table, linear-Gaussian for the continuous one."""

    def __init__(self, df: pd.DataFrame, discrete: bool):
        self.discrete = discrete
        self.n = len(df)
        self.data = {c: df[c].to_numpy() for c in df.columns}
        self.levels = {c: df[c].nunique() for c in df.columns}
        self._cache = {}

    def local(self, node: str, parents) -> float:
        parents = sorted(parents)
        key = (node, *parents)
        if key not in self._cache:
            fn = self._multinomial if self.discrete else self._gaussian
            self._cache[key] = fn(node, parents)
        return self._cache[key]

    def _multinomial(self, node: str, parents: list) -> float:
        table = pd.DataFrame({c: self.data[c] for c in [node] + parents})
        n_ijk = table.groupby([node] + parents).size()
        n_ij = n_ijk.groupby(level=parents).transform("sum") if parents else self.n
        loglik = float((n_ijk * np.log(n_ijk / n_ij)).sum())
        n_params = (self.levels[node] - 1) * int(np.prod([self.levels[p] for p in parents], dtype=int))
        return loglik - 0.5 * np.log(self.n) * n_params

    def _gaussian(self, node: str, parents: list) -> float:
        X = np.column_stack([np.ones(self.n)] + [self.data[p] for p in parents])
        y = self.data[node]
        residual = y - X @ np.linalg.lstsq(X, y, rcond=None)[0]
        loglik = -0.5 * self.n * (np.log(2 * np.pi * np.mean(residual ** 2)) + 1)
        return float(loglik - 0.5 * np.log(self.n) * (X.shape[1] + 1))

    def score(self, G: nx.DiGraph) -> float:
        return sum(self.local(v, G.predecessors(v)) for v in G)


def apply_move(G: nx.DiGraph, move: dict) -> nx.DiGraph:
    a, b = move["from"], move["to"]
    H = G.copy()
    if move["type"] == "add":
        H.add_edge(a, b)
    else:
        H.remove_edge(a, b)
        if move["type"] == "flip":
            H.add_edge(b, a)
    return H


def candidate_moves(G: nx.DiGraph, scorer: BIC, forbidden: set, tabu: list,
                    top_k: int, rng: np.random.Generator) -> list:
    """Top-k legal moves by BIC change. Exact ties (A->B vs. B->A for an
    otherwise unconnected pair always tie) are broken at random, so column
    order never decides an edge's direction."""
    moves = []
    for a, b in permutations(G.nodes, 2):
        if G.has_edge(a, b):
            moves.append({"type": "remove", "from": a, "to": b})
            if (b, a) not in forbidden:
                moves.append({"type": "flip", "from": a, "to": b})
        elif not G.has_edge(b, a) and (a, b) not in forbidden:
            moves.append({"type": "add", "from": a, "to": b})

    current = scorer.score(G)
    legal = []
    for move in moves:
        H = apply_move(G, move)
        if frozenset(H.edges) in tabu or not nx.is_directed_acyclic_graph(H):
            continue
        legal.append(dict(move, delta=round(scorer.score(H) - current, 6)))
    order = rng.permutation(len(legal))
    return sorted((legal[i] for i in order), key=lambda m: -m["delta"])[:top_k]


def run_reactbn(nodes: list, scorer: BIC, policy, forbidden: set, init_edges: list,
                rng: np.random.Generator, top_k: int = TOP_K, max_iter: int = MAX_ITER,
                tabu_length: int = TABU_LENGTH) -> dict:
    G = nx.DiGraph()
    G.add_nodes_from(nodes)
    G.add_edges_from(init_edges)
    if not nx.is_directed_acyclic_graph(G) or set(G.edges) & forbidden:
        raise InvalidRun("initial graph is cyclic or uses a forbidden edge")

    init_score = scorer.score(G)
    tabu = [frozenset(G.edges)]
    trace = []
    stopped = "max_iter"
    for step in range(1, max_iter + 1):
        moves = candidate_moves(G, scorer, forbidden, tabu, top_k, rng)
        if not moves:
            stopped = "no_legal_moves"
            break
        decision = policy.choose(G, scorer.score(G), moves, trace)
        index = decision["action_index"]
        entry = {"step": step, "best_delta": moves[0]["delta"], "n_candidates": len(moves), **decision}
        if index == STOP:
            trace.append(dict(entry, move=None))
            stopped = "policy"
            break
        move = moves[index]
        G = apply_move(G, move)
        tabu = (tabu + [frozenset(G.edges)])[-tabu_length:]
        trace.append(dict(entry, move=move, score=round(scorer.score(G), 4)))

    return {
        "init_edges": sorted(init_edges),
        "init_bic": round(init_score, 4),
        "edges": sorted(G.edges),
        "bic": round(scorer.score(G), 4),
        "n_moves": sum(t["move"] is not None for t in trace),
        "stopped": stopped,
        "trace": trace,
    }


def _adjacency(nodes: list, edges: list) -> np.ndarray:
    A = np.zeros((len(nodes), len(nodes)), dtype=int)
    for a, b in edges:
        A[nodes.index(a), nodes.index(b)] = 1
    return A


def cpdag(nodes: list, edges: list) -> np.ndarray:
    """A[i, j] = 1 for i -> j, and A[i, j] = A[j, i] = 1 for i -- j."""
    graph_nodes = {n: GraphNode(n) for n in nodes}
    dag = Dag(list(graph_nodes.values()))
    for a, b in edges:
        dag.add_directed_edge(graph_nodes[a], graph_nodes[b])
    A = np.zeros((len(nodes), len(nodes)), dtype=int)
    for edge in dag2cpdag(dag).get_graph_edges():
        i, j = nodes.index(edge.get_node1().get_name()), nodes.index(edge.get_node2().get_name())
        ends = str(edge.get_endpoint1()), str(edge.get_endpoint2())
        A[i, j] = ends[1] == "ARROW" or ends == ("TAIL", "TAIL")
        A[j, i] = ends[0] == "ARROW" or ends == ("TAIL", "TAIL")
    return A


def shd(nodes: list, edges: list, reference: list) -> int:
    """Structural Hamming distance between CPDAGs; a reversal counts once."""
    diff = cpdag(nodes, edges) != cpdag(nodes, reference)
    return int(np.triu(diff | diff.T).sum())


def nhd(nodes: list, edges: list, reference: list) -> float:
    """Share of the N x N directed adjacency matrix that differs."""
    return float((_adjacency(nodes, edges) != _adjacency(nodes, reference)).mean())


class GreedyPolicy:
    """Always the best BIC move, stopping when none improves: plain BIC hill
    climbing, i.e. ReActBN with the LLM's judgement taken out."""
    label = "greedy"

    def __init__(self, rng: np.random.Generator):
        pass

    def choose(self, G, score, moves, trace) -> dict:
        return {"action_index": 0 if moves[0]["delta"] > 0 else STOP}


class RandomPolicy:
    """Uniform over the candidates and 'stop', as in the authors' ablation."""
    label = "random"

    def __init__(self, rng: np.random.Generator):
        self.rng = rng

    def choose(self, G, score, moves, trace) -> dict:
        return {"action_index": int(self.rng.integers(-1, len(moves)))}


STAND_INS = {p.label: p for p in (GreedyPolicy, RandomPolicy)}
