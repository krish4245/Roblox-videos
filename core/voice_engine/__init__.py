"""Voice synthesis, benchmarking, and narration track alignment."""

from core.voice_engine.models import VoiceBenchmarkEntry, VoiceSynthesisResult
from core.voice_engine.narrator import (
    benchmark_free_voices,
    synthesize_line_audio,
    synthesize_story_narration,
)

__all__ = [
    "VoiceBenchmarkEntry",
    "VoiceSynthesisResult",
    "benchmark_free_voices",
    "synthesize_line_audio",
    "synthesize_story_narration",
]
