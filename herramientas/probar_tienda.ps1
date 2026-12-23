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
Add-Type @"
using System;
using System.Runtime.InteropServices;
[ComImport, Guid("2e941141-7f97-4756-ba1d-9decde894a3d"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IActivar {
  void ActivateApplication([MarshalAs(UnmanagedType.LPWStr)] string app, [MarshalAs(UnmanagedType.LPWStr)] string args, int options, out uint pid);
  void ActivateForFile([MarshalAs(UnmanagedType.LPWStr)] string app, IntPtr items, [MarshalAs(UnmanagedType.LPWStr)] string verb, out uint pid);
}
public static class AbrirCon {
  [DllImport("shell32.dll", CharSet = CharSet.Unicode, PreserveSig = false)]
  static extern void SHCreateItemFromParsingName(string path, IntPtr bc, [MarshalAs(UnmanagedType.LPStruct)] Guid iid, out IntPtr item);
  [DllImport("shell32.dll", PreserveSig = false)]
  static extern void SHCreateShellItemArrayFromShellItem(IntPtr item, [MarshalAs(UnmanagedType.LPStruct)] Guid iid, out IntPtr items);
  public static uint Abrir(string app, string path) {
    IntPtr item, items; uint pid;
    SHCreateItemFromParsingName(path, IntPtr.Zero, new Guid("43826d1e-e718-42ee-bc55-a1e261c37bfe"), out item);
    SHCreateShellItemArrayFromShellItem(item, new Guid("b63ea76d-1f85-456f-a19c-48159efa858b"), out items);
    var a = (IActivar)Activator.CreateInstance(Type.GetTypeFromCLSID(new Guid("45ba127d-10a8-46ea-8ab7-56ea9078943c")));
    a.ActivateForFile(app, items, null, out pid);
    return pid;
  }
}
"@
[AbrirCon]::Abrir("$family!Modiffica", (Get-Item $pdf).FullName) | Out-Null
"Con un PDF: " + (Ventana "*prueba de*")
if (Test-Path "$env:LOCALAPPDATA\Packages\$family\LocalCache\Roaming\Modiffica\errores.log") { Get-Content "$env:LOCALAPPDATA\Packages\$family\LocalCache\Roaming\Modiffica\errores.log"; throw "Modiffica ha anotado errores" }
#TEMPORAL
Start-Sleep 6
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$b = [Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object Drawing.Bitmap $b.Width, $b.Height
[Drawing.Graphics]::FromImage($bmp).CopyFromScreen(0, 0, 0, 0, $bmp.Size)
$bmp.Save("$tmp\c.jpg", [Drawing.Imaging.ImageFormat]::Jpeg)
"CAPTURA " + [Convert]::ToBase64String([IO.File]::ReadAllBytes("$tmp\c.jpg"))
#FIN
Get-Process pythonw -ErrorAction SilentlyContinue | Stop-Process -Force
powershell -NoProfile -Command "Get-AppxPackage '$($id.nombre)' | Remove-AppxPackage"
exit 0
