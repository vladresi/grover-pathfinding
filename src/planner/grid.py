"""Random occupancy grids, 8-connected, by default without cutting corners."""
import math
import numpy as np
from scipy.ndimage import label

SQRT2 = math.sqrt(2.0)
STEPS = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]


class Grid:
    """Cells are numbered row * width + column. `free` is a boolean array."""

    def __init__(self, free, cut_corners=False):
        self.free = np.asarray(free, dtype=bool)
        self.height, self.width = self.free.shape
        self.size = self.free.size
        self.cut_corners = cut_corners
        self.neighbours = self._build_neighbours()

    def _build_neighbours(self):
        free, h, w = self.free.tolist(), self.height, self.width
        out = [()] * self.size
        for r in range(h):
            for c in range(w):
                if not free[r][c]:
                    continue
                cell = []
                for dr, dc in STEPS:
                    nr, nc = r + dr, c + dc
                    if not (0 <= nr < h and 0 <= nc < w and free[nr][nc]):
                        continue
                    if dr and dc:
                        # a diagonal needs both side cells free
                        if not self.cut_corners and not (free[r][nc] and free[nr][c]):
                            continue
                        cell.append((nr * w + nc, SQRT2))
                    else:
                        cell.append((nr * w + nc, 1.0))
                out[r * w + c] = tuple(cell)
        return out

    def octile(self, goal):
        """Octile distance from every cell to the goal (2-D array)."""
        gr, gc = divmod(goal, self.width)
        dr = np.abs(np.arange(self.height) - gr)[:, None]
        dc = np.abs(np.arange(self.width) - gc)[None, :]
        return np.maximum(dr, dc) + (SQRT2 - 1.0) * np.minimum(dr, dc)


def random_grid(n, density, rng):
    return Grid(rng.random((n, n)) >= density)


def largest_component(grid):
    """Cells of the largest connected region.

    With no corner cutting, a diagonal step implies the two straight steps
    exist, so 4-connectivity gives exactly the reachable regions.
    """
    labels, _ = label(grid.free)
    counts = np.bincount(labels.ravel())
    counts[0] = 0
    return np.flatnonzero(labels.ravel() == counts.argmax())
