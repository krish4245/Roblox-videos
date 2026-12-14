"""Remotion 16:9 programmatic motion-graphics renderer & verification wrapper."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

from core.config_loader import LongformConfig
from core.story_engine.architect import VisualBeat


def beat_to_remotion_props(
    beat: VisualBeat,
    width: int,
    height: int,
    fps: int,
    duration_sec: float | None = None,
) -> dict[str, Any]:
    """Convert a VisualBeat into typed props for Remotion LongformScene."""
    dur = max(1.0, float(duration_sec if duration_sec is not None else beat.estimated_duration_sec))
    frames = max(15, int(round(dur * fps)))
    if beat.stat_value is not None:
        scene_type = "stat_callout"
    elif beat.bullets:
        scene_type = "concept_diagram"
    elif beat.visual_mode == "title_card" or beat.beat_number == 1:
        scene_type = "chapter_divider" if beat.visual_mode == "title_card" else "hook_card"
    else:
        scene_type = "vox_quote"

    return {
        "sceneType": scene_type,
        "themeName": beat.theme_name or "dark_atelier",
        "chapterLabel": f"CHAPTER {beat.chapter_index:02d} · {beat.chapter_title.upper()}",
        "title": beat.headline,
        "subtitle": beat.subtitle or beat.narration_text[:110],
        "bullets": beat.bullets,
        "statValue": beat.stat_value if beat.stat_value is not None else 0,
        "statSuffix": beat.stat_suffix or "%",
        "statLabel": beat.stat_label or "KEY METRIC",
        "highlightPhrase": beat.highlight_phrase,
        "durationInFrames": frames,
        "fps": fps,
        "width": width,
        "height": height,
    }


def render_remotion_clip(
    config: LongformConfig,
    props: dict[str, Any],
    out_mp4: Path,
    props_json_path: Path,
    still_out_png: Path | None = None,
    crf: int = 20,
    timeout_sec: int = 300,
) -> Path:
    """Invoke npx.cmd remotion render on LongformScene cleanly (Windows physical-core safe)."""
    if not config.npx_executable:
        raise RuntimeError("npx executable not found (Node.js LTS required for Remotion).")

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    props_json_path.parent.mkdir(parents=True, exist_ok=True)
    props_json_path.write_text(json.dumps(props, indent=2), encoding="utf-8")

    rem_cfg = config.studio.get("remotion", {})
    concurrency = int(rem_cfg.get("concurrency", 4))
    img_fmt = str(rem_cfg.get("image_format", "jpeg"))

    env = os.environ.copy()
    node_dir = str(Path(config.npx_executable).parent)
    if node_dir not in env.get("PATH", ""):
        env["PATH"] = f"{node_dir}{os.pathsep}{env.get('PATH', '')}"

    cmd = [
        config.npx_executable,
        "remotion",
        "render",
        "src/index.ts",
        "LongformScene",
        str(out_mp4.resolve()),
        f"--props={props_json_path.resolve()}",
        f"--concurrency={concurrency}",
        f"--image-format={img_fmt}",
        "--codec=h264",
        f"--crf={int(crf)}",
        "--overwrite",
    ]
    proc = subprocess.run(
        cmd,
        cwd=str(config.paths.remotion_dir),
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout_sec,
        check=False,
    )
    if proc.returncode != 0 or not out_mp4.is_file() or out_mp4.stat().st_size == 0:
        raise RuntimeError(f"Remotion render failed (rc={proc.returncode}): {proc.stderr[-600:] or proc.stdout[-600:]}")

    if still_out_png is not None:
        still_out_png.parent.mkdir(parents=True, exist_ok=True)
        mid_frame = max(5, int(props.get("durationInFrames", 60)) // 2)
        still_cmd = [
            config.npx_executable,
            "remotion",
            "still",
            "src/index.ts",
            "LongformScene",
            str(still_out_png.resolve()),
            f"--props={props_json_path.resolve()}",
            f"--frame={mid_frame}",
            "--overwrite",
        ]
        subprocess.run(
            still_cmd,
            cwd=str(config.paths.remotion_dir),
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    return out_mp4
