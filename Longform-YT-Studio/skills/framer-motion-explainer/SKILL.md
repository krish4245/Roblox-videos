---
name: framer-motion-explainer
description: Build high-aesthetic 16:9 (1920x1080) Framer/Linear/Vox-style motion graphics, kinetic typography, animated diagrams, UI mockups, and chapter cards in Longform-YT-Studio/remotion_app using Remotion.
---

# Framer & Vox Motion Explainer Skill (`16:9` Remotion)

Derived from `haidrrrry/claude-remotion-skill`, `remotion-dev/skills`, `Remocn`, and `htlin222/vox-styled-reels`.

## Non-Negotiable Motion Rules (Zero "Generic AI Slideshow" Look)
1. **BAN Linear Interpolation:** Never use linear `interpolate()` for entrances, pans, or UI motion. Use physics `spring()` (`snappy` for words/pops, `smooth` for cards, `bouncy` for icons) or `Easing.bezier(0.16, 1, 0.3, 1)` (`easeOutExpo`) with BOTH `extrapolateLeft: "clamp"` and `extrapolateRight: "clamp"`.
2. **Multi-Property Entrances (2–3 Properties):** Never fade with `opacity` alone. Combine `opacity` + `translateY` (`24–40px -> 0`) + `scale` (`0.94 -> 1.0`), optionally paired with blur-in (`6px -> 0`).
3. **Stagger Everything (3–6 Frame Offsets):** Words, stat counters, diagram nodes, and list items stagger by `3–6` frames (`useVideoConfig().fps` relative). Nothing enters in a simultaneous block.
4. **Asymmetric Faster Exits:** Exits run ~2× faster than entrances (`~10 frames` vs `~20 frames`) with `easeIn`.
5. **5-Layer Visual Stack in Every 16:9 Frame (Bottom to Top):**
   - Layer 1: **Drifting Background Mesh / Subtle Grid** (`BgMesh`, subtle Vox paper/grid overlay — never dead flat `#000`/`#fff`).
   - Layer 2: **Media / 3D / Charts / Collage Cutouts** (still images ALWAYS get slow Ken Burns `1.0 -> 1.07`; video uses `<OffthreadVideo>`).
   - Layer 3: **Kinetic Typography, Marker Highlights & Phosphor/Lucide SVG Callouts** (use px `gap` inside flex rows of large display text, never `em`).
   - Layer 4: **Unified Color Grade Overlay** (`soft-light` tint).
   - Layer 5: **Procedural Grain + Vignette** (keeps typography crisp while unifying frame texture).
6. **Idle Micro-Motion & Framer-Safety:** Elements resting >2s get smooth sinusoidal float (`Math.sin(frame / 35)`). Never use DOM `framer-motion` `animate=` props or `requestAnimationFrame` inside Remotion—compute everything deterministically from `useCurrentFrame()`.

## Windows Stability & Verification Loop
- Invoke Remotion via `npx.cmd` (`C:\Program Files\nodejs\npx.cmd`).
- Keep `--concurrency` capped to physical cores (`4`–`6` on i5-11400H) and render modular scene chunks (`jpeg` frames when no alpha needed) stitched cleanly in FFmpeg.
- Always extract inspection stills (`npx.cmd remotion still ... --frame ...`) and visually inspect before marking a render complete.
