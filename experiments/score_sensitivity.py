"""Does the conclusion depend on how we defined the score c_v?

Counts nodes only (no timing), so maps can safely run in parallel.
"""
import csv
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter

from benchmark import make_case
from planner import grover, search

OUT = Path(__file__).resolve().parents[1] / "results"
MAPS, QUERIES = 30, 30


def scores(grid, goal):
    octile = grid.octile(goal)
    closeness = np.where(grid.free, 1 - octile / (octile.max() + 1), 0)
    openness = np.where(grid.free, uniform_filter(grid.free.astype(float), 3, mode="constant"), 0)
    dist = np.array(search.distance_map(grid, goal)[0]).reshape(octile.shape)
    finite = np.isfinite(dist)
    ideal = np.zeros_like(dist)
    ideal[finite] = 1 - dist[finite] / (dist[finite].max() + 1)
    return {"closeness x openness (used)": closeness * openness, "closeness": closeness,
            "openness": openness, "exact distance (ideal, not practical)": ideal}


def run(case):
    n, density, index = case
    grid, goal, starts, _ = make_case(n, density, index, QUERIES)
    octile = grid.octile(goal)
    base = [search.best_first(grid, s, goal, octile.ravel().tolist()) for s in starts]
    rows = []
    for name, score in scores(grid, goal).items():
        for k in (0, 1, 2):
            h = (octile - np.log(grover.grover_probability(score, k))).ravel().tolist()
            res = [search.best_first(grid, s, goal, h) for s in starts]
            rows.append([n, density, index, name, k,
                         sum(r[2] for r in res) / sum(b[2] for b in base),
                         np.mean([r[1] > b[1] + 1e-6 for r, b in zip(res, base)])])
    return rows


if __name__ == "__main__":
    cases = list(product((30, 64), (0.10, 0.25, 0.40), range(MAPS)))
    with ProcessPoolExecutor(4) as pool:
        rows = [r for part in pool.map(run, cases, chunksize=5) for r in part]
    with open(OUT / "score_sensitivity.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow("size density map score k nodes_vs_astar non_optimal".split())
        writer.writerows(rows)
    lines = ["# Sensitivity to the score c_v", "", "Median over maps of nodes relative to A*, and share of non-optimal paths.", "",
             "| Size | Obstacles | Score | k | Nodes vs A* | Non-optimal |", "|---|---|---|---|---|---|"]
    for key in sorted({tuple(r[:2] + r[3:5]) for r in rows}):
        sel = [r for r in rows if tuple(r[:2] + r[3:5]) == key]
        lines.append(f"| {key[0]} | {key[1]:.0%} | {key[2]} | {key[3]} | {np.median([r[5] for r in sel]):.2f} | {np.mean([r[6] for r in sel]):.1%} |")
    (OUT / "score_sensitivity.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
