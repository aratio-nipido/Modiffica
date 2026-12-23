# Instala el paquete de la Store en este Windows (firmado con un certificado de usar y tirar) y comprueba que Modiffica abre, también con un PDF.
# Pensado para GitHub Actions: necesita permisos de administrador.
$ErrorActionPreference = "Stop"
$id = Get-Content -Raw -Encoding utf8 instalador\tienda\identidad.json | ConvertFrom-Json
$sdk = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\10.*\x64\signtool.exe" | Sort-Object { [version]$_.Directory.Parent.Name } | Select-Object -Last 1
$tmp = $env:TEMP
Copy-Item dist-tienda\Modiffica-tienda.msix "$tmp\prueba.msix" -Force
$cert = New-SelfSignedCertificate -Type Custom -Subject $id.editor -KeyUsage DigitalSignature -CertStoreLocation Cert:\CurrentUser\My `
  -TextExtension "2.5.29.37={text}1.3.6.1.5.5.7.3.3", "2.5.29.19={text}"
Export-Certificate -Cert $cert -FilePath "$tmp\prueba.cer" | Out-Null
Import-Certificate -FilePath "$tmp\prueba.cer" -CertStoreLocation Cert:\LocalMachine\TrustedPeople | Out-Null
& $sdk.FullName sign /fd SHA256 /sha1 $cert.Thumbprint "$tmp\prueba.msix"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
# En un Windows PowerShell aparte: el módulo Appx no siempre carga en PowerShell 7.
powershell -NoProfile -Command "`$ErrorActionPreference='Stop'; Add-AppxPackage '$tmp\prueba.msix'; (Get-AppxPackage '$($id.nombre)').PackageFamilyName" | Tee-Object -Variable out
if ($LASTEXITCODE) { exit $LASTEXITCODE }
$family = @($out)[-1].Trim()

function Ventana($titulo) {
  # Espera a que haya una ventana de Modiffica (del paquete, no de otro sitio) con ese título.
  foreach ($i in 1..60) {
    $p = Get-Process pythonw -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "*\WindowsApps\*" -and $_.MainWindowTitle -like $titulo }
    if ($p) { return "$($p[0].MainWindowTitle) ($($p[0].Path))" }
    Start-Sleep 1
  }
  Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Format-List CommandLine | Out-Host
  Get-Process python* | Format-List Path, MainWindowTitle | Out-Host
  Get-ChildItem "$env:LOCALAPPDATA\Packages\$family\LocalCache\Roaming\Modiffica\errores.log" -ErrorAction SilentlyContinue | Get-Content | Out-Host
  throw "Modiffica no ha abierto la ventana «$titulo»"
}

Start-Process "shell:AppsFolder\$family!Modiffica"
"Desde el menú Inicio: " + (Ventana "Modiffica*")
# Un PDF con espacios y acentos en el nombre, como al elegir Modiffica en «Abrir con».
$pdf = "$tmp\prueba de ñandú.pdf"
build\Modiffica\python\python.exe -s -c "import sys, pymupdf; d = pymupdf.open(); d.new_page().insert_text((72, 72), 'Hola'); d.save(sys.argv[1])" $pdf
if ($LASTEXITCODE) { exit $LASTEXITCODE }
# Modiffica tiene que salir en la lista «Abrir con» de los PDF (elegirlo allí pide un clic, así que aquí solo se mira la lista).
Add-Type @"
using System.Collections.Generic;
using System.Runtime.InteropServices;
[ComImport, Guid("F04061AC-1659-4a3f-A954-775AA57FC083"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IPrograma {
  [return: MarshalAs(UnmanagedType.LPWStr)] string GetName();
  [return: MarshalAs(UnmanagedType.LPWStr)] string GetUIName();
}
[ComImport, Guid("973810ae-9599-4b88-9e4d-6ee98c9552da"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IProgramas {
  [PreserveSig] int Next(uint n, out IPrograma p, out uint got);
}
public static class AbrirCon {
  [DllImport("shell32.dll", CharSet = CharSet.Unicode, PreserveSig = false)]
  static extern IProgramas SHAssocEnumHandlers(string ext, int filter);
  public static string[] Lista(string ext) {
    var names = new List<string>();
    var all = SHAssocEnumHandlers(ext, 0);
    IPrograma p; uint got;
    while (all.Next(1, out p, out got) == 0 && got == 1) names.Add(p.GetUIName());
    return names.ToArray();
  }
}
"@
$lista = [AbrirCon]::Lista(".pdf")
"«Abrir con» de los PDF: " + ($lista -join ", ")
if ($lista -notcontains "Modiffica") { throw "Modiffica no sale en «Abrir con»" }
# Lo que hace Windows al elegirlo: ejecutar el .exe del paquete con la ruta. Modiffica ya está abierto: lo abre esa misma ventana.
$exe = (powershell -NoProfile -Command "(Get-AppxPackage '$($id.nombre)').InstallLocation").Trim() + "\Modiffica.exe"
Start-Process $exe -ArgumentList "`"$pdf`""
"Con un PDF: " + (Ventana "*prueba de*")
if (Test-Path "$env:LOCALAPPDATA\Packages\$family\LocalCache\Roaming\Modiffica\errores.log") { Get-Content "$env:LOCALAPPDATA\Packages\$family\LocalCache\Roaming\Modiffica\errores.log"; throw "Modiffica ha anotado errores" }
#TEMPORAL: elegir Modiffica en la ventana de Windows
Get-Process pythonw | Stop-Process -Force; Start-Sleep 2
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -Namespace T -Name M -MemberDefinition '[DllImport("user32.dll")] public static extern void mouse_event(int f, int x, int y, int d, int e);'
function Clic($x, $y) { [Windows.Forms.Cursor]::Position = New-Object Drawing.Point $x, $y; Start-Sleep -m 400; [T.M]::mouse_event(2,0,0,0,0); [T.M]::mouse_event(4,0,0,0,0); Start-Sleep 2 }
function Foto { $b = [Windows.Forms.Screen]::PrimaryScreen.Bounds; $bmp = New-Object Drawing.Bitmap $b.Width, $b.Height
  [Drawing.Graphics]::FromImage($bmp).CopyFromScreen(0, 0, 0, 0, $bmp.Size); $bmp.Save("$tmp\c.jpg", [Drawing.Imaging.ImageFormat]::Jpeg)
  "CAPTURA " + [Convert]::ToBase64String([IO.File]::ReadAllBytes("$tmp\c.jpg")) }
Start-Process $pdf; Start-Sleep 5; Foto
Clic 500 298; Clic 411 666; Start-Sleep 5; Foto
"Elegido en Windows (Siempre): " + (Ventana "*prueba de*")
Get-Process pythonw | Stop-Process -Force; Start-Sleep 2
Start-Process $pdf; "Doble clic después: " + (Ventana "*prueba de*"); Foto
#FIN
Get-Process pythonw -ErrorAction SilentlyContinue | Stop-Process -Force
powershell -NoProfile -Command "Get-AppxPackage '$($id.nombre)' | Remove-AppxPackage"
exit 0
