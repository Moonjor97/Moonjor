; Moonjor — installateur Windows (Inno Setup 6)
; Compilé par GitHub Actions : iscc /DAppVersion=1.1.0 packaging\installer.iss
#ifndef AppVersion
  #define AppVersion "1.3.0"
#endif

[Setup]
AppId={{8F3C2A51-6B7E-4D2A-9C1E-5A4B3D2C1E0F}
AppName=Moonjor
AppVersion={#AppVersion}
AppVerName=Moonjor {#AppVersion}
AppPublisher=Moonjor
VersionInfoVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\Moonjor
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=Moonjor-Setup-{#AppVersion}
SetupIconFile=moonjor.ico
UninstallDisplayIcon={app}\Moonjor.exe
UninstallDisplayName=Moonjor
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\Moonjor\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\extension\*"; DestDir: "{app}\chrome-extension"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Moonjor"; Filename: "{app}\Moonjor.exe"; AppUserModelID: "Moonjor"
Name: "{autodesktop}\Moonjor"; Filename: "{app}\Moonjor.exe"; Tasks: desktopicon; AppUserModelID: "Moonjor"

[Registry]
; moonjor:// links (used by the Chrome extension to start Moonjor)
Root: HKCU; Subkey: "Software\Classes\moonjor"; ValueType: string; ValueName: ""; ValueData: "URL:Moonjor"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\moonjor"; ValueType: string; ValueName: "URL Protocol"; ValueData: ""
Root: HKCU; Subkey: "Software\Classes\moonjor\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\Moonjor.exe,0"
Root: HKCU; Subkey: "Software\Classes\moonjor\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Moonjor.exe"" ""%1"""

[CustomMessages]
french.SetupExtension=Ajouter l'extension Chrome « Télécharger avec Moonjor » (assistant)
english.SetupExtension=Add the "Download with Moonjor" Chrome extension (guided)

[Run]
Filename: "{app}\Moonjor.exe"; Parameters: "--setup-extension"; Description: "{cm:SetupExtension}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\Moonjor.exe"; Description: "{cm:LaunchProgram,Moonjor}"; Flags: nowait postinstall skipifsilent unchecked
; Silent self-update started by Moonjor (/RELAUNCH=1): start the new version when done
Filename: "{app}\Moonjor.exe"; Flags: nowait; Check: ShouldRelaunch

[Code]
function ShouldRelaunch: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:RELAUNCH|0}') = '1');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
begin
  { Moonjor often keeps running in the notification area: Windows then refuses to replace its
    files ("utilisé par un autre processus"). Stop it first, quietly. }
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /T /IM Moonjor.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  if ResultCode = 0 then
    Sleep(1000);
  Result := '';
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  { "Démarrer avec Windows" is set by the app itself: remove it with the app }
  if CurUninstallStep = usUninstall then
    RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Moonjor');
end;
