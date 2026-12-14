"""Live YouTube Video Title Auto-Updater ("This video has X views and Y likes").

Uses YouTube Data API v3 Read-Modify-Write (`videos.list` = 1 unit, `videos.update` = 50 units)
with OAuth 2.0 offline refresh tokens, change-detection deduplication, adaptive polling,
exponential backoff with jitter, and a daily 10,000-unit Midnight PT quota guard.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import http.server
import json
import os
import random
import secrets
import sys
import time
import urllib.parse
import webbrowser
from pathlib import Path
from typing import Any

import requests

YOUTUBE_VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
YOUTUBE_SCOPE = "https://www.googleapis.com/auth/youtube.force-ssl"

LIST_QUOTA_COST = 1
UPDATE_QUOTA_COST = 50
DEFAULT_DAILY_QUOTA = 10_000
MAX_TITLE_LEN = 100


def _pacific_tz(now_utc: dt.datetime | None = None) -> dt.tzinfo:
    """Return America/Los_Angeles tzinfo, with zero-dependency US Pacific DST fallback on Windows."""
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo("America/Los_Angeles")
    except Exception:
        ref = (now_utc or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
        y = ref.year
        # US DST: 2nd Sunday in March (10:00 UTC) to 1st Sunday in November (09:00 UTC)
        mar1 = dt.datetime(y, 3, 1, 10, 0, tzinfo=dt.timezone.utc)
        dst_start = mar1 + dt.timedelta(days=(6 - mar1.weekday()) % 7 + 7)
        nov1 = dt.datetime(y, 11, 1, 9, 0, tzinfo=dt.timezone.utc)
        dst_end = nov1 + dt.timedelta(days=(6 - nov1.weekday()) % 7)
        offset_h = -7 if dst_start <= ref < dst_end else -8
        return dt.timezone(dt.timedelta(hours=offset_h), name="PT")


@dataclasses.dataclass
class QuotaState:
    quota_date_pt: str
    units_used: int = 0
    updates_today: int = 0
    last_views: int | None = None
    last_likes: int | None = None
    last_title: str | None = None

    @classmethod
    def for_today(cls, now_utc: dt.datetime | None = None) -> "QuotaState":
        ref = now_utc or dt.datetime.now(dt.timezone.utc)
        now_pt = ref.astimezone(_pacific_tz(ref))
        return cls(quota_date_pt=now_pt.strftime("%Y-%m-%d"))

    def roll_day_if_needed(self, now_utc: dt.datetime | None = None) -> None:
        ref = now_utc or dt.datetime.now(dt.timezone.utc)
        today_pt = ref.astimezone(_pacific_tz(ref)).strftime("%Y-%m-%d")
        if today_pt != self.quota_date_pt:
            self.quota_date_pt = today_pt
            self.units_used = 0
            self.updates_today = 0

    @classmethod
    def load(cls, path: Path) -> "QuotaState":
        if not path.is_file():
            return cls.for_today()
        data = json.loads(path.read_text(encoding="utf-8"))
        state = cls(
            quota_date_pt=str(data.get("quota_date_pt") or cls.for_today().quota_date_pt),
            units_used=int(data.get("units_used", 0)),
            updates_today=int(data.get("updates_today", 0)),
            last_views=data.get("last_views"),
            last_likes=data.get("last_likes"),
            last_title=data.get("last_title"),
        )
        state.roll_day_if_needed()
        return state

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(dataclasses.asdict(self), indent=2), encoding="utf-8")


def format_live_title(
    views: int,
    likes: int,
    template: str = "This video has {views_str} {view_word} and {likes_str} {like_word}",
) -> str:
    """Format the YouTube title cleanly within YouTube's 100-char & forbidden-char rules."""
    view_word = "view" if views == 1 else "views"
    like_word = "like" if likes == 1 else "likes"
    raw = template.format(
        views=views,
        likes=likes,
        views_str=f"{views:,}",
        likes_str=f"{likes:,}",
        view_word=view_word,
        like_word=like_word,
    )
    sanitized = raw.replace("<", "(").replace(">", ")").strip()
    if len(sanitized) > MAX_TITLE_LEN:
        sanitized = sanitized[:MAX_TITLE_LEN].rstrip()
    return sanitized


def build_preserved_snippet(existing_snippet: dict[str, Any], new_title: str) -> dict[str, Any]:
    """Preserve all writable snippet fields during Read-Modify-Write so nothing is wiped."""
    if "categoryId" not in existing_snippet or not existing_snippet["categoryId"]:
        raise ValueError("Existing snippet is missing required 'categoryId'.")
    payload: dict[str, Any] = {
        "title": new_title,
        "categoryId": str(existing_snippet["categoryId"]),
    }
    for key in ("description", "tags", "defaultLanguage", "defaultAudioLanguage"):
        if key in existing_snippet and existing_snippet[key] is not None:
            payload[key] = existing_snippet[key]
    return payload


def seconds_until_midnight_pt(now_utc: dt.datetime | None = None) -> float:
    ref = now_utc or dt.datetime.now(dt.timezone.utc)
    now_pt = ref.astimezone(_pacific_tz(ref))
    next_midnight = (now_pt + dt.timedelta(days=1)).replace(hour=0, minute=0, second=5, microsecond=0)
    return max(5.0, (next_midnight - now_pt).total_seconds())


def compute_adaptive_poll_interval(
    daily_quota: int,
    state: QuotaState,
    min_poll_sec: float = 15.0,
    max_poll_sec: float = 300.0,
    views: int | None = None,
) -> float:
    """Poll fast at launch (when catching 0->1 view/like) while protecting remaining daily quota."""
    remaining = max(0, daily_quota - state.units_used)
    if remaining < LIST_QUOTA_COST + UPDATE_QUOTA_COST:
        return min(3600.0, seconds_until_midnight_pt())
    # Keep fast cadence during early views (< 50) if plenty of quota remains
    if views is not None and views < 50 and remaining > 2000:
        return min_poll_sec
    secs_left = seconds_until_midnight_pt()
    # Budget roughly 15% of remaining quota for read polls, 85% for writes
    affordable_reads = max(1.0, (remaining * 0.25) / LIST_QUOTA_COST)
    paced = secs_left / affordable_reads
    return max(min_poll_sec, min(max_poll_sec, paced))


def load_client_config(client_secrets_path: Path) -> dict[str, str]:
    raw = json.loads(client_secrets_path.read_text(encoding="utf-8"))
    cfg = raw.get("installed") or raw.get("web") or raw
    for req in ("client_id", "client_secret"):
        if req not in cfg:
            raise ValueError(f"{client_secrets_path} missing '{req}'.")
    return {
        "client_id": str(cfg["client_id"]),
        "client_secret": str(cfg["client_secret"]),
        "token_uri": str(cfg.get("token_uri") or GOOGLE_TOKEN_URL),
    }


def run_oauth_browser_flow(client_secrets_path: Path, token_path: Path, port: int = 8765) -> dict[str, Any]:
    """Run one-time OAuth 2.0 localhost consent flow to obtain a persistent offline refresh_token."""
    cfg = load_client_config(client_secrets_path)
    redirect_uri = f"http://127.0.0.1:{port}/callback"
    csrf_state = secrets.token_urlsafe(24)
    result_box: dict[str, str] = {}

    class CallbackHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            if qs.get("state", [""])[0] != csrf_state:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Invalid OAuth state.")
                return
            if "code" in qs:
                result_box["code"] = qs["code"][0]
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"YouTube OAuth complete! You can close this tab.")
            else:
                result_box["error"] = qs.get("error", ["unknown_error"])[0]
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"OAuth authorization failed.")

        def log_message(self, _fmt: str, *_args: Any) -> None:
            return

    auth_params = urllib.parse.urlencode(
        {
            "client_id": cfg["client_id"],
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": YOUTUBE_SCOPE,
            "access_type": "offline",
            "prompt": "consent",
            "state": csrf_state,
        }
    )
    auth_url = f"{GOOGLE_AUTH_URL}?{auth_params}"
    server = http.server.HTTPServer(("127.0.0.1", port), CallbackHandler)
    print(f"Open this URL in your browser to authorize YouTube title updates:\n{auth_url}\n")
    webbrowser.open(auth_url)
    while not result_box:
        server.handle_request()
    server.server_close()

    if "error" in result_box:
        raise RuntimeError(f"OAuth consent failed: {result_box['error']}")

    resp = requests.post(
        cfg["token_uri"],
        data={
            "code": result_box["code"],
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
        timeout=20,
    )
    resp.raise_for_status()
    tok = resp.json()
    tok["obtained_at"] = int(time.time())
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(json.dumps(tok, indent=2), encoding="utf-8")
    print(f"Saved OAuth refresh token to {token_path}")
    return tok


def get_valid_access_token(client_secrets_path: Path, token_path: Path) -> str:
    cfg = load_client_config(client_secrets_path)
    tok = json.loads(token_path.read_text(encoding="utf-8"))
    obtained = int(tok.get("obtained_at", 0))
    expires_in = int(tok.get("expires_in", 3500))
    if tok.get("access_token") and time.time() < obtained + expires_in - 90:
        return str(tok["access_token"])

    refresh_token = tok.get("refresh_token")
    if not refresh_token:
        raise RuntimeError(f"No refresh_token in {token_path}. Re-run with --auth.")

    resp = requests.post(
        cfg["token_uri"],
        data={
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=20,
    )
    resp.raise_for_status()
    refreshed = resp.json()
    tok["access_token"] = refreshed["access_token"]
    tok["expires_in"] = refreshed.get("expires_in", 3600)
    tok["obtained_at"] = int(time.time())
    token_path.write_text(json.dumps(tok, indent=2), encoding="utf-8")
    return str(tok["access_token"])


def _request_with_backoff(method: str, url: str, headers: dict[str, str], max_retries: int = 5, **kwargs: Any) -> requests.Response:
    for attempt in range(max_retries):
        resp = requests.request(method, url, headers=headers, timeout=20, **kwargs)
        if resp.status_code < 400:
            return resp
        try:
            err_body = resp.json()
            reasons = [e.get("reason", "") for e in err_body.get("error", {}).get("errors", [])]
        except Exception:
            reasons = []
        if "quotaExceeded" in reasons or "dailyLimitExceeded" in reasons:
            raise QuotaExhaustedError(f"YouTube API daily quota exhausted ({resp.status_code}): {resp.text[:300]}")
        if resp.status_code in (429, 500, 502, 503, 504) or any(
            r in ("rateLimitExceeded", "userRateLimitExceeded", "backendError") for r in reasons
        ):
            sleep_s = (2 ** attempt) + random.uniform(0.1, 0.9)
            print(f"[backoff] HTTP {resp.status_code} ({reasons}); retrying in {sleep_s:.1f}s...", file=sys.stderr)
            time.sleep(sleep_s)
            continue
        resp.raise_for_status()
    raise RuntimeError(f"Exceeded max retries ({max_retries}) for {method} {url}")


class QuotaExhaustedError(RuntimeError):
    """Raised when the project's 10,000 daily YouTube Data API units are spent."""


def fetch_video_state(video_id: str, access_token: str) -> tuple[int, int, dict[str, Any]]:
    resp = _request_with_backoff(
        "GET",
        YOUTUBE_VIDEOS_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        params={"part": "statistics,snippet", "id": video_id},
    )
    items = resp.json().get("items", [])
    if not items:
        raise RuntimeError(f"Video ID '{video_id}' not found or inaccessible.")
    item = items[0]
    stats = item.get("statistics", {})
    views = int(stats.get("viewCount", 0))
    likes = int(stats.get("likeCount", 0))
    return views, likes, item.get("snippet", {})


def push_video_title(video_id: str, snippet_payload: dict[str, Any], access_token: str) -> dict[str, Any]:
    resp = _request_with_backoff(
        "PUT",
        YOUTUBE_VIDEOS_URL,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        params={"part": "snippet"},
        json={"id": video_id, "snippet": snippet_payload},
    )
    return resp.json()


def sync_once(
    video_id: str,
    access_token: str,
    state: QuotaState,
    template: str,
    daily_quota: int,
    dry_run: bool = False,
) -> tuple[bool, int, int, str]:
    """Run one Read-Modify-Write cycle with change-detection & quota guard."""
    state.roll_day_if_needed()
    if state.units_used + LIST_QUOTA_COST > daily_quota:
        raise QuotaExhaustedError("Local daily quota guard reached.")

    views, likes, snippet = fetch_video_state(video_id, access_token)
    state.units_used += LIST_QUOTA_COST
    current_title = str(snippet.get("title", ""))
    target_title = format_live_title(views, likes, template=template)

    changed = (views != state.last_views) or (likes != state.last_likes) or (current_title != target_title)
    if not changed:
        return False, views, likes, current_title

    if state.units_used + UPDATE_QUOTA_COST > daily_quota:
        raise QuotaExhaustedError("Insufficient daily quota for 50-unit videos.update call.")

    new_snippet = build_preserved_snippet(snippet, target_title)
    if dry_run:
        print(f"[dry-run] Would update '{video_id}' -> {target_title!r} (categoryId={new_snippet['categoryId']})")
    else:
        push_video_title(video_id, new_snippet, access_token)
        state.units_used += UPDATE_QUOTA_COST
        state.updates_today += 1
        print(f"[updated] views={views:,} likes={likes:,} -> {target_title!r} (units_today={state.units_used}/{daily_quota})")

    state.last_views = views
    state.last_likes = likes
    state.last_title = target_title
    return True, views, likes, target_title


def run_self_test() -> int:
    """Offline self-test verifying title grammar, snippet preservation, and quota math."""
    assert format_live_title(0, 0) == "This video has 0 views and 0 likes"
    assert format_live_title(1, 0) == "This video has 1 view and 0 likes"
    assert format_live_title(1, 1) == "This video has 1 view and 1 like"
    assert format_live_title(154200, 12500) == "This video has 154,200 views and 12,500 likes"
    assert "<" not in format_live_title(1, 1, template="Views <{views}>")
    assert len(format_live_title(999_999_999, 999_999, template="X" * 150)) <= MAX_TITLE_LEN

    sample_snippet = {
        "title": "Old Title",
        "categoryId": "28",
        "description": "How this title updates automatically.",
        "tags": ["youtube api", "python"],
        "defaultLanguage": "en",
    }
    preserved = build_preserved_snippet(sample_snippet, "This video has 1 view and 1 like")
    assert preserved["categoryId"] == "28"
    assert preserved["description"] == sample_snippet["description"]
    assert preserved["tags"] == sample_snippet["tags"]
    assert preserved["defaultLanguage"] == "en"

    st = QuotaState.for_today()
    assert compute_adaptive_poll_interval(DEFAULT_DAILY_QUOTA, st, min_poll_sec=15.0, views=1) == 15.0
    st.units_used = 9960
    assert compute_adaptive_poll_interval(DEFAULT_DAILY_QUOTA, st, min_poll_sec=15.0, views=1) >= 5.0
    print("Self-test passed: title grammar, <=100 char guard, Read-Modify-Write preservation, and quota pacing verified.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Live YouTube Video Title Auto-Updater (YouTube Data API v3)")
    parser.add_argument("--video-id", help="11-character YouTube video ID")
    parser.add_argument("--client-secrets", type=Path, default=Path("client_secrets.json"))
    parser.add_argument("--token", type=Path, default=Path("token.json"))
    parser.add_argument("--state", type=Path, default=Path("quota_state.json"))
    parser.add_argument("--template", default="This video has {views_str} {view_word} and {likes_str} {like_word}")
    parser.add_argument("--daily-quota", type=int, default=DEFAULT_DAILY_QUOTA)
    parser.add_argument("--min-poll", type=float, default=15.0, help="Fastest read poll interval in seconds")
    parser.add_argument("--max-poll", type=float, default=300.0, help="Slowest read poll interval in seconds")
    parser.add_argument("--auth", action="store_true", help="Run interactive OAuth 2.0 browser flow to create token.json")
    parser.add_argument("--once", action="store_true", help="Run one read/update check and exit")
    parser.add_argument("--dry-run", action="store_true", help="Read live stats but do not call videos.update")
    parser.add_argument("--self-test", action="store_true", help="Run offline unit verification and exit")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if args.auth:
        run_oauth_browser_flow(args.client_secrets, args.token)
        return 0
    if not args.video_id:
        parser.error("--video-id is required unless --auth or --self-test is set.")

    state = QuotaState.load(args.state)
    while True:
        try:
            token = get_valid_access_token(args.client_secrets, args.token)
            updated, views, likes, title = sync_once(
                args.video_id, token, state, args.template, args.daily_quota, dry_run=args.dry_run
            )
            state.save(args.state)
            if args.once:
                print(json.dumps({"updated": updated, "views": views, "likes": likes, "title": title}))
                return 0
            sleep_s = compute_adaptive_poll_interval(
                args.daily_quota, state, min_poll_sec=args.min_poll, max_poll_sec=args.max_poll, views=views
            )
        except QuotaExhaustedError as exc:
            state.save(args.state)
            sleep_s = min(3600.0, seconds_until_midnight_pt())
            print(f"[quota] {exc} Sleeping {sleep_s:.0f}s toward Midnight PT reset.", file=sys.stderr)
            if args.once:
                return 2
        except Exception as exc:
            print(f"[error] {exc}", file=sys.stderr)
            if args.once:
                return 1
            sleep_s = 60.0
        time.sleep(sleep_s)


if __name__ == "__main__":
    raise SystemExit(main())
