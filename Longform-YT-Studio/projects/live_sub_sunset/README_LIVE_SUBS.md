# Live Subscriber Count Sunset Video — Setup Guide

## What Changed vs. Video #1
- This script updates the video's title automatically based on your **channel's subscriber count**:
  - From **0 to 999 subscribers** (exact count in YouTube Data API v3):
    `I have exactly 33 subscribers, let's reach 1M`
  - Once you pass **1,000 subscribers** (YouTube rounds `subscriberCount` to 3 significant figures):
    `I have 1,230+ subscribers, let's reach 1M`
- Runs **100% free** on Google Apps Script every 1 minute using `2,880 / 10,000` free daily polling quota units, and only writes (`50` units) when someone subscribes/unsubscribes.

## Setup Steps (Takes ~2 Minutes)
1. Upload your rendered video (`Live_Sub_Sunset_Loop_1920x1080.mp4`) and set a clean starting title like:
   `I have exactly 33 subscribers, let's reach 1M`
2. Copy the 11-character video ID from YouTube Studio (`studio.youtube.com/video/<VIDEO_ID>/edit`).
3. Go to [script.google.com](https://script.google.com) -> **New project** (keep your first Views/Likes project separate!).
4. Left sidebar **Services (+)** -> choose **YouTube Data API v3** -> **Add**.
5. Paste `google_apps_script_live_subs.gs`, replace `YOUR_11_CHAR_VIDEO_ID`, save (`Ctrl+S`), and click **Run** once to grant permission.
6. Left sidebar **Triggers (alarm clock icon)** -> **+ Add Trigger**:
   - Function: `updateLiveSubscriberTitle`
   - Event source: `Time-driven`
   - Type: `Minutes timer` -> `Every 1 minute`
