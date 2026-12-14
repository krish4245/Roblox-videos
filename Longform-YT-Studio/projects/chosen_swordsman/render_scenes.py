"""Modular per-scene Blender 5.3 render launcher for THE CHOSEN SWORDSMAN."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.config_loader import load_longform_config

PROJ_DIR = Path(__file__).resolve().parent
RENDERS_DIR = PROJ_DIR / "renders"
STILLS_DIR = RENDERS_DIR / "stills"
JOBS_DIR = RENDERS_DIR / "jobs"


def render_scene(scene_num: int, blender_exe: str, timeline: dict, samples: int = 6, force: bool = False) -> dict:
    sc_info = next(s for s in timeline["scenes"] if s["scene"] == scene_num)
    out_mp4 = RENDERS_DIR / f"scene_{scene_num:02d}_raw.mp4"
    if out_mp4.is_file() and out_mp4.stat().st_size > 10240 and not force:
        return {"scene": scene_num, "status": "cached", "out_mp4": str(out_mp4)}

    STILLS_DIR.mkdir(parents=True, exist_ok=True)
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    job_path = JOBS_DIR / f"scene_{scene_num:02d}_job.json"
    job = {
        "scene_num": scene_num,
        "scene_info": sc_info,
        "out_mp4": str(out_mp4),
        "stills_dir": str(STILLS_DIR),
        "width": int(timeline["width"]),
        "height": int(timeline["height"]),
        "fps": int(timeline["fps"]),
        "samples": int(samples),
    }
    job_path.write_text(json.dumps(job, indent=2), encoding="utf-8")

    script_file = PROJ_DIR / ("scenes_01_04.py" if scene_num <= 4 else "scenes_05_08.py")
    t0 = time.monotonic()
    proc = subprocess.run(
        [blender_exe, "-b", "--factory-startup", "--python", str(script_file), "--", "--job", str(job_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed = round(time.monotonic() - t0, 1)
    if proc.returncode != 0 or not out_mp4.is_file():
        raise RuntimeError(f"Scene {scene_num} render failed (rc={proc.returncode}):\n{proc.stderr[-800:] or proc.stdout[-800:]}")
    return {"scene": scene_num, "status": "rendered", "elapsed_sec": elapsed, "out_mp4": str(out_mp4)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenes", nargs="+", type=int, default=list(range(1, 9)))
    ap.add_argument("--samples", type=int, default=6)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    cfg = load_longform_config()
    if not cfg.blender_executable:
        raise RuntimeError("Blender executable not found.")
    timeline = json.loads((PROJ_DIR / "timeline.json").read_text(encoding="utf-8"))

    results = []
    for sc in args.scenes:
        res = render_scene(sc, cfg.blender_executable, timeline, samples=args.samples, force=args.force)
        results.append(res)
        print(json.dumps(res), flush=True)


if __name__ == "__main__":
    main()
