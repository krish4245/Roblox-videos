"""Headless Blender 16:9 3D scene runner for Longform-YT-Studio."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from core.config_loader import LongformConfig
from core.story_engine.architect import VisualBeat


def render_blender_16x9_clip(
    config: LongformConfig,
    beat: VisualBeat,
    out_mp4: Path,
    job_json_path: Path,
    width: int,
    height: int,
    fps: int,
    samples: int,
    duration_sec: float | None = None,
    still_preview_path: Path | None = None,
    timeout_sec: int = 300,
) -> Path:
    if not config.blender_executable:
        raise RuntimeError("Blender executable not found.")

    dur = max(1.0, float(duration_sec if duration_sec is not None else beat.estimated_duration_sec))
    frame_count = max(8, int(round(dur * fps)))

    payload: dict[str, Any] = {
        "beat_number": beat.beat_number,
        "width": width,
        "height": height,
        "fps": fps,
        "eevee_samples": samples,
        "frame_count": frame_count,
        "scene_preset": beat.blender_scene_preset,
        "camera_move": beat.camera_move,
        "output_path": str(out_mp4.resolve()),
    }
    if still_preview_path is not None:
        payload["still_preview_path"] = str(still_preview_path.resolve())

    job_json_path.parent.mkdir(parents=True, exist_ok=True)
    job_json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    script_p = config.paths.blender_scripts_dir / "render_16x9_scene.py"
    cmd = [
        config.blender_executable,
        "-b",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "-P",
        str(script_p),
        "--",
        "--job",
        str(job_json_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec, check=False)
    if proc.returncode != 0 or not out_mp4.is_file() or out_mp4.stat().st_size == 0:
        raise RuntimeError(f"Blender 16:9 render failed (rc={proc.returncode}): {proc.stderr[-500:] or proc.stdout[-500:]}")
    return out_mp4
