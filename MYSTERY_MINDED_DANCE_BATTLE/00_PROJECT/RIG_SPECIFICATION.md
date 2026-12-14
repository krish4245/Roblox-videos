# CANONICAL RIG SPECIFICATION (`mm_humanoid_rig` v1.0)
**Goal:** Build a repeatable **Mystery Minded Dance Battle** rig standard so future battles only swap character skins/accessories, music, and dance `.blend` actions.

---

## 1. Why R15-Articulated Over Classic R6
Classic R6 (6 rigid limbs, no elbows/knees/waist) breaks on viral dance choreography:
- **Patrick/Petryk dance** requires alternating arm swings, opposite hip sway, low body squats/swings, and a **hand-to-mouth gesture** (impossible without elbow + wrist bend).
- **Huss / REDRED street dance** requires sharp shoulder/elbow isolations, torso lean/twist, and knee/ankle footwork bounces.
- **Solution:** Keep the iconic **chunky blocky Roblox visual silhouette**, while segmenting limbs at joints (`Upper/Lower/Hand`, `Upper/Lower/Foot`, `Pelvis/LowerTorso/UpperTorso`) driven by a single standardized `Armature`.

---

## 2. Canonical Bone Hierarchy (`mm_humanoid_rig`)
All characters must use **exact bone names** so any retargeted or hand-polished Action strip (`04_ANIMATIONS/`) plays on any Mystery Minded contestant:

```text
root                        (Floor origin Z=0; world placement only)
└── hips                    (Center of gravity; handles bounce, squats, hip sway)
    ├── spine_lower         (Waist twist & forward/side lean)
    │   └── spine_upper     (Chest pop, shoulder isolation)
    │       ├── neck
    │       │   └── head    (4x4 Roblox face UV plane + optional accessory anchors)
    │       ├── shoulder.L -> upper_arm.L -> lower_arm.L -> hand.L
    │       └── shoulder.R -> upper_arm.R -> lower_arm.R -> hand.R
    ├── thigh.L -> shin.L -> foot.L -> toe.L
    └── thigh.R -> shin.R -> foot.R -> toe.R
```

### Standard Rest Pose & Conventions
- **Rest Pose:** Clean **A-pose** or **T-pose** (to match Rokoko Vision FBX default T-pose for 1:1 bone axis mapping) facing **`-Y`** (Blender standard front).
- **Units & Height:** Total character height `~2.0 m` (matching Roblox-Story-Studio scale so arena props/stage heights align cleanly).
- **Foot Contact:** `foot.L` / `foot.R` sole bottoms sit cleanly at `Z = 0.0` in rest pose; Phase 2 retargeting script enforces an anti-floor-penetration clamp + IK/FK foot lock pass on contact frames.

---

## 3. Character A: HUSS DANCER (`03_CHARACTERS/huss/`)
- **Proportions:** Standard blocky Roblox R15 humanoid (`~2.0 m` tall, square shoulders, beveled blocky limbs `bevel=0.025`).
- **Visual Identity:** Street-dance aesthetic matching the *In This Town / Huss Huss Huss* vibe (oversized hoodie/jacket torso shell, baggy blocky pants silhouette, expressive 4x4 Roblox face sheet with smug/hype/locked-in expressions, optional cap/headphones parented to `head`).
- **Armature:** Strict `mm_humanoid_rig` (no extra limb bones needed).

---

## 4. Character B: PATRICK / PETRYK RABBIT DANCER (`03_CHARACTERS/patrick/`)
- **Silhouette & Proportions:** Immediately recognizable **rabbit/hare silhouette** adapted to Roblox-friendly stylized proportions (`~1.85–2.0 m` effective head height so framing next to Huss works cleanly, or slightly shorter chunky torso + nimble legs, *plus* tall upright ears pushing top silhouette higher).
- **Adapted Dance Rig:**
  - Uses the **exact same `mm_humanoid_rig` core bones** so standard mocap retargeting works automatically.
  - **Extended Ear Chain** parented to `head`:
    - `ear.L.01 -> ear.L.02 -> ear.L.03`
    - `ear.R.01 -> ear.R.02 -> ear.R.03`
    - Driven by **secondary spring/lag animation** (follow-through on every `hips` bounce, head tilt, and low body swing—never stiff static ears).
  - **Tail Bone** parented to `hips`: `tail.01` (subtle counter-bounce).
  - **Snout / Cheeks / Paws:** Stylized chunky paw-hands (`hand.L`/`hand.R`) capable of clean **hand-to-mouth gesture** clearance without intersecting the snout mesh!
  - **Body Bounce & Foot Contact:** Slight squash/stretch tolerance on `hips` bounce, with strict ground-contact enforcement on `foot.L`/`foot.R` during step-backs and low swings.

---

## 5. Facial Expression & Crowd Rig Notes
- **Contestant Faces:** Reuse `Roblox-Story-Studio` 4x4 face-sheet UV-offset driver (`smiling`, `happy`, `surprised`, `angry`, `suspicious`, `blink`, `happy_talk`, etc.) so expressions snap cleanly to musical drops and judge reactions.
- **Crowd & Judges (`04_ANIMATIONS/crowd/`):** Lightweight R6 or simplified R15 background rigs (instanced collections with staggered NLA phase offsets so 20–40 spectators bounce independently without blowing the `<= 4 GB VRAM` budget).
