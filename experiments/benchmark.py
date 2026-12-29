"""Run all planners on random maps and write results/queries.csv and k_sweep.csv."""
import argparse
import csv
from pathlib import Path
from time import perf_counter

import numpy as np

from planner import grover, search
from planner.grid import largest_component, random_grid

OUT = Path(__file__).resolve().parents[1] / "results"
MS = 1000.0


def planners(grid, goal):
    """Yield (name, precompute ms, query function). Tables are timed as precompute."""
    t = perf_counter()
    zeros = [0.0] * grid.size
    yield "dijkstra", (perf_counter() - t) * MS, lambda s: search.best_first(grid, s, goal, zeros)

    yield "bfs", 0.0, lambda s: search.bfs(grid, s, goal)

    t = perf_counter()
    octile = grid.octile(goal).ravel().tolist()
    t_octile = (perf_counter() - t) * MS
    yield "astar", t_octile, lambda s: search.best_first(grid, s, goal, octile)

    t = perf_counter()
    weighted = (1.2 * grid.octile(goal)).ravel().tolist()
    yield "weighted_astar", (perf_counter() - t) * MS, lambda s: search.best_first(grid, s, goal, weighted)

    t = perf_counter()
    raw_array = grover.raw_heuristic(grid, goal)
    raw = raw_array.tolist()
    t_raw = (perf_counter() - t) * MS
    yield "grover_raw", t_raw, lambda s: search.best_first(grid, s, goal, raw)

    t = perf_counter()
    tie = grover.tie_break(grid, goal).tolist()
    yield "grover_tie", t_octile + (perf_counter() - t) * MS, lambda s: search.best_first(grid, s, goal, octile, tie)

    t = perf_counter()
    dist, nxt = search.distance_map(grid, goal)
    t_exact = (perf_counter() - t) * MS
    yield "exact_map", t_exact, lambda s: search.follow(dist, nxt, s, goal)

    t = perf_counter()
    scaled = grover.scaled_heuristic(raw_array, dist)[0].tolist()
    yield "grover_scaled", t_raw + t_exact + (perf_counter() - t) * MS, lambda s: search.best_first(grid, s, goal, scaled)


def make_case(n, density, index, queries):
    rng = np.random.default_rng([2026, n, int(density * 100), index])
    grid = random_grid(n, density, rng)
    cells = largest_component(grid)
    goal = int(rng.choice(cells))
    others = cells[cells != goal]
    starts = rng.choice(others, queries, replace=len(others) < queries).tolist()
    connected = (len(cells) / grid.free.sum()) ** 2
    return grid, goal, starts, connected


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="small run, written to results/quick")
    quick = parser.parse_args().quick
    sizes, maps, queries = ((30, 64), 4, 10) if quick else ((30, 64, 128), 30, 100)
    out = OUT / "quick" if quick else OUT
    out.mkdir(parents=True, exist_ok=True)

    with open(out / "queries.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow("size density map query planner precompute_ms query_ms expanded cost optimal connected".split())
        for n in sizes:
            for density in (0.10, 0.25, 0.40):
                for index in range(maps):
                    grid, goal, starts, connected = make_case(n, density, index, queries)
                    optimal = search.distance_map(grid, goal)[0]
                    items = list(planners(grid, goal))
                    # rotate the order so no planner always runs first
                    shift = index % len(items)
                    for name, pre, query in items[shift:] + items[:shift]:
                        for q, start in enumerate(starts):
                            t = perf_counter()
                            _, cost, expanded = query(start)
                            ms = (perf_counter() - t) * MS
                            writer.writerow([n, density, index, q, name, f"{pre:.5f}", f"{ms:.5f}", expanded,
                                             f"{cost:.9f}", f"{optimal[start]:.9f}", f"{connected:.4f}"])
                print(f"{n}x{n}, {density:.0%} obstacles: done", flush=True)

    with open(out / "k_sweep.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow("density map query k expanded astar_expanded cost optimal".split())
        for density in (0.10, 0.25, 0.40):
            for index in range(maps):
                grid, goal, starts, _ = make_case(30, density, index, queries)
                octile = grid.octile(goal).ravel().tolist()
                base = [search.best_first(grid, s, goal, octile) for s in starts]
                for k in range(5):
                    raw = grover.raw_heuristic(grid, goal, k).tolist()
                    for q, start in enumerate(starts):
                        _, cost, expanded = search.best_first(grid, start, goal, raw)
                        writer.writerow([density, index, q, k, expanded, base[q][2], f"{cost:.9f}", f"{base[q][1]:.9f}"])


if __name__ == "__main__":
    main()
