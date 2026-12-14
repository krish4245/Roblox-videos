"""Tests for procedural audio library, default BGM resolution, and WAV lip-sync amplitude extraction."""

from pathlib import Path

from core.animation_engine.sequencer import compute_lipsync_amplitudes
from core.audio_engine.mixer import resolve_music_bed
from core.audio_engine.synthesizer import ensure_audio_library
from core.config_loader import load_studio_config
from core.voice_engine.providers import synthesize_with_fish_audio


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


def test_fish_audio_roblox_rant_profile_and_guard(tmp_path: Path) -> None:
    import pytest

    config = load_studio_config()
    fish_cfg = config.voice.get("providers", {}).get("fish_audio", {})
    assert fish_cfg.get("default_reference_id") == "5355e61fa47849b4bac5a3417837eb58"
    assert config.voice.get("narration", {}).get("provider_priority", [])[0] == "fish_audio"
    with pytest.raises(ValueError, match="FISH_API_KEY"):
        synthesize_with_fish_audio("hello", tmp_path / "out.mp3", api_key="")


def test_earshot_sfx_peak_and_action_apex_sync() -> None:
    from core.audio_engine.mixer import compute_sfx_delay_ms, measure_sfx_peak_sec
    from core.shot_engine.models import Shot

    config = load_studio_config()
    ensure_audio_library(config.paths.music_dir, config.paths.sfx_dir)
    explode_wav = config.paths.sfx_dir / "earth_explode.wav"
    assert explode_wav.is_file()
    peak_s = measure_sfx_peak_sec(explode_wav)
    assert 0.0 <= peak_s < 2.0

    shot = Shot(
        shot_number=18,
        line_number=18,
        beat="SAVE",
        narration_text="The fart creates a shockwave so powerful that the entire Earth EXPLODES.",
        visual_description="Earth explodes in space",
        characters=[],
        character_expressions={},
        character_actions={},
        environment="secret_room",
        props=["earth_planet_boom"],
        camera_angle="medium_action",
        camera_movement="crash_zoom",
        lighting="dark_secret",
        sound_effects=["earth_explode"],
        music_mood="dark_mystery",
        duration_sec=3.0,
        start_time_sec=40.0,
    )
    delay_ms = compute_sfx_delay_ms(shot, explode_wav)
    expected_ms = max(0, int(round((40.0 + 0.44 * 3.0 - peak_s) * 1000.0)))
    assert delay_ms == expected_ms
