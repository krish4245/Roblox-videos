"""Data models for Blender animation payloads."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ShotAnimationPayload:
    """Serialized scene job passed to headless Blender for a single shot."""

    shot_number: int
    fps: int
    frame_count: int
    resolution_x: int
    resolution_y: int
    eevee_samples: int
    environment: str
    props: list[str]
    lighting: str
    camera_angle: str
    camera_movement: str
    characters: list[dict[str, Any]]
    expressions: dict[str, str]
    actions: dict[str, str]
    lipsync_open_values: list[float] = field(default_factory=list)
    spring_tracks: dict[str, dict[str, list[float]]] = field(default_factory=dict)
    extras: list[dict[str, Any]] = field(default_factory=list)
    output_path: str = ""
    render_mode: str = "video"  # "still" or "video"
    story_rule_banner: str = ""
    env_actions: list[str] = field(default_factory=list)
    body_states: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
