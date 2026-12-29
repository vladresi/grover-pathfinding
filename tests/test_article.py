import math

import numpy as np
import pytest

from planner import article, search
from planner.grid import Grid


@pytest.mark.parametrize("cells,marks,r", [(100, 1, 7), (256, 1, 12), (1024, 1, 25), (1024, 30, 4)])
def test_simulation_matches_the_closed_form(cells, marks, r):
    marked = np.arange(cells) < marks
    p = article.grover_state(marked)
    assert math.floor(math.pi / 4 * math.sqrt(cells / marks)) == r
    assert p.sum() == pytest.approx(1)
    assert p[marked].sum() == pytest.approx(math.sin((2 * r + 1) * math.asin(math.sqrt(marks / cells))) ** 2)


def test_all_unmarked_cells_get_the_same_probability():
    marked = np.zeros((32, 32), bool)
    marked[7, 20] = True
    assert np.ptp(article.grover_state(marked)[~marked]) < 1e-12


def test_goal_marker_is_a_constant_penalty_per_step():
    rng = np.random.default_rng(0)
    free = rng.random((30, 30)) > 0.15
    free[0, 0] = free[29, 29] = True
    grid = Grid(free)
    p = article.goal_map(grid, 899)
    path, cost, n = article.article_search(grid, 0, 899, p, relax=True)
    _, flat_cost, m = article.article_search(grid, 0, 899, np.zeros_like(p), relax=True)
    assert search.path_cost(grid, path) == pytest.approx(cost) == pytest.approx(flat_cost)
    assert abs(n - m) <= 3
