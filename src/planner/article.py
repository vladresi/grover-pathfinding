"""The method as written in the article (Kolota, Mechatronics 121, 103604).

Eq. 5-7   Grover state simulated on a grid register with marked cells
Eq. 8     r = floor(pi/4 * sqrt(N / |M|))
Eq. 10    Cost(v) = cost(u) + w(u, v) + gamma * (1 - P(v)),  gamma = 1
Alg. 3    a cell is marked visited when it is pushed, not when it is popped
"""
from heapq import heappop, heappush
import math

import numpy as np

from .search import EPS, _path, path_cost


def grover_state(marked, iterations=None):
    """Probability of every cell after the Grover iterations (Eq. 5-8)."""
    marked = np.asarray(marked, bool)
    if iterations is None:
        iterations = math.floor(math.pi / 4 * math.sqrt(marked.size / marked.sum()))
    a = np.full(marked.shape, 1 / math.sqrt(marked.size))
    for _ in range(iterations):
        a = np.where(marked, -a, a)  # oracle
        a = 2 * a.mean() - a         # diffusion
    return a ** 2


def goal_map(grid, goal):
    """One marker, the goal, on the smallest power-of-two register."""
    side = 2 ** math.ceil(math.log2(max(grid.height, grid.width)))
    marked = np.zeros((side, side), bool)
    marked[divmod(goal, grid.width)] = True
    return grover_state(marked)[:grid.height, :grid.width]


def block_map(grid, start, goal, block=10, iterations=None):
    """One marker per 10 x 10 block, r = 7, as in Section 3.3.

    The article leaves the macro planner open. Here it is the straight block
    route from start to goal, marking the free cell nearest each block centre.
    """
    p = np.full((grid.height, grid.width), 1 / block ** 2)
    br, bc = (x // block for x in divmod(start, grid.width))
    gr, gc = (x // block for x in divmod(goal, grid.width))
    while True:
        r0, c0 = br * block, bc * block
        free = np.argwhere(grid.free[r0:r0 + block, c0:c0 + block])
        if (br, bc) == (gr, gc):
            cell = np.array(divmod(goal, grid.width)) - (r0, c0)
        else:
            cell = free[np.argmin(((free - (block - 1) / 2) ** 2).sum(1))]
        marked = np.zeros((block, block), bool)
        marked[tuple(cell)] = True
        p[r0:r0 + block, c0:c0 + block] = grover_state(marked, iterations)
        if (br, bc) == (gr, gc):
            return p
        br += int(np.sign(gr - br))
        bc += int(np.sign(gc - bc))


def path_map(grid, path):
    """Unrealistic best case: the oracle already knows a shortest path.

    Scaled to a maximum of 1, otherwise the probability is shared between the
    marked cells and the guidance almost disappears.
    """
    marked = np.zeros(grid.size, bool)
    marked[path] = True
    p = grover_state(marked.reshape(grid.height, grid.width))
    return p / p.max()


def article_search(grid, start, goal, p, gamma=1.0, relax=False, trace=None):
    """Algorithm 3. relax=True lets a better route replace an earlier one."""
    penalty = (gamma * (1 - p)).ravel().tolist()
    inf = math.inf
    cost = [inf] * grid.size
    parent = [-1] * grid.size
    cost[start] = 0.0
    heap = [(0.0, start)]
    expanded = 0
    while heap:
        c, u = heappop(heap)
        if c > cost[u] + EPS:
            continue
        expanded += 1
        if trace is not None:
            trace.append(u)
        if u == goal:
            path = _path(parent, start, goal)
            return path, path_cost(grid, path), expanded
        for v, step in grid.neighbours[u]:
            new = c + step + penalty[v]
            if (new < cost[v] - EPS) if relax else cost[v] == inf:
                cost[v] = new
                parent[v] = u
                heappush(heap, (new, v))
    return None, inf, expanded
