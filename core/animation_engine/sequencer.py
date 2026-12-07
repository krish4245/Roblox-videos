"""Builds Blender shot render jobs including WAV-driven or syllable lip-sync."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path
from typing import Any

from core.animation_engine.models import ShotAnimationPayload
from core.animation_engine.spring_solver import build_actor_spring_tracks
from core.character_engine.models import CharacterProfile
from core.shot_engine.models import Shot


def compute_lipsync_amplitudes(
    frame_count: int,
    fps: int,
    audio_wav_path: Path | None = None,
    start_sec: float = 0.0,
    duration_sec: float = 2.0,
    narration_text: str = "",
) -> list[float]:
    """Return normalized 0..1 mouth-open curve per frame from WAV energy or syllable cadence."""
    if frame_count <= 0:
        return []

    if audio_wav_path is not None and audio_wav_path.is_file():
        try:
            with wave.open(str(audio_wav_path), "rb") as wf:
                sr = wf.getframerate()
                n_channels = wf.getnchannels()
                sampwidth = wf.getsampwidth()
                total_frames = wf.getnframes()
                if sampwidth == 2 and sr > 0 and total_frames > 0:
                    start_sample = max(0, min(total_frames - 1, int(start_sec * sr)))
                    end_sample = max(start_sample + 1, min(total_frames, int((start_sec + duration_sec) * sr)))
                    wf.setpos(start_sample)
                    raw_bytes = wf.readframes(end_sample - start_sample)
                    total_vals = len(raw_bytes) // 2
                    samples = struct.unpack(f"<{total_vals}h", raw_bytes)
                    if n_channels > 1:
                        samples = samples[::n_channels]
                    if samples:
                        per_frame = max(1, len(samples) // frame_count)
                        vals: list[float] = []
                        for f_i in range(frame_count):
                            chunk = samples[f_i * per_frame : (f_i + 1) * per_frame]
                            if not chunk:
                                vals.append(0.05)
                                continue
                            rms = math.sqrt(sum(s * s for s in chunk) / len(chunk)) / 32768.0
                            vals.append(round(min(1.0, max(0.05, rms * 4.5)), 3))
                        return vals
        except (wave.Error, OSError, struct.error):
            pass

    # Deterministic syllable-cadence fallback when WAV is unavailable
    has_speech = bool(narration_text.strip())
    if not has_speech:
        return [0.05] * frame_count
    return [
        round(0.15 + 0.75 * abs(math.sin((i / max(1, fps)) * 11.0)), 3)
        for i in range(frame_count)
    ]


def build_shot_render_job(
    shot: Shot,
    cast: dict[str, CharacterProfile],
    output_path: Path,
    fps: int,
    width: int,
    height: int,
    eevee_samples: int,
    render_mode: str = "video",
    audio_wav_path: Path | None = None,
    story_rule_banner: str = "",
) -> dict[str, Any]:
    """Assemble complete Blender job dictionary with pre-baked Bounce spring tracks."""
    frame_count = 1 if render_mode == "still" else max(4, int(round(shot.duration_sec * fps)))
    char_dicts: list[dict[str, Any]] = []
    spring_tracks: dict[str, dict[str, list[float]]] = {}
    for idx, cname in enumerate(shot.characters):
        profile = cast.get(cname)
        if profile is not None:
            char_dicts.append(profile.to_dict())
            act = shot.character_actions.get(cname, "stand")
            spring_tracks[cname] = build_actor_spring_tracks(
                action=act,
                fps=fps,
                frame_count=frame_count,
                char_index=idx,
            )

    lipsync = compute_lipsync_amplitudes(
        frame_count=frame_count,
        fps=fps,
        audio_wav_path=audio_wav_path,
        start_sec=shot.start_time_sec,
        duration_sec=shot.duration_sec,
        narration_text=shot.narration_text,
    )

    # Background town extras so public spaces feel alive (never empty)
    extras: list[dict[str, Any]] = []
    if shot.environment in ("residential_street", "town_hall", "park", "shop", "hospital", "school", "casino", "rooftop_pool"):
        fallback_face = next((c.get("face_sheet_path") for c in char_dicts if c.get("face_sheet_path")), None)
        is_shadow_story = "shadow" in shot.story_rule_banner.lower() or any(
            "shadow" in cname.lower() for cname in shot.characters
        ) if hasattr(shot, "story_rule_banner") else ("shadow" in story_rule_banner.lower() or any("shadow" in c.lower() for c in shot.characters))
        extras = [
            {
                "name": "TownExtra1",
                "shirt": [0.18, 0.72, 0.96],
                "loc": [-3.8, 3.6, 0.0],
                "yaw": 35.0,
                "face_sheet_path": fallback_face,
                "action": "walk" if is_shadow_story else "stand",
            },
            {
                "name": "TownExtra2",
                "shirt": [0.96, 0.42, 0.24],
                "loc": [3.9, 3.8, 0.0],
                "yaw": -40.0,
                "face_sheet_path": fallback_face,
                "body_state": "shadow_entity" if is_shadow_story else "normal",
                "action": "sweep" if is_shadow_story else "stand",
            },
        ]

    payload = ShotAnimationPayload(
        shot_number=shot.shot_number,
        fps=fps,
        frame_count=frame_count,
        resolution_x=width,
        resolution_y=height,
        eevee_samples=eevee_samples,
        environment=shot.environment,
        props=list(shot.props),
        lighting=shot.lighting,
        camera_angle=shot.camera_angle,
        camera_movement=shot.camera_movement,
        characters=char_dicts,
        expressions=dict(shot.character_expressions),
        actions=dict(shot.character_actions),
        lipsync_open_values=lipsync,
        spring_tracks=spring_tracks,
        extras=extras,
        output_path=str(output_path),
        render_mode=render_mode,
        story_rule_banner=story_rule_banner,
        env_actions=list(shot.env_actions),
        body_states=dict(shot.body_states),
    )
    return payload.to_dict()
