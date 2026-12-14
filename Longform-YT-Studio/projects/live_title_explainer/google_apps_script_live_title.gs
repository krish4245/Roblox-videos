/**
 * Card-Free 24/7 Live YouTube Title Auto-Updater (Google Apps Script)
 *
 * Setup at https://script.google.com :
 * 1. Click "New project".
 * 2. Left sidebar -> Services (+) -> Select "YouTube Data API v3" -> Click "Add".
 * 3. Paste this file, replace VIDEO_ID below, and save (Ctrl+S).
 * 4. Click "Run" once on updateLiveTitle -> Review Permissions -> Advanced -> Go to project -> Allow.
 * 5. Left sidebar -> Triggers (alarm clock icon) -> "+ Add Trigger":
 *      Function: updateLiveTitle
 *      Event source: Time-driven
 *      Type: Minutes timer -> Every 1 minute (polls 1,440 units/day; only writes on change!)
 */

var VIDEO_ID = "YOUR_11_CHAR_VIDEO_ID";

function updateLiveTitle() {
  var res = YouTube.Videos.list("statistics,snippet", { id: VIDEO_ID });
  if (!res.items || res.items.length === 0) {
    Logger.log("Video not found: " + VIDEO_ID);
    return;
  }

  var video = res.items[0];
  var views = parseInt(video.statistics.viewCount || "0", 10);
  var likes = parseInt(video.statistics.likeCount || "0", 10);

  var viewWord = views === 1 ? "view" : "views";
  var likeWord = likes === 1 ? "like" : "likes";
  var newTitle =
    "This video has " +
    views.toLocaleString("en-US") +
    " " +
    viewWord +
    " and " +
    likes.toLocaleString("en-US") +
    " " +
    likeWord;

  if (newTitle.length > 100) {
    newTitle = newTitle.slice(0, 100).trim();
  }

  // Skip 50-unit write if title is already up to date
  if (video.snippet.title === newTitle) {
    Logger.log("No change (" + newTitle + ")");
    return;
  }

  // Read-Modify-Write: keep categoryId, description, tags intact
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
  Logger.log("Updated title -> " + newTitle);
}
