import numpy as np
import pytest
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra as scipy_dijkstra

from planner import grover, search
from planner.grid import Grid, largest_component, random_grid


def cases(count=200):
    for seed in range(count):
        rng = np.random.default_rng(seed)
        grid = random_grid(int(rng.integers(8, 25)), rng.choice([0.1, 0.25, 0.4]), rng)
        cells = largest_component(grid)
        if len(cells) > 1:
            start, goal = map(int, rng.choice(cells, 2, replace=False))
            yield grid, start, goal


def test_distances_match_scipy():
    for grid, _, goal in cases(60):
        rows, cols, w = [], [], []
        for u, ns in enumerate(grid.neighbours):
            for v, c in ns:
                rows.append(u); cols.append(v); w.append(c)
        ref = scipy_dijkstra(csr_matrix((w, (rows, cols)), (grid.size,) * 2), indices=goal)
        np.testing.assert_allclose(search.distance_map(grid, goal)[0], ref)


def test_admissible_planners_are_optimal_and_paths_valid():
    for grid, start, goal in cases():
        dist, nxt = search.distance_map(grid, goal)
        octile = grid.octile(goal).ravel()
        scaled, _ = grover.scaled_heuristic(grover.raw_heuristic(grid, goal), dist)
        finite = np.isfinite(dist)
        for h in (octile, scaled):
            assert np.all(h[finite] <= np.asarray(dist)[finite] + 1e-9)
        h = octile.tolist()
        results = [
            search.best_first(grid, start, goal, [0.0] * grid.size),
            search.best_first(grid, start, goal, h),
            search.best_first(grid, start, goal, scaled.tolist()),
            search.best_first(grid, start, goal, h, grover.tie_break(grid, goal).tolist()),
            search.follow(dist, nxt, start, goal),
        ]
        for path, cost, _ in results:
            assert cost == pytest.approx(dist[start])
            assert search.path_cost(grid, path) == pytest.approx(cost)
            assert path[0] == start and path[-1] == goal


def test_inadmissible_planners_still_return_valid_paths():
    for grid, start, goal in cases():
        best = search.distance_map(grid, goal)[0][start]
        raw = grover.raw_heuristic(grid, goal).tolist()
        for path, cost, _ in (search.best_first(grid, start, goal, raw), search.bfs(grid, start, goal)):
            assert search.path_cost(grid, path) == pytest.approx(cost)
            assert cost >= best - 1e-9


def test_raw_formula_is_not_admissible():
    """Counterexample: on an empty map the octile distance is already exact."""
    grid = Grid(np.ones((10, 10), bool))
    dist = np.asarray(search.distance_map(grid, 55)[0])
    assert np.max(grover.raw_heuristic(grid, 55) - dist) > 0.1


def test_no_corner_cutting_and_unreachable():
    grid = Grid([[1, 0], [0, 1]])
    assert search.best_first(grid, 0, 3, [0.0] * 4)[0] is None
    assert search.bfs(grid, 0, 3)[0] is None
