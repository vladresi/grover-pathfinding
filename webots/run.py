"""Run the Webots comparison. uv run python webots/run.py [--movies]"""
import argparse
import csv
import json
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from make_world import write
from scene import ROOT, load_grid

WEBOTS = os.environ.get("WEBOTS") or shutil.which("webots") or r"C:\Program Files\Webots\msys64\mingw64\bin\webots.exe"


def simulate(job):
    index, planner, surprise, movie, port = job
    world = write(load_grid(index), index, planner, surprise)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "result.json"
        env = dict(os.environ, GP_RESULT=str(out), **({"GP_MOVIE": str(movie)} if movie else {}))
        run = subprocess.run([WEBOTS, "--batch", "--mode=fast", "--minimize", "--stdout", "--stderr", f"--port={port}", str(world)],
                             env=env, capture_output=True, text=True, timeout=240)
        if not out.exists():
            raise RuntimeError(f"{world.name}: no result\n{run.stdout}\n{run.stderr}")
        return json.loads(out.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--maps", type=int, default=5)
    parser.add_argument("--blind", action="store_true", help="control: ignore the lidar, so the surprise box must be hit")
    parser.add_argument("--movies", action="store_true", help="only record map 0 and the surprise box")
    args = parser.parse_args()
    if args.blind:
        os.environ["GP_BLIND"] = "1"
        jobs = [(0, "astar", True, None)]
    elif args.movies:
        media = ROOT / "results/media"
        media.mkdir(parents=True, exist_ok=True)
        jobs = [(0, "astar", False, media / "map0_astar.mp4"), (0, "grover", False, media / "map0_grover.mp4"), (0, "astar", True, media / "surprise.mp4")]
    else:
        jobs = [(i, p, False, None) for i in range(args.maps) for p in ("astar", "grover")] + [(0, p, True, None) for p in ("astar", "grover")]
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(simulate, [(*j, (1400 if args.movies else 1500 if args.blind else 1300) + n) for n, j in enumerate(jobs)]))
    for r in rows:
        print({k: round(v, 2) if isinstance(v, float) else v for k, v in r.items()})
    if not (args.movies or args.blind):
        with open(ROOT / "results/webots_runs.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, rows[0].keys())
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()
