// Small three-dot button on videos that opens a download menu (qualities + streams found on the page).
(() => {
  if (window.__myDownloaderLoaded) return;
  window.__myDownloaderLoaded = true;

  const MIN_W = 200;
  const MIN_H = 110;
  const SIZE = 30;                // the round button, in px
  const overlays = new Map();     // video element -> overlay
  let formatsCache = null;        // { key, promise }
  let mouse = { x: -1, y: -1 };

  // In an embedded player (e.g. Vimeo inside another site), the parent page is the referer.
  const inFrame = window.top !== window;
  const pageUrl = () => location.href;
  const refererUrl = () => (inFrame && document.referrer) || location.href;

  // "My Video - Some Site" -> "My Video". Used to name files when the server's name is useless.
  function pageTitle() {
    const og = document.querySelector('meta[property="og:title"]');
    let t = (og && og.content) || document.title || "";
    t = t.replace(/\s*[|–—-]\s*[^|–—-]{2,40}$/, "").trim();
    return t.slice(0, 150);
  }

  // ---------------- Styles (inside a shadow root, so page CSS can't break them) ----------------
  const CSS = `
    :host { all: initial; --bg:#ffffff; --text:#0f172a; --muted:#64748b; --line:#e2e8f0; --hover:#f1f5f9;
      --accent:#0d9488; --err:#b91c1c; }
    @media (prefers-color-scheme: dark) {
      :host { --bg:#1b1f23; --text:#e5e7eb; --muted:#9ca3af; --line:#2f353b; --hover:#262b30;
        --accent:#2dd4bf; --err:#f87171; }
    }
    .dots { width:${SIZE}px; height:${SIZE}px; border-radius:50%; border:0; padding:0; cursor:pointer;
      display:flex; align-items:center; justify-content:center; background:transparent;
      opacity:0; pointer-events:none; transition:opacity .18s ease, transform .15s ease; }
    .dots.show { opacity:1; pointer-events:auto; }
    .dots:hover, .dots[aria-expanded="true"] { transform:scale(1.15); }
    .dots:focus-visible { outline:2px solid #2dd4bf; outline-offset:2px; opacity:1; pointer-events:auto; }
    /* Just the three dots; a soft shadow keeps them visible on bright videos */
    .dots svg { width:20px; height:20px; display:block; filter:drop-shadow(0 0 2px rgba(0,0,0,.85)); }
    .menu { position:absolute; top:${SIZE + 6}px; right:0; width:340px; max-height:60vh; overflow-y:auto;
      background:var(--bg); color:var(--text); border:1px solid var(--line); border-radius:10px;
      box-shadow:0 10px 30px rgba(0,0,0,.28); font:13px/1.45 "Segoe UI Variable Text","Segoe UI",Inter,Arial,sans-serif;
      padding:4px; }
    .menu[hidden] { display:none; }
    .head { padding:8px 10px 6px; color:var(--muted); font-size:12px; white-space:nowrap; overflow:hidden;
      text-overflow:ellipsis; }
    .label { padding:8px 10px 4px; color:var(--muted); font-size:11px; font-weight:600; letter-spacing:.04em;
      text-transform:uppercase; }
    .item { display:flex; justify-content:space-between; align-items:center; gap:12px; padding:7px 10px;
      border-radius:6px; cursor:pointer; min-height:22px; }
    .item:hover, .item:focus-visible { background:var(--hover); outline:none; }
    .item .name { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .item .detail { color:var(--muted); white-space:nowrap; font-variant-numeric:tabular-nums; }
    .item.quiet { color:var(--muted); font-size:12px; }
    .sep { height:1px; background:var(--line); margin:4px 2px; }
    .note { padding:10px; color:var(--muted); }
    .note.err { color:var(--err); }
    .spin { display:inline-block; width:12px; height:12px; border:2px solid var(--line);
      border-top-color:var(--accent); border-radius:50%; animation:s .8s linear infinite;
      vertical-align:-2px; margin-right:8px; }
    @keyframes s { to { transform:rotate(360deg); } }
    .toast { position:absolute; top:${SIZE + 6}px; right:0; white-space:nowrap; padding:6px 12px;
      border-radius:6px; background:#0f766e; color:#fff; font:600 12px/1.4 "Segoe UI",Arial,sans-serif; }
    .toast.err { background:#b91c1c; }
    @media (prefers-reduced-motion: reduce) { .dots { transition:none; } .spin { animation:none; } }
  `;

  const DOTS = `<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="3" r="1.6" fill="#fff"/>
    <circle cx="8" cy="8" r="1.6" fill="#fff"/><circle cx="8" cy="13" r="1.6" fill="#fff"/></svg>`;

  // ---------------- Building one overlay ----------------
  function createOverlay(video) {
    const host = document.createElement("div");
    host.style.cssText = "position:fixed;z-index:2147483647;top:0;left:0;display:none;";
    const root = host.attachShadow({ mode: "closed" });
    root.innerHTML = `
      <style>${CSS}</style>
      <button class="dots" type="button" title="Download with MyDownloader"
        aria-label="Download with MyDownloader" aria-haspopup="menu" aria-expanded="false">${DOTS}</button>
      <div class="menu" role="menu" hidden></div>`;
    (document.body || document.documentElement).appendChild(host);

    const ov = { video, host, root, btn: root.querySelector(".dots"), menu: root.querySelector(".menu"),
                 dismissed: false };
    ov.btn.addEventListener("click", (e) => {
      e.stopPropagation();
      toggleMenu(ov);
    });
    ov.btn.addEventListener("mouseenter", prefetch);
    host.addEventListener("click", (e) => e.stopPropagation());
    root.addEventListener("keydown", (e) => {
      if (e.key === "Escape") { closeMenu(ov); ov.btn.focus(); }
    });

    // Look up qualities early (when the video plays or the mouse goes over it),
    // so the menu is usually ready by the time the button is clicked.
    video.addEventListener("play", prefetch);
    video.addEventListener("mouseenter", prefetch);
    video.addEventListener("loadedmetadata", () => place(ov));
    video.addEventListener("resize", () => place(ov));
    if (!video.paused) prefetch();
    return ov;
  }

  function prefetch() {
    getFormats().catch(() => {});
  }

  function place(ov) {
    const v = ov.video;
    if (ov.dismissed || !v.isConnected) {
      ov.host.style.display = "none";
      return;
    }
    const r = v.getBoundingClientRect();
    const style = getComputedStyle(v);
    const visible =
      r.width >= MIN_W && r.height >= MIN_H && r.bottom > 0 && r.right > 0 &&
      r.top < innerHeight && r.left < innerWidth &&
      style.visibility !== "hidden" && style.display !== "none" && style.opacity !== "0";
    if (!visible || document.fullscreenElement) {
      ov.host.style.display = "none";
      return;
    }
    ov.host.style.display = "block";
    const pic = pictureRect(v, r, style);
    // Just inside the top-right corner of the picture
    ov.host.style.top = `${Math.round(Math.max(4, pic.top + 10))}px`;
    ov.host.style.left = `${Math.round(Math.max(4, Math.min(pic.right, innerWidth) - SIZE - 10))}px`;
    ov.pic = pic;
    updateHover(ov);
  }

  // Only show the button while the mouse is over the video (or its menu is open)
  function updateHover(ov) {
    const p = ov.pic;
    const over = p && mouse.x >= p.left && mouse.x <= p.right && mouse.y >= p.top && mouse.y <= p.bottom;
    ov.btn.classList.toggle("show", !!over || !ov.menu.hidden);
  }

  // Players like Vimeo stretch the <video> box wider than the picture (black bars), so work
  // out where the picture itself is drawn from the video's own size and object-fit.
  function pictureRect(v, r, style) {
    const vw = v.videoWidth, vh = v.videoHeight;
    const fit = style.objectFit || "contain";
    if (!vw || !vh || (fit !== "contain" && fit !== "scale-down")) return r;
    const scale = Math.min(r.width / vw, r.height / vh);
    const pw = vw * scale, ph = vh * scale;
    const left = r.left + (r.width - pw) / 2;
    const top = r.top + (r.height - ph) / 2;
    return { left, top, right: left + pw, bottom: top + ph, width: pw, height: ph };
  }

  // ---------------- Menu ----------------
  function closeMenu(ov) {
    ov.menu.hidden = true;
    ov.btn.setAttribute("aria-expanded", "false");
    updateHover(ov);
  }

  function closeAllMenus() {
    overlays.forEach(closeMenu);
  }

  function toggleMenu(ov) {
    const open = ov.menu.hidden;
    closeAllMenus();
    if (!open) return;
    ov.menu.hidden = false;
    ov.btn.setAttribute("aria-expanded", "true");
    loadFormats(ov);
  }

  function getFormats() {
    const key = pageUrl();
    if (!formatsCache || formatsCache.key !== key) {
      formatsCache = {
        key,
        promise: chrome.runtime.sendMessage({
          type: "getFormats", pageUrl: key, referer: refererUrl(), pageTitle: pageTitle(),
        }),
      };
      // Don't keep a failed lookup cached; let the user retry.
      formatsCache.promise.then((r) => {
        if (!r || !r.ok) formatsCache = null;
      }).catch(() => (formatsCache = null));
    }
    return formatsCache.promise;
  }

  function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  }

  function item(menu, name, detail, onPick) {
    const it = el("div", "item");
    it.setAttribute("role", "menuitem");
    it.tabIndex = 0;
    it.append(el("span", "name", name), el("span", "detail", detail || ""));
    it.addEventListener("click", onPick);
    it.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(); } });
    menu.append(it);
    return it;
  }

  const EXT_BY_TYPE = { "video/mp4": "mp4", "video/webm": "webm", "video/x-matroska": "mkv",
    "video/quicktime": "mov", "video/x-flv": "flv", "audio/mpeg": "mp3", "audio/mp4": "m4a",
    "video/mp2t": "ts", "video/3gpp": "3gp" };

  function pageVideoLinks() {
    const urls = new Set();
    const add = (u) => {
      try {
        const abs = new URL(u, location.href).href.split("#")[0];
        if (/^https?:/i.test(abs) && !/\.(m3u8|mpd)(\?|$)/i.test(abs)) urls.add(abs);
      } catch {}
    };
    document.querySelectorAll("video").forEach((v) => {
      [v.currentSrc, v.getAttribute("src")].forEach((u) => u && !u.startsWith("blob:") && add(u));
      v.querySelectorAll("source[src]").forEach((s) => add(s.getAttribute("src")));
    });
    document.querySelectorAll('meta[property="og:video"], meta[property="og:video:url"], meta[property="og:video:secure_url"]')
      .forEach((m) => m.content && add(m.content));
    return [...urls].slice(0, 6);
  }

  function sizeText(bytes) {
    if (!bytes) return "";
    if (bytes >= 1073741824) return `${(bytes / 1073741824).toFixed(2)} GB`;
    return `${Math.max(1, Math.round(bytes / 1048576))} MB`;
  }

  async function loadFormats(ov) {
    const menu = ov.menu;
    menu.replaceChildren();
    const loading = el("div", "note");
    loading.append(el("span", "spin"), "Finding qualities…");
    menu.append(loading);

    let res;
    try {
      res = await getFormats();
    } catch {
      res = { ok: false, error: "The extension was updated. Refresh this page." };
    }
    if (menu.hidden) return;
    menu.replaceChildren();

    const title = pageTitle();
    const qualities = res && res.ok && res.formats && res.formats.length;
    const detected = ((res && res.detected) || []).filter((m) => m.kind === "vimeo" || !m.size || m.size >= 1048576);
    // Also offer video links written in the page itself (<video src>, <source>, og:video), for
    // sites that block outside lookups but still give the browser a plain file link
    pageVideoLinks().forEach((url) => {
      if (!detected.some((m) => m.url.split("#")[0] === url)) detected.push({ url, kind: "file", size: 0, type: "" });
    });

    if (qualities) {
      menu.append(el("div", "head", res.title + (res.duration ? `  ·  ${fmtTime(res.duration)}` : "")));
      res.formats.forEach((f) =>
        item(menu, f.label, f.detail, () =>
          startDownload(ov, {
            url: res.source_url, referer: refererUrl(), kind: "ytdlp", format: f.format, ext: f.ext,
            suffix: f.suffix, label: f.label, title: res.title, page_title: title, impersonate: !!res.impersonate,
          })
        )
      );
    }

    // Streams the browser loaded directly. These often work even when the site itself isn't
    // supported, so they're shown as normal options instead of behind an error.
    if (detected.length) {
      if (qualities) menu.append(el("div", "sep"));
      menu.append(el("div", "label", "Found on this page"));
      detected.slice(-8).reverse().forEach((m) => {
        const ext = EXT_BY_TYPE[m.type] || (m.url.split("?")[0].match(/\.(mp4|webm|mkv|mov|m4v)$/i) || [])[1] || "mp4";
        const name = m.kind === "vimeo" ? "Vimeo stream" : `${title || "Video"}.${ext}`;
        const detail = [ext.toUpperCase(), sizeText(m.size)].filter(Boolean).join(" · ");
        item(menu, name, detail, () =>
          startDownload(ov, {
            url: m.url, referer: refererUrl(), kind: m.kind === "file" ? "file" : "auto",
            title, page_title: title, filename: m.kind === "file" ? `${title || "video"}.${ext}` : "",
          })
        );
      });
    }

    if (!qualities && !detected.length) {
      const err = (res && res.error) || "";
      const unsupported = /unsupported url|unable to extract/i.test(err);
      menu.append(el("div", "note err", unsupported
        ? "This site isn't supported yet. Play the video for a few seconds, then open this menu again."
        : err || "Couldn't read this video."));
    }

    menu.append(el("div", "sep"));
    const hide = item(menu, "Hide on this video", "", () => {
      ov.dismissed = true;
      closeMenu(ov);
      ov.host.style.display = "none";
    });
    hide.classList.add("quiet");
    const first = menu.querySelector(".item");
    if (first && ov.root.activeElement === ov.btn) first.focus();
  }

  function fmtTime(sec) {
    sec = Math.round(sec);
    const m = Math.floor(sec / 60), s = sec % 60;
    return `${m} min ${s} sec`;
  }

  async function startDownload(ov, payload) {
    closeMenu(ov);
    let res;
    try {
      res = await chrome.runtime.sendMessage({ type: "download", payload });
    } catch {
      res = { ok: false, error: "The extension was updated. Refresh this page." };
    }
    toast(ov, res && res.ok ? "Sent to MyDownloader" : (res && res.error) || "Failed", !(res && res.ok));
  }

  function toast(ov, text, isErr) {
    const t = el("div", "toast" + (isErr ? " err" : ""), text);
    t.setAttribute("role", "status");
    ov.root.append(t);
    setTimeout(() => t.remove(), 3000);
  }

  // ---------------- Find videos and keep the buttons in place ----------------
  function scan() {
    document.querySelectorAll("video").forEach((v) => {
      if (!overlays.has(v)) overlays.set(v, createOverlay(v));
    });
    overlays.forEach((ov, v) => {
      if (!v.isConnected) {
        ov.host.remove();
        overlays.delete(v);
      } else {
        place(ov);
      }
    });
  }

  let ticking = false;
  function reposition() {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => {
      ticking = false;
      overlays.forEach(place);
    });
  }

  document.addEventListener("click", closeAllMenus);
  document.addEventListener("mousemove", (e) => {
    mouse = { x: e.clientX, y: e.clientY };
    overlays.forEach(updateHover);
  }, { passive: true, capture: true });
  document.addEventListener("mouseleave", () => {
    mouse = { x: -1, y: -1 };
    overlays.forEach(updateHover);
  });
  addEventListener("scroll", reposition, true);
  addEventListener("resize", reposition);
  setInterval(scan, 1000);
  scan();
})();
