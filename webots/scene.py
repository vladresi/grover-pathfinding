"""Shared by the world generator and the controllers: maps, planning, geometry."""
import itertools
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from article_replication import GOAL, N, START, maps, rectangles  # noqa: E402
from planner import article, search  # noqa: E402

CELL = 0.25          # m; wider than the robot, so a free cell is always wide enough
SIZE = N * CELL
SEARCH_SPEED = 120   # cells per second in the floor animation (not the real planning time)
PLANNERS = {"astar": "A* (Euclidean)", "grover": "Grover, block markers"}
CAD = {s["name"]: s["value"] for s in json.loads((ROOT / "cad/robot.json").read_text(encoding="utf-8")) if s["cmd"] == "add_parameter"}
RADIUS = CAD["body_d"] / 2000
WHEEL_R = CAD["wheel_d"] / 2000
TRACK = CAD["track"] / 1000


def load_grid(index):
    """Map number `index` of the replication experiment, not hand picked."""
    return next(itertools.islice(maps(rectangles, False, index + 1), index, None))[0]


def plan(grid, start, planner):
    """Return (path, length in cells, cells in expansion order)."""
    trace = []
    if planner == "astar":
        rows, cols = np.mgrid[:N, :N]
        h = np.hypot(rows - GOAL // N, cols - GOAL % N).ravel().tolist()
        path, length, _ = search.best_first(grid, start, GOAL, h, trace=trace)
    else:
        path, length, _ = article.article_search(grid, start, GOAL, article.block_map(grid, start, GOAL), trace=trace)
    return path, length, trace


def centre(cell):
    r, c = divmod(cell, N)
    return (c + 0.5) * CELL - SIZE / 2, (r + 0.5) * CELL - SIZE / 2


def cell_at(x, y):
    c, r = int((x + SIZE / 2) // CELL), int((y + SIZE / 2) // CELL)
    return r * N + c if 0 <= r < N and 0 <= c < N else None


def surprise_cell(grid):
    """The cell where an unannounced box appears: on the A* path, 55% of the way."""
    path = plan(grid, START, "astar")[0]
    return path[int(0.55 * len(path))]
