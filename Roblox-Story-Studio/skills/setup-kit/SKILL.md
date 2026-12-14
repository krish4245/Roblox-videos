---
name: setup-kit
description: Verify dependencies, Blender, FFmpeg, characters, test environment, animation, voice, and video assembly.
---

# Setup Kit Workflow (`/setup-kit`)

Platform-agnostic execution:

```powershell
cd Roblox-Story-Studio
python -m core.cli setup-kit
```

Checklist enforced before marking setup complete:
1. System inspection (OS, CPU, RAM, GPU, disk space, Python, Blender, FFmpeg).
2. Sample character generation (`assets/characters/`).
3. Test environment & prop generation (`residential_street`, `rule_sign`, `mailbox`).
4. Blender Eevee test renders, camera orbit/pan movement, and keyframe character animation.
5. Free TTS voice test + FFmpeg audio/video assembly (`output/previews/setup_test_preview.mp4`).
