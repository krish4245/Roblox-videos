---
name: cinema-edit-longform
description: Cinematic 16:9 post-production, J-cuts & L-cuts, .cube LUT grading, Blender 5.3 AgX/Glare 3D scenes, 3-layer sound design, and -14 LUFS mastering for 4+ minute YouTube videos in Longform-YT-Studio.
---

# Cinema Edit & Longform Mastering Skill (`16:9`)

Derived from `kajisho5/ffmpeg-skill` (`probe -> edit -> check -> verify`), `slaycamera/luts`, `Leonxlnx/earshot`, and Blender 5.x Eevee 4 GB VRAM production rules.

## 1. Blender 5.3 `16:9` Short-Movie & Hybrid 3D Rules (`<= 4 GB VRAM`)
- **Resolution & Sensor:** Render `1280×720` (`24 fps`) for preview approval and `1920×1080` (`30` or `60 fps`) for final. Use `50mm–85mm` lenses for dramatic dialogue/character portraits and `24mm–32mm` for wide environment resets.
- **AgX + Blender 5.x Compositor Bloom/Vignette:**
  - Set `scene.view_settings.view_transform = "AgX"` (or `"Standard"` for stylized bright scenes) with clean contrast look.
  - Enable compositing glow via **Glare (`FOG_GLOW` / `BLOOM`)** at `Quality = MEDIUM`, plus zero-VRAM **Ellipse Mask -> Blur -> Mix (Multiply)** procedural vignette.
- **Resumable Chapter Rendering:** Render each scene independently to disk (`<= 1 GB` shadow pool, `<= 1024 px` textures) so long 4+ min movies never hit single-`.blend` OOM.

## 2. FFmpeg Editorial Assembly (`xfade` + Staggered J/L-Cuts)
- Never slam dry hard cuts across every scene change in a 4+ min film.
- Apply **J-cuts** (incoming ambient/voice audio enters `0.25–0.65s` early across transition) and **L-cuts** (outgoing ambience/tail overlaps `0.25–0.65s` into the next shot) using staggered `xfade` + `acrossfade`.
- Color unify mismatched clips (Remotion graphics + Blender 3D + stills) via `lut3d` (`assets/luts/slay-04-film.cube`, `slay-01-amber.cube`, `slay-02-fade.cube`, `slay-03-neon.cube`, `slay-05-portrait.cube`) plus subtle procedural film grain (`noise=c0s=8:c0f=t+u`).

## 3. Three-Layer Sound Design & `-14 LUFS` Master
- **Layer 1 (Narration + Music Arc):** Natural documentary pacing (`1.0x`), `-14 LUFS` integrated YouTube target (`loudnorm=I=-14:TP=-1.0:LRA=9`), shifting music stems per chapter mood with smooth sidechain ducking (`threshold=0.18:ratio=1.8`).
- **Layer 2 (Skeuomorphic Micro-Foley):** Pair every UI card slide, callout pop, or chapter title reveal with subtle whoosh/tick/paper/chime SFX aligned on its exact `5ms` `peak_s` (`earshot` metric).
- **Layer 3 (Risers & Sub-Drops):** Place low-end impact/riser cues across chapter dividers and climax turns.

## 4. Mandatory Probe & Visual Verification (`ffmpeg-skill` Contract)
- Always run `ffprobe` + `volumedetect` / `loudnorm` + extract storyboard tiles / frames on finished `16:9` MP4s (`1280×720` or `1920×1080`, zero blank frames, clean AV sync).
