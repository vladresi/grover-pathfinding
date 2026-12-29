"""The additive -log p formula from a secondary description of the article.

It is NOT the article's method, which is in article.py.

Known formula:  p(v) ~ sin^2((2k + 1) theta_v),  sin(theta_v) = sqrt(c_v / Cmax)
                h(v) = h_octile(v) - log p(v)
The description does not define c_v. OUR choice is c_v = closeness to the goal * local free space,
which needs only O(N) work and no search.
"""
import numpy as np
from scipy.ndimage import uniform_filter

P_MIN = 1e-6  # keeps -log p finite where the sine is zero


def promise(grid, goal):
    d = grid.octile(goal)
    closeness = 1.0 - d / (d.max() + 1.0)
    openness = uniform_filter(grid.free.astype(float), size=3, mode="constant")
    return np.where(grid.free, closeness * openness, 0.0)


def grover_probability(score, k=1):
    """Scaled so that the maximum is 1.

    Dividing by the sum instead only adds a constant to -log p, which does not
    change the order in which cells are expanded.
    """
    theta = np.arcsin(np.sqrt(np.clip(score / score.max(), 0.0, 1.0)))
    p = np.sin((2 * k + 1) * theta) ** 2
    return np.maximum(p / p.max(), P_MIN)


def raw_heuristic(grid, goal, k=1):
    p = grover_probability(promise(grid, goal), k)
    return (grid.octile(goal) - np.log(p)).ravel()


def scaled_heuristic(raw, dist):
    """Largest scale * raw that never exceeds the true distance.

    `dist` is the exact distance map, so finding the scale already costs a full
    Dijkstra from the goal.
    """
    dist = np.asarray(dist)
    ok = np.isfinite(dist) & (raw > 0)
    scale = min(1.0, float(np.min(dist[ok] / raw[ok])))
    return scale * raw, scale


def tie_break(grid, goal, k=1):
    """Smaller is better: used only between cells with equal f."""
    return (-grover_probability(promise(grid, goal), k)).ravel()
