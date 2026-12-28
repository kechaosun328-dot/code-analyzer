"""Graph algorithms used by CodeGraph.

The dependency graph is directed: an edge A -> B means "A imports B".
Keeping the algorithms dependency-free makes the project easy to run and
easy to study.
"""

from __future__ import annotations

from collections import defaultdict


def strongly_connected_components(graph: dict[str, list[str]]) -> list[list[str]]:
    """Return strongly connected components using Tarjan's algorithm.

    Tarjan runs in O(V + E). A component with more than one node is a
    dependency cycle; a single node with a self-edge is also a cycle.
    The implementation is iterative so very deep import chains do not hit
    Python's recursion limit.
    """
    index_counter = 0
    stack: list[str] = []
    lowlink: dict[str, int] = {}
    index: dict[str, int] = {}
    on_stack: set[str] = set()
    components: list[list[str]] = []

    for root in graph:
        if root in index:
            continue
        work: list[tuple[str, int]] = [(root, 0)]
        while work:
            node, child_pos = work[-1]
            if child_pos == 0:
                index[node] = index_counter
                lowlink[node] = index_counter
                index_counter += 1
                stack.append(node)
                on_stack.add(node)

            neighbours = graph.get(node, [])
            descended = False
            while child_pos < len(neighbours):
                neighbour = neighbours[child_pos]
                child_pos += 1
                if neighbour not in graph:
                    continue
                if neighbour not in index:
                    work[-1] = (node, child_pos)
                    work.append((neighbour, 0))
                    descended = True
                    break
                if neighbour in on_stack:
                    lowlink[node] = min(lowlink[node], index[neighbour])
            if descended:
                continue

            work.pop()
            if work:
                parent = work[-1][0]
                lowlink[parent] = min(lowlink[parent], lowlink[node])

            if lowlink[node] == index[node]:
                component: list[str] = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    component.append(member)
                    if member == node:
                        break
                components.append(sorted(component))

    return components


def find_cycles(graph: dict[str, list[str]]) -> list[list[str]]:
    """Return only the components that represent real dependency cycles."""
    cycles = []
    for component in strongly_connected_components(graph):
        if len(component) > 1:
            cycles.append(component)
        elif component and component[0] in graph.get(component[0], []):
            cycles.append(component)
    return sorted(cycles)


def pagerank(
    graph: dict[str, list[str]], damping: float = 0.85, iterations: int = 100
) -> dict[str, float]:
    """Rank modules by structural importance with a small PageRank.

    A module imported by many important modules receives a high score.
    Scores are normalised so the most central module is 1.0, which makes
    them easier to compare in reports.
    """
    nodes = list(graph)
    if not nodes:
        return {}

    incoming: dict[str, list[str]] = defaultdict(list)
    for source, targets in graph.items():
        for target in targets:
            if target in graph:
                incoming[target].append(source)

    rank = {node: 1.0 / len(nodes) for node in nodes}
    for _ in range(iterations):
        dangling = sum(rank[node] for node in nodes if not graph.get(node))
        new_rank: dict[str, float] = {}
        for node in nodes:
            contribution = sum(
                rank[source] / max(1, len(graph[source]))
                for source in incoming.get(node, [])
            )
            new_rank[node] = (
                (1 - damping) / len(nodes)
                + damping * (contribution + dangling / len(nodes))
            )
        if sum(abs(new_rank[n] - rank[n]) for n in nodes) < 1e-9:
            rank = new_rank
            break
        rank = new_rank

    maximum = max(rank.values()) or 1.0
    return {node: round(score / maximum, 4) for node, score in sorted(rank.items())}
