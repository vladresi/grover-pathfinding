"""Paint the searched cells on the floor. Drops the surprise box when asked to."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from controller import Supervisor
from scene import CELL, GOAL, N, SEARCH_SPEED, START, centre, load_grid, plan, surprise_cell

robot = Supervisor()
step = int(robot.getBasicTimeStep())
index, planner, surprise = int(sys.argv[1]), sys.argv[2], sys.argv[3] == "1"
grid = load_grid(index)
path, _, trace = plan(grid, START, planner)
display = robot.getDevice("display")
PX = display.getWidth() // N


def paint(cell, color, inset=1):
    r, c = divmod(cell, N)
    display.setColor(color)
    display.fillRectangle(c * PX + inset, (N - 1 - r) * PX + inset, PX - 2 * inset, PX - 2 * inset)


display.setColor(0xB9BEC6)
display.fillRectangle(0, 0, N * PX, N * PX)
for cell in range(N * N):
    paint(cell, 0xF4F5F7)
paint(START, 0x2E9E5B)
paint(GOAL, 0xD1343F)

movie = os.environ.get("GP_MOVIE")
if movie:
    robot.movieStartRecording(movie, 960, 720, 0, 90, 1, False)
if surprise:
    box = surprise_cell(grid)
    car = robot.getFromDef("CAR")
done, begin, path_drawn, dropped = 0, robot.getTime(), False, False
while robot.step(step) != -1:
    upto = min(len(trace), int((robot.getTime() - begin) * SEARCH_SPEED))
    for i in range(done, upto):
        if trace[i] not in (START, GOAL):
            f = i / len(trace)  # early cells dark, late cells light
            paint(trace[i], (int(70 + 120 * f) << 16) | (int(130 + 85 * f) << 8) | int(215 + 30 * f))
    done = upto
    if done == len(trace) and not path_drawn:
        path_drawn = True
        for cell in path[1:-1]:
            paint(cell, 0xF2A33A, 9)
    if surprise and path_drawn and not dropped:
        x, y, _ = car.getPosition()
        bx, by = centre(box)
        if ((x - bx) ** 2 + (y - by) ** 2) ** 0.5 < 8 * CELL:
            dropped = True
            robot.getRoot().getField("children").importMFNodeFromString(-1, f'Solid {{ translation {bx} {by} 0.1 name "surprise" children [ DEF S Shape {{ appearance PBRAppearance {{ baseColor 0.85 0.15 0.15 roughness 0.6 metalness 0 }} geometry Box {{ size {CELL} {CELL} 0.2 }} }} ] boundingObject USE S }}')
