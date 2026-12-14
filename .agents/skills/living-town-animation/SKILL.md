---
name: living-town-animation
description: Enforce full-body Roblox R6 locomotion, 8-12 independent background NPCs, multi-vehicle traffic, full object-interaction sequences, and 3-frame motion QC before rendering any story video.
---

# Living Town Animation Rules

Every Roblox story shot must feel like a living 3D animated short—never a static background with arm-only or face-only motion.

## 1. Frame-Driven Determinism
- Every character, NPC, vehicle, prop, and camera transform MUST be a pure function of frame index (`frame_idx` / `u = i / total`).
- Use seeded deterministic RNG (`random.Random(seed)`) for NPC variation—never unseeded randomness at render time.

## 2. Full-Body Character Locomotion (R6 Rig)
- **Walk:** Leg swing `±38°–44°` opposite phase, arm swing `±32°–38°` opposite legs, torso vertical bob `0.07` units at `2x` step frequency, torso yaw twist `±6°`. Root MUST translate along a waypoint path with `step_freq` matched to `speed / stride_length` (zero foot sliding).
- **Run / Flee:** Stride frequency `1.6x`, leg swing `±56°`, arm swing `±52°`, forward torso lean `14°`, vertical bob `0.13`.
- **Turn:** Rotate `root_yaw` smoothly over `8–12` frames; head leads the turn by `2–3` frames.
- **Idle / Talk:** Never frozen—breathing weight shift, torso sway, head glances, and rhythmic hand gestures.
- **State Machine:** Support `IDLE`, `WALK`, `RUN`, `TURN`, `TALK`, `INTERACT`, `JUMP`, `FALL`, `SIT`, `STAND`, `REACT`, `SCARED` with smooth damped-spring blending (`build_actor_spring_tracks`).

## 3. Living Town Crowd Checklist (Public & Street Scenes)
- Spawn **8–12 independent background NPCs** on streets/plazas (4–6 in smaller interiors/venues).
- Give each NPC:
  - Distinct outfit/skin/hair palette
  - Independent waypoint path (sidewalk L→R, R→L, crosswalk, building entry, or talking pair)
  - Randomized speed multiplier (`0.75x–1.30x`) and phase offset
  - Story-aware behavior (`walk`, `talk`, `enter_building`, `run_flee`, `zombie_march`, `sweep`)
- Never move all NPCs in the same direction or lockstep (except deliberate mind-control / zombie-trance beats).

## 4. Vehicles & Environment Life
- **Vehicles:** At least 1–2 cars driving along road lanes with physically rotating wheels, intersection slowdowns, and illuminated headlights at dusk/night.
- **Environment:** Per-tree wind sway with staggered phases, drifting sky clouds, flickering practical lights in horror beats, rotating indoor ceiling fans, swaying curtains, and animated TV/monitor screens.

## 5. Full Object Interactions
- Doors/windows/drawers must follow: **approach → reach arm → contact frame → object rotates/slides → character passes → object closes/settles**. Never animate only the character while the door/window stays frozen.

## 6. Cinematic Camera & 3-Frame Motion QC
- Every shot >1s has continuous camera motion (`pan_follow`, `dolly_in`, `dolly_out`, `orbit_left`, `orbit_right`, `whip_tilt`, `snap_zoom`, `handheld_tense`, `crane_down`).
- Verify start, middle, and end frames of key shots visibly differ across walkers, vehicles, doors, and camera framing before final export.
