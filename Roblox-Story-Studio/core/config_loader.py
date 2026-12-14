"""Configuration, path resolution, and secure environment loading."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional before venv install
    load_dotenv = None


STUDIO_ROOT = Path(__file__).resolve().parent.parent


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected mapping in YAML config: {path}")
    return data


def _find_winget_binary(binary_name: str) -> str | None:
    """Locate a binary installed via WinGet Links or Packages if PATH is stale."""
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


def resolve_blender_executable(configured_path: str | None = None) -> str | None:
    """Resolve Blender executable from env, config, PATH, or standard install folders."""
    candidates: list[str] = []
    env_path = os.environ.get("BLENDER_PATH", "").strip()
    if env_path:
        candidates.append(env_path)
    if configured_path:
        candidates.append(configured_path)
    which_path = shutil.which("blender")
    if which_path:
        candidates.append(which_path)

    program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Blender Foundation"
    if program_files.is_dir():
        for folder in sorted(program_files.glob("Blender*"), reverse=True):
            exe = folder / "blender.exe"
            if exe.is_file():
                candidates.append(str(exe))

    for candidate in candidates:
        if Path(candidate).is_file():
            return str(Path(candidate))
    return None


def resolve_ffmpeg_binary(name: str, env_var: str) -> str | None:
    """Resolve ffmpeg.exe or ffprobe.exe from env, PATH, or WinGet packages."""
    env_path = os.environ.get(env_var, "").strip()
    if env_path and Path(env_path).is_file():
        return str(Path(env_path))
    which_path = shutil.which(name)
    if which_path:
        return which_path
    exe_name = f"{name}.exe" if os.name == "nt" and not name.endswith(".exe") else name
    return _find_winget_binary(exe_name)


@dataclass(frozen=True)
class StudioPaths:
    """Resolved workspace directories for Roblox Story Studio."""

    root: Path
    config_dir: Path
    assets_dir: Path
    characters_dir: Path
    environments_dir: Path
    props_dir: Path
    textures_dir: Path
    music_dir: Path
    sfx_dir: Path
    stories_dir: Path
    output_dir: Path
    scripts_out_dir: Path
    previews_out_dir: Path
    renders_out_dir: Path
    audio_out_dir: Path
    thumbnails_out_dir: Path
    final_videos_dir: Path
    blender_dir: Path
    blender_scripts_dir: Path
    blender_templates_dir: Path
    blender_scenes_dir: Path

    def ensure_all(self) -> None:
        """Create any missing studio directories safely."""
        for field_name in self.__dataclass_fields__:
            value = getattr(self, field_name)
            if isinstance(value, Path):
                value.mkdir(parents=True, exist_ok=True)


@dataclass
class StudioConfig:
    """Unified studio configuration loaded from YAML and environment."""

    paths: StudioPaths
    studio: dict[str, Any]
    voice: dict[str, Any]
    creative: dict[str, Any]
    blender_executable: str | None
    ffmpeg_executable: str | None
    ffprobe_executable: str | None

    @property
    def elevenlabs_api_key(self) -> str | None:
        key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
        return key or None

    @property
    def fish_api_key(self) -> str | None:
        key = (os.environ.get("FISH_API_KEY") or os.environ.get("FISH_AUDIO_API_KEY") or "").strip()
        return key or None


def load_studio_config(root: Path | None = None) -> StudioConfig:
    """Load studio YAML configs, .env file, and resolved tool executables."""
    studio_root = (root or STUDIO_ROOT).resolve()
    env_file = studio_root / ".env"
    if load_dotenv is not None and env_file.is_file():
        load_dotenv(env_file, override=False)

    config_dir = studio_root / "config"
    studio_yaml = _load_yaml(config_dir / "studio_config.yaml")
    voice_yaml = _load_yaml(config_dir / "voice_profiles.yaml")
    creative_yaml = _load_yaml(config_dir / "creative_rules.yaml")

    path_cfg = studio_yaml.get("paths", {})
    assets_dir = studio_root / path_cfg.get("assets_dir", "assets")
    output_dir = studio_root / path_cfg.get("output_dir", "output")
    blender_dir = studio_root / path_cfg.get("blender_dir", "blender")

    paths = StudioPaths(
        root=studio_root,
        config_dir=config_dir,
        assets_dir=assets_dir,
        characters_dir=assets_dir / "characters",
        environments_dir=assets_dir / "environments",
        props_dir=assets_dir / "props",
        textures_dir=assets_dir / "textures",
        music_dir=assets_dir / "music",
        sfx_dir=assets_dir / "sound_effects",
        stories_dir=studio_root / path_cfg.get("stories_dir", "stories"),
        output_dir=output_dir,
        scripts_out_dir=output_dir / "scripts",
        previews_out_dir=output_dir / "previews",
        renders_out_dir=output_dir / "renders",
        audio_out_dir=output_dir / "audio",
        thumbnails_out_dir=output_dir / "thumbnails",
        final_videos_dir=output_dir / "final_videos",
        blender_dir=blender_dir,
        blender_scripts_dir=blender_dir / "scripts",
        blender_templates_dir=blender_dir / "templates",
        blender_scenes_dir=blender_dir / "scenes",
    )
    paths.ensure_all()

    blender_cfg_path = studio_yaml.get("blender", {}).get("executable")
    return StudioConfig(
        paths=paths,
        studio=studio_yaml,
        voice=voice_yaml,
        creative=creative_yaml,
        blender_executable=resolve_blender_executable(blender_cfg_path),
        ffmpeg_executable=resolve_ffmpeg_binary("ffmpeg", "FFMPEG_PATH"),
        ffprobe_executable=resolve_ffmpeg_binary("ffprobe", "FFPROBE_PATH"),
    )
