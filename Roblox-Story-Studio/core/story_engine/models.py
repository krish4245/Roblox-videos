"""Data models for town-rule story ideas and 7-beat scripts."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


SEVEN_BEATS = (
    "RULE",
    "NORMAL_LIFE",
    "PERSONAL_STAKES",
    "PRICE",
    "DARK_SECRET",
    "LOOPHOLE",
    "SAVE",
)


@dataclass
class StoryScore:
    """7-dimension creative evaluation (1-10 each)."""

    hook_strength: int
    originality: int
    curiosity: int
    emotional_impact: int
    loophole_creativity: int
    visual_potential: int
    ending_satisfaction: int

    @property
    def total_score(self) -> int:
        return (
            self.hook_strength
            + self.originality
            + self.curiosity
            + self.emotional_impact
            + self.loophole_creativity
            + self.visual_potential
            + self.ending_satisfaction
        )

    @property
    def average_score(self) -> float:
        return round(self.total_score / 7.0, 2)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["total_score"] = self.total_score
        data["average_score"] = self.average_score
        return data


@dataclass
class StoryIdea:
    """Complete town-rule story pitch with exact rule wording and 7-beat arc."""

    idea_id: str
    story_title: str
    town_name: str
    strange_rule: str
    rule_exact_wording: str
    rule_explanation: str
    consequences: str
    protagonist: str
    affected_person: str
    antagonist: str
    emotional_conflict: str
    hidden_secret: str
    clever_loophole: str
    ending: str
    opening_narration_hook: str
    loophole_keywords: list[str] = field(default_factory=list)
    environments: list[str] = field(default_factory=list)
    props: list[str] = field(default_factory=list)
    scores: StoryScore | None = None
    rank: int = 0
    recommended: bool = False

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        if self.scores is not None:
            data["scores"] = self.scores.to_dict()
        return data

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "StoryIdea":
        data = dict(raw)
        raw_scores = data.get("scores")
        if isinstance(raw_scores, dict):
            score_fields = {
                k: int(raw_scores[k])
                for k in (
                    "hook_strength",
                    "originality",
                    "curiosity",
                    "emotional_impact",
                    "loophole_creativity",
                    "visual_potential",
                    "ending_satisfaction",
                )
            }
            data["scores"] = StoryScore(**score_fields)
        return cls(**data)


@dataclass
class NarrationLine:
    """Single script beat line paired with explicit visual staging instructions."""

    line_number: int
    beat: str
    narration_text: str
    visual_instruction: str
    characters: list[str]
    expressions: dict[str, str]
    actions: dict[str, str]
    environment: str
    props: list[str]
    camera_hint: str
    sfx_hint: str
    music_mood: str
    estimated_duration_sec: float
    env_actions: list[str] = field(default_factory=list)
    body_states: dict[str, str] = field(default_factory=dict)
    lighting_hint: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "NarrationLine":
        return cls(**raw)


@dataclass
class StoryScript:
    """Full 7-beat script ready for shot planning and audio synthesis."""

    story_id: str
    idea: StoryIdea
    lines: list[NarrationLine]
    total_words: int
    estimated_duration_sec: float
    validation_report: dict[str, Any] = field(default_factory=dict)
    approved: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "story_id": self.story_id,
            "idea": self.idea.to_dict(),
            "lines": [line.to_dict() for line in self.lines],
            "total_words": self.total_words,
            "estimated_duration_sec": self.estimated_duration_sec,
            "validation_report": self.validation_report,
            "approved": self.approved,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "StoryScript":
        return cls(
            story_id=raw["story_id"],
            idea=StoryIdea.from_dict(raw["idea"]),
            lines=[NarrationLine.from_dict(item) for item in raw["lines"]],
            total_words=int(raw["total_words"]),
            estimated_duration_sec=float(raw["estimated_duration_sec"]),
            validation_report=dict(raw.get("validation_report", {})),
            approved=bool(raw.get("approved", False)),
        )
