# Does Grover-style guidance beat A* on grid maps?

**I could not reproduce the advantage.** Implemented from the published equations, the Grover-guided search visits almost as many cells as Dijkstra, and about three times as many as A*.

![Nodes expanded, reported and reimplemented](results/article_replication.png)

The method comes from J. Kołota, *Enhancing classical pathfinding via probabilistically guided search governed by Grover probability distributions*, Mechatronics 121, 103604, [doi:10.1016/j.mechatronics.2026.103604](https://doi.org/10.1016/j.mechatronics.2026.103604) (CC BY 4.0). It simulates Grover's algorithm on an ordinary CPU and uses the resulting probabilities to steer a path search.

## Why the guidance has little effect

The article adds a penalty to every step (Eq. 10, with γ = 1):

```
Cost(n) = cost(current) + w(current, n) + γ · (1 − P(n))
```

A simulated Grover search gives only **two** probabilities: one shared by all marked cells and one shared by all other cells. With one marker, almost every step gets the same penalty, so there is no corridor to follow. The search stays close to Dijkstra.

## Results

300 random 30 × 30 maps, 15% rectangular obstacles, from corner to corner as in the article's Fig. 2.

| Planner | Nodes, here | Nodes, article | Relative to A* (Euclidean), here | Relative, article |
|---|---|---|---|---|
| Dijkstra | 756 | 585 | 2.91 | 1.98 |
| A* (Euclidean) | 260 | 296 | 1.00 | 1.00 |
| A* (octile) | 145 | not tested | 0.56 | not tested |
| Grover, one marker per 10 × 10 block | 753 | 214 | 2.90 | 0.72 |
| Grover, shortest path known in advance | 575 | not tested | 2.21 | not tested |

- The result holds for scattered or rectangular obstacles, with or without cutting corners.
- Changing the number of Grover iterations from 1 to 14 moves the count only between 752 and 755. The article reports a clear minimum at 7.
- Even marking the whole shortest path in advance does not reach A*.

Full tables: [results/article_replication.md](results/article_replication.md).

## Open questions about the article

- **How the markers are chosen.** The article leaves this to an unspecified "macro planner". I tried the goal alone, one marker per block, and the full shortest path. The author's code may do something the text does not describe.
- **Path lengths.** Fig. 2 goes from (0, 0) to (29, 29), where no path can be shorter than 29√2 ≈ 41.01. Table 1 gives a mean of 40.82 for Dijkstra. Other start and goal cells may have been used for the table.
- **Baselines differ too.** A* with the Manhattan distance needs 0.16 of the nodes of Euclidean A* here, against 0.89 in the article. The two setups are therefore not identical.
- **Fig. 3** shows roughly 950 visited nodes for 14 iterations, on a map with 900 cells.

The article offers its data on request, and I have not contacted the author. This is a failed reproduction from the text, not proof that the reported numbers are wrong.

## Robot simulation

![A* and Grover-guided search on the same map](results/media/comparison.gif)

Blue cells were searched, orange marks the chosen path. The search animation runs at a fixed display speed, not at the real computing time.

- The robot is a parametric MitCad model ([cad/robot.json](cad/robot.json)), 160 mm wide. Webots reads its dimensions from the same file. It is a digital prototype: screws, wiring and real motor models are missing.
- It drove the first five maps of the experiment with both planners, plus two runs where an unmapped box appears on the path. All 12 runs reached the goal without a collision. With the lidar ignored, the robot does hit the box and the contacts are counted.
- Both planners found paths of equal length on these maps. A* searched 271 cells on average, the Grover-guided search 749.
- Position and heading come from ideal simulated sensors. Masses and friction are estimates.

Results: [results/webots_runs.csv](results/webots_runs.csv). Full report as a Word file: [English](docs/Grover-robot-report.docx), [Romanian](docs/Documentatie-Grover-robot.docx).

![The robot, closed and open](cad/export/views.png)

## Second experiment: guidance inside the A* heuristic

I also tested a different formula, taken from a secondary description of the article: `h = octile distance − log p`. The article does not contain it. 270 maps up to 128 × 128, 100 queries each. On 128 × 128 maps with 25% obstacles:

| Planner | Nodes vs A* | Mean extra path cost | Total time, 50 queries |
|---|---|---|---|
| Dijkstra | 6.62 | 0% | 502 ms |
| A* (octile) | 1.00 | 0% | 95 ms |
| Weighted A* (1.2) | 0.29 | 1.50% | 32 ms |
| `−log p` added to the heuristic | 1.76 | 1.45% | 160 ms |
| Exact distance map, reused | 0.08 | 0% | 10 ms |

It has a lower median time than Dijkstra but a higher one than A* in all nine conditions, and it can miss the shortest path. The Nemenyi test confirms the gain over Dijkstra in one condition of nine and the loss to A* in seven. The score inside `p` is my own choice; [other choices](results/score_sensitivity.md) did not change the conclusion. Details: [results/summary.md](results/summary.md).

## Limitations

- Pure Python. Node counts carry over to other languages, timings do not. My Grover times are not comparable with the article's, which used the Cirq simulator.
- Random maps, not real buildings.

## Run it

Needs [uv](https://docs.astral.sh/uv/).

```
uv sync
uv run pytest
uv run python experiments/article_replication.py
```

That takes well under a minute. With [Webots](https://cyberbotics.com) R2025a installed, `uv run python webots/run.py` repeats the simulations. Start them this way, not from the Webots window, so that the controllers find their Python packages.

After changing the robot, run `python cad/write_script.py`, then rebuild and export it with `mitcad-cli`.

The second experiment, `experiments/benchmark.py` followed by `experiments/plots.py`, takes about 5 minutes, or a few seconds with `--quick`.

## Pe scurt, în română

Am reimplementat metoda din articol după ecuațiile publicate și nu am putut reproduce avantajul raportat. Simularea Grover dă doar două valori de probabilitate, deci aproape toți pașii primesc aceeași penalizare și căutarea se comportă aproape ca Dijkstra. Este o reproducere nereușită pornind de la text, nu o dovadă că cifrele autorului sunt greșite.

## License

MIT
