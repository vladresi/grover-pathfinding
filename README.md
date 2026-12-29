# Does Grover-style guidance beat A* on grid maps?

**In these experiments, no.** The guidance is faster than Dijkstra, but plain A* is faster still, and it always finds the shortest path.

![Path cost against nodes, and total time](results/main.png)

## What was tested

A probability map inspired by Grover's quantum search steers a classical path search. Everything runs on an ordinary CPU, so there is no quantum speed-up here.

```
p(v) ~ sin^2((2k + 1) theta_v),   sin(theta_v) = sqrt(c_v / Cmax)
h(v) = octile distance - log p(v)
```

The idea comes from J. Kołota, *Enhancing classical pathfinding via probabilistically guided search governed by Grover probability distributions*, Mechatronics 121, 103604, [doi:10.1016/j.mechatronics.2026.103604](https://doi.org/10.1016/j.mechatronics.2026.103604).

> **This is a reconstruction, not a replication.** I could read only the abstract of the article. The formula comes from a secondary description, and the definition of the score `c_v` is my own (closeness to the goal × local free space). These results do not show that the article is wrong.

## Results

270 random maps (30, 64 and 128 cells wide; 10, 25 and 40% obstacles), 100 queries each. For 128 × 128 maps with 25% obstacles:

| Planner | Nodes vs A* | Mean extra path cost | Total time, 50 queries |
|---|---|---|---|
| Dijkstra | 6.62 | 0% | 502 ms |
| A* | 1.00 | 0% | 95 ms |
| Weighted A* (1.2) | 0.29 | 1.50% | 32 ms |
| Grover, raw formula | 1.76 | 1.45% | 160 ms |
| Grover, tie-break only | 1.03 | 0% | 98 ms |
| Exact distance map | 0.08 | 0% | 10 ms |

- **40% fewer nodes than A* on 30 × 30 maps, at equal cost: not supported.** The raw formula expands more nodes than A* at every density.
- **Faster than Dijkstra over 50 queries: supported by the medians** in all nine conditions (1.2 to 4.7 times). A* beats the raw formula in all nine.
- **Statistics are more cautious.** With eight planners compared together, the Nemenyi test confirms the gain over Dijkstra in only one condition of nine, and the loss to A* in seven of nine.
- **The raw formula can miss the shortest path.** Octile distance is already exact on open ground, so adding `-log p` overestimates. A test contains a counterexample.
- **For many queries to one goal, compute the exact distances once.** That makes the guidance map unnecessary.
- **The score definition does not rescue it.** With four definitions and k = 0, 1, 2, the best median saving was 17%, using a score that already knows the exact distances and k = 0, which means no Grover iteration.

All tables: [results/summary.md](results/summary.md), [results/score_sensitivity.md](results/score_sensitivity.md).

## Limitations

- Pure Python searches. Node counts carry over to other languages, timings do not.
- Times were measured once per query on one computer.
- Maps are random obstacles, not real buildings.
- Start and goal always lie in the largest connected region.

## Run it

Needs [uv](https://docs.astral.sh/uv/).

```
uv sync
uv run pytest
uv run python experiments/benchmark.py --quick
uv run python experiments/plots.py --quick
```

Without `--quick`, the benchmark takes about 5 minutes. It runs one search at a time so that the timings stay clean.

## Pe scurt, în română

Am testat dacă o hartă de probabilitate inspirată din algoritmul Grover face planificarea mai rapidă. În experimentele mele e mai rapidă decât Dijkstra, dar mai lentă decât A*, și uneori ratează drumul cel mai scurt. Este o reconstrucție după rezumatul articolului și o descriere secundară, nu o replicare exactă.

## License

MIT
