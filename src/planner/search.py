"""One best-first search shared by all planners, plus BFS and an exact map."""
from collections import deque
from heapq import heappop, heappush
import math

EPS = 1e-9


def _path(parent, start, goal):
    path = [goal]
    while path[-1] != start:
        path.append(parent[path[-1]])
    return path[::-1]


def best_first(grid, start, goal, h, tie=None, trace=None):
    """A* with re-opening. Returns (path, cost, number of expansions).

    h    list with one value per cell (all zeros gives Dijkstra)
    tie  list, smaller first among equal f; default prefers the larger g
    trace  optional list that receives the cells in expansion order
    """
    inf = math.inf
    g = [inf] * grid.size
    parent = [-1] * grid.size
    closed = [False] * grid.size
    neighbours = grid.neighbours
    g[start] = 0.0
    heap = [(round(h[start], 9), 0.0, 0.0, start)]
    expanded = 0
    while heap:
        _, _, minus_g, u = heappop(heap)
        gu = -minus_g
        if closed[u] or gu > g[u] + EPS:
            continue
        closed[u] = True
        expanded += 1
        if trace is not None:
            trace.append(u)
        if u == goal:
            return _path(parent, start, goal), gu, expanded
        for v, step in neighbours[u]:
            new = gu + step
            if new < g[v] - EPS:
                g[v] = new
                parent[v] = u
                closed[v] = False
                heappush(heap, (round(new + h[v], 9),
                                -new if tie is None else tie[v], -new, v))
    return None, inf, expanded


def bfs(grid, start, goal):
    """Fewest moves, which is not the lowest cost when diagonals cost sqrt(2)."""
    parent = [-2] * grid.size
    parent[start] = -1
    queue = deque([start])
    expanded = 0
    while queue:
        u = queue.popleft()
        expanded += 1
        if u == goal:
            path = _path(parent, start, goal)
            return path, path_cost(grid, path), expanded
        for v, _ in grid.neighbours[u]:
            if parent[v] == -2:
                parent[v] = u
                queue.append(v)
    return None, math.inf, expanded


def distance_map(grid, goal):
    """Exact distance from every cell to the goal and the next cell to take."""
    dist = [math.inf] * grid.size
    nxt = [-1] * grid.size
    dist[goal] = 0.0
    heap = [(0.0, goal)]
    while heap:
        d, u = heappop(heap)
        if d > dist[u] + EPS:
            continue
        for v, step in grid.neighbours[u]:
            if d + step < dist[v] - EPS:
                dist[v] = d + step
                nxt[v] = u
                heappush(heap, (d + step, v))
    return dist, nxt


def follow(dist, nxt, start, goal):
    """Read a path from the exact map. No search is needed."""
    path = [start]
    while path[-1] != goal:
        path.append(nxt[path[-1]])
    return path, dist[start], len(path)


def path_cost(grid, path):
    return sum(dict(grid.neighbours[a])[b] for a, b in zip(path, path[1:]))
