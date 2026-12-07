"""Legal royalty-free procedural music/SFX synthesis and FFmpeg multi-track mixing."""

from core.audio_engine.mixer import build_story_audio_mix
from core.audio_engine.synthesizer import ensure_audio_library

__all__ = ["build_story_audio_mix", "ensure_audio_library"]
