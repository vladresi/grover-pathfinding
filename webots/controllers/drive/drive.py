"""Plan, follow the path cell by cell, and replan when the lidar sees an unknown obstacle.

Simplification: position and heading come from ideal simulated sensors.
"""
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
from controller import Supervisor
from planner.grid import Grid
from scene import CELL, GOAL, N, PLANNERS, RADIUS, SEARCH_SPEED, SIZE, START, TRACK, WHEEL_R, cell_at, centre, load_grid, plan, surprise_cell

V_MAX, TIME_LIMIT = 0.35, 180.0
robot = Supervisor()
step = int(robot.getBasicTimeStep())
index, planner, surprise = int(sys.argv[1]), sys.argv[2], sys.argv[3] == "1"
grid = load_grid(index)
motors = [robot.getDevice(f"{s} motor") for s in ("left", "right")]
for m in motors:
    m.setPosition(math.inf)
    m.setVelocity(0)
gps, imu, lidar = (robot.getDevice(n) for n in ("gps", "inertial unit", "lidar"))
for d in (gps, imu, lidar):
    d.enable(step)
me = robot.getSelf()


def drive(v, w):
    for m, sign in zip(motors, (-1, 1)):
        m.setVelocity(max(-20, min(20, (v + sign * w * TRACK / 2) / WHEEL_R)))


def corners(path):
    """Keep only the cells where the direction changes, and the goal."""
    keep = [b for a, b, c in zip(path, path[1:], path[2:]) if b - a != c - b]
    return [centre(c) for c in keep + [path[-1]]]


def boxes(free):
    """Obstacle cell centres plus the outer wall, for the clearance measurement."""
    return np.array([centre(int(c)) for c in np.flatnonzero(~free.ravel())])


def clearance(x, y, cells):
    d = np.maximum(np.abs(cells - (x, y)) - CELL / 2, 0)
    return min(np.hypot(d[:, 0], d[:, 1]).min(), SIZE / 2 - max(abs(x), abs(y))) - RADIUS


def unknown_cells(x, y, yaw):
    """Cells the map says are free although at least three lidar points lie on them.

    Points within 3 cm of a known obstacle are explained by it. Without this, rays
    that graze a corner would create obstacles that do not exist.
    """
    r = np.array(lidar.getRangeImage())
    a = yaw + math.pi - (np.arange(len(r)) + 0.5) * 2 * math.pi / len(r)
    ok = (r > 0.1) & (r < 1.5)
    r, a = r[ok], a[ok]
    points = np.column_stack((x + r * np.cos(a), y + r * np.sin(a)))
    inside = points + 0.04 * np.column_stack((np.cos(a), np.sin(a)))
    keep = np.abs(points).max(axis=1) < SIZE / 2 - 0.03
    d = np.maximum(np.abs(points[:, None] - boxes(grid.free)[None]) - CELL / 2, 0)
    keep &= np.hypot(d[..., 0], d[..., 1]).min(axis=1) > 0.03
    points, inside, found = points[keep], inside[keep], []
    while len(points) >= 3:
        cells = [cell_at(*q) for q in inside]
        cell = max(set(cells), key=cells.count)
        if cell is None or cells.count(cell) < 3:
            break
        found.append(cell)
        d = np.maximum(np.abs(points - centre(cell)) - CELL / 2, 0)
        far = np.hypot(d[:, 0], d[:, 1]) > 0.03
        points, inside = points[far], inside[far]
    return found


path, length, trace = plan(grid, START, planner)
result = dict(map=index, planner=PLANNERS[planner], surprise=surprise, nodes=len(trace), path_m=length * CELL,
              reached=False, collisions=0, replans=0, replan_nodes=0, discovered=[])
targets, k = corners(path), 0
while robot.step(step) != -1 and robot.getTime() < len(trace) / SEARCH_SPEED + 0.5:
    pass
begin, travelled, last, smallest, turning = robot.getTime(), 0.0, gps.getValues()[:2], math.inf, True
real = grid.free.copy()
if surprise:
    real.ravel()[surprise_cell(grid)] = False
solid, touching = boxes(real), False
while robot.step(step) != -1 and robot.getTime() - begin < TIME_LIMIT:
    x, y, _ = gps.getValues()
    yaw = imu.getRollPitchYaw()[2]
    travelled += math.dist((x, y), last)
    last = (x, y)
    smallest = min(smallest, clearance(x, y, solid))
    # the floor touches wheels and casters below 1 cm; anything higher is a crash
    hit = any(p.point[2] > 0.012 for p in me.getContactPoints(True))
    result["collisions"] += hit and not touching
    touching = hit

    new = [] if os.environ.get("GP_BLIND") else unknown_cells(x, y, yaw)
    if new:
        free = grid.free.copy()
        free.ravel()[new] = False
        grid = Grid(free)
        result["discovered"] += new
        if set(new) & set(path):
            drive(0, 0)
            path, _, extra = plan(grid, cell_at(x, y), planner)
            if path is None:
                break
            result["replans"] += 1
            result["replan_nodes"] += len(extra)
            targets, k, turning = [centre(path[0])] + corners(path), 0, True

    tx, ty = targets[k]
    distance = math.dist((x, y), (tx, ty))
    if distance < 0.015:
        k, turning = k + 1, True
        if k == len(targets):
            result["reached"] = True
            break
        continue
    error = math.remainder(math.atan2(ty - y, tx - x) - yaw, 2 * math.pi)
    if turning and abs(error) > 0.03:
        drive(0, max(-3.0, min(3.0, 5 * error)))
    else:
        turning = abs(error) > 0.6
        drive(min(V_MAX, 0.05 + 1.5 * distance), 4 * error)
drive(0, 0)
result.update(drive_s=robot.getTime() - begin, travelled_m=travelled, min_clearance_cm=100 * smallest,
              final_error_cm=100 * math.dist(gps.getValues()[:2], centre(GOAL)))
for _ in range(60):
    robot.step(step)
if os.environ.get("GP_MOVIE"):
    robot.movieStopRecording()
    while not robot.movieIsReady():
        robot.step(step)
out = os.environ.get("GP_RESULT")
if out:
    Path(out).write_text(json.dumps(result), encoding="utf-8")
    robot.simulationQuit(0)
