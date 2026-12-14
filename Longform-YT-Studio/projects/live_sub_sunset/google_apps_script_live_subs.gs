/**
 * Card-Free 24/7 Live Subscriber Count YouTube Title Auto-Updater (Google Apps Script)
 *
 * Title format:
 *   - 0..999 subscribers (exact): "I have exactly 33 subscribers, let's reach 1M"
 *   - 1,000+ subscribers (YouTube API rounds to 3 sig figs):
 *       "I have 1,230+ subscribers, let's reach 1M"
 *
 * Setup at https://script.google.com :
 * 1. Open your existing Google Apps Script project (or click "New project").
 *    Note: You can keep your old Views & Likes project untouched and create a 2nd script project!
 * 2. Left sidebar -> Services (+) -> Select "YouTube Data API v3" -> Click "Add".
 * 3. Paste this file, replace VIDEO_ID below with your new Sunset video ID, and save (Ctrl+S).
 * 4. Click "Run" once on updateLiveSubscriberTitle -> Review Permissions -> Allow.
 * 5. Left sidebar -> Triggers (alarm clock icon) -> "+ Add Trigger":
 *      Function: updateLiveSubscriberTitle
 *      Event source: Time-driven
 *      Type: Minutes timer -> Every 1 minute
 *      (Quota used for polling: 2 units/min = 2,880/day out of 10,000 free!
 *       Only spends the 50-unit write call when the subscriber count actually changes.)
 */

var VIDEO_ID = "YOUR_11_CHAR_VIDEO_ID";

function updateLiveSubscriberTitle() {
  // 1. Fetch your channel's live subscriber count (1 quota unit)
  var chRes = YouTube.Channels.list("statistics", { mine: true });
  if (!chRes.items || chRes.items.length === 0) {
    Logger.log("Channel not found for authenticated user.");
    return;
  }

  var stats = chRes.items[0].statistics;
  if (stats.hiddenSubscriberCount) {
    Logger.log("Subscriber count is hidden on this channel; unhide it in YouTube Studio.");
    return;
  }

  var subs = parseInt(stats.subscriberCount || "0", 10);
  var formattedSubs = subs.toLocaleString("en-US");
  var subWord = subs === 1 ? "subscriber" : "subscribers";

  // YouTube returns exact counts up to 999, then rounds public subscriberCount to 3 sig figs at 1,000+
  var newTitle;
  if (subs < 1000) {
    newTitle = "I have exactly " + formattedSubs + " " + subWord + ", let's reach 1M";
  } else {
    newTitle = "I have " + formattedSubs + "+ subscribers, let's reach 1M";
  }

  if (newTitle.length > 100) {
    newTitle = newTitle.slice(0, 100).trim();
  }

  // 2. Fetch current video metadata (1 quota unit)
  var vidRes = YouTube.Videos.list("snippet", { id: VIDEO_ID });
  if (!vidRes.items || vidRes.items.length === 0) {
    Logger.log("Video not found: " + VIDEO_ID);
    return;
  }

  var video = vidRes.items[0];

  // Skip 50-unit write if title is already up to date
  if (video.snippet.title === newTitle) {
    Logger.log("No change (" + newTitle + ")");
    return;
  }

  // 3. Read-Modify-Write keeping description, categoryId, tags intact (50 quota units)
  var updateBody = {
    id: VIDEO_ID,
    snippet: {
      title: newTitle,
      categoryId: video.snippet.categoryId,
      description: video.snippet.description,
      tags: video.snippet.tags,
      defaultLanguage: video.snippet.defaultLanguage,
      defaultAudioLanguage: video.snippet.defaultAudioLanguage
    }
  };

  YouTube.Videos.update(updateBody, "snippet");
  Logger.log("Updated subscriber title -> " + newTitle);
}
