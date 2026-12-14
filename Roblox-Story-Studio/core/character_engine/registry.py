"""Persistent character registry ensuring visual consistency across all shots and stories."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from core.character_engine.face_sheet import ensure_character_face_sheet
from core.character_engine.models import (
    CharacterProfile,
    ClothingConfig,
    HairConfig,
    ProportionsConfig,
)
from core.story_engine.models import StoryScript


def _char_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "character"


_ARCHETYPE_PALETTES: list[dict[str, object]] = [
    {
        "skin": [0.95, 0.78, 0.62],
        "hair_style": "spiky",
        "hair_color": [0.14, 0.09, 0.05],
        "shirt": [0.14, 0.48, 0.90],
        "pattern": "star_badge",
        "accent": [0.98, 0.80, 0.16],
        "pants": [0.14, 0.18, 0.28],
        "freckles": True,
        "accessories": ["backpack"],
    },
    {
        "skin": [0.96, 0.80, 0.68],
        "hair_style": "ponytail",
        "hair_color": [0.35, 0.18, 0.08],
        "shirt": [0.92, 0.34, 0.45],
        "pattern": "striped",
        "accent": [0.98, 0.95, 0.92],
        "pants": [0.18, 0.32, 0.56],
        "freckles": True,
        "accessories": ["headband"],
    },
    {
        "skin": [0.89, 0.70, 0.54],
        "hair_style": "slick",
        "hair_color": [0.22, 0.22, 0.25],
        "shirt": [0.16, 0.16, 0.22],
        "pattern": "suit",
        "accent": [0.92, 0.74, 0.16],
        "pants": [0.10, 0.10, 0.14],
        "freckles": False,
        "accessories": ["top_hat", "glasses"],
    },
    {
        "skin": [0.76, 0.54, 0.38],
        "hair_style": "curly",
        "hair_color": [0.08, 0.07, 0.06],
        "shirt": [0.18, 0.68, 0.46],
        "pattern": "checkered",
        "accent": [0.94, 0.90, 0.32],
        "pants": [0.22, 0.22, 0.26],
        "freckles": False,
        "accessories": ["cap"],
    },
]


class CharacterRegistry:
    """Manages reusable Roblox-style character blueprints in assets/characters/."""

    def __init__(self, characters_dir: Path) -> None:
        self.characters_dir = characters_dir
        self.characters_dir.mkdir(parents=True, exist_ok=True)
        self.textures_dir = self.characters_dir.parent / "textures"

    def _ensure_face(self, profile: CharacterProfile) -> CharacterProfile:
        face_path = ensure_character_face_sheet(
            textures_dir=self.textures_dir,
            character_id=profile.character_id,
            skin_tone=profile.skin_tone,
            eye_color=profile.eye_color,
            hair_color=profile.hair.color,
            freckles=profile.freckles,
        )
        if profile.face_sheet_path != str(face_path):
            profile.face_sheet_path = str(face_path)
            self.save(profile)
        return profile

    def profile_path(self, character_id: str) -> Path:
        return self.characters_dir / f"{_char_slug(character_id)}.json"

    def load(self, name_or_id: str) -> CharacterProfile | None:
        path = self.profile_path(name_or_id)
        if not path.is_file():
            return None
        raw = json.loads(path.read_text(encoding="utf-8"))
        return self._ensure_face(CharacterProfile.from_dict(raw))

    def save(self, profile: CharacterProfile) -> Path:
        path = self.profile_path(profile.character_id)
        path.write_text(json.dumps(profile.to_dict(), indent=2), encoding="utf-8")
        return path

    def list_characters(self) -> list[CharacterProfile]:
        profiles: list[CharacterProfile] = []
        for file_path in sorted(self.characters_dir.glob("*.json")):
            profiles.append(CharacterProfile.from_dict(json.loads(file_path.read_text(encoding="utf-8"))))
        return profiles

    def get_or_create(
        self,
        name: str,
        role: str = "citizen",
        age_appearance: str | None = None,
    ) -> CharacterProfile:
        cid = _char_slug(name)
        existing = self.load(cid)
        if existing is not None:
            return existing

        digest = int(hashlib.sha256(cid.encode("utf-8")).hexdigest(), 16)
        if "monster" in cid:
            preset = {
                "skin": [0.10, 0.09, 0.14],
                "hair_style": "bald",
                "hair_color": [0.06, 0.05, 0.08],
                "shirt": [0.07, 0.06, 0.10],
                "pattern": "solid",
                "accent": [0.95, 0.12, 0.16],
                "pants": [0.05, 0.05, 0.08],
                "freckles": False,
                "accessories": ["monster_horns"],
            }
            inferred_age = "adult"
            proportions = ProportionsConfig(height_scale=1.62, torso_width=1.28, limb_thickness=1.22, head_scale=1.12)
        elif role == "antagonist" or "mayor" in cid or "chief" in cid or "warden" in cid or "director" in cid:
            preset = _ARCHETYPE_PALETTES[2]
            inferred_age = age_appearance or "adult"
            proportions = ProportionsConfig(height_scale=1.12, torso_width=1.15, limb_thickness=1.08, head_scale=1.0)
        elif "smart" in cid:
            preset = {
                "skin": [0.95, 0.80, 0.66],
                "hair_style": "slick",
                "hair_color": [0.14, 0.10, 0.08],
                "shirt": [0.16, 0.44, 0.78],
                "pattern": "suit",
                "accent": [0.96, 0.96, 0.98],
                "pants": [0.14, 0.16, 0.24],
                "freckles": False,
                "accessories": ["glasses"],
            }
            inferred_age = age_appearance or "teen"
            proportions = ProportionsConfig(height_scale=0.94, torso_width=0.95, limb_thickness=0.94, head_scale=1.04)
        elif "anchor" in cid:
            preset = {
                "skin": [0.92, 0.74, 0.58],
                "hair_style": "slick",
                "hair_color": [0.12, 0.12, 0.16],
                "shirt": [0.14, 0.18, 0.34],
                "pattern": "suit",
                "accent": [0.92, 0.14, 0.20],
                "pants": [0.10, 0.12, 0.20],
                "freckles": False,
                "accessories": [],
            }
            inferred_age = age_appearance or "adult"
            proportions = ProportionsConfig(height_scale=1.06, torso_width=1.06, limb_thickness=1.0, head_scale=1.0)
        elif "guard" in cid:
            preset = {
                "skin": [0.84, 0.66, 0.50],
                "hair_style": "slick",
                "hair_color": [0.12, 0.10, 0.08],
                "shirt": [0.14, 0.22, 0.42],
                "pattern": "star_badge",
                "accent": [0.98, 0.82, 0.18],
                "pants": [0.10, 0.12, 0.20],
                "freckles": False,
                "accessories": ["cap"],
            }
            inferred_age = age_appearance or "adult"
            proportions = ProportionsConfig(height_scale=1.10, torso_width=1.12, limb_thickness=1.08, head_scale=1.0)
        elif "doctor" in cid:
            preset = {
                "skin": [0.92, 0.75, 0.62],
                "hair_style": "slick",
                "hair_color": [0.24, 0.24, 0.28],
                "shirt": [0.95, 0.96, 0.98],
                "pattern": "suit",
                "accent": [0.14, 0.56, 0.72],
                "pants": [0.16, 0.20, 0.28],
                "freckles": False,
                "accessories": [],
            }
            inferred_age = age_appearance or "adult"
            proportions = ProportionsConfig(height_scale=1.08, torso_width=1.06, limb_thickness=1.02, head_scale=1.0)
        elif role == "loved_one":
            preset = _ARCHETYPE_PALETTES[1]
            inferred_age = age_appearance or "kid"
            proportions = ProportionsConfig(height_scale=0.86, torso_width=0.90, limb_thickness=0.90, head_scale=1.06)
        elif role == "protagonist":
            preset = _ARCHETYPE_PALETTES[0]
            inferred_age = age_appearance or "teen"
            proportions = ProportionsConfig(height_scale=0.96, torso_width=0.98, limb_thickness=0.96, head_scale=1.04)
        else:
            preset = _ARCHETYPE_PALETTES[digest % len(_ARCHETYPE_PALETTES)]
            inferred_age = age_appearance or "teen"
            proportions = ProportionsConfig()

        profile = CharacterProfile(
            character_id=cid,
            name=name,
            role=role,
            age_appearance=inferred_age,
            proportions=proportions,
            skin_tone=list(preset["skin"]),  # type: ignore[arg-type]
            eye_color=[0.10, 0.28, 0.56] if digest % 2 == 0 else [0.22, 0.45, 0.22],
            eye_scale=1.18 if inferred_age in ("kid", "teen") else 1.05,
            freckles=bool(preset["freckles"]),
            hair=HairConfig(
                style=str(preset["hair_style"]),
                color=list(preset["hair_color"]),  # type: ignore[arg-type]
            ),
            clothing=ClothingConfig(
                shirt_color=list(preset["shirt"]),  # type: ignore[arg-type]
                shirt_pattern=str(preset["pattern"]),
                accent_color=list(preset["accent"]),  # type: ignore[arg-type]
                pants_color=list(preset["pants"]),  # type: ignore[arg-type]
            ),
            accessories=list(preset["accessories"]),  # type: ignore[arg-type]
            default_expression="smiling" if role != "antagonist" else "suspicious",
            voice_profile="villain_deep" if role == "antagonist" else "energetic_story",
        )
        self.save(profile)
        return self._ensure_face(profile)

    def ensure_sample_cast(self) -> list[CharacterProfile]:
        """Create baseline reusable sample characters for /setup-kit and demos."""
        return [
            self.get_or_create("Leo", role="protagonist", age_appearance="teen"),
            self.get_or_create("Maya", role="loved_one", age_appearance="kid"),
            self.get_or_create("Mayor Sterling", role="antagonist", age_appearance="adult"),
        ]

    def ensure_script_cast(self, script: StoryScript) -> dict[str, CharacterProfile]:
        """Ensure every character referenced in a StoryScript has a persistent profile."""
        hero_name = script.idea.protagonist.split(",")[0].strip().split()[0]
        loved_name = script.idea.affected_person.split(",")[0].strip().split()[0]
        villain_name = script.idea.antagonist.split(",")[0].strip().split()[0]

        cast: dict[str, CharacterProfile] = {}
        seen_names: list[str] = []
        for line in script.lines:
            for char_name in line.characters:
                if char_name not in seen_names:
                    seen_names.append(char_name)

        for name in seen_names:
            if name.lower() == hero_name.lower():
                role = "protagonist"
            elif name.lower() == loved_name.lower():
                role = "loved_one"
            elif name.lower() == villain_name.lower():
                role = "antagonist"
            else:
                role = "citizen"
            cast[name] = self.get_or_create(name, role=role)
        return cast
