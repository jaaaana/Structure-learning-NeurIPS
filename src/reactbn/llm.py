"""The Claude side of ReActBN: PromptBN's starting graph and the per-step choice."""
import json

import networkx as nx

from constraints import _base_name
from reactbn.model import STOP, InvalidRun, forbidden_edges, tier

DEFAULT_MODEL = "claude-sonnet-5-6"
DEFAULT_EFFORT = "medium"
MAX_ATTEMPTS = 3
MAX_TOKENS = 16000

# What each variable is, from refresh_citations.py. Deliberately says nothing
# about what Steps 1-5 found, so the LLM cannot echo our own results back.
DESCRIPTIONS = {
    "year": "Calendar year t of the topic-year observation.",
    "topic_share_t1": "Share of all NeurIPS papers in year t-1 that belong to the topic.",
    "cross_topic_rate_t1": "Share of the topic's authors in year t-1 who also published in at least "
                           "one other NeurIPS topic that year.",
    "connectivity_t1": "Mean number of co-authors per author in the topic's co-authorship graph in year t-1.",
    "modularity_t1": "Modularity of the topic's co-authorship graph in year t-1: how strongly it splits "
                     "into separate author communities.",
    "topic_share_t": "Share of all NeurIPS papers in year t that belong to the topic.",
    "log1p_median_c2": "log(1 + median citations) that the topic's year-t papers received within two years.",
}

SYSTEM = (
    "You are an expert in Bayesian network structure learning and in the science of science. "
    "The data are a panel of NeurIPS research topics; each row is one topic in one year t."
)

CONSTRAINT_TEXT = {
    "main": "Edges may only go from an earlier time group to a later one. The groups, in order, are:\n{groups}\n"
            "Edges inside a group and edges back in time are not allowed.",
    "temporal": "Edges may not go back in time. The time groups, in order, are:\n{groups}\n"
                "Edges inside a group are allowed.",
    "none": "Any directed edge is allowed as long as the graph stays acyclic.",
}

PROMPTBN = """Construct a Bayesian network over the variables below from domain knowledge alone. No data are shown.

Variables:
{variables}

Constraints:
{constraints}
The graph must be acyclic.

Give the graph twice, and make the two versions agree exactly:
1. "nodes": every variable once, with the list of its parents (empty if it has none).
2. "edges": every edge once, with a short justification.
Include an edge only where you expect a direct dependence that the other variables do not already explain."""

REACT = """You are refining a Bayesian network structure one edge change at a time.

Variables:
{variables}

Constraints:
{constraints}

Current edges:
{edges}

Current BIC score (higher is better, {n} observations): {score:.2f}

Changes made so far:
{history}

Candidate actions, best BIC change first:
{actions}

The BIC change measures how the action alters the penalised fit to this sample. The sample is small, so a \
change near zero is weak evidence either way, and the score cannot tell some edge directions apart. Weigh it \
against what you know about the variables. Actions that would break a constraint, create a cycle, or return to \
a graph already visited have been left out.

Choose the action you are most confident improves the network, or -1 to stop if none does. \
Give your reasoning, the action index, and your confidence from 0 to 1."""


def _object(**properties) -> dict:
    return {"type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False}


def _promptbn_schema(nodes: list) -> dict:
    name = {"type": "string", "enum": nodes}
    return _object(
        nodes={"type": "array", "items": _object(name=name, parents={"type": "array", "items": name})},
        edges={"type": "array", "items": _object(**{"from": name, "to": name, "justification": {"type": "string"}})},
    )


def _react_schema(n_actions: int) -> dict:
    return _object(
        reasoning={"type": "string"},
        action_index={"type": "integer", "enum": list(range(STOP, n_actions))},
        confidence={"type": "number"},
    )


def describe_variables(nodes: list, discrete: bool) -> str:
    kind = "three ordered levels (tertiles)" if discrete else "continuous"
    lines = []
    for n in nodes:
        note = ", log-transformed" if n.endswith("_log") else ""
        lines.append(f"- {n}: {DESCRIPTIONS[_base_name(n)]} Distribution: {kind}{note}.")
    return "\n".join(lines)


def describe_constraints(nodes: list, mode: str) -> str:
    groups = [[n for n in nodes if tier(n) == t] for t in range(3)]
    text = "\n".join(f"{i}. {', '.join(g)}" for i, g in enumerate(groups, 1))
    return CONSTRAINT_TEXT[mode].format(groups=text)


def check_promptbn(answer: dict, nodes: list, mode: str) -> list:
    """The paper's dual validation (both versions agree, acyclic) plus our constraints."""
    if sorted(n["name"] for n in answer["nodes"]) != sorted(nodes):
        raise ValueError('"nodes" must list every variable exactly once')
    from_nodes = {(p, n["name"]) for n in answer["nodes"] for p in n["parents"]}
    from_edges = {(e["from"], e["to"]) for e in answer["edges"]}
    if from_nodes != from_edges:
        raise ValueError(f'"nodes" and "edges" disagree on: {sorted(from_nodes ^ from_edges)}')
    illegal = from_edges & forbidden_edges(nodes, mode)
    if illegal:
        raise ValueError(f"these edges break the constraints: {sorted(illegal)}")
    if not nx.is_directed_acyclic_graph(nx.DiGraph(from_edges)):
        raise ValueError("the graph contains a cycle")
    return sorted(from_edges)


def check_react(answer: dict, n_actions: int) -> dict:
    if not STOP <= answer["action_index"] < n_actions:
        raise ValueError(f"action_index must be between {STOP} and {n_actions - 1}")
    return answer


class ClaudePolicy:
    def __init__(self, client, model: str, effort: str, nodes: list, discrete: bool, mode: str, n_rows: int):
        self.client = client
        self.model = model
        self.effort = effort
        self.nodes = nodes
        self.mode = mode
        self.n_rows = n_rows
        self.variables = describe_variables(nodes, discrete)
        self.constraints = describe_constraints(nodes, mode)
        self.usage = {"calls": 0, "input_tokens": 0, "output_tokens": 0}

    def _ask(self, prompt: str, schema: dict, check):
        """One validated answer. An unusable one is asked for again; after
        MAX_ATTEMPTS the run is invalid. It never falls back to a default
        action, which would pass off a greedy step as the LLM's choice."""
        problem = None
        for _ in range(MAX_ATTEMPTS):
            retry = f"\n\nA previous answer was rejected: {problem}." if problem else ""
            response = self.client.messages.create(
                model=self.model, max_tokens=MAX_TOKENS, system=SYSTEM,
                output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": schema}},
                messages=[{"role": "user", "content": prompt + retry}],
            )
            self.usage["calls"] += 1
            self.usage["input_tokens"] += response.usage.input_tokens
            self.usage["output_tokens"] += response.usage.output_tokens
            if response.stop_reason != "end_turn":
                problem = f"it ended with {response.stop_reason}"
                continue
            text = [b.text for b in response.content if b.type == "text"]
            try:
                return check(json.loads(text[-1]))
            except (ValueError, KeyError, IndexError, TypeError) as e:
                problem = str(e) or type(e).__name__
        raise InvalidRun(f"no usable answer in {MAX_ATTEMPTS} attempts; last problem: {problem}")

    def initial_graph(self) -> list:
        prompt = PROMPTBN.format(variables=self.variables, constraints=self.constraints)
        return self._ask(prompt, _promptbn_schema(self.nodes),
                         lambda a: check_promptbn(a, self.nodes, self.mode))

    def choose(self, G, score, moves, trace) -> dict:
        prompt = REACT.format(
            variables=self.variables, constraints=self.constraints, n=self.n_rows, score=score,
            edges="\n".join(f"- {a} -> {b}" for a, b in G.edges) or "(none)",
            history="\n".join(f"- {t['move']['type']} {t['move']['from']} -> {t['move']['to']} "
                              f"(BIC change {t['move']['delta']:+.2f})" for t in trace) or "(none)",
            actions="\n".join(f"{i}: {m['type']} {m['from']} -> {m['to']} (BIC change {m['delta']:+.2f})"
                              for i, m in enumerate(moves)),
        )
        return self._ask(prompt, _react_schema(len(moves)), lambda a: check_react(a, len(moves)))
