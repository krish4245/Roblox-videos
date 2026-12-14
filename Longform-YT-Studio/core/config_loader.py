"""Configuration, tool resolution, and isolated paths for Longform-YT-Studio (16:9)."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None


STUDIO_ROOT = Path(__file__).resolve().parent.parent


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected YAML mapping in {path}")
    return data


def _find_winget_binary(binary_name: str) -> str | None:
    local_app = os.environ.get("LOCALAPPDATA", "")
    if not local_app:
        return None
    links_candidate = Path(local_app) / "Microsoft" / "WinGet" / "Links" / binary_name
    if links_candidate.is_file():
        return str(links_candidate)
    packages_dir = Path(local_app) / "Microsoft" / "WinGet" / "Packages"
    if packages_dir.is_dir():
        for match in packages_dir.rglob(binary_name):
            if match.is_file():
                return str(match)
    return None


def resolve_node_binary(name: str = "npx") -> str | None:
    if os.name == "nt":
        candidates = [
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "nodejs" / f"{name}.cmd",
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "nodejs" / f"{name}.exe",
        ]
        for c in candidates:
            if c.is_file():
                return str(c)
    found = shutil.which(f"{name}.cmd" if os.name == "nt" and name in ("npm", "npx") else name)
    return found or shutil.which(name)


def resolve_blender_executable() -> str | None:
    env_p = os.environ.get("BLENDER_PATH", "").strip()
    if env_p and Path(env_p).is_file():
        return env_p
    w = shutil.which("blender")
    if w:
        return w
    pf = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Blender Foundation"
    if pf.is_dir():
        for folder in sorted(pf.glob("Blender*"), reverse=True):
            exe = folder / "blender.exe"
            if exe.is_file():
                return str(exe)
    return None


def resolve_ffmpeg_binary(name: str, env_var: str) -> str | None:
    env_p = os.environ.get(env_var, "").strip()
    if env_p and Path(env_p).is_file():
        return env_p
    w = shutil.which(name)
    if w:
        return w
    exe = f"{name}.exe" if os.name == "nt" and not name.endswith(".exe") else name
    return _find_winget_binary(exe)


@dataclass(frozen=True)
class LongformPaths:
    root: Path
    config_dir: Path
    assets_dir: Path
    luts_dir: Path
    sfx_dir: Path
    music_dir: Path
    remotion_dir: Path
    blender_scripts_dir: Path
    projects_dir: Path
    output_dir: Path
    previews_out_dir: Path
    final_videos_dir: Path
    renders_out_dir: Path
    audio_out_dir: Path
    thumbnails_out_dir: Path

    def ensure_all(self) -> None:
        for field_name in self.__dataclass_fields__:
            val = getattr(self, field_name)
            if isinstance(val, Path):
                val.mkdir(parents=True, exist_ok=True)


@dataclass
class LongformConfig:
    paths: LongformPaths
    studio: dict[str, Any]
    voice: dict[str, Any]
    node_executable: str | None
    npx_executable: str | None
    blender_executable: str | None
    ffmpeg_executable: str | None
    ffprobe_executable: str | None

    @property
    def fish_api_key(self) -> str | None:
        return (os.environ.get("FISH_API_KEY") or os.environ.get("FISH_AUDIO_API_KEY") or "").strip() or None

    @property
    def elevenlabs_api_key(self) -> str | None:
        return os.environ.get("ELEVENLABS_API_KEY", "").strip() or None


def load_longform_config(root: Path | None = None) -> LongformConfig:
    studio_root = (root or STUDIO_ROOT).resolve()
    if load_dotenv is not None:
        local_env = studio_root / ".env"
        if local_env.is_file():
            load_dotenv(local_env, override=False)
        sibling_env = studio_root.parent / "Roblox-Story-Studio" / ".env"
        if sibling_env.is_file():
            load_dotenv(sibling_env, override=False)

    cfg_dir = studio_root / "config"
    studio_yaml = _load_yaml(cfg_dir / "studio_config.yaml")
    voice_yaml = _load_yaml(cfg_dir / "voice_profiles.yaml")

    assets_dir = studio_root / "assets"
    output_dir = studio_root / "output"
    paths = LongformPaths(
        root=studio_root,
        config_dir=cfg_dir,
        assets_dir=assets_dir,
        luts_dir=assets_dir / "luts",
        sfx_dir=assets_dir / "sfx",
        music_dir=assets_dir / "music",
        remotion_dir=studio_root / "remotion_app",
        blender_scripts_dir=studio_root / "cinema_engine" / "blender_scripts",
        projects_dir=studio_root / "projects",
        output_dir=output_dir,
        previews_out_dir=output_dir / "previews",
        final_videos_dir=output_dir / "final_videos",
        renders_out_dir=output_dir / "renders",
        audio_out_dir=output_dir / "audio",
        thumbnails_out_dir=output_dir / "thumbnails",
    )
    paths.ensure_all()

    return LongformConfig(
        paths=paths,
        studio=studio_yaml,
        voice=voice_yaml,
        node_executable=resolve_node_binary("node"),
        npx_executable=resolve_node_binary("npx"),
        blender_executable=resolve_blender_executable(),
        ffmpeg_executable=resolve_ffmpeg_binary("ffmpeg", "FFMPEG_PATH"),
        ffprobe_executable=resolve_ffmpeg_binary("ffprobe", "FFPROBE_PATH"),
    )
