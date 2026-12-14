"""FFmpeg multi-track audio mixer with automatic narration-priority music ducking."""

from __future__ import annotations

import struct
import subprocess
import wave
from pathlib import Path
from typing import Any

from core.audio_engine.synthesizer import ensure_audio_library
from core.config_loader import StudioConfig
from core.shot_engine.models import Shot, ShotList


_ACTION_APEX_U: dict[str, float] = {
    "step_boom": 0.42,
    "door_stuck_bounce": 0.45,
    "baby_fart_cry": 0.35,
    "speech_fart_oops": 0.44,
    "mayor_explosion_blast": 0.38,
}
_PROP_APEX_U: dict[str, float] = {
    "earth_planet_boom": 0.44,
    "prison_bars": 0.35,
    "mayor_podium_boom": 0.32,
    "town_launch_space": 0.22,
}
_BODY_STATE_APEX_U: dict[str, float] = {
    "gyatt_boom": 0.22,
    "baby_toot": 0.32,
    "comic_fart_puff": 0.32,
    "mayor_mega_fart": 0.38,
    "everyone_fart_blast": 0.20,
    "shrink_burger": 0.34,
    "shrink_car": 0.34,
    "shrink_tiny": 0.28,
    "shrink_vanish": 0.32,
}


def measure_sfx_peak_sec(wav_path: Path) -> float:
    """Measure loudest 5ms window apex time (earshot metric) for exact frame-sync alignment."""
    try:
        with wave.open(str(wav_path), "rb") as wf:
            sr = wf.getframerate()
            n_frames = wf.getnframes()
            if wf.getsampwidth() != 2 or sr <= 0 or n_frames <= 0:
                return 0.0
            n_ch = wf.getnchannels()
            raw = wf.readframes(n_frames)
            total_vals = len(raw) // 2
            samples = struct.unpack(f"<{total_vals}h", raw)
            if n_ch > 1:
                samples = samples[::n_ch]
            win = max(1, int(sr * 0.005))
            hop = max(1, int(sr * 0.001))
            if len(samples) <= win:
                return 0.0
            best_e = -1.0
            best_idx = 0
            for idx in range(0, len(samples) - win, hop):
                chunk = samples[idx : idx + win]
                energy = sum(s * s for s in chunk) / win
                if energy > best_e:
                    best_e = energy
                    best_idx = idx
            return round(best_idx / float(sr), 4)
    except (wave.Error, OSError, struct.error):
        return 0.0


def compute_sfx_delay_ms(shot: Shot, sfx_path: Path) -> int:
    """Compute millisecond offset aligning the SFX peak_s with the shot's visual action apex."""
    apex_u = 0.0
    for prop in shot.props:
        if prop in _PROP_APEX_U:
            apex_u = max(apex_u, _PROP_APEX_U[prop])
    for bs in shot.body_states.values():
        if bs in _BODY_STATE_APEX_U:
            apex_u = max(apex_u, _BODY_STATE_APEX_U[bs])
    for act in shot.character_actions.values():
        if act in _ACTION_APEX_U:
            apex_u = max(apex_u, _ACTION_APEX_U[act])

    visual_event_sec = shot.start_time_sec + apex_u * max(0.2, shot.duration_sec)
    peak_s = measure_sfx_peak_sec(sfx_path)
    return max(0, int(round((visual_event_sec - peak_s) * 1000.0)))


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

    # Collect up to 24 timed SFX events so FFmpeg filter_complex captures every key story beat
    sfx_events: list[tuple[int, Path]] = []
    music_cuts: list[tuple[float, float]] = []
    for shot in shot_list.shots:
        for sfx_name in shot.sound_effects:
            sfx_path = config.paths.sfx_dir / f"{sfx_name}.wav"
            if sfx_path.is_file() and len(sfx_events) < 24:
                sfx_events.append((compute_sfx_delay_ms(shot, sfx_path), sfx_path))
        if shot.music_mood == "music_cut":
            s_t = max(0.0, shot.start_time_sec)
            e_t = s_t + max(0.8, min(1.4, shot.duration_sec))
            music_cuts.append((s_t, e_t))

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
    cut_filters = "".join(f",volume=0:enable='between(t,{s_t:.2f},{e_t:.2f})'" for s_t, e_t in music_cuts)
    filter_parts = [
        "[0:a]aresample=44100,aformat=channel_layouts=mono,highpass=f=85,equalizer=f=2800:width_type=o:width=1.4:g=2.8,acompressor=threshold=-18dB:ratio=2.5:attack=10:release=120,volume=1.85[nar]",
        (
            f"[1:a]aresample=44100,aformat=channel_layouts=mono,volume={music_vol:.3f}"
            f"{cut_filters},"
            f"afade=t=in:st=0:d={fade_in_sec:.2f},afade=t=out:st={fade_out_start:.2f}:d={fade_out_sec:.2f}[mus]"
        ),
        f"[2:a]aresample=44100,aformat=channel_layouts=mono,volume={amb_vol:.3f}[amb]",
        f"[mus][nar]sidechaincompress=threshold={duck_threshold:.3f}:ratio={duck_ratio:.2f}:attack=20:release=280[mus_ducked]",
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
        f"alimiter=limit=0.92,loudnorm=I=-14:TP=-1.0:LRA=7[out]"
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
