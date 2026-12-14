---
name: find-town-rule
description: Generate 10 original 7-beat town-rule story ideas, score them, rank the top 3, recommend the best, and wait for user approval.
---

# Find Town Rule Workflow (`/find-town-rule`)

Platform-agnostic execution:

```powershell
cd Roblox-Story-Studio
python -m core.cli find-town-rule --count 10 --output stories/latest_ideas.json
```

Rules:
- Each idea must include all 11 required story fields and 7 score dimensions (1–10).
- Rank Top 3 and recommend #1.
- **STOP and WAIT for explicit user selection before approving or generating any video.**
