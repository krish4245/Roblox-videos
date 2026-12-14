"""Data models for reusable 3D environments and props."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class AssetRecord:
    """Metadata for a reusable environment or prop stored in assets/."""

    asset_id: str
    category: str  # "environment" or "prop"
    style: str = "roblox_blocky"
    blend_path: str | None = None
    json_path: str | None = None
    dimensions_m: list[float] = field(default_factory=lambda: [2.0, 2.0, 2.0])
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "AssetRecord":
        return cls(**raw)


@dataclass
class StoryAssetManifest:
    """Tracks every environment, prop, and character required by a story."""

    story_id: str
    environments: list[str]
    props: list[str]
    characters: list[str]
    newly_generated_assets: list[str] = field(default_factory=list)
    missing_assets: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
