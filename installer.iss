[Setup]

AppName=Notile Control
AppVersion=4.0.0

AppPublisher=Notile Systems
AppPublisherURL=https://notile.com.br
AppSupportURL=https://notile.com.br/suporte

DefaultDirName={commonpf}\NotileControl
DefaultGroupName=Notile Control

OutputDir=dist
OutputBaseFilename=NotileControl_Setup

; Ícone do instalador
SetupIconFile=assets\icon.ico

; Logos do instalador
WizardImageFile=assets\logo.bmp
WizardSmallImageFile=assets\logo_small.bmp

Compression=lzma2
SolidCompression=yes

WizardStyle=modern
DisableProgramGroupPage=yes
UsePreviousAppDir=yes
PrivilegesRequired=admin



[Files]

; Executável principal
Source: "dist\NotileControl.exe"; DestDir: "{app}"; Flags: ignoreversion

; Assets
Source: "assets\*"; DestDir: "{app}\assets"; Flags: recursesubdirs createallsubdirs



[Icons]

Name: "{group}\Notile Control"; \
Filename: "{app}\NotileControl.exe"; \
IconFilename: "{app}\assets\icon.ico"

Name: "{commondesktop}\Notile Control"; \
Filename: "{app}\NotileControl.exe"; \
IconFilename: "{app}\assets\icon.ico"



[Run]

Filename: "{app}\NotileControl.exe"; \
Description: "Abrir Notile Control"; \
Flags: nowait postinstall skipifsilent
