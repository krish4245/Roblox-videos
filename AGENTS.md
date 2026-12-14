# Unified AI Video Studio — Agent Operating Rules (Shorts + Long-Form)

This repository contains complete automated Blender 5.3 Eevee + FFmpeg + Remotion + TTS production pipelines for **both** viral vertical Shorts (`9:16`) and cinematic widescreen YouTube Long-Form videos (`16:9`).

Discoverable skills for Antigravity and compatible agents live in `.agents/skills/`.

---

## 1. Choose the Right Studio for the User's Request

| Video Format | Workspace | Aspect / Target | Core Skills |
|---|---|---|---|
| **Roblox Story Shorts** ("In this town...", 7-beat law/twist) | `Roblox-Story-Studio/` | `9:16` (`1080×1920`, 30 FPS, 60–180s) | `setup-kit`, `find-town-rule`, `make-town-video`, `living-town-animation`, `roblox-in-this-town`, `cinema-camera-fx` |
| **Long-Form Explainers & Short Movies** (4+ min YouTube) | `Longform-YT-Studio/` | `16:9` (`1920×1080`, 30/60 FPS, 240–600s+) | `longform-yt-architect`, `framer-motion-explainer`, `cinema-edit-longform` |
| **3D Animated Dance Battles** (Rokoko FBX + Arena + Commentary) | `MYSTERY_MINDED_DANCE_BATTLE/` | `16:9` (`1920×1080`, 30 FPS, ~180s reusable template) | `cinema-camera-fx`, `cinema-edit-longform` |

**Hard Separation Rule:** Never mix `9:16` Shorts render settings or asset folders into `Longform-YT-Studio/` (`16:9`) or vice versa. Always keep each studio isolated inside its own folder.

---

## 2. Mandatory Approval Gates & Verification

1. **Pre-Production Approval:**
   - **Shorts:** Follow `Roblox-Story-Studio/AGENTS.md` — pitch/rank town-rule concepts and get explicit approval before building shots; always render `480×854` preview before `1080×1920` final.
   - **Long-Form:** Follow `Longform-YT-Studio/AGENTS.md` — validate 4+ min multi-chapter script and render `1280×720` preview + QC contact sheet before `1920×1080` final.
   - **Dance Battles:** Build canonical rigs & cleaned dance loops first (`7s`–`10s` dance PoC clips), get user approval on choreography fidelity, then assemble the full arena/lighting/audio pass.
2. **Quality Control:** Inspect rendered contact sheets/frames visually, run `ffprobe` stream checks, and verify `-14 LUFS` EBU R128 loudness normalization before declaring any export done.
3. **Secrets & Media Hygiene:** Never hardcode or commit `.env` API keys, `.venv/`, `node_modules/`, frame sequences (`frames_*/`), or multi-hundred-MB render files. Keep `.env` strictly local using `Roblox-Story-Studio/.env.example`.
