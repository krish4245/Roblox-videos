"""Data models for consistent, reusable Roblox-style 3D characters."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


SUPPORTED_EXPRESSIONS = (
    "happy",
    "sad",
    "angry",
    "scared",
    "surprised",
    "confused",
    "crying",
    "smiling",
    "suspicious",
)


@dataclass
class ProportionsConfig:
    height_scale: float = 1.0
    torso_width: float = 1.0
    limb_thickness: float = 1.0
    head_scale: float = 1.0


@dataclass
class HairConfig:
    style: str = "spiky"  # spiky, bob, ponytail, slick, curly, bun, bald
    color: list[float] = field(default_factory=lambda: [0.16, 0.10, 0.06])


@dataclass
class ClothingConfig:
    shirt_color: list[float] = field(default_factory=lambda: [0.16, 0.45, 0.88])
    shirt_pattern: str = "striped"  # solid, striped, checkered, star_badge, suit
    accent_color: list[float] = field(default_factory=lambda: [0.95, 0.82, 0.18])
    pants_color: list[float] = field(default_factory=lambda: [0.14, 0.18, 0.28])
    shoes_color: list[float] = field(default_factory=lambda: [0.12, 0.12, 0.14])


@dataclass
class CharacterProfile:
    """Complete persistent character blueprint consumed by Blender character_builder."""

    character_id: str
    name: str
    role: str = "citizen"  # protagonist, loved_one, antagonist, citizen
    age_appearance: str = "teen"  # kid, teen, adult, elder
    proportions: ProportionsConfig = field(default_factory=ProportionsConfig)
    skin_tone: list[float] = field(default_factory=lambda: [0.95, 0.78, 0.62])
    eye_color: list[float] = field(default_factory=lambda: [0.12, 0.30, 0.55])
    eye_scale: float = 1.15
    freckles: bool = False
    hair: HairConfig = field(default_factory=HairConfig)
    clothing: ClothingConfig = field(default_factory=ClothingConfig)
    accessories: list[str] = field(default_factory=list)
    default_expression: str = "smiling"
    voice_profile: str = "energetic_teen"
    blend_asset_path: str | None = None
    face_sheet_path: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "CharacterProfile":
        data = dict(raw)
        if isinstance(data.get("proportions"), dict):
            data["proportions"] = ProportionsConfig(**data["proportions"])
        if isinstance(data.get("hair"), dict):
            data["hair"] = HairConfig(**data["hair"])
        if isinstance(data.get("clothing"), dict):
            data["clothing"] = ClothingConfig(**data["clothing"])
        return cls(**data)
