; Instalador de Modiffica (Inno Setup 6). Lo compila GitHub Actions: .github/workflows/compilar.yml
; Espera la carpeta ..\build\Modiffica ya preparada (Python + librerías + código).
#ifndef AppVersion
  #define AppVersion "1.3"
#endif

[Setup]
AppId=Modiffica
AppName=Modiffica
AppVersion={#AppVersion}
AppPublisher=TallerAdam
AppPublisherURL=https://github.com/aratio-nipido/Modiffica
DefaultDirName={localappdata}\Programs\Modiffica
DefaultGroupName=TallerAdam
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=Instalar-Modiffica
SetupIconFile=..\modiffica.ico
UninstallDisplayIcon={app}\modiffica.ico
UninstallDisplayName=Modiffica
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
CloseApplications=yes
ChangesAssociations=yes
LicenseFile=..\LICENSE

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
es.AbrirCon=Añadir Modiffica a «Abrir con» de los archivos PDF
en.AbrirCon=Add Modiffica to "Open with" for PDF files
es.Escritorio=Crear un acceso directo en el escritorio
en.Escritorio=Create a desktop shortcut

[Tasks]
Name: "escritorio"; Description: "{cm:Escritorio}"
Name: "abrircon"; Description: "{cm:AbrirCon}"

[InstallDelete]
; El código viejo se borra antes de copiar el nuevo, así no quedan archivos sueltos.
Type: filesandordirs; Name: "{app}\modiffica"
Type: filesandordirs; Name: "{app}\modiffica.anterior"
Type: filesandordirs; Name: "{app}\modiffica.nueva"
Type: filesandordirs; Name: "{app}\modiffica.fallida"
; Las librerías también: así no quedan las partes de Qt que ya no se usan (desde la 1.3 se instalan menos).
Type: filesandordirs; Name: "{app}\python\Lib\site-packages"

[Files]
Source: "..\build\Modiffica\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Modiffica"; Filename: "{app}\python\pythonw.exe"; Parameters: "-s ""{app}\Modiffica.pyw"""; WorkingDir: "{app}"; IconFilename: "{app}\modiffica.ico"; AppUserModelID: "TallerAdam.Modiffica"
Name: "{autodesktop}\Modiffica"; Filename: "{app}\python\pythonw.exe"; Parameters: "-s ""{app}\Modiffica.pyw"""; WorkingDir: "{app}"; IconFilename: "{app}\modiffica.ico"; AppUserModelID: "TallerAdam.Modiffica"; Tasks: escritorio

[Registry]
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF"; ValueType: string; ValueData: "PDF (Modiffica)"; Flags: uninsdeletekey; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF\DefaultIcon"; ValueType: string; ValueData: "{app}\modiffica.ico"; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF\shell\open\command"; ValueType: string; ValueData: """{app}\python\pythonw.exe"" -s ""{app}\Modiffica.pyw"" ""%1"""; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\.pdf\OpenWithProgids"; ValueType: string; ValueName: "TallerAdam.Modiffica.PDF"; ValueData: ""; Flags: uninsdeletevalue; Tasks: abrircon

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: "-s ""{app}\Modiffica.pyw"""; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,Modiffica}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
