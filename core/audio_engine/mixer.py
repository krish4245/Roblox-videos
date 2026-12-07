"""FFmpeg multi-track audio mixer with automatic narration-priority music ducking."""

from __future__ import annotations

import subprocess
from pathlib import Path

from core.audio_engine.synthesizer import ensure_audio_library
from core.config_loader import StudioConfig
from core.shot_engine.models import ShotList


def resolve_music_bed(music_dir: Path, mix_cfg: dict[str, Any]) -> Path:
    """Resolve the studio-wide background music track, preferring configured default_bgm."""
    default_bgm_name = str(mix_cfg.get("default_bgm", "custom_theme_bgm.wav") or "").strip()
    if default_bgm_name:
        candidate = music_dir / default_bgm_name
        if candidate.exists() and candidate.stat().st_size > 1000:
            return candidate
    return music_dir / "suspense.wav"


def build_story_audio_mix(
    config: StudioConfig,
    shot_list: ShotList,
    narration_wav: Path,
    out_wav: Path,
) -> Path:
    """Mix narration + background music (ducked) + ambience + timed SFX into master WAV."""
    if not config.ffmpeg_executable:
        raise RuntimeError("FFmpeg is required for audio mixing.")

    ensure_audio_library(config.paths.music_dir, config.paths.sfx_dir)
    mix_cfg = config.voice.get("audio_mix", {})
    music_vol = float(mix_cfg.get("music_base_volume", 0.35))
    duck_threshold = float(mix_cfg.get("music_duck_threshold", 0.03))
    duck_ratio = float(mix_cfg.get("music_duck_ratio", 3.0))
    sfx_vol = float(mix_cfg.get("sfx_volume", 0.45))
    amb_vol = float(mix_cfg.get("ambience_volume", 0.06))
    fade_in_sec = float(mix_cfg.get("fade_in_sec", 0.5))
    fade_out_sec = float(mix_cfg.get("fade_out_sec", 1.2))

    music_bed = resolve_music_bed(config.paths.music_dir, mix_cfg)
    amb_bed = config.paths.music_dir / "ambience_town.wav"
    total_dur = max(2.0, shot_list.total_duration_sec)

    # Collect up to 16 timed SFX events so FFmpeg filter_complex stays fast and clean
    sfx_events: list[tuple[int, Path]] = []
    for shot in shot_list.shots:
        for sfx_name in shot.sound_effects:
            sfx_path = config.paths.sfx_dir / f"{sfx_name}.wav"
            if sfx_path.is_file():
                sfx_events.append((int(shot.start_time_sec * 1000), sfx_path))
        if len(sfx_events) >= 16:
            break

    cmd: list[str] = [
        config.ffmpeg_executable,
        "-y",
        "-i",
        str(narration_wav),
        "-stream_loop",
        "-1",
        "-t",
        f"{total_dur:.2f}",
        "-i",
        str(music_bed),
        "-stream_loop",
        "-1",
        "-t",
        f"{total_dur:.2f}",
        "-i",
        str(amb_bed),
    ]
    for _, sfx_p in sfx_events:
        cmd.extend(["-i", str(sfx_p)])

    fade_out_start = max(0.0, total_dur - fade_out_sec)
    filter_parts = [
        "[0:a]aresample=44100,aformat=channel_layouts=mono,volume=1.35[nar]",
        (
            f"[1:a]aresample=44100,aformat=channel_layouts=mono,volume={music_vol:.3f},"
            f"afade=t=in:st=0:d={fade_in_sec:.2f},afade=t=out:st={fade_out_start:.2f}:d={fade_out_sec:.2f}[mus]"
        ),
        f"[2:a]aresample=44100,aformat=channel_layouts=mono,volume={amb_vol:.3f}[amb]",
        f"[mus][nar]sidechaincompress=threshold={duck_threshold:.3f}:ratio={duck_ratio:.2f}:attack=30:release=350[mus_ducked]",
    ]
    mix_inputs = ["[nar]", "[mus_ducked]", "[amb]"]
    for idx, (delay_ms, _) in enumerate(sfx_events, start=3):
        tag = f"sfx{idx}"
        filter_parts.append(
            f"[{idx}:a]aresample=44100,aformat=channel_layouts=mono,volume={sfx_vol:.3f},adelay={delay_ms}|{delay_ms}[{tag}]"
        )
        mix_inputs.append(f"[{tag}]")

    filter_parts.append(
        f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:dropout_transition=2:normalize=0,"
        f"alimiter=limit=0.92[out]"
    )

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    cmd.extend([
        "-filter_complex",
        ";".join(filter_parts),
        "-map",
        "[out]",
        "-ar",
        "44100",
        "-ac",
        "1",
        "-c:a",
        "pcm_s16le",
        str(out_wav),
    ])
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, check=False)
    if proc.returncode != 0 or not out_wav.is_file():
        raise RuntimeError(f"FFmpeg audio mix failed: {proc.stderr}")
    return out_wav
