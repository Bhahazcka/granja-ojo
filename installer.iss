; Instalador Windows (Inno Setup 6).
; 1) En esta PC: .\scripts\build_exe.ps1
; 2) Instalar https://jrsoftware.org/isinfo.php
; 3) Abrir este archivo y Build / Compile (o: iscc installer.iss)

#define MyAppName "Android Control Center"
#define MyAppVersion "0.1.0"
#define MyAppExeName "AndroidControlCenter.exe"

[Setup]
AppId={{8E3C2A11-7B4F-4D2A-9C1E-ANDROIDCONTROL01}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={localappdata}\AndroidControlCenter
DefaultGroupName={#MyAppName}
OutputDir=dist
OutputBaseFilename=AndroidControlCenter-Setup
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
WizardStyle=modern
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Files]
Source: "dist\AndroidControlCenter\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{userdesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Crear icono en el escritorio"; GroupDescription: "Accesos directos:"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Abrir {#MyAppName}"; Flags: nowait postinstall skipifsilent
