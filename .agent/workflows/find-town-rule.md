# Workflow: /find-town-rule

1. Run `python -m core.cli find-town-rule --count 10 --output stories/latest_ideas.json`.
2. Display all 10 ideas with all 11 metadata fields and 7 scores.
3. Rank Top 3 and recommend #1.
4. Wait for explicit user selection before running `python -m core.cli approve-idea --ideas stories/latest_ideas.json --pick <N>`.
