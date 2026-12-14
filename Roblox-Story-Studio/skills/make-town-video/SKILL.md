---
name: make-town-video
description: Turn an approved town-rule story into a 480x854 preview first, wait for explicit approval, then render 1080x1920 final video and run QC.
---

# Make Town Video Workflow (`/make-town-video`)

Platform-agnostic execution:

```powershell
cd Roblox-Story-Studio
python -m core.cli make-town-video --story-id <story_id> --stage preview
```

After user explicitly approves the preview (`480x854` video + storyboard + script):

```powershell
python -m core.cli make-town-video --story-id <story_id> --stage final --approve-preview
```
