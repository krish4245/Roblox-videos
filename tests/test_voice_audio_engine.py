"""Tests for procedural audio library, default BGM resolution, and WAV lip-sync amplitude extraction."""

from pathlib import Path

from core.animation_engine.sequencer import compute_lipsync_amplitudes
from core.audio_engine.mixer import resolve_music_bed
from core.audio_engine.synthesizer import ensure_audio_library
from core.config_loader import load_studio_config


def test_procedural_audio_library_and_lipsync(tmp_path: Path) -> None:
    music_dir = tmp_path / "music"
    sfx_dir = tmp_path / "sfx"
    created = ensure_audio_library(music_dir, sfx_dir)
    assert len(created["music"]) >= 12
    assert len(created["sfx"]) >= 20

    sample_wav = Path(created["sfx"][0])
    amps = compute_lipsync_amplitudes(frame_count=12, fps=30, audio_wav_path=sample_wav, start_sec=0.0, duration_sec=0.4)
    assert len(amps) == 12
    assert all(0.0 <= val <= 1.0 for val in amps)


def test_default_bgm_resolution_uses_custom_track(tmp_path: Path) -> None:
    config = load_studio_config()
    assert config.voice.get("audio_mix", {}).get("default_bgm") == "custom_theme_bgm.wav"
    resolved = resolve_music_bed(config.paths.music_dir, config.voice.get("audio_mix", {}))
    assert resolved.name == "custom_theme_bgm.wav"
    assert resolved.exists() and resolved.stat().st_size > 1000

    # Fallback when custom track does not exist
    fallback = resolve_music_bed(tmp_path, {"default_bgm": "missing_track.wav"})
    assert fallback.name == "suspense.wav"
