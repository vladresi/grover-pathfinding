"""The article's own setting: 30 x 30, 15% obstacles, corner to corner as in its Fig. 2."""
import argparse
import csv
from pathlib import Path
from time import perf_counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from planner import article, search
from planner.grid import Grid

OUT = Path(__file__).resolve().parents[1] / "results"
START, GOAL, N, DENSITY = 0, 899, 30, 0.15
# nodes, path length, time in ms: Table 1 of the article
TABLE1 = {"BFS": (612.4, 42.15, 4.12), "Dijkstra": (585.1, 40.82, 5.84), "A* (Euclidean)": (295.6, 40.82, 3.15),
          "A* (Manhattan)": (264.1, 41.20, 2.94), "Grover": (214.3, 41.04, 124.50)}


def rectangles(rng):
    """Blocks of 2 to 6 cells, as they look in Fig. 2, until 15% is covered."""
    free = np.ones((N, N), bool)
    while (~free).mean() < DENSITY:
        h, w = rng.integers(2, 7, 2)
        r, c = rng.integers(0, N - h + 1), rng.integers(0, N - w + 1)
        free[r:r + h, c:c + w] = False
    return free


def scattered(rng):
    return rng.random((N, N)) >= DENSITY


def maps(make, cut, count):
    """Yield solvable maps and the number of blocked ones skipped so far."""
    seed = found = 0
    while found < count:
        free = make(np.random.default_rng([103604, seed]))
        seed += 1
        free[0, 0] = free[-1, -1] = True
        grid = Grid(free, cut)
        if search.bfs(grid, START, GOAL)[0] is not None:
            found += 1
            yield grid, seed - found


def planners(grid):
    rows, cols = np.mgrid[:N, :N]
    dr, dc = N - 1 - rows, N - 1 - cols
    def astar(h):
        return lambda: search.best_first(grid, START, GOAL, h().ravel().tolist())
    def grover(make, relax=False):
        return lambda: article.article_search(grid, START, GOAL, make(), relax=relax)
    known = astar(lambda: grid.octile(GOAL))()[0]
    blocks = lambda: article.block_map(grid, START, GOAL)
    return {"BFS": lambda: search.bfs(grid, START, GOAL), "Dijkstra": astar(lambda: np.zeros(grid.size)),
            "A* (Euclidean)": astar(lambda: np.hypot(dr, dc)), "A* (Manhattan)": astar(lambda: dr + dc),
            "A* (octile)": astar(lambda: grid.octile(GOAL)),
            "Grover, goal marker": grover(lambda: article.goal_map(grid, GOAL)),
            "Grover, block markers": grover(blocks), "Grover, block markers, relaxed": grover(blocks, True),
            "Grover, path known in advance": grover(lambda: article.path_map(grid, known))}


def measure(make, cut, count):
    data = {}
    for grid, skipped in maps(make, cut, count):
        for name, run in planners(grid).items():
            t = perf_counter()
            _, cost, nodes = run()
            data.setdefault(name, []).append((nodes, cost, (perf_counter() - t) * 1000))
    return {k: np.array(v) for k, v in data.items()}, skipped


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--maps", type=int, default=300)
    count = parser.parse_args().maps
    settings = [("rectangles", rectangles, False), ("rectangles", rectangles, True),
                ("scattered cells", scattered, False), ("scattered cells", scattered, True)]
    results = [measure(make, cut, count) for _, make, cut in settings]
    data, skipped = results[0]
    OUT.mkdir(exist_ok=True)
    with open(OUT / "article_replication.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["obstacles", "cut_corners", "planner", "map", "nodes", "length", "ms"])
        for (kind, _, cut), (d, _) in zip(settings, results):
            for name, x in d.items():
                w.writerows([kind, cut, name, i, int(a), f"{b:.6f}", f"{c:.4f}"] for i, (a, b, c) in enumerate(x))

    pick = np.random.default_rng(0).integers(count, size=(2000, count))
    astar, best = data["A* (Euclidean)"], data["Dijkstra"][:, 1]
    lines = ["# The article's method, in the article's setting", "",
             f"{count} random 30 x 30 maps, 15% rectangular obstacles, corner to corner, no corner cutting ({skipped} blocked maps skipped). Mean ± SD.", "",
             "| Planner | Nodes | Nodes vs A* (Euclidean), 95% CI | Path length | Non-optimal | Median ms |", "|---|---|---|---|---|---|"]
    for name, x in data.items():
        ci = np.percentile(x[pick, 0].mean(1) / astar[pick, 0].mean(1), [2.5, 97.5])
        lines.append(f"| {name} | {x[:, 0].mean():.1f} ± {x[:, 0].std(ddof=1):.1f} | {x[:, 0].mean() / astar[:, 0].mean():.2f} ({ci[0]:.2f} to {ci[1]:.2f}) "
                     f"| {x[:, 1].mean():.2f} ± {x[:, 1].std(ddof=1):.2f} | {np.mean(x[:, 1] > best + 1e-6):.0%} | {np.median(x[:, 2]):.2f} |")
    lines += ["", "## Reported in the article (Table 1)", "", "| Planner | Nodes | Nodes vs A* (Euclidean) | Path length | ms |", "|---|---|---|---|---|"]
    lines += [f"| {n} | {a} | {a / 295.6:.2f} | {b} | {c:.2f} |" for n, (a, b, c) in TABLE1.items()]

    names = ["Dijkstra", "A* (Euclidean)", "A* (octile)", "Grover, goal marker", "Grover, block markers", "Grover, path known in advance"]
    lines += ["", "## Other map assumptions", "", "Mean nodes.", "", "| Obstacles | Corner cutting | " + " | ".join(names) + " | Shortest path, mean |",
              "|" + "---|" * (len(names) + 3)]
    for (kind, _, cut), (d, _) in zip(settings, results):
        lines.append(f"| {kind} | {'yes' if cut else 'no'} | " + " | ".join(f"{d[n][:, 0].mean():.0f}" for n in names) + f" | {d['Dijkstra'][:, 1].mean():.2f} |")

    grids = [g for g, _ in maps(rectangles, False, min(count, 100))]
    def mean_nodes(iterations=None, gamma=1.0):
        return np.mean([article.article_search(g, START, GOAL, article.block_map(g, START, GOAL, iterations=iterations), gamma)[2] for g in grids])
    lines += ["", "## Parameters, block markers", "", f"Mean nodes on {len(grids)} maps.", "", "| Grover iterations | " + " | ".join(map(str, range(1, 15))) + " |",
              "|" + "---|" * 15, "| Nodes | " + " | ".join(f"{mean_nodes(k):.0f}" for k in range(1, 15)) + " |", "",
              "| Penalty weight gamma | 0 | 0.5 | 1 | 2 | 5 |", "|" + "---|" * 6, "| Nodes | " + " | ".join(f"{mean_nodes(None, g):.0f}" for g in (0, .5, 1, 2, 5)) + " |"]
    text = "\n".join(lines) + "\n"
    (OUT / "article_replication.md").write_text(text, encoding="utf-8")

    labels = ["BFS", "Dijkstra", "A* (Euclidean)", "A* (Manhattan)", "Grover"]
    ours = [data[n if n != "Grover" else "Grover, block markers"][:, 0].mean() / astar[:, 0].mean() for n in labels]
    theirs = [TABLE1[n][0] / 295.6 for n in labels]
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(9, 4.6), layout="constrained")
    for shift, values, color, label in ((-0.2, theirs, "#b4bac4", "Reported in the article"), (0.2, ours, "#1f5fbf", "This reimplementation")):
        ax.bar_label(ax.bar(np.arange(5) + shift, values, 0.38, color=color, label=label), fmt="%.2f", padding=3)
    ax.axhline(1, color="#555", lw=0.8, ls=":")
    ax.set_xticks(range(5), labels)
    ax.set(ylabel="Nodes expanded, relative to A* (Euclidean)", title="30 x 30 maps, 15% obstacles, corner to corner")
    ax.margins(y=0.12)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.6, 1))
    fig.savefig(OUT / "article_replication.png", dpi=160)
    print(text.encode("ascii", "replace").decode())


if __name__ == "__main__":
    main()
