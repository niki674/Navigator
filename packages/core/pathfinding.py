import heapq
from typing import Dict, List, Optional, Tuple
from PyQt5.QtCore import QPointF

from packages.core.geometry import (
    distance,
    find_segments_intersection,
    project_point_onto_segment,
)
from packages.core.models import CorridorSegment, MapPoint, PointType


class VirtualGraph:
    """Динамический граф для поиска пути на этаже."""

    def __init__(self):
        self.adj: Dict[Tuple[float, float], List[Tuple[Tuple[float, float], float]]] = {}

    def add_edge(self, p1: Tuple[float, float], p2: Tuple[float, float]):
        dist = distance(p1, p2)
        if dist < 1e-5:
            return
        self.adj.setdefault(p1, []).append((p2, dist))
        self.adj.setdefault(p2, []).append((p1, dist))


def dijkstra_find_path(
    graph: VirtualGraph, start: Tuple[float, float], end: Tuple[float, float]
) -> Optional[List[Tuple[float, float]]]:
    """Поиск кратчайшего пути по координатам в виртуальном графе."""
    distances = {start: 0.0}
    previous = {}
    queue = [(0.0, start)]

    while queue:
        current_dist, current_node = heapq.heappop(queue)

        if current_node == end:
            path = []
            curr = end
            while curr in previous:
                path.append(curr)
                curr = previous[curr]
            path.append(start)
            return path[::-1]

        if current_dist > distances.get(current_node, float("inf")):
            continue

        for neighbor, weight in graph.adj.get(current_node, []):
            new_dist = current_dist + weight
            if new_dist < distances.get(neighbor, float("inf")):
                distances[neighbor] = new_dist
                previous[neighbor] = current_node
                heapq.heappush(queue, (new_dist, neighbor))

    return None


def qpoint_to_tuple(pt: QPointF) -> Tuple[float, float]:
    return (float(pt.x()), float(pt.y()))


def calculate_path_length(path: List[Tuple[float, float]]) -> float:
    """Вычисляет общую длину пути по списку координат."""
    total = 0.0
    for i in range(len(path) - 1):
        total += distance(path[i], path[i + 1])
    return total


def build_floor_graph(points_db, corridors, floor):
    """Split each corridor at all intersections and door projections together."""
    graph = VirtualGraph()
    segments = []
    for c in corridors:
        a, b = ((c.start_node_id, c.end_node_id)
                if isinstance(c, CorridorSegment) else c[:2])
        if a not in points_db or b not in points_db:
            continue
        if not (points_db[a].floor == points_db[b].floor == floor == getattr(c, 'floor', floor)):
            continue
        segments.append((qpoint_to_tuple(points_db[a].coords),
                         qpoint_to_tuple(points_db[b].coords)))
    cuts = [set(pair) for pair in segments]
    for i, ab in enumerate(segments):
        for j in range(i):
            crossing = find_segments_intersection(*ab, *segments[j])
            if crossing is not None:
                cuts[i].add(crossing)
                cuts[j].add(crossing)
    for p in points_db.values():
        if p.floor != floor or p.point_type == PointType.REGULAR or not segments:
            continue
        xy = qpoint_to_tuple(p.coords)
        options = [project_point_onto_segment(xy,*pair) for pair in segments]
        index = min(range(len(options)),key=lambda i: options[i][1])
        projection = options[index][0]
        cuts[index].add(projection)
        graph.add_edge(xy, projection)
    for (a,b), split in zip(segments,cuts):
        ordered = sorted(split,key=lambda xy: distance(a,xy))
        for u,v in zip(ordered,ordered[1:]):
            graph.add_edge(u,v)
    return graph


def build_full_route(points_db, corridors, start_id, end_id):
    from packages.core.routing import connect, tree, path

    if start_id not in points_db or end_id not in points_db:
        return [], "Одна из выбранных точек не найдена."

    def key(p):
        return p.floor, *qpoint_to_tuple(p.coords)

    graph, known, stairs = {}, {}, {}
    for p in points_db.values():
        known[key(p)] = p
        if p.point_type == PointType.STAIR and p.name.strip():
            stairs[p.floor, p.name.strip()] = key(p)
    for (floor, name), a in stairs.items():
        b = stairs.get((floor+1, name))
        if b is not None:
            connect(graph,a,b,95)
    for floor in {p.floor for p in points_db.values()}:
        layer = build_floor_graph(points_db,corridors,floor)
        for a, neighbors in layer.adj.items():
            for b, cost in neighbors:
                connect(graph,(floor,*a),(floor,*b),cost)
    start, end = key(points_db[start_id]), key(points_db[end_id])
    keys = path(tree(graph,start)[0],start,end)
    if not keys:
        return [], "Нет связного маршрута."
    result = [known.get(k) or MapPoint(-1,'',QPointF(*k[1:]),k[0]) for k in keys]
    result[0], result[-1] = points_db[start_id], points_db[end_id]
    return result, "Маршрут построен."
