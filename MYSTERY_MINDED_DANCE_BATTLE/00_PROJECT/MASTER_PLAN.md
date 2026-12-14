# MYSTERY MINDED — DANCE BATTLE MASTER PLAN
**Project ID:** `MM_DANCE_BATTLE_001`  
**Matchup:** Huss Huss Huss Dancer vs. Patrick (Petryk) Rabbit Dancer  
**Format:** `16:9` Landscape (`1280×720` Preview -> `1920×1080` Final @ `30 FPS`, ~3:00 / `5,400 frames`)  
**Phase Status:** `PHASE 1 — Research, Reference Acquisition & Technical Preparation (Awaiting Reference Media & Phase 2 Approval)`

---

## 1. Core Architectural Principle: Reusable Asset-First Pipeline
We build **rigs and dance animations as standalone, reusable assets first**, then direct the arena, lighting, crowd, and cameras around them:
1. **Standardized Humanoid Rig (`03_CHARACTERS/`):** Both contestants share a canonical R15-style articulated humanoid armature (`mm_humanoid_rig`), so mocap cleanup and retargeting scripts work across future Mystery Minded dance battles without rebuilding from zero.
2. **Isolated Dance Libraries (`04_ANIMATIONS/`):** Signature choreography clips, beat-synced loops, and transitions are baked into `.blend` Action / NLA libraries (`huss/`, `patrick/`, `crowd/`) before any arena rendering begins.
3. **Scene & Camera Assembly (`05_ARENA/`, `06_SCENES/`):** The stage, DJ booth, judges' desk, crowd, and multi-camera rig link the character/animation assets cleanly. Camera or arena mistakes never invalidate the dance animations.

---

## 2. Three-Minute Tournament Storyboard (16:9, 30 FPS)
| Segment | Timecode | Frames (30 FPS) | Beat & Visual Focus |
|---|---|---|---|
| **1. Tournament Intro** | `0:00 – 0:20` | `1 – 600` | Arena establishing shot (`24mm`), DJ & judges intro, contestant walkouts, dramatic face-off. |
| **2. Round 1 — Huss Performance** | `0:20 – 0:55` | `601 – 1650` | Full-body front-facing choreography pass (readable silhouette + feet), escalating to dynamic low-angle `35mm–50mm` cuts. |
| **3. Crowd & Judge Reaction A** | `0:55 – 1:05` | `1651 – 1950` | Crowd bounce/cheer loops, judges reacting, Huss victory pose. |
| **4. Round 2 — Patrick Performance** | `1:05 – 1:40` | `1951 – 3000` | Full Petryk/Kapustochka choreography; full-body pass showing alternating arm swings, hip/low-body swings, hand-to-mouth gesture, ear bounce & footwork. |
| **5. Crowd & Judge Reaction B** | `1:40 – 1:50` | `3001 – 3300` | Patrick supporters react, judges surprised. |
| **6. Round 3 — Final Dance Battle** | `1:50 – 2:35` | `3301 – 4650` | Alternating 4–8 bar call-and-response solo bursts -> synchronized climax sequence. |
| **7. Judges' Decision** | `2:35 – 2:50` | `4651 – 5100` | Slow-motion reaction shots (`50–85mm`), tension lighting shift, drum roll / scorecards. |
| **8. Winner Reveal** | `2:50 – 3:00` | `5101 – 5400` | Winner spotlight, confetti burst, crowd eruption, final hero pose. |

---

## 3. Phased Execution & Mandatory Gates
- **Phase 1 (Current):** Trend verification, missing reference reporting, tool/Blender audit, rig & choreography spec documentation. **STOP & WAIT FOR APPROVAL.**
- **Phase 2 (10-Second Proof of Concept Gate):**
  - Receive verified `reference.mp4` + `audio.wav` for both trends + Rokoko Vision `.fbx`/`.bvh` (or approved local mocap fallback).
  - Build canonical `huss` and `patrick` R15-articulated rigs.
  - Retarget, clean foot sliding/root drift, and render **two 10-second (`300-frame`) full-body `1280×720` PoC clips** on a neutral grid stage.
  - Verify choreography fidelity & Blender 5.3 Eevee frame render speed (`<= 4 GB VRAM` budget) before building the arena.
- **Phase 3 (Full Dance Library & Arena):** Expand into full round animations, crowd loops, arena/DJ/judges `05_ARENA/`, and `06_SCENES/`.
- **Phase 4 (Preview -> Final 1080p & Audio Master):** Assemble `1280×720` full edit -> user approval -> `1920×1080` final render + `-14 LUFS` audio master + YouTube Shorts/Longform licensing check.

---

## 4. Open Creative Decisions (Confirm Before Phase 2)
1. **Announcer / Commentary Layer:** TTS announcer voiceovers during `0:00–0:20`, `0:55–1:05`, `1:40–1:50`, `2:35–2:50`, or purely music + SFX + 3D/HUD text callouts?
2. **Winner Outcome (`2:50–3:00`):** Huss wins, Patrick wins, or tied sudden-death cliffhanger?
3. **YouTube Music Licensing:** Confirm whether final upload uses licensed/royalty-safe cover/recreation tracks or YouTube Shorts-cleared audio.
