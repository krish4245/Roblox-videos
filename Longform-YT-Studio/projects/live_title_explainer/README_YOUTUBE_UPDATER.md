# Live YouTube Title Auto-Updater Setup Guide

This script updates your YouTube video's title automatically whenever `viewCount` or `likeCount` changes (for example: `"This video has 1 view and 1 like"`).

## 1. Google Cloud & OAuth 2.0 Setup (One-Time)
1. Open [Google Cloud Console](https://console.cloud.google.com/), create/select a project, and enable **YouTube Data API v3**.
2. Configure **OAuth consent screen**:
   - Set **Publishing status** to **In Production** (so offline refresh tokens do **not** expire after 7 days; Testing-mode tokens expire every 7 days).
   - Add scope `https://www.googleapis.com/auth/youtube.force-ssl`.
3. Create **OAuth 2.0 Client ID** (`Desktop app`), download JSON as `client_secrets.json` next to `youtube_live_title_updater.py`.
4. Run one-time login:
   ```powershell
   .\.venv\Scripts\python.exe projects\live_title_explainer\youtube_live_title_updater.py --auth --client-secrets projects\live_title_explainer\client_secrets.json --token projects\live_title_explainer\token.json
   ```

## 2. Run the Updater
```powershell
.\.venv\Scripts\python.exe projects\live_title_explainer\youtube_live_title_updater.py --video-id YOUR_VIDEO_ID --min-poll 15
```
- Optional exact phrasing: `--template "This video has exact {views_str} {view_word} and {likes_str} {like_word}"`
- Quota math: `videos.list` = **1 unit**, `videos.update` = **50 units**, daily cap = **10,000 units/day** (resets Midnight PT -> max **196 updates/day** on free quota).
- Real-world latency note: YouTube applies server-side anti-bot view verification and distributed edge caching before committing public `viewCount`/`likeCount`, so `videos.list` polls as soon as YouTube's backend increments the counter.
