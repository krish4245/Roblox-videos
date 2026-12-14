---
name: cinema-camera-fx
description: Higgsfield Cinema Studio 4.0 camera movement, focal-length pacing, Vertigo dolly-zoom, orbital arc, and beat-aligned cinematography adapted from neuregex/freefield for Blender 5.3 Eevee 9:16 Roblox story shorts.
---

# Cinema Camera & Motion FX Skill (Higgsfield / Freefield Integration)

Adapted from `neuregex/freefield` (`apps/cinema-video` and `apps/cinema-studio`, MIT) for real-time 3D rendering in Blender 5.3 Eevee on 4 GB VRAM without heavy diffusion models.

## Core Camera Moves Implemented in Blender (`animator.py`)
1. **`dolly_zoom` (Vertigo / Hitchcock Twist)**:
   - Camera dollies forward toward the character while animating focal length wider (`52mm -> 24mm` keeping subject framing locked: $f(t) = f_0 \cdot d(t)/d_0$), stretching the background dramatically on `DARK_SECRET` or horror reveal shots.
2. **`crash_zoom`**:
   - Exponential ease punch-in on focal length (`28mm -> 56mm` across the first half of the shot) plus a subtle 4-frame impact micro-shake on `PRICE` / threat beats.
3. **`orbit_left` / `orbit_right` / `drone_orbit`**:
   - True trigonometric circular orbital sweep around `target_point` (maintaining constant radius & smooth easing) instead of flat linear X-translation. `drone_orbit` elevates slightly as it sweeps over hero & town environment.
4. **`snorricam`**:
   - Actor-locked chest/face energy: subtle panic sway + dynamic Dutch roll oscillation (`±2.5°`) while keeping the character centered during chase/panic beats.
5. **`whip_pan` & `crane_up`**:
   - Fast S-curve horizontal whip (`target.location` + `cam.location`) for energetic mid-story transitions, and rising vertical crane sweep (`crane_up`) for `SAVE` / dawn triumph endings.
6. **`handheld_tense` & existing moves**:
   - Upgraded with subtle organic micro-roll and character-clearance safety guard (`_push_camera_clear`) so actors never clip the lens.

## Beat-to-Move Cinema Mapping (`planner.py`)
- `RULE`: dramatic `low_angle_dramatic` / `establishing_wide` + `slow_push_in` or `crane_up`
- `NORMAL_LIFE`: `medium_action` / `over_shoulder` + `pan_across` or `orbit_left`
- `PERSONAL_STAKES`: `closeup_face` / `medium_action` + `snorricam` or `handheld_tense`
- `PRICE`: dramatic punch (`crash_zoom` or `whip_tilt`)
- `DARK_SECRET`: psychological tension (`dolly_zoom` Vertigo or `orbit_right`)
- `LOOPHOLE`: fast realization (`crash_zoom` or `dolly_in`)
- `SAVE`: heroic payoff (`drone_orbit` or `crane_up`)

## Quality & Compatibility Guardrails
- Keep `cam_data.dof.use_dof = False` so blocky Roblox faces and UI props stay razor sharp on 9:16 mobile screens (`laSenu` readability rule).
- Never allow two consecutive shots to repeat both the same angle preset and camera movement.
- Local ComfyUI diffusion workflows in `freefield` (`FLUX 3`, `LTX-2.5`, `Wan 2.2`) require 24–48 GB VRAM; keep all rendering in deterministic Blender 5.3 Eevee (`<= 4 GB VRAM`).
