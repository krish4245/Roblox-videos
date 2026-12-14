"""Hardware, dependency, disk space, and Blender capability inspection."""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from core.config_loader import StudioConfig


@dataclass
class SystemReport:
    """Verified snapshot of host hardware and studio dependencies."""

    os_name: str
    os_version: str
    architecture: str
    cpu_count: int
    python_version: str
    python_executable: str
    free_disk_gb: float
    total_disk_gb: float
    gpu_summary: str
    blender_path: str | None
    blender_version: str | None
    blender_engines: list[str] = field(default_factory=list)
    blender_gpu_devices: list[str] = field(default_factory=list)
    ffmpeg_path: str | None = None
    ffmpeg_version: str | None = None
    ffprobe_path: str | None = None
    ready: bool = False
    issues: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _run_quick(cmd: list[str], timeout: int = 30) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, str(exc)


def get_free_disk_gb(path: Path) -> tuple[float, float]:
    usage = shutil.disk_usage(path)
    return round(usage.free / (1024**3), 2), round(usage.total / (1024**3), 2)


def inspect_system(config: StudioConfig, probe_blender: bool = True) -> SystemReport:
    """Inspect host hardware and external binaries without mutating system state."""
    free_gb, total_gb = get_free_disk_gb(config.paths.root)
    issues: list[str] = []

    min_disk = float(config.studio.get("hardware", {}).get("min_free_disk_gb", 5.0))
    if free_gb < min_disk:
        issues.append(f"Low disk space: {free_gb} GB free (minimum {min_disk} GB required)")

    rc_gpu, gpu_out = _run_quick(
        ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
        timeout=10,
    )
    gpu_summary = gpu_out.strip().splitlines()[0] if rc_gpu == 0 and gpu_out.strip() else "Unavailable"

    blender_version: str | None = None
    blender_engines: list[str] = []
    blender_gpu_devices: list[str] = []
    if not config.blender_executable:
        issues.append("Blender executable not found.")
    else:
        rc_b, b_out = _run_quick([config.blender_executable, "--version"], timeout=20)
        if rc_b == 0 and b_out.strip():
            blender_version = b_out.strip().splitlines()[0]
        else:
            issues.append(f"Blender failed version check: {b_out.strip()}")

        if probe_blender and blender_version:
            probe_expr = (
                "import bpy, json; "
                "engines=[e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]; "
                "prefs=bpy.context.preferences.addons['cycles'].preferences; "
                "prefs.refresh_devices(); "
                "devs=[f'{d.name} ({d.type})' for d in prefs.devices]; "
                "print('PROBE_JSON:' + json.dumps({'engines': engines, 'devices': devs}))"
            )
            rc_p, p_out = _run_quick(
                [config.blender_executable, "-b", "--factory-startup", "--python-expr", probe_expr],
                timeout=45,
            )
            for line in p_out.splitlines():
                if line.startswith("PROBE_JSON:"):
                    payload = json.loads(line.split("PROBE_JSON:", 1)[1])
                    blender_engines = payload.get("engines", [])
                    blender_gpu_devices = payload.get("devices", [])
                    break
            if rc_p != 0 or not blender_engines:
                issues.append("Blender render engine probe did not return available engines.")

    ffmpeg_version: str | None = None
    if not config.ffmpeg_executable:
        issues.append("FFmpeg executable not found.")
    else:
        rc_f, f_out = _run_quick([config.ffmpeg_executable, "-version"], timeout=10)
        if rc_f == 0 and f_out.strip():
            ffmpeg_version = f_out.strip().splitlines()[0]
        else:
            issues.append(f"FFmpeg failed version check: {f_out.strip()}")

    if not config.ffprobe_executable:
        issues.append("FFprobe executable not found.")

    return SystemReport(
        os_name=platform.system(),
        os_version=platform.version(),
        architecture=platform.machine(),
        cpu_count=os.cpu_count() or 1,
        python_version=sys.version.split()[0],
        python_executable=sys.executable,
        free_disk_gb=free_gb,
        total_disk_gb=total_gb,
        gpu_summary=gpu_summary,
        blender_path=config.blender_executable,
        blender_version=blender_version,
        blender_engines=blender_engines,
        blender_gpu_devices=blender_gpu_devices,
        ffmpeg_path=config.ffmpeg_executable,
        ffmpeg_version=ffmpeg_version,
        ffprobe_path=config.ffprobe_executable,
        ready=len(issues) == 0,
        issues=issues,
    )


def estimate_render_requirements(num_shots: int, width: int, height: int, fps: int, duration_sec: float) -> dict[str, Any]:
    """Estimate frame count and temporary disk footprint without claiming fixed render times."""
    total_frames = max(1, int(round(duration_sec * fps)))
    # Approximate uncompressed/compressed PNG + intermediate MP4 overhead safely
    bytes_per_frame_est = 350_000 if width <= 480 else 1_100_000
    est_disk_mb = round((total_frames * bytes_per_frame_est) / (1024**2), 1)
    return {
        "shots": num_shots,
        "resolution": f"{width}x{height}",
        "fps": fps,
        "estimated_frames": total_frames,
        "estimated_temp_disk_mb": est_disk_mb,
        "recommended_vram_mode": "Eevee scene-by-scene (<= 4 GB VRAM safe)",
    }


def write_setup_report_markdown(report: SystemReport, checks: dict[str, Any], out_path: Path) -> None:
    """Write a human-readable setup verification report."""
    lines = [
        "# Roblox Story Studio — Setup Report",
        "",
        "## System & Dependency Status",
        f"- **OS:** {report.os_name} ({report.os_version}, {report.architecture})",
        f"- **CPU Threads:** {report.cpu_count}",
        f"- **Python:** `{report.python_version}` (`{report.python_executable}`)",
        f"- **GPU:** `{report.gpu_summary}`",
        f"- **Disk Free:** `{report.free_disk_gb} GB` / `{report.total_disk_gb} GB`",
        f"- **Blender:** `{report.blender_version or 'Missing'}` (`{report.blender_path or 'N/A'}`)",
        f"- **Blender Engines:** {', '.join(report.blender_engines) or 'None detected'}",
        f"- **Blender GPU Devices:** {', '.join(report.blender_gpu_devices) or 'None detected'}",
        f"- **FFmpeg:** `{report.ffmpeg_version or 'Missing'}` (`{report.ffmpeg_path or 'N/A'}`)",
        "",
        "## Functional Verification Checks",
    ]
    for name, info in checks.items():
        status = "PASS" if info.get("passed") else "FAIL"
        lines.append(f"- **{name}:** `{status}` — {info.get('detail', '')}")

    if report.issues:
        lines.extend(["", "## Issues Detected"] + [f"- {item}" for item in report.issues])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
