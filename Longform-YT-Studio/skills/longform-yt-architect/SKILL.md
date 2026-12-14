---
name: longform-yt-architect
description: Plan, script, and validate 4+ minute (240-600s) 16:9 landscape YouTube explainers, essays, and cinematic short movies inside Longform-YT-Studio—completely separate from 9:16 Roblox-Story-Studio shorts.
---

# Longform YouTube Story & Explainer Architect (`16:9`, 4+ Min)

Derived from `sergebulaev/youtube-skills` (`yt-hook-scripter`, `yt-thumbnail-brief`) and `summitsingh/ai-video-factory`.

## Strict Workspace Separation
- ALWAYS build `16:9` long-form videos inside `Longform-YT-Studio/`.
- NEVER mix 9:16 town-rule Shorts rules, popping center captions, or 60–90 1s shot counts into `Longform-YT-Studio/`.

## Non-Negotiable Retention & Pacing Architecture (4+ Minutes)
1. **0–30s Hook (Zero Intro Cliff):**
   - **0:00–0:04 (Cold Open / Restate-and-Raise):** Deliver the title's exact promise or central mystery on frame one. Zero "Hey guys", zero channel logos, zero throat-clearing.
   - **0:04–0:15 (Stakes + Open Loop):** Raise the stakes cleanly and open an explicit curiosity question.
   - **0:15–0:30 (Escalation Contract):** Preview the payoff ("by the end of this...") before the 30-second retention drop-off point.
2. **Minimum Length & Chapter Arc:**
   - **Duration floor:** `>= 240 seconds` (`4:00+`, typically `600–1200+` words across `4–6` escalating chapters).
   - **Open-Loop Chapter Transitions ("Forward Nudges"):** Never end a chapter with tidy closure; end every chapter with an unresolved question or twist leading directly into the next chapter card.
   - **Jeopardy Delayed Reveals:** Reveal visual evidence progressively (cropped clue / highlighted stat -> 2-5s spoken tension -> full reveal).
3. **Visual Mode Reset Every 4–8 Seconds:**
   - Alternate cleanly between visual modes so no static visual drags past 8 seconds:
     - `remotion_motion`: Framer-style kinetic typography, glass UI cards, animated metrics/charts, Vox paper-collage highlights (`1920×1080`).
     - `blender_3d`: 16:9 cinematic 3D environments & characters (`50–85mm` dialogue, `24mm` establishing, AgX + Compositor Glare).
     - `title_card`: Stark minimalist chapter divider or quote card (Lemmino palette-cleanser reset).
4. **Thumbnail-First Packaging:**
   - Pair every long-form script with a `1280×720` / `1920×1080` high-contrast thumbnail brief (max 3-4 words on thumbnail, distinct visual curiosity gap from the title).
