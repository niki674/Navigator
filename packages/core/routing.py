"""Weighted, undirected indoor graph. Costs use plan units."""
import heapq
import math


def connect(graph, a, b, cost):
    if not math.isfinite(cost) or cost < 0:
        raise ValueError("Invalid edge cost")
    if a == b:
        return
    graph.setdefault(a, {})[b] = graph.setdefault(b, {})[a] = min(
        graph.get(a, {}).get(b, math.inf), cost)


def tree(graph, start):
    distance, parent = {start: 0}, {}
    queue = [(0, start)]
    while queue:
        cost, here = heapq.heappop(queue)
        if cost != distance[here]:
            continue
        for other, weight in graph.get(here, {}).items():
            candidate = cost + weight
            if candidate < distance.get(other, math.inf):
                distance[other], parent[other] = candidate, here
                heapq.heappush(queue, (candidate, other))
    return parent, distance


def path(parent, start, end):
    result = [end]
    while result[-1] != start:
        if result[-1] not in parent:
            return []
        result.append(parent[result[-1]])
    return result[::-1]
