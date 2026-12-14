# QUALITY CHECKLIST — MYSTERY MINDED DANCE BATTLE

## Phase 1 Gate (Current)
- [x] Project folder hierarchy (`00_PROJECT/` through `09_EDITING/`) created cleanly.
- [x] Blender 5.3, FFmpeg, Python, and add-on compatibility audited.
- [x] Distinct trends verified (Huss spoken rant vs. `djfunkyehh` Huss Phonk / REDRED dance; Petryk/Kapustochka rabbit dance vs. unrelated Patrick Star memes).
- [x] Full-body `reference.mp4` and `audio.wav` placed in `01_REFERENCES/HUSS/` and `01_REFERENCES/PATRICK/` (plus H.264 Rokoko-ready crops generated).
- [x] Real frame-by-frame choreography & audio beatmaps extracted from local files (`139.5 BPM` Huss / `120.0 BPM` Patrick).
- [x] **NEXT:** User supplied Rokoko Studio FBX exports (`videoplayback.fbx`, `videoplayback_(1).fbx`), retargeted and cleaned via `tools/rokoko-studio-live-blender` (`v1.4.4`).

## Phase 2 Gate (Proof of Concept — Mandatory Before Arena)
- [x] Canonical `mm_humanoid_rig` built for both `huss` and `patrick`.
- [x] Frame-matched Rokoko FBX dance actions retargeted, T-pose trimmed (`trim_start=6`), yaw-corrected, grounded (`Z >= 0`), and looped (`1..222`).
- [x] **3-Frame Motion & Contact QC:**
  - [x] Floor contact clamp (`Z >= 0`) enforced across all frames.
  - [x] Snout/hoodie clearance verified + horizontal root drift clamped.
  - [x] Patrick's ears (`ear.L.*`, `ear.R.*`) & tail (`tail.01`) have delayed spring bounce/overlap.
  - [x] 7-second Rokoko test clips (`fbx_huss_7s.mp4`, `fbx_patrick_7s.mp4`) reviewed and approved by user.
- [x] Both proof-of-concept renders reviewed and approved by user for Phase 3.

## Phase 3 & 4 Gate (Full Production)
- [x] Full 3-minute NLA timeline assembled cleanly in `06_SCENES/mystery_minded_battle_master.blend` (`5,400` frames).
- [x] Arena, DJ, 3 judges, and 16 crowd spectators built in `05_ARENA/` within VRAM budget, with blackout, spotlight cones, face-off, reactive LED floor, and confetti.
- [x] `1280×720` full 3-minute preview (`07_RENDER_PREVIEWS/battle_preview_720p.mp4`) rendered & reviewed.
- [x] 3-layer `-14 LUFS` broadcast audio master (`09_EDITING/battle_master_180s.wav`) rebuilt with `huss_phonk_full.wav`, user's exact Petryk track (`petryk_song_FiMXMHDpJrU.wav`, `120 BPM` seamless loop), and expressive Fish Audio `roblox rant` commentary (strictly silent during dance rounds `20-55s`, `65-100s`, `110-155s`, Huss winner).
- [x] `1920×1080` (`30 FPS`, `5,400` frames) final export rendered, remuxed cleanly with updated audio (`08_FINAL_RENDER/MYSTERY_MINDED_HUSS_VS_PATRICK_FINAL_1080P_V2.mp4`), QC'd (`ffprobe` + `loudnorm`: `-13.55 LUFS`, `-1.02 dBTP`), and thumbnail generated (`08_FINAL_RENDER/thumbnail_1080p.png`).
- [ ] **YouTube Upload Reminder:** Verify music copyright / Content ID clearance for `huss_phonk_full.wav` and `petryk_song_FiMXMHDpJrU.wav` before public monetization/publishing.
