"""Transparent dependency-aware chaos experiment prioritization."""

from collections import deque
from typing import Any

FAULT_TYPES = ("failure", "latency", "timeout")


def downstream_counts(nodes: list[str], edges: list[tuple[str, str]]) -> dict[str, int]:
    """Count distinct downstream nodes reachable from each workflow node."""
    graph = {node: [] for node in nodes}
    for source, target in edges:
        graph.setdefault(source, []).append(target)
        graph.setdefault(target, [])

    counts: dict[str, int] = {}
    for source in nodes:
        visited: set[str] = set()
        queue = deque(graph[source])
        while queue:
            node = queue.popleft()
            if node in visited:
                continue
            visited.add(node)
            queue.extend(graph[node])
        counts[source] = len(visited)
    return counts


def generate_candidates(nodes: list[str]) -> list[dict[str, str]]:
    return [
        {"target_component": node, "fault_type": fault_type}
        for node in nodes
        for fault_type in FAULT_TYPES
    ]


def prioritize(
    candidates: list[dict[str, str]],
    impact: dict[str, int],
    history: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Score candidates using structure, observed impact, and exploration value."""
    history = history or []
    maximum_impact = max(impact.values(), default=0) or 1
    observed: dict[tuple[str, str], float] = {}
    tested: set[tuple[str, str]] = set()

    for result in history:
        key = (result["target_component"], result["fault_type"])
        tested.add(key)
        observed[key] = max(observed.get(key, 0.0), float(result.get("impact_score", 0)))

    ranked = []
    for candidate in candidates:
        key = (candidate["target_component"], candidate["fault_type"])
        dependency_score = impact.get(candidate["target_component"], 0) / maximum_impact
        historical_score = observed.get(key, 0.0)
        exploration_score = 0.0 if key in tested else 1.0
        score = (
            0.50 * dependency_score
            + 0.30 * historical_score
            + 0.20 * exploration_score
        )
        ranked.append({
            **candidate,
            "priority_score": round(score, 4),
            "reason": (
                f"downstream impact={dependency_score:.2f}, "
                f"historical impact={historical_score:.2f}, "
                f"exploration={'new' if exploration_score else 'tested'}"
            ),
        })

    return sorted(ranked, key=lambda item: item["priority_score"], reverse=True)
