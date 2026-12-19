@echo off
REM Builds MyDownloader into dist\MyDownloader\MyDownloader.exe
REM Run from the project folder:  build.bat

pip install -r requirements.txt pyinstaller || goto :error

pyinstaller --noconfirm --clean --onedir --windowed ^
  --name MyDownloader ^
  --icon icon.ico ^
  --add-data "icon.ico;." ^
  --add-data "icon.png;." ^
  --collect-all yt_dlp_ejs --collect-all curl_cffi ^
  gui_downloader.py || goto :error

REM The helper programs go next to the .exe (the app looks there first)
for %%F in (aria2c.exe ffmpeg.exe ffprobe.exe deno.exe) do (
  if exist %%F (copy /Y %%F dist\MyDownloader\ >nul) else (echo WARNING: %%F not found, copy it into dist\MyDownloader yourself)
)

echo.
echo Done: dist\MyDownloader\MyDownloader.exe
echo Share the whole dist\MyDownloader folder (zip it), not just the .exe.
goto :eof

:error
echo Build failed.
exit /b 1
