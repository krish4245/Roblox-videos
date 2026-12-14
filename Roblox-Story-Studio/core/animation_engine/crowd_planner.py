"""Story-aware independent background NPC crowd planner with waypoint locomotion."""

from __future__ import annotations

import hashlib
import math
import random
from typing import Any

from core.animation_engine.spring_solver import (
    build_actor_spring_tracks,
    build_path_locomotion_tracks,
)


_NPC_SHIRTS = (
    [0.14, 0.72, 0.98],  # sky blue
    [0.98, 0.36, 0.44],  # coral red
    [0.18, 0.82, 0.44],  # emerald
    [1.00, 0.78, 0.16],  # sunny gold
    [0.64, 0.28, 0.96],  # vibrant violet
    [1.00, 0.50, 0.16],  # tangerine
    [0.14, 0.84, 0.78],  # turquoise
    [0.98, 0.34, 0.72],  # hot pink
)

_NPC_SKINS = (
    [0.95, 0.78, 0.62],
    [0.92, 0.74, 0.58],
    [0.84, 0.64, 0.48],
    [0.72, 0.50, 0.36],
)

_HAIR_STYLES = ("spiky", "bob", "slick", "ponytail", "curly")


def _detect_crowd_mood(narration_text: str, story_banner: str, body_states: dict[str, str]) -> str:
    txt = (narration_text + " " + story_banner).lower()
    if any(bs == "brainwashed" for bs in body_states.values()):
        return "brainwashed"
    if any(k in txt for k in ("running away", "everyone ran", "fled", "panic", "monster", "scream", "terror", "evacuat")):
        return "flee"
    if "shadow" in txt and any(k in txt for k in ("work", "sweep", "clean", "shift", "detach")):
        return "shadow_workers"
    return "normal"


def generate_town_crowd(
    environment: str,
    fps: int,
    frame_count: int,
    narration_text: str = "",
    story_banner: str = "",
    body_states: dict[str, str] | None = None,
    fallback_face_path: str | None = None,
    seed: int = 1,
    min_npcs: int = 8,
    camera_angle: str = "medium_action",
    env_actions: list[str] | None = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Generate 8-12 independently animated NPCs with paths, speeds, phases, and extra env actions."""
    act_set = set(env_actions or [])
    allow_interior_special = bool({"party_room", "bank_guards", "exam_students"} & act_set)
    # Keep tight private interiors empty unless a party/bank/classroom crowd is requested
    if environment in ("house", "kitchen", "secret_room", "warehouse", "bank_cctv", "news_studio", "library_foyer", "library_staircase", "library_fourth_floor") and not allow_interior_special:
        return [], []

    b_states = dict(body_states or {})
    mood = _detect_crowd_mood(narration_text, story_banner, b_states)
    rng_seed = int(hashlib.sha256(f"{environment}:{seed}:{mood}".encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(rng_seed)

    is_street = environment in ("residential_street", "town_hall", "park", "shop", "library_plaza", "police_street")
    effective_min = 12 if "superpower_town" in act_set else min_npcs
    target_count = 4 if camera_angle == "closeup_face" else (max(effective_min, 10) if is_street else 6)

    # Blueprints: (role, waypoints_or_spot, yaw, mode)
    if "party_room" in act_set:
        blueprints: list[tuple[str, list[tuple[float, float]], float, str]] = [
            ("PartyDancer_1", [(-3.0, 2.3)], -18.0, "dance_happy"),
            ("PartyDancer_2", [(3.1, 2.5)], 20.0, "dance_happy"),
            ("PartyDancer_3", [(-1.8, 3.6)], -8.0, "dance_happy"),
            ("PartyDancer_4", [(1.9, 3.8)], 12.0, "dance_happy"),
            ("PartyTalker", [(-4.2, 3.3)], 45.0, "react_happy"),
            ("PartyReacher", [(4.0, 3.5)], -40.0, "react_shock"),
        ]
        target_count = 5
    elif "bank_guards" in act_set:
        blueprints = [
            ("BankGuard_1", [(-3.2, 2.4)], -15.0, "react_shock"),
            ("BankGuard_2", [(3.3, 2.8)], 18.0, "react_shock"),
            ("BankCustomer", [(-4.6, 3.9)], -20.0, "stand"),
        ]
        target_count = 3
    elif "queue_line" in act_set:
        blueprints = [
            ("QueueNPC_1", [(-2.6, 1.8)], -80.0, "react_shock"),
            ("QueueNPC_2", [(-1.4, 2.3)], -80.0, "react_shock"),
            ("QueueNPC_3", [(-0.2, 2.8)], -80.0, "react_shock"),
            ("QueueNPC_4", [(1.1, 3.2)], -80.0, "stand"),
            ("QueueNPC_5", [(2.4, 3.6)], -80.0, "stand"),
            ("QueueClerk", [(3.6, 2.2)], 90.0, "react_shock"),
        ]
        target_count = 6
    elif is_street:
        blueprints: list[tuple[str, list[tuple[float, float]], float, str]] = [
            ("SidewalkL2R_A", [(-9.5, 1.50), (9.5, 1.50)], 90.0, "walk"),
            ("SidewalkR2L_A", [(9.2, 2.25), (-9.2, 2.25)], -90.0, "walk"),
            ("DoorEnterer", [(-4.4, 2.55), (-6.8, 3.65), (-6.8, 5.15)], 180.0, "enter_building"),
            ("CrosswalkWalker", [(5.5, -5.6), (5.5, 1.9)], 180.0, "walk"),
            ("Talker_A", [(-4.1, 1.85)], 85.0, "stand"),
            ("Talker_B", [(-2.9, 1.85)], -85.0, "stand"),
            ("SidewalkSouth_A", [(-8.8, -5.75), (8.8, -5.75)], 90.0, "walk"),
            ("SidewalkSouth_B", [(8.2, -6.55), (-8.2, -6.55)], -90.0, "walk"),
            ("Jogger", [(-10.5, 2.75), (10.5, 2.75)], 90.0, "run"),
            ("ShopStroller", [(3.8, 1.05), (-4.2, 1.05)], -90.0, "walk"),
            ("GroupWalker_1", [(7.4, -6.10), (-6.5, -6.10)], -90.0, "walk"),
            ("GroupWalker_2", [(8.1, -6.85), (-5.8, -6.85)], -90.0, "walk"),
        ]
    else:
        # Public interior (casino, electronics_store, hospital)
        blueprints = [
            ("IndoorWalker_1", [(-5.4, 2.4), (5.4, 2.4)], 90.0, "walk"),
            ("IndoorWalker_2", [(5.2, 3.8), (-5.2, 3.8)], -90.0, "walk"),
            ("IndoorTalker_1", [(-4.0, 3.1)], 80.0, "stand"),
            ("IndoorTalker_2", [(-3.0, 3.1)], -80.0, "stand"),
            ("IndoorBrowser", [(3.8, 3.2), (3.8, 4.6)], 180.0, "walk"),
            ("IndoorIdle", [(4.8, 2.1)], -35.0, "stand"),
        ]

    extras: list[dict[str, Any]] = []
    extra_env_actions: list[str] = []

    for idx in range(min(target_count, len(blueprints))):
        role, pts, yaw, base_mode = blueprints[idx]
        if "hero_clear_front" in act_set or environment in ("library_plaza", "police_street"):
            # Keep walkers behind the foreground cast/props (y >= 2.2) so no NPC blocks the lens
            pts = [(x, max(2.2, abs(y) * 0.55 if abs(y) > 0.5 else 2.6)) for (x, y) in pts]
        speed_mult = round(rng.uniform(0.78, 1.28), 2)
        phase = rng.uniform(0.0, math.pi * 2.0)

        mode = base_mode
        npc_body_state = "normal"
        if mood == "flee" and len(pts) >= 2:
            mode = "run"
            speed_mult = round(rng.uniform(1.15, 1.45), 2)
        elif mood == "brainwashed":
            mode = "zombie_march" if len(pts) >= 2 else "stand"
            npc_body_state = "brainwashed"
        elif mood == "shadow_workers" and idx % 2 == 1:
            npc_body_state = "shadow_entity"
            if len(pts) < 2:
                mode = "sweep"

        if mode == "enter_building" and environment == "residential_street":
            extra_env_actions.append("door_cycle")

        if len(pts) >= 2:
            spring = build_path_locomotion_tracks(
                waypoints=pts,
                fps=fps,
                frame_count=frame_count,
                mode=mode,
                phase_offset=phase,
                speed_mult=speed_mult,
            )
            loc = (0.0, 0.0, 0.0)
            spawn_yaw = 0.0
        else:
            spring = build_actor_spring_tracks(
                action=mode,
                fps=fps,
                frame_count=frame_count,
                char_index=idx + 3,
            )
            loc = (pts[0][0], pts[0][1], 0.0)
            spawn_yaw = yaw

        extras.append({
            "name": f"Crowd_{idx + 1}_{role}",
            "shirt": list(_NPC_SHIRTS[(idx + seed) % len(_NPC_SHIRTS)]),
            "skin_tone": list(_NPC_SKINS[(idx + seed) % len(_NPC_SKINS)]),
            "hair_style": _HAIR_STYLES[(idx + seed) % len(_HAIR_STYLES)],
            "height_scale": round(rng.uniform(0.88, 1.06), 2),
            "loc": list(loc),
            "yaw": spawn_yaw,
            "face_sheet_path": fallback_face_path,
            "body_state": npc_body_state,
            "action": mode,
            "spring_track": spring,
            "fast_mesh": True,
        })

    return extras, sorted(set(extra_env_actions))
