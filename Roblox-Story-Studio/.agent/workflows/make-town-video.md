# Workflow: /make-town-video

1. Run `python -m core.cli make-town-video --story-id <story_id> --stage preview`.
2. Present script, storyboard (`output/previews/<story_id>_storyboard.png`), and `480x854` preview (`output/previews/<story_id>_preview.mp4`).
3. Wait for explicit user approval (or apply requested edits and re-run preview).
4. After explicit approval, run `python -m core.cli make-town-video --story-id <story_id> --stage final --approve-preview`.
5. Run automated QC and present final outputs from `output/final_videos/`.
