"""Data models for TTS synthesis and voice benchmarks."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class VoiceSynthesisResult:
    line_number: int
    provider: str
    voice_name: str
    wav_path: str
    duration_sec: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class VoiceBenchmarkEntry:
    provider: str
    voice_name: str
    success: bool
    wav_path: str | None
    duration_sec: float
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
