<p align="center">
 <img width="128" height="128" alt="MyDownloader icon" src="icon.png" />
</p>

<h1 align="center">MyDownloader</h1>

An IDM-style download manager for Windows, written in Python (PySide6), with a companion Chrome extension.

- Multi-connection downloads with **aria2c**, pause/resume, auto-resume when the network comes back
- Video downloads with **yt-dlp**, quality picker, video + audio merged with **ffmpeg**
- Chrome extension: takes over Chrome downloads, download button on videos, detects streams
- "Download File Info" dialog that starts downloading in the background (like IDM)
- A progress window for each download (speed, time left, pause, open when done)
- Search, status filters and categories with counts, light/dark theme, tray icon, notifications
- Chrome extension: a small ⋮ button on videos with a quality menu and the files found on the page

<p align="center">
- <img width="688" height="424" alt="image" src="https://github.com/user-attachments/assets/47f4f132-051e-42a6-910d-127ab47eb7d1" />
</p>


## Project layout

```
gui_downloader.py   window (PySide6) - start here
manager.py          download list, routing, settings, Chrome listener (127.0.0.1:9614)
engine.py           download engines: aria2c, yt-dlp, Vimeo, built-in fallback
icon.ico / icon.png app icon
extension/          Chrome extension (Manifest V3)
qt_compat.py        picks PySide6 (normal build) or PySide2 (Windows 7 build)
build.bat           builds the .exe with PyInstaller
build-win7.bat      builds the Windows 7 / 32-bit version
```

## Run from source

```
pip install -r requirements.txt
python gui_downloader.py
```

Put these helper programs in the project folder (they are not in the repo):

| File | Needed for | Get it from |
|---|---|---|
| `aria2c.exe` | fast multi-connection downloads | https://github.com/aria2/aria2/releases |
| `ffmpeg.exe`, `ffprobe.exe` | merging video + audio | https://www.gyan.dev/ffmpeg/builds/ (essentials) |
| `deno.exe` | YouTube | https://github.com/denoland/deno/releases |

## Install the Chrome extension

1. Open `chrome://extensions` and turn on **Developer mode**.
2. Click **Load unpacked** and select the `extension` folder.

The app must be running for the extension to work.

## Install

Download **MyDownloader-Setup-win64.exe** from the [Releases](../../releases) page and run it.
It installs for your user (no admin needed), adds a Start menu entry, can start with Windows,
and can be removed from **Settings → Apps**. Updating keeps your settings and download list.
Prefer no install? Use the portable `MyDownloader-win64.zip` instead.

## Build the .exe

```
build.bat
```

The result is `dist\MyDownloader\` - zip and share that whole folder.

## Notes

- The app and the extension share a token (`EXTENSION_TOKEN` in `manager.py`, `TOKEN` in
  `extension/background.js`). If you change it, change both.
- Downloading from sites like YouTube may be against their terms; this project is for personal use.
- aria2 and FFmpeg are GPL/LGPL licensed; include their license files if you distribute builds.

## Windows 7 / 32-bit

There is a separate build for Windows 7 and 32-bit Windows. Download `MyDownloader-Setup-win7-x86.exe`
(or the portable `MyDownloader-win7-x86.zip`) from the [Releases](../../releases) page.

What works: normal downloads (multi-connection with aria2c), pause/resume, the Chrome extension,
Vimeo and most video sites. **YouTube does not work** on this build: it needs a current yt-dlp and
Deno, and neither runs on Windows 7 any more. It uses an older yt-dlp (2024.10.22), so some other
sites may also fail.

For video + audio merging, put a 32-bit, Windows 7-compatible `ffmpeg.exe` and `ffprobe.exe` next to
`MyDownloader.exe`.

To build it yourself you need **32-bit Python 3.8.10** (the last Python for Windows 7), then run
`build-win7.bat`. Put 32-bit helper programs in a `win7-tools` folder first.

## Automatic builds

`.github/workflows/build.yml` builds both versions on GitHub. Run it from the **Actions** tab, or push
a tag (`git tag v1.1 && git push --tags`) to attach both zips to a new release.
