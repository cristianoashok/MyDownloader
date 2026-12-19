// Link to the desktop app. These must match EXTENSION_PORT / EXTENSION_TOKEN in gui_downloader.py.
const APP_URL = "http://127.0.0.1:9614";
const TOKEN = "1922bb3123e141edd854398b611ea8ff";

// Downloads smaller than this stay in Chrome (when the size is known up front).
const MIN_CAPTURE_BYTES = 512 * 1024;

// ======================================================================
// Talking to the desktop app
// ======================================================================
async function pingApp() {
  try {
    const r = await fetch(`${APP_URL}/ping`, { headers: { "X-Token": TOKEN } });
    return r.ok;
  } catch {
    return false; // app not running
  }
}

async function postToApp(path, body) {
  try {
    const r = await fetch(`${APP_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Token": TOKEN },
      body: JSON.stringify(body),
    });
    const data = await r.json().catch(() => ({}));
    if (!r.ok && data.ok === undefined) data.ok = false;
    if (!r.ok && !data.error) data.error = `HTTP ${r.status}`;
    return data;
  } catch {
    return { ok: false, error: "MyDownloader app is not running. Open it and try again." };
  }
}

// Cookies for a URL as one "Cookie:" header, so logged-in downloads work in the app.
async function cookieHeader(url) {
  try {
    const cookies = await chrome.cookies.getAll({ url });
    return cookies.map((c) => `${c.name}=${c.value}`).join("; ");
  } catch {
    return "";
  }
}

async function sendDownload(payload) {
  const cookie = payload.cookie ?? (await cookieHeader(payload.url));
  // Sites tie their cookies to the browser's identity, so send Chrome's user agent with them
  const res = await postToApp("/download", { ...payload, cookie, user_agent: navigator.userAgent });
  flashBadge(res.ok);
  return res;
}

// Brief OK / ERR badge on the toolbar icon so the user gets feedback.
function flashBadge(ok) {
  chrome.action.setBadgeBackgroundColor({ color: ok ? "#1a7f37" : "#cf222e" });
  chrome.action.setBadgeText({ text: ok ? "OK" : "ERR" });
  setTimeout(() => chrome.action.setBadgeText({ text: "" }), 3000);
}

async function getSetting(key, fallback) {
  const v = await chrome.storage.local.get(key);
  return v[key] === undefined ? fallback : v[key];
}

// ======================================================================
// 1. Capture browser downloads (like IDM's "take over" of Chrome downloads)
// ======================================================================
chrome.downloads.onCreated.addListener(async (item) => {
  if (!(await getSetting("captureDownloads", true))) return;
  if (item.byExtensionId === chrome.runtime.id) return; // our own fallback re-download
  if (item.state !== "in_progress") return;

  const url = item.finalUrl || item.url;
  if (!/^https?:/i.test(url)) return; // blob:/data: downloads only exist inside Chrome
  if (/^(text\/html|image\/)/i.test(item.mime || "")) return;
  if (item.totalBytes > 0 && item.totalBytes < MIN_CAPTURE_BYTES) return;

  // App closed? Leave the download to Chrome, exactly like IDM does.
  if (!(await pingApp())) return;

  try {
    await chrome.downloads.cancel(item.id);
  } catch {
    return;
  }
  const [after] = await chrome.downloads.search({ id: item.id });
  if (after && after.state === "complete") return; // finished before we could take it
  chrome.downloads.erase({ id: item.id }).catch(() => {});

  const res = await sendDownload({
    url,
    referer: item.referrer || "",
    cookie: await cookieHeader(url),
    filename: (item.filename || "").split(/[\\/]/).pop(),
    kind: "file",
  });
  if (!res.ok) chrome.downloads.download({ url }); // give it back to Chrome
});

// ======================================================================
// 2. Detect video streams the page loads (for the popup and the video menu)
// ======================================================================
const SEGMENT_RE = /\.(ts|m4s|aac|vtt|webvtt)(\?|$)|\/(segment|seg|frag|fragment|chunk|range)[-_/=]/i;

function classify(url, contentType) {
  const ct = (contentType || "").toLowerCase();
  if (/\.m3u8(\?|$)/i.test(url) || ct.includes("mpegurl")) return "hls";
  if (/\.mpd(\?|$)/i.test(url) || ct.includes("dash+xml")) return "dash";
  if (/vimeocdn\.com/i.test(url) && /\/playlist\.json/i.test(url)) return "vimeo";
  if (SEGMENT_RE.test(url)) return null;
  if (ct.startsWith("video/") || /\.(mp4|webm|m4v|mov|mkv)(\?|$)/i.test(url)) return "file";
  return null;
}

async function getMedia(tabId) {
  const key = `media_${tabId}`;
  return (await chrome.storage.session.get(key))[key] || [];
}

// Requests arrive in bursts; run updates one at a time so none overwrite each other.
let mediaQueue = Promise.resolve();
function addMedia(tabId, entry) {
  mediaQueue = mediaQueue
    .then(async () => {
      const key = `media_${tabId}`;
      const list = await getMedia(tabId);
      const base = entry.url.split("#")[0];
      const old = list.find((m) => m.url === base);
      if (old) {
        if (entry.size > (old.size || 0)) old.size = entry.size;   // keep the largest size seen
      } else {
        list.push({ ...entry, url: base, time: Date.now() });
      }
      await chrome.storage.session.set({ [key]: list.slice(-30) });
    })
    .catch(() => {});
}

chrome.webRequest.onHeadersReceived.addListener(
  (details) => {
    if (details.tabId < 0 || !/^https?:/i.test(details.url)) return;
    if (details.statusCode >= 400) return;
    const header = (name) =>
      (details.responseHeaders || []).find((h) => h.name.toLowerCase() === name)?.value || "";
    const kind = classify(details.url, header("content-type"));
    if (!kind) return;
    // Players fetch video in pieces (HTTP 206); the full size is after the "/" in Content-Range
    const range = header("content-range").match(/\/(\d+)\s*$/);
    const size = range ? parseInt(range[1], 10) : parseInt(header("content-length"), 10) || 0;
    if (kind === "file" && size > 0 && size < 1024 * 1024) return; // tiny clips, previews, ads
    const type = header("content-type").split(";")[0].trim().toLowerCase();
    addMedia(details.tabId, { url: details.url, kind, size, type });
  },
  { urls: ["<all_urls>"], types: ["media", "xmlhttprequest", "other"] },
  ["responseHeaders"]
);

// Forget a tab's streams when it navigates away or closes.
chrome.tabs.onUpdated.addListener((tabId, info) => {
  if (info.url) chrome.storage.session.remove(`media_${tabId}`);
});
chrome.tabs.onRemoved.addListener((tabId) => chrome.storage.session.remove(`media_${tabId}`));

// ======================================================================
// 3. Right-click menu
// ======================================================================
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({ id: "md-link", title: "Download link with MyDownloader", contexts: ["link"] });
    chrome.contextMenus.create({
      id: "md-media",
      title: "Download this video/audio with MyDownloader",
      contexts: ["video", "audio"],
    });
    chrome.contextMenus.create({
      id: "md-page",
      title: "Download video on this page with MyDownloader",
      contexts: ["page"],
    });
  });
});

chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  const pageUrl = info.pageUrl || (tab && tab.url) || "";
  let url;
  if (info.menuItemId === "md-link") url = info.linkUrl;
  else if (info.menuItemId === "md-media")
    // blob: URLs only exist inside the page; send the page and let yt-dlp find the stream
    url = info.srcUrl && !info.srcUrl.startsWith("blob:") ? info.srcUrl : pageUrl;
  else url = pageUrl;

  if (!url || !/^https?:/i.test(url)) return flashBadge(false);
  await sendDownload({ url, referer: pageUrl, kind: "auto", page_title: (tab && tab.title) || "" });
});

// ======================================================================
// 4. Messages from the video button (content.js) and the popup
// ======================================================================
chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  (async () => {
    const tabId = msg.tabId ?? sender.tab?.id;
    switch (msg.type) {
      case "ping":
        return { ok: await pingApp() };

      case "getMedia":
        return { media: await getMedia(tabId) };

      case "getFormats": {
        const media = await getMedia(tabId);
        const streams = media.filter((m) => m.kind === "hls" || m.kind === "dash").map((m) => m.url);
        const res = await postToApp("/formats", {
          page_url: msg.pageUrl,
          page_title: msg.pageTitle || "",
          referer: msg.referer,
          cookie: await cookieHeader(msg.pageUrl),
          user_agent: navigator.userAgent,
          streams,
        });
        // Streams Chrome saw that yt-dlp didn't cover (direct files, Vimeo playlists)
        res.detected = media.filter((m) => m.kind === "file" || m.kind === "vimeo");
        return res;
      }

      case "download":
        return await sendDownload(msg.payload);

      default:
        return { ok: false, error: "unknown message" };
    }
  })().then(sendResponse);
  return true; // keep the channel open for the async reply
});
