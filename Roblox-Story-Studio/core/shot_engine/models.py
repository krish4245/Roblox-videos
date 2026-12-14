"""Data models for shot lists and storyboard frames."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Shot:
    """Single 1-3 second visual shot aligned to narration timing."""

    shot_number: int
    line_number: int
    beat: str
    narration_text: str
    visual_description: str
    characters: list[str]
    character_expressions: dict[str, str]
    character_actions: dict[str, str]
    environment: str
    props: list[str]
    camera_angle: str
    camera_movement: str
    lighting: str
    sound_effects: list[str]
    music_mood: str
    duration_sec: float
    start_time_sec: float = 0.0
    sub_shot_index: int = 1
    sub_shot_total: int = 1
    env_actions: list[str] = field(default_factory=list)
    body_states: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Shot":
        return cls(**raw)


@dataclass
class ShotList:
    """Complete ordered 60-90 shot sequence for a story video."""

    story_id: str
    story_title: str
    total_shots: int
    total_duration_sec: float
    shots: list[Shot] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "story_id": self.story_id,
            "story_title": self.story_title,
            "total_shots": self.total_shots,
            "total_duration_sec": self.total_duration_sec,
            "shots": [s.to_dict() for s in self.shots],
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "ShotList":
        return cls(
            story_id=raw["story_id"],
            story_title=raw["story_title"],
            total_shots=int(raw["total_shots"]),
            total_duration_sec=float(raw["total_duration_sec"]),
            shots=[Shot.from_dict(s) for s in raw["shots"]],
        )
