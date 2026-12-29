# The article's method, in the article's setting

300 random 30 x 30 maps, 15% rectangular obstacles, corner to corner, no corner cutting (13 blocked maps skipped). Mean ± SD.

| Planner | Nodes | Nodes vs A* (Euclidean), 95% CI | Path length | Non-optimal | Median ms |
|---|---|---|---|---|---|
| BFS | 753.2 ± 11.2 | 2.90 (2.78 to 3.04) | 44.56 ± 1.67 | 0% | 0.26 |
| Dijkstra | 755.6 ± 8.1 | 2.91 (2.79 to 3.05) | 44.56 ± 1.67 | 0% | 0.98 |
| A* (Euclidean) | 259.8 ± 105.2 | 1.00 (1.00 to 1.00) | 44.56 ± 1.67 | 0% | 0.58 |
| A* (Manhattan) | 40.7 ± 15.0 | 0.16 (0.15 to 0.16) | 45.09 ± 2.27 | 25% | 0.13 |
| A* (octile) | 144.8 ± 80.1 | 0.56 (0.54 to 0.57) | 44.56 ± 1.67 | 0% | 0.35 |
| Grover, goal marker | 752.7 ± 10.1 | 2.90 (2.78 to 3.04) | 44.56 ± 1.67 | 0% | 0.98 |
| Grover, block markers | 752.6 ± 10.3 | 2.90 (2.77 to 3.04) | 44.56 ± 1.69 | 1% | 0.97 |
| Grover, block markers, relaxed | 752.6 ± 10.3 | 2.90 (2.77 to 3.04) | 44.58 ± 1.70 | 3% | 0.99 |
| Grover, path known in advance | 575.2 ± 32.5 | 2.21 (2.13 to 2.31) | 44.56 ± 1.67 | 0% | 0.58 |

## Reported in the article (Table 1)

| Planner | Nodes | Nodes vs A* (Euclidean) | Path length | ms |
|---|---|---|---|---|
| BFS | 612.4 | 2.07 | 42.15 | 4.12 |
| Dijkstra | 585.1 | 1.98 | 40.82 | 5.84 |
| A* (Euclidean) | 295.6 | 1.00 | 40.82 | 3.15 |
| A* (Manhattan) | 264.1 | 0.89 | 41.2 | 2.94 |
| Grover | 214.3 | 0.72 | 41.04 | 124.50 |

## Other map assumptions

Mean nodes.

| Obstacles | Corner cutting | Dijkstra | A* (Euclidean) | A* (octile) | Grover, goal marker | Grover, block markers | Grover, path known in advance | Shortest path, mean |
|---|---|---|---|---|---|---|---|---|
| rectangles | no | 756 | 260 | 145 | 753 | 753 | 575 | 44.56 |
| rectangles | yes | 756 | 209 | 111 | 753 | 753 | 569 | 43.65 |
| scattered cells | no | 765 | 342 | 215 | 764 | 764 | 595 | 45.91 |
| scattered cells | yes | 766 | 123 | 57 | 765 | 765 | 564 | 42.24 |

## Parameters, block markers

Mean nodes on 100 maps.

| Grover iterations | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Nodes | 755 | 755 | 754 | 754 | 753 | 752 | 752 | 752 | 753 | 753 | 754 | 755 | 755 | 755 |

| Penalty weight gamma | 0 | 0.5 | 1 | 2 | 5 |
|---|---|---|---|---|---|
| Nodes | 755 | 754 | 752 | 750 | 747 |
