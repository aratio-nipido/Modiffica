; Instalador de Modiffica (Inno Setup 6). Lo compila GitHub Actions: .github/workflows/compilar.yml
; Espera la carpeta ..\build\Modiffica ya preparada (Python + librerías + código).
#ifndef AppVersion
  #define AppVersion "1.5.1"
#endif

[Setup]
AppId=Modiffica
AppName=Modiffica
AppVersion={#AppVersion}
AppVerName=Modiffica {#AppVersion}
AppPublisher=TallerAdam
AppPublisherURL=https://github.com/aratio-nipido/Modiffica
AppSupportURL=https://github.com/aratio-nipido/Modiffica
AppUpdatesURL=https://github.com/aratio-nipido/Modiffica/releases
AppComments=Editor de PDF gratis de TallerAdam
; Datos que Windows muestra en Propiedades → Detalles del Instalar-Modiffica.exe (el CI comprueba que la versión coincida).
VersionInfoVersion={#AppVersion}
VersionInfoProductName=Modiffica
VersionInfoProductVersion={#AppVersion}
VersionInfoProductTextVersion={#AppVersion}
VersionInfoCompany=TallerAdam
VersionInfoDescription=Instalador de Modiffica, editor de PDF
VersionInfoCopyright=TallerAdam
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
; Aspecto con la marca (mismos colores que la app y que Atrapa): verde #12352F, naranja #E9A23B, claro #EEF2F0.
; "dynamic" sigue el modo claro u oscuro de Windows (las imágenes se repiten en *DynamicDark; si no, en oscuro sale la caja de Inno Setup).
; Las imágenes las dibuja herramientas/imagenes_instalador.py.
WizardStyle=modern dynamic windows11 includetitlebar
WizardBackColor=#EEF2F0
WizardBackColorDynamicDark=#12352F
WizardImageFile=imagenes\lateral-100.png,imagenes\lateral-125.png,imagenes\lateral-150.png,imagenes\lateral-200.png,imagenes\lateral-250.png
WizardImageFileDynamicDark=imagenes\lateral-100.png,imagenes\lateral-125.png,imagenes\lateral-150.png,imagenes\lateral-200.png,imagenes\lateral-250.png
WizardSmallImageFile=imagenes\logo-100.png,imagenes\logo-125.png,imagenes\logo-150.png,imagenes\logo-200.png,imagenes\logo-250.png
WizardSmallImageFileDynamicDark=imagenes\logo-100.png,imagenes\logo-125.png,imagenes\logo-150.png,imagenes\logo-200.png,imagenes\logo-250.png
WizardImageStretch=no
WizardSmallImageBackColor=#EEF2F0
WizardSmallImageBackColorDynamicDark=#12352F
; Página de bienvenida con el logo y qué es Modiffica (el estilo "modern" la oculta si no se pide).
DisableWelcomePage=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
CloseApplications=yes
ChangesAssociations=yes
LicenseFile=..\LICENSE

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Messages]
; Título de la ventana con nombre y versión, para que se vea qué se instala.
es.SetupWindowTitle=Instalar - Modiffica {#AppVersion}
en.SetupWindowTitle=Setup - Modiffica {#AppVersion}
es.WelcomeLabel1=Te damos la bienvenida a Modiffica {#AppVersion}
en.WelcomeLabel1=Welcome to Modiffica {#AppVersion}
es.WelcomeLabel2=Se va a instalar Modiffica {#AppVersion}, el editor de PDF gratis de TallerAdam.%n%nCon Modiffica puedes cambiar textos e imágenes de un PDF, rellenar y firmar formularios, añadir comentarios, sellos y marcas de agua, ordenar páginas y exportar a Word.%n%nSe instala solo para tu usuario, sin pedir permisos de administrador. Tus ajustes se conservan si ya lo tenías.%n%nLa primera vez que lo abras te preguntará si quieres contar este equipo de forma anónima. Si dices que no, no se cuenta.
en.WelcomeLabel2=This will install Modiffica {#AppVersion}, the free PDF editor from TallerAdam.%n%nWith Modiffica you can change the text and images of a PDF, fill in and sign forms, add comments, stamps and watermarks, reorder pages and export to Word.%n%nIt is installed for your user only, without administrator rights. Your settings are kept if you already had it.%n%nThe first time you open it, it will ask whether to count this computer anonymously. If you say no, it is not counted.
es.FinishedHeadingLabel=Modiffica {#AppVersion} está instalado
en.FinishedHeadingLabel=Modiffica {#AppVersion} is installed

[CustomMessages]
es.Programa=Programa:
en.Programa=Program:
es.Descripcion=editor de PDF gratis
en.Descripcion=free PDF editor
es.De=De:
en.De=By:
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
; «Abrir con»: nombre e icono propios, porque el programa que arranca es pythonw.exe y si no Windows enseña «Python».
; Los mismos datos están en modiffica/predeterminado.py (el CI comprueba que coinciden).
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF"; ValueType: string; ValueData: "PDF (Modiffica)"; Flags: uninsdeletekey; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF\DefaultIcon"; ValueType: string; ValueData: "{app}\modiffica.ico"; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF\shell\open\command"; ValueType: string; ValueData: """{app}\python\pythonw.exe"" -s ""{app}\Modiffica.pyw"" ""%1"""; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF"; ValueType: string; ValueName: "AppUserModelID"; ValueData: "TallerAdam.Modiffica"; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF\shell\open"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "Modiffica"; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF\Application"; ValueType: string; ValueName: "ApplicationName"; ValueData: "Modiffica"; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF\Application"; ValueType: string; ValueName: "ApplicationDescription"; ValueData: "Editor de PDF gratis de TallerAdam"; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF\Application"; ValueType: string; ValueName: "ApplicationCompany"; ValueData: "TallerAdam"; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF\Application"; ValueType: string; ValueName: "ApplicationIcon"; ValueData: "{app}\modiffica.ico"; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF\Application"; ValueType: string; ValueName: "AppUserModelID"; ValueData: "TallerAdam.Modiffica"; Tasks: abrircon
; Para que Windows lo ofrezca en Aplicaciones predeterminadas (elegirlo solo puede hacerlo la persona).
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF\Capabilities"; ValueType: string; ValueName: "ApplicationName"; ValueData: "Modiffica"; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF\Capabilities"; ValueType: string; ValueName: "ApplicationDescription"; ValueData: "Editor de PDF gratis de TallerAdam"; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF\Capabilities"; ValueType: string; ValueName: "ApplicationIcon"; ValueData: "{app}\modiffica.ico"; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\TallerAdam.Modiffica.PDF\Capabilities\FileAssociations"; ValueType: string; ValueName: ".pdf"; ValueData: "TallerAdam.Modiffica.PDF"; Tasks: abrircon
Root: HKCU; Subkey: "Software\RegisteredApplications"; ValueType: string; ValueName: "Modiffica"; ValueData: "Software\Classes\TallerAdam.Modiffica.PDF\Capabilities"; Flags: uninsdeletevalue; Tasks: abrircon
Root: HKCU; Subkey: "Software\Classes\.pdf\OpenWithProgids"; ValueType: string; ValueName: "TallerAdam.Modiffica.PDF"; ValueData: ""; Flags: uninsdeletevalue; Tasks: abrircon

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: "-s ""{app}\Modiffica.pyw"""; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,Modiffica}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
// Página «Listo para instalar»: primero qué se instala (nombre, versión, de quién) y luego carpeta y tareas.
function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo, MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := CustomMessage('Programa') + NewLine + Space + 'Modiffica {#AppVersion} (' + CustomMessage('Descripcion') + ')' + NewLine +
    NewLine + CustomMessage('De') + NewLine + Space + 'TallerAdam' + NewLine + NewLine + MemoDirInfo;
  if MemoTasksInfo <> '' then
    Result := Result + NewLine + NewLine + MemoTasksInfo;
end;
