"""Manages reusable environments and props and identifies/builds missing assets."""

from __future__ import annotations

import json
import re
from pathlib import Path

from core.asset_engine.models import AssetRecord, StoryAssetManifest
from core.story_engine.models import StoryScript


DEFAULT_ENVIRONMENTS = (
    "residential_street",
    "house",
    "kitchen",
    "school",
    "warehouse",
    "town_hall",
    "shop",
    "mansion",
    "secret_room",
    "park",
    "casino",
    "rooftop_pool",
    "electronics_store",
    "bank_cctv",
    "news_studio",
    "library_plaza",
    "library_foyer",
    "library_staircase",
    "library_fourth_floor",
    "police_street",
)

DEFAULT_PROPS = (
    "chair",
    "table",
    "bed",
    "food_plate",
    "book",
    "car",
    "toy",
    "rule_sign",
    "mailbox",
    "vault_door",
    "ledger",
    "pedestal",
    "spotlight",
    "microphone",
    "earth_planet_boom",
    "mountain_trail",
    "emergency_alert_sign",
    "the_end_skull_card",
    "library_clock_217",
    "step_counter_sign",
    "flashlight",
    "thought_32",
    "police_cruiser",
    "fourth_floor_door",
    "exit_door_locked",
)


def _asset_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "custom_asset"


class AssetLibrary:
    """Catalogs reusable environments and props and registers missing story assets."""

    def __init__(self, environments_dir: Path, props_dir: Path) -> None:
        self.environments_dir = environments_dir
        self.props_dir = props_dir
        self.environments_dir.mkdir(parents=True, exist_ok=True)
        self.props_dir.mkdir(parents=True, exist_ok=True)

    def _dir_for(self, category: str) -> Path:
        return self.environments_dir if category == "environment" else self.props_dir

    def exists(self, category: str, asset_id: str) -> bool:
        slug = _asset_slug(asset_id)
        folder = self._dir_for(category)
        return (folder / f"{slug}.json").is_file()

    def get(self, category: str, asset_id: str) -> AssetRecord | None:
        slug = _asset_slug(asset_id)
        meta = self._dir_for(category) / f"{slug}.json"
        if not meta.is_file():
            return None
        return AssetRecord.from_dict(json.loads(meta.read_text(encoding="utf-8")))

    def register(self, record: AssetRecord) -> Path:
        folder = self._dir_for(record.category)
        meta_path = folder / f"{record.asset_id}.json"
        record.json_path = str(meta_path)
        meta_path.write_text(json.dumps(record.to_dict(), indent=2), encoding="utf-8")
        return meta_path

    def ensure_baseline_library(self) -> list[AssetRecord]:
        """Seed metadata records for all standard environments and props."""
        created: list[AssetRecord] = []
        for env_id in DEFAULT_ENVIRONMENTS:
            if not self.exists("environment", env_id):
                rec = AssetRecord(
                    asset_id=env_id,
                    category="environment",
                    dimensions_m=[24.0, 24.0, 8.0],
                    tags=["standard", "roblox_town"],
                )
                self.register(rec)
                created.append(rec)
        for prop_id in DEFAULT_PROPS:
            if not self.exists("prop", prop_id):
                rec = AssetRecord(
                    asset_id=prop_id,
                    category="prop",
                    dimensions_m=[1.5, 1.5, 1.5],
                    tags=["standard", "roblox_prop"],
                )
                self.register(rec)
                created.append(rec)
        return created

    def resolve_story_assets(self, script: StoryScript) -> StoryAssetManifest:
        """Identify required assets for a script, auto-register any missing story-specific props."""
        envs: list[str] = []
        props: list[str] = []
        chars: list[str] = []
        newly_registered: list[str] = []

        for line in script.lines:
            env_id = _asset_slug(line.environment)
            if env_id not in envs:
                envs.append(env_id)
            for p in line.props:
                pid = _asset_slug(p)
                if pid not in props:
                    props.append(pid)
            for c in line.characters:
                if c not in chars:
                    chars.append(c)

        for env_id in envs:
            if not self.exists("environment", env_id):
                self.register(
                    AssetRecord(
                        asset_id=env_id,
                        category="environment",
                        dimensions_m=[24.0, 24.0, 8.0],
                        tags=["auto_generated", script.story_id],
                    )
                )
                newly_registered.append(f"environment:{env_id}")

        for prop_id in props:
            if not self.exists("prop", prop_id):
                self.register(
                    AssetRecord(
                        asset_id=prop_id,
                        category="prop",
                        dimensions_m=[1.2, 1.2, 1.2],
                        tags=["story_specific", script.story_id],
                    )
                )
                newly_registered.append(f"prop:{prop_id}")

        return StoryAssetManifest(
            story_id=script.story_id,
            environments=envs,
            props=props,
            characters=chars,
            newly_generated_assets=newly_registered,
            missing_assets=[],
        )
