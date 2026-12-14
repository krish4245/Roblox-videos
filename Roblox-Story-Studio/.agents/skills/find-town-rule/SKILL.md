---
name: find-town-rule
description: >-
  Brainstorm, score, and rank 10 original 7-beat Roblox town-rule story ideas,
  recommend the #1 concept, and wait for explicit user approval before producing any video.
---

# Workflow 2: `/find-town-rule`

Use this skill when the user wants new town-rule story ideas before video production.

## Execution Steps

1. Run the story idea generator from `Roblox-Story-Studio`:
   ```powershell
   python -m core.cli find-town-rule --count 10 --output stories/latest_ideas.json
   ```
   (Optionally pass `--theme "<keyword>"` or `--seed <int>`.)
2. Verify that all 10 ideas include:
   - Story title, town name, strange rule, rule explanation, consequences, protagonist, emotional conflict, hidden secret, clever loophole, ending, and opening narration hook.
   - Scores (1–10) across: Hook strength, Originality, Curiosity, Emotional impact, Loophole creativity, Visual potential, and Ending satisfaction.
3. Present all 10 ideas clearly, highlight the **Top 3 Ranked** ideas, and recommend the **#1 best idea** with reasoning.
4. **Strict Rule:** **WAIT for the user's explicit selection/approval.** Never automatically start generating or rendering a full video before the user approves a story.
5. Once the user picks an idea (e.g., `#1` or a custom twist), approve & save it to `stories/<story_id>/` using:
   ```powershell
   python -m core.cli approve-idea --ideas stories/latest_ideas.json --pick 1
   ```
