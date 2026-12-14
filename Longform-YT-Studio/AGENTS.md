# Longform YouTube Studio (`16:9` Explainers & Short Movies) — Agent Operating Rules

This workspace is **completely independent** from `Roblox-Story-Studio/` (`9:16` Shorts).

## Mandatory Separation & Format Rules
1. **Aspect Ratio & Resolution:** Always render **`16:9` landscape** (`1280×720` preview -> `1920×1080` final @ `30` or `60` FPS). Never switch to `9:16` here.
2. **Minimum Runtime & Retention Architecture:** Target **`>= 4 minutes` (`>= 240s`, `600–1200+` spoken words)** structured into `4–6` escalating chapters with a 0–30s Hook (zero greetings/logos) and visual mode resets every `4–8s`.
3. **Hybrid Aesthetic Pipeline:**
   - Use **Remotion (`remotion_app/`)** for Framer/Linear/Vox-style kinetic typography, glass UI cards, stat counters, timelines, and paper-collage highlights.
   - Use **Blender 5.3 Eevee (`cinema_engine/`)** for 16:9 cinematic 3D environments, `50–85mm` dramatic character shots, AgX color grading, and Compositor Glare bloom.
   - Use **FFmpeg (`editing_engine/`)** for staggered J-cuts & L-cuts (`xfade` + `acrossfade`), `.cube` LUT grading (`assets/luts/`), procedural grain, 3-layer sound design, and `-14 LUFS` EBU R128 mastering.
4. **Zero Unwanted API Spend:** Keep `fish_audio` and `elevenlabs` protected with automatic free `edge_tts` / `sapi` fallback and line caching; never retry `401/402/403/429`.
5. **Approval & Verification Gate:** Always generate the `1280×720` preview + storyboard + visual inspection stills before running the `1920×1080` final export.
