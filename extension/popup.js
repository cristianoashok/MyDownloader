const dot = document.getElementById("dot");
const state = document.getElementById("state");
const capture = document.getElementById("capture");
const mediaBox = document.getElementById("media");
const msg = document.getElementById("msg");

(async () => {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

  // Capture switch (on by default)
  const { captureDownloads = true } = await chrome.storage.local.get("captureDownloads");
  capture.checked = captureDownloads;
  capture.addEventListener("change", () =>
    chrome.storage.local.set({ captureDownloads: capture.checked })
  );

  // Is the desktop app running?
  const ping = await chrome.runtime.sendMessage({ type: "ping" });
  const appOk = !!(ping && ping.ok);
  dot.className = "dot " + (appOk ? "on" : "off");
  state.textContent = appOk ? "App connected" : "App not running";
  if (!appOk) msg.textContent = "Open MyDownloader, then reopen this popup.";

  // Streams detected on this tab
  if (!tab) return;
  const { media = [] } = await chrome.runtime.sendMessage({ type: "getMedia", tabId: tab.id });
  if (!media.length) return;
  mediaBox.replaceChildren();
  media.slice().reverse().forEach((m) => {
    const row = document.createElement("div");
    row.className = "row";
    const name = document.createElement("span");
    name.className = "name";
    name.textContent = decodeURIComponent(m.url.split("?")[0].split("/").pop() || m.url);
    name.title = m.url;
    const kind = document.createElement("span");
    kind.className = "kind";
    kind.textContent = m.kind.toUpperCase() + (m.size ? ` · ${(m.size / 1048576).toFixed(0)} MB` : "");
    row.append(name, kind);
    row.addEventListener("click", async () => {
      if (!appOk) return;
      msg.textContent = "Sending...";
      const res = await chrome.runtime.sendMessage({
        type: "download",
        payload: { url: m.url, referer: tab.url, kind: "auto" },
      });
      msg.textContent = res && res.ok ? "Sent to MyDownloader." : (res && res.error) || "Failed.";
    });
    mediaBox.append(row);
  });
})();
