# PATRICK / PETRYK — CHOREOGRAPHY SPECIFICATION
**Status:** `EXTRACTED_FROM_REFERENCE` (`01_REFERENCES/PATRICK/reference.mp4`)  
**Source Clip:** `https://youtube.com/shorts/YoNQ1qZLrwo` (`8.52s`, `1080×1920`, `30 FPS`, stationary solo studio shot, Roblox R15-style avatar)  
**Estimated Audio Tempo:** `120.0 BPM` (`17` detected beats; beatmap in `02_CHOREOGRAPHY/patrick_beatmap.csv`)

---

## 1. Visual Verification Summary (From `contact_sheet.png`)
- **Rig Style Confirmed:** Roblox **R15-articulated** proportions (clear shoulder/elbow/wrist bends, knee/ankle bounce, waist twist).
- **Subject Isolation:** Single solo dancer on a clean dark-grey studio backdrop, zero occluding background characters, full body visible from head to shoes.
- **Rokoko Vision Input:** `01_REFERENCES/PATRICK/rokoko_ready_clean.mp4` (`1080×1280` center crop removing blurred vertical letterbox bars, `30 FPS`, H.264, `8.52s` — ideal tracking quality).

---

## 2. Observed Frame-by-Frame Choreography Sequence (`0.5s` Contact Sheet)
| Timestamp | Beat Cue (`120.0 BPM`) | L Arm | R Arm | L Leg | R Leg | Foot Contact | Torso Rot | Hip Move | Head Move | Ear Lag Cue (Rabbit Rig) | Dir & Speed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `0.00s` | Beat 1 | Relaxed down at side | Relaxed down at side | Slight bend, close stance | Slight bend | Both feet planted | Upright, slight lean | Neutral | Facing front | Settled upright | Ready pose |
| `0.50 – 1.50s` | Beats 2–4 | Extends out to left (`~75–90°` elbow soft) | Raises bent across chest with **hand-to-mouth gesture** | Slight knee bounce, subtle lift | Supporting leg, knee soft | Alternating light weight shift | Slight yaw (`~10°`) | Opposite hip counter-sway | Slight tilt toward raised hand | Delayed sway opposite hip | Medium groove |
| `2.00 – 3.00s` | Bar 2, Beats 1–3 | Swings inward/up to **hand-to-mouth gesture** (`2.5–3.0s`) | Swings out horizontally to right (`2.0–3.0s`) | Knee bounce, subtle heel lift | Supporting plant | Light rhythmic step bounce | Swivels across center (`-10°` to `+10°`) | Opposite hip sway | Follows arm swap | Soft bounce lag on beat | Crisp alternating swap |
| `3.50 – 4.50s` | Bar 2–3 | Swings back out horizontally (`4.5s`) | Alternates back up toward mouth/chin (`3.5–4.0s`), drops at `4.5s` | Soft knee bounce | Soft knee bounce | Both feet grounded/light shift | Counter-twists smoothly | Opposite hip groove | Turns slightly (`~15°`) | Subtle follow-through | Smooth alternating |
| `5.00 – 8.00s` | Bars 3–5 | Extended out straight to viewer's right (`~80–90°`) | Bent inward holding **hand-to-mouth / chin pose** | Turned ~35–45° angle, knees soft | Turned ~35–45° angle, knees soft | Both feet planted in angled stance | **Angled `~35–45°` three-quarter turn** | Subtle rhythmic hip pulse | Looks front/slightly over shoulder toward camera | Gentle upright pulse | Held angled groove |

---

## 3. Rabbit Adaptation & QC Priorities
1. **Hand-to-Mouth Clearance:** In `0.5–4.0s` and `5.5–8.0s`, the raised hand sits right in front of the mouth/chin (`~0.15 m` in front of lower face). When retargeting onto Patrick's rabbit head/snout, apply a subtle local Z/Y offset guard so the paw stops cleanly *just* before the rabbit muzzle without clipping.
2. **Ear Secondary Motion (`ear.L.*`, `ear.R.*`):** Layer 2–3 frames of spring lag off `head` and `hips` bounce so the rabbit ears feel alive on every arm swap and angled turn.
3. **Full Loop Budget:** `8.52s` fits completely inside Rokoko Vision Starter quota alongside HUSS (`10.52s + 8.52s = 19.04s < 30s`).
