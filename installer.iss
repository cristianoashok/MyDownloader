; Inno Setup script: turns dist\MyDownloader\ into a normal Windows installer.
; Built automatically by .github/workflows/build.yml. To build by hand:
;   1. Run build.bat (or build-win7.bat)
;   2. Install Inno Setup 6 (https://jrsoftware.org/isdl.php)
;   3. iscc installer.iss            (64-bit)
;      iscc /DArch=x86 /DSrc=dist\win7-x86\MyDownloader installer.iss   (Windows 7 / 32-bit)

#ifndef AppVersion
  #define AppVersion "1.0"
#endif
#ifndef Arch
  #define Arch "x64"
#endif
#ifndef Src
  #define Src "dist\MyDownloader"
#endif
#if Arch == "x64"
  #define Suffix "win64"
#else
  #define Suffix "win7-x86"
#endif

[Setup]
AppId={{8F3C2A51-6B7D-4E2A-9C1F-4D5E6A7B8C90}
AppName=MyDownloader
AppVersion={#AppVersion}
AppVerName=MyDownloader {#AppVersion}
AppPublisher=cristianoashok
AppPublisherURL=https://github.com/cristianoashok/MyDownloader
AppSupportURL=https://github.com/cristianoashok/MyDownloader/issues
; Installs for the current user (no admin prompt). The app keeps its settings and
; download list next to the .exe, which Windows doesn't allow inside Program Files.
DefaultDirName={localappdata}\Programs\MyDownloader
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
DefaultGroupName=MyDownloader
OutputDir=installer
OutputBaseFilename=MyDownloader-Setup-{#Suffix}
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\MyDownloader.exe
UninstallDisplayName=MyDownloader
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; Close a running MyDownloader before updating it
CloseApplications=yes
RestartApplications=no
LicenseFile=LICENSE
#if Arch == "x64"
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
#else
MinVersion=6.1sp1
#endif

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"
Name: startup; Description: "Start MyDownloader when Windows starts (so Chrome downloads always work)"; GroupDescription: "Startup:"

[Files]
; Keep the user's settings and download list when updating
Source: "{#Src}\*"; DestDir: "{app}"; Excludes: "settings.json,downloads_state.json"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\MyDownloader"; Filename: "{app}\MyDownloader.exe"
Name: "{autodesktop}\MyDownloader"; Filename: "{app}\MyDownloader.exe"; Tasks: desktopicon
Name: "{userstartup}\MyDownloader"; Filename: "{app}\MyDownloader.exe"; Tasks: startup

[Run]
Filename: "{app}\MyDownloader.exe"; Description: "Launch MyDownloader"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{app}\downloads_state.json.tmp"
