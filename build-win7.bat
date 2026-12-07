@echo off
REM Builds the Windows 7 / 32-bit version into dist\MyDownloader-win7-x86\
REM Needs 32-bit Python 3.8.10: https://www.python.org/downloads/release/python-3810/
REM ("Windows installer (32-bit)"). Run from the project folder:  build-win7.bat
REM If "py -3.8-32" isn't found, install that Python first.

set PY=py -3.8-32
%PY% -c "import struct,sys; assert sys.version_info[:2]==(3,8) and struct.calcsize('P')==4" || (
  echo Need 32-bit Python 3.8 ^(py -3.8-32^). See the top of this file.
  goto :error
)

%PY% -m pip install -r requirements-win7.txt || goto :error

%PY% -m PyInstaller --noconfirm --clean --onedir --windowed ^
  --name MyDownloader --distpath dist\win7-x86 --workpath build\win7-x86 ^
  --icon icon.ico ^
  --add-data "icon.ico;." ^
  --add-data "icon.png;." ^
  gui_downloader.py || goto :error

REM 32-bit helper programs go next to the .exe. Put them in a folder called win7-tools\
REM (aria2c.exe from aria2-1.37.0-win-32bit, and a 32-bit Windows 7-compatible ffmpeg.exe/ffprobe.exe).
for %%F in (aria2c.exe ffmpeg.exe ffprobe.exe) do (
  if exist win7-tools\%%F (copy /Y win7-tools\%%F dist\win7-x86\MyDownloader\ >nul) else (echo WARNING: win7-tools\%%F not found)
)

echo.
echo Done: dist\win7-x86\MyDownloader\MyDownloader.exe
goto :eof

:error
echo Build failed.
exit /b 1
