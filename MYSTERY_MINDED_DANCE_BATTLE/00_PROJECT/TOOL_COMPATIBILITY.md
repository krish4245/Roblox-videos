# TOOL COMPATIBILITY & AUTOMATION AUDIT
**Audited:** `2026-12-13` on local Windows workstation

---

## 1. Installed Core Software (Verified)
| Tool | Status | Exact Path / Version | Notes |
|---|---|---|---|
| **Blender** | Installed (Not on `PATH`) | `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` — **Blender 5.3.0** (build `2026-11-10`, hash `02f0899d78e3`) | Must invoke via full path in scripts. Existing `Longform-YT-Studio/cinema_engine/blender_scripts/render_16x9_scene.py` targets Eevee (`BLENDER_EEVEE` / `BLENDER_EEVEE_NEXT`), AgX, Compositor `FOG_GLOW`, `<= 4 GB VRAM` safe settings. |
| **FFmpeg** | Installed (On `PATH`) | `Gyan.FFmpeg` via WinGet | Ready for audio extraction, frame assembly, contact sheets, LUT grading, and `-14 LUFS` EBU R128 mastering. |
| **System Python** | Installed (On `PATH`) | `Python 3.12` | Minimal global packages (`yt-dlp` now installed; `librosa`, `mediapipe`, `opencv` not installed globally). |
| **Workspace `.venv`s** | Installed | `Longform-YT-Studio\.venv` & `Roblox-Story-Studio\.venv` | Include `edge-tts 7.4.2`, `pillow 13.0.0`, `PyYAML 6.0.4`, `requests 2.34.2`, `pyttsx3 2.99`, `pytest 9.2.0`. |
| **Blender Bundled Python** | Installed | `Blender 5.3\5.3\python\bin\python.exe` | Includes `numpy 2.3.4`, `requests 2.32.3`. |
| **yt-dlp** | **Installed** | `yt-dlp 2026.12.12` via `python -m yt_dlp` | Verified working after install; ready to fetch public reference videos/audio when URLs are supplied/approved. |
| **Hardware GPU** | **Unverified via CIM** | `Get-CimInstance Win32_VideoController` blocked by sandbox CIM access | Existing `render_16x9_scene.py` documents a `<= 4 GB VRAM` target; Phase 2 10s PoC will benchmark actual Eevee frame time. |

---

## 2. Blender 5.3 Add-On & Rigging Capabilities
Checked via headless `--background --python-expr`:
- **`io_scene_fbx`**: `True` (Enabled — ready for Rokoko Vision `.fbx` import)
- **`io_anim_bvh`**: `True` (Enabled — ready for `.bvh` mocap import)
- **`io_scene_gltf2`**: `True` (Enabled — ready for `.glb`/`.gltf` characters/props)
- **`rigify`**: `False` (Installed but disabled; can be enabled via `bpy.ops.preferences.addon_enable(module="rigify")` if needed, though a direct standardized humanoid armature is cleaner for automated retargeting)
- **Rokoko Studio Live for Blender (`v1.4.4`)**: **Cloned & Verified in Blender 5.3.0** at `MYSTERY_MINDED_DANCE_BATTLE/tools/rokoko-studio-live-blender/`.
  - Headless smoke test (`bpy.ops.rsl.build_bone_list()` + `bpy.ops.rsl.retarget_animation()`) returned `{'FINISHED'}` (`TGT_ACTION: True`) in `0.01s` on Blender 5.3.0 with zero login required.
  - Note: `login_manager.py` logs non-blocking `boto3`/`LZ4` warnings on import (only used for live cloud streaming, not offline FBX/BVH retargeting).
  - *Impact:* We get Rokoko's auto bone detection, custom naming schemes, and Blender 5.0+ retargeting out of the box, paired with our own post-bake foot-contact & root-drift cleanup script.

---

## 3. Existing Workspace Code Assets
- **`Roblox-Story-Studio/blender/scripts/character_builder.py`**: Builds Roblox R6 characters (`Head`, `Torso`, `LeftArm`, `RightArm`, `LeftLeg`, `RightLeg` + 4x4 UV face sheet swaps). **Limitation:** R6 has *no elbow, knee, wrist, or waist/spine articulation*—it is rigid 6-part geometry. We can reuse its **4x4 face-sheet swapping logic and material helpers**, but must upgrade the armature/mesh segmentation to **R15-articulated** for authentic dance mocap.
- **`Longform-YT-Studio/cinema_engine/blender_scripts/render_16x9_scene.py`**: Verified Blender 5.3 16:9 Eevee + AgX + Glare compositor setup (`1280×720` preview / `1920×1080` final).

---

## 4. Mocap & Audio Analysis Gaps (Action Plan)
| Need | Status | Free / Recommended Path |
|---|---|---|
| **Video-to-Mocap (`Rokoko Vision`)** | External web tool (not local CLI; free Starter tier = 30s/month) | Use Starter quota strictly for the **core 10–15s signature dance loops** (Huss loop + Patrick loop), export `.fbx`/`.bvh` into `04_ANIMATIONS/`, and let Blender Python loop/blend/polish. |
| **Local Fallback Mocap (if >30s needed)** | Not yet installed | Can optionally install `mediapipe` + `opencv-python` in a dedicated local venv (free, unlimited local 3D pose estimation) for entrance/freestyle/crowd tests if Rokoko quota runs out. |
| **Audio Beatmap Extraction** | `librosa` / `scipy` not installed | Install `librosa` + `soundfile` + `numpy` (or use pure-Python `wave` + `numpy` / FFmpeg onset detection) once `audio.wav` files are placed in `01_REFERENCES/`. |
| **Reference Video Downloader** | `yt-dlp 2026.12.12` installed | Run `python -m yt_dlp` (outside sandbox) on user-supplied or verified public URLs to populate `01_REFERENCES/`. |
