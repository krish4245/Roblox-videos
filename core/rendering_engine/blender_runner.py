"""Headless Blender runner with disk-space guards and blank-frame detection."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageStat

from core.config_loader import StudioConfig
from core.system_inspector import get_free_disk_gb


def is_image_blank(image_path: Path, min_stddev: float = 3.0) -> bool:
    """Return True if an image is missing, unreadable, or visually flat/blank."""
    if not image_path.is_file() or image_path.stat().st_size == 0:
        return True
    try:
        with Image.open(image_path) as img:
            rgb = img.convert("RGB")
            stat = ImageStat.Stat(rgb)
            return max(stat.stddev) < min_stddev
    except Exception:  # noqa: BLE001
        return True


def run_blender_shot_job(
    config: StudioConfig,
    job_payload: dict[str, Any],
    job_json_path: Path,
    save_blend_path: Path | None = None,
    timeout_sec: int = 300,
) -> Path:
    """Execute blender/scripts/render_shot.py in headless --factory-startup mode."""
    if not config.blender_executable:
        raise RuntimeError("Blender executable is not configured or missing.")

    free_gb, _ = get_free_disk_gb(config.paths.root)
    min_free = float(config.studio.get("hardware", {}).get("min_free_disk_gb", 5.0))
    if free_gb < min_free:
        raise RuntimeError(f"Insufficient disk space ({free_gb} GB free < {min_free} GB minimum).")

    job_json_path.parent.mkdir(parents=True, exist_ok=True)
    job_json_path.write_text(json.dumps(job_payload, indent=2), encoding="utf-8")

    render_script = config.paths.blender_scripts_dir / "render_shot.py"
    cmd = [
        config.blender_executable,
        "-b",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "-P",
        str(render_script),
        "--",
        "--job",
        str(job_json_path),
    ]
    if save_blend_path is not None:
        cmd.extend(["--save-blend", str(save_blend_path)])

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout_sec,
        check=False,
    )
    out_path = Path(job_payload["output_path"])
    if proc.returncode != 0:
        raise RuntimeError(
            f"Blender shot {job_payload.get('shot_number')} failed (rc={proc.returncode}): "
            f"{proc.stderr[-600:] or proc.stdout[-600:]}"
        )
    if not out_path.is_file() or out_path.stat().st_size == 0:
        raise RuntimeError(f"Blender finished but output file is missing or empty: {out_path}")
    return out_path
