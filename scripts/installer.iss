; AFET — Inno Setup installer script (TD-010)
;
; Builds a Windows installer from the PyInstaller one-folder output.
; Prerequisites:
;   1. Run scripts/build.ps1 (produces dist/AFET/AFET.exe)
;   2. Install Inno Setup 6+ (https://jrsoftware.org/isinfo.php)
;   3. Compile:  iscc scripts/installer.iss
;
; Output: dist/installer/AFET-<version>-setup.exe
;
; Code signing (optional, see docs/RELEASE_CHECKLIST.md):
;   signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 ^
;     /f <certificate.pfx> /p <password> dist/installer/AFET-<version>-setup.exe

#define AppName "AFET"
#define AppVersion "1.1.0"
#define AppPublisher "AFET Project"
#define AppExeName "AFET.exe"

[Setup]
AppId={{8E4B2C1A-5F3D-4A7B-9C6E-2D1F0A3B5C7E}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=..\dist\installer
OutputBaseFilename={#AppName}-{#AppVersion}-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; SignTool=signtool  ; enable after configuring the certificate

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\AFET\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; User data in %LOCALAPPDATA%\AFET is intentionally NOT removed on uninstall.
Type: filesandordirs; Name: "{app}"
