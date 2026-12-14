"""Narration synthesis, FFmpeg pitch/speed tuning, voice benchmarking, and track concatenation."""

from __future__ import annotations

import json
import os
import subprocess
import wave
from pathlib import Path
from typing import Any

from core.config_loader import StudioConfig
from core.story_engine.models import StoryScript
from core.voice_engine.models import VoiceBenchmarkEntry, VoiceSynthesisResult
from core.voice_engine.providers import (
    synthesize_with_edge_tts,
    synthesize_with_elevenlabs,
    synthesize_with_fish_audio,
    synthesize_with_sapi,
)


def get_wav_duration(wav_path: Path) -> float:
    """Read exact duration of a PCM WAV file in seconds."""
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        return round(frames / float(rate), 3) if rate > 0 else 0.0


def _convert_and_tune_audio(
    ffmpeg_exe: str,
    src_path: Path,
    dst_wav: Path,
    sample_rate: int = 44100,
    speed: float = 1.0,
    pitch_semitones: float = 0.0,
) -> None:
    """Convert any audio to normalized mono WAV with optional pitch/speed shaping via FFmpeg."""
    dst_wav.parent.mkdir(parents=True, exist_ok=True)
    filters: list[str] = []
    if abs(pitch_semitones) > 0.05:
        pitch_factor = 2.0 ** (pitch_semitones / 12.0)
        filters.append(f"asetrate={sample_rate}*{pitch_factor:.5f}")
        filters.append(f"aresample={sample_rate}")
        # Compensate pitch-shift tempo drift, then apply requested speed
        tempo_total = max(0.5, min(2.0, speed / pitch_factor))
        filters.append(f"atempo={tempo_total:.4f}")
    elif abs(speed - 1.0) > 0.02:
        tempo_val = max(0.5, min(2.0, speed))
        filters.append(f"atempo={tempo_val:.4f}")

    cmd = [ffmpeg_exe, "-y", "-i", str(src_path)]
    if filters:
        cmd.extend(["-af", ",".join(filters)])
    cmd.extend(["-ar", str(sample_rate), "-ac", "1", "-c:a", "pcm_s16le", str(dst_wav)])
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
    if proc.returncode != 0 or not dst_wav.is_file():
        raise RuntimeError(f"FFmpeg audio tuning failed: {proc.stderr}")


def synthesize_line_audio(
    config: StudioConfig,
    text: str,
    out_wav: Path,
    line_number: int = 1,
    preferred_provider: str | None = None,
    apply_experimental_tuning: bool = False,
) -> VoiceSynthesisResult:
    """Synthesize one narration line using ElevenLabs (if key set), Edge-TTS, or offline SAPI."""
    if not config.ffmpeg_executable:
        raise RuntimeError("FFmpeg is required for narration normalization.")

    nar_cfg = config.voice.get("narration", {})
    prov_cfg = config.voice.get("providers", {})
    sample_rate = int(nar_cfg.get("target_sample_rate", 44100))
    speed = float(nar_cfg.get("experimental_speed", 1.4)) if apply_experimental_tuning else 1.0
    semitones = float(nar_cfg.get("experimental_pitch_semitones", 5.0)) if apply_experimental_tuning else 0.0

    priority = list(nar_cfg.get("provider_priority", ["elevenlabs", "edge_tts", "sapi"]))
    if preferred_provider and preferred_provider in priority:
        priority.remove(preferred_provider)
        priority.insert(0, preferred_provider)

    raw_tmp = out_wav.with_suffix(".raw.mp3")
    raw_wav = out_wav.with_suffix(".raw.wav")
    last_err = "No provider attempted"

    for provider in priority:
        try:
            if provider == "fish_audio":
                fish_key = config.fish_api_key
                if not fish_key:
                    continue
                fish_cfg = prov_cfg.get("fish_audio", {})
                ref_id = os.environ.get("FISH_VOICE_ID") or fish_cfg.get(
                    "default_reference_id", "5355e61fa47849b4bac5a3417837eb58"
                )
                synthesize_with_fish_audio(
                    text=text,
                    out_audio_path=raw_tmp,
                    api_key=fish_key,
                    reference_id=ref_id,
                    model=str(fish_cfg.get("model", "") or ""),
                    audio_format=str(fish_cfg.get("format", "mp3") or "mp3"),
                )
                is_cctv_villain = "nobody can catch me" in text.lower()
                fa_speed = 0.94 if is_cctv_villain else (speed if apply_experimental_tuning else 1.0)
                fa_semi = -6.0 if is_cctv_villain else semitones
                _convert_and_tune_audio(config.ffmpeg_executable, raw_tmp, out_wav, sample_rate, fa_speed, fa_semi)
                raw_tmp.unlink(missing_ok=True)
                return VoiceSynthesisResult(line_number, "fish_audio", ref_id, str(out_wav), get_wav_duration(out_wav))

            if provider == "elevenlabs":
                api_key = config.elevenlabs_api_key
                if not api_key:
                    continue
                el_cfg = prov_cfg.get("elevenlabs", {})
                voice_id = os.environ.get("ELEVENLABS_VOICE_ID") or el_cfg.get(
                    "default_voice_id", "pNInz6obpgDQGcFmaJgB"
                )
                synthesize_with_elevenlabs(
                    text=text,
                    out_audio_path=raw_tmp,
                    api_key=api_key,
                    voice_id=voice_id,
                    model_id=el_cfg.get("model_id", "eleven_turbo_v2_5"),
                    stability=float(el_cfg.get("stability", 0.45)),
                    similarity_boost=float(el_cfg.get("similarity_boost", 0.75)),
                )
                is_cctv_villain = "nobody can catch me" in text.lower()
                el_speed = 0.94 if is_cctv_villain else (speed if apply_experimental_tuning else 1.18)
                el_semi = -6.0 if is_cctv_villain else semitones
                _convert_and_tune_audio(config.ffmpeg_executable, raw_tmp, out_wav, sample_rate, el_speed, el_semi)
                raw_tmp.unlink(missing_ok=True)
                return VoiceSynthesisResult(line_number, "elevenlabs", voice_id, str(out_wav), get_wav_duration(out_wav))

            if provider == "edge_tts":
                edge_cfg = prov_cfg.get("edge_tts", {})
                voice_name = edge_cfg.get("default_voice", "en-US-AndrewMultilingualNeural")
                synthesize_with_edge_tts(
                    text=text,
                    out_audio_path=raw_tmp,
                    voice=voice_name,
                    rate=edge_cfg.get("rate", "+32%"),
                    pitch=edge_cfg.get("pitch", "+28Hz"),
                )
                # Edge already applies energetic rate/pitch cleanly; only apply experimental tuning if requested
                is_cctv_villain = "nobody can catch me" in text.lower()
                el_speed = 0.94 if is_cctv_villain else (speed if apply_experimental_tuning else 1.18)
                el_semi = -6.0 if is_cctv_villain else semitones
                _convert_and_tune_audio(config.ffmpeg_executable, raw_tmp, out_wav, sample_rate, el_speed, el_semi)
                raw_tmp.unlink(missing_ok=True)
                return VoiceSynthesisResult(line_number, "edge_tts", voice_name, str(out_wav), get_wav_duration(out_wav))

            if provider == "sapi":
                sapi_cfg = prov_cfg.get("sapi", {})
                voice_name = sapi_cfg.get("default_voice", "Microsoft David Desktop")
                synthesize_with_sapi(
                    text=text,
                    out_wav_path=raw_wav,
                    voice_name=voice_name,
                    rate=int(sapi_cfg.get("rate", 3)),
                )
                use_tuning = apply_experimental_tuning or bool(sapi_cfg.get("apply_ffmpeg_speed_pitch", True))
                sapi_speed = float(nar_cfg.get("experimental_speed", 1.4)) if use_tuning else 1.0
                sapi_pitch = float(nar_cfg.get("experimental_pitch_semitones", 5.0)) if use_tuning else 0.0
                _convert_and_tune_audio(
                    config.ffmpeg_executable, raw_wav, out_wav, sample_rate, sapi_speed, sapi_pitch
                )
                raw_wav.unlink(missing_ok=True)
                return VoiceSynthesisResult(line_number, "sapi", voice_name, str(out_wav), get_wav_duration(out_wav))
        except Exception as exc:  # noqa: BLE001
            last_err = f"{provider}: {exc}"
            raw_tmp.unlink(missing_ok=True)
            raw_wav.unlink(missing_ok=True)

    raise RuntimeError(f"All voice providers failed. Last error: {last_err}")


def benchmark_free_voices(
    config: StudioConfig,
    out_dir: Path,
    sample_text: str = "In Lexicon Falls, every single word you speak out loud costs one coin!",
) -> list[VoiceBenchmarkEntry]:
    """Test available free voices (Edge-TTS neural candidates + offline SAPI) on identical text."""
    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[VoiceBenchmarkEntry] = []
    if not config.ffmpeg_executable:
        return [VoiceBenchmarkEntry("ffmpeg", "N/A", False, None, 0.0, "FFmpeg not found")]

    edge_voices = config.voice.get("providers", {}).get("edge_tts", {}).get(
        "candidate_voices", ["en-US-AndrewMultilingualNeural", "en-US-GuyNeural"]
    )
    for voice_name in edge_voices:
        dst = out_dir / f"bench_edge_{voice_name}.wav"
        tmp = dst.with_suffix(".mp3")
        try:
            synthesize_with_edge_tts(sample_text, tmp, voice=voice_name)
            _convert_and_tune_audio(config.ffmpeg_executable, tmp, dst, 44100, 1.0, 0.0)
            tmp.unlink(missing_ok=True)
            results.append(VoiceBenchmarkEntry("edge_tts", voice_name, True, str(dst), get_wav_duration(dst)))
        except Exception as exc:  # noqa: BLE001
            tmp.unlink(missing_ok=True)
            results.append(VoiceBenchmarkEntry("edge_tts", voice_name, False, None, 0.0, str(exc)))

    sapi_voice = config.voice.get("providers", {}).get("sapi", {}).get("default_voice", "Microsoft David Desktop")
    dst_sapi = out_dir / "bench_sapi_david.wav"
    tmp_sapi = dst_sapi.with_suffix(".raw.wav")
    try:
        synthesize_with_sapi(sample_text, tmp_sapi, voice_name=sapi_voice, rate=3)
        _convert_and_tune_audio(config.ffmpeg_executable, tmp_sapi, dst_sapi, 44100, 1.4, 5.0)
        tmp_sapi.unlink(missing_ok=True)
        results.append(VoiceBenchmarkEntry("sapi", sapi_voice, True, str(dst_sapi), get_wav_duration(dst_sapi)))
    except Exception as exc:  # noqa: BLE001
        tmp_sapi.unlink(missing_ok=True)
        results.append(VoiceBenchmarkEntry("sapi", sapi_voice, False, None, 0.0, str(exc)))

    (out_dir / "voice_benchmark.json").write_text(
        json.dumps([r.to_dict() for r in results], indent=2), encoding="utf-8"
    )
    return results


def synthesize_story_narration(
    config: StudioConfig,
    script: StoryScript,
    out_dir: Path,
    preferred_provider: str | None = None,
    force_rerender: bool = False,
) -> tuple[Path, dict[int, float], list[VoiceSynthesisResult]]:
    """Synthesize every script line with one consistent voice provider and concatenate."""
    if not config.ffmpeg_executable:
        raise RuntimeError("FFmpeg is required for narration concatenation.")

    lines_dir = out_dir / "lines"
    lines_dir.mkdir(parents=True, exist_ok=True)
    line_results: list[VoiceSynthesisResult] = []
    line_durations: dict[int, float] = {}
    concat_entries: list[str] = []

    if not force_rerender and all(
        (lines_dir / f"line_{line.line_number:03d}.wav").is_file()
        and (lines_dir / f"line_{line.line_number:03d}.wav").stat().st_size > 1000
        for line in script.lines
    ):
        for line in script.lines:
            wav_path = lines_dir / f"line_{line.line_number:03d}.wav"
            dur = get_wav_duration(wav_path)
            line_results.append(VoiceSynthesisResult(line.line_number, "cached", "cached", str(wav_path), dur))
            line_durations[line.line_number] = dur
            concat_entries.append(f"file '{wav_path.resolve().as_posix()}'")
        master_wav = out_dir / f"{script.story_id}_narration.wav"
        if master_wav.is_file() and master_wav.stat().st_size > 1000:
            return master_wav, line_durations, line_results

    active_provider = preferred_provider
    cached_first: VoiceSynthesisResult | None = None
    if active_provider is None:
        # Lock a single consistent provider on line 1 AND keep line_001.wav (never double-bill line 1)
        first_line = script.lines[0]
        first_wav = lines_dir / f"line_{first_line.line_number:03d}.wav"
        probe_res = synthesize_line_audio(
            config=config,
            text=first_line.narration_text,
            out_wav=first_wav,
            line_number=first_line.line_number,
        )
        active_provider = probe_res.provider
        cached_first = probe_res

    for line in script.lines:
        wav_path = lines_dir / f"line_{line.line_number:03d}.wav"
        if cached_first is not None and line.line_number == cached_first.line_number and wav_path.is_file():
            res = cached_first
        else:
            last_exc: Exception | None = None
            res = None
            for _attempt in range(3):
                try:
                    res = synthesize_line_audio(
                        config=config,
                        text=line.narration_text,
                        out_wav=wav_path,
                        line_number=line.line_number,
                        preferred_provider=active_provider,
                    )
                    if res.provider == active_provider:
                        break
                    # Avoid burning paid retries if a quota/payment fallback already occurred
                    break
                except Exception as exc:  # noqa: BLE001
                    last_exc = exc
                    msg = str(exc)
                    if any(code in msg for code in ("401", "402", "403", "429")):
                        break

        if res is None:
            raise RuntimeError(f"Line {line.line_number} synthesis failed: {last_exc}")
        # If an online provider failed mid-story, fall back cleanly to free neural Edge-TTS (or SAPI if offline)
        if res.provider != active_provider and active_provider != "sapi":
            next_free = "edge_tts" if active_provider in ("fish_audio", "elevenlabs") else "sapi"
            return synthesize_story_narration(
                config=config,
                script=script,
                out_dir=out_dir,
                preferred_provider=next_free,
                force_rerender=True,
            )

        line_results.append(res)
        line_durations[line.line_number] = res.duration_sec
        concat_entries.append(f"file '{wav_path.resolve().as_posix()}'")

    concat_list = out_dir / "narration_concat.txt"
    concat_list.write_text("\n".join(concat_entries) + "\n", encoding="utf-8")
    master_wav = out_dir / f"{script.story_id}_narration.wav"

    cmd = [
        config.ffmpeg_executable,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_list),
        "-ar",
        "44100",
        "-ac",
        "1",
        "-c:a",
        "pcm_s16le",
        str(master_wav),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=False)
    if proc.returncode != 0 or not master_wav.is_file():
        raise RuntimeError(f"Failed to concatenate narration WAV: {proc.stderr}")

    return master_wav, line_durations, line_results
