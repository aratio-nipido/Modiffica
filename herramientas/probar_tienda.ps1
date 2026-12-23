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
# Se busca Modiffica en la lista «Abrir con» de Windows y se abre desde ahí, como hace el Explorador.
Add-Type @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
[ComImport, Guid("43826d1e-e718-42ee-bc55-a1e261c37bfe"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IElemento {
  [return: MarshalAs(UnmanagedType.IUnknown)] object BindToHandler(IntPtr bc, [MarshalAs(UnmanagedType.LPStruct)] Guid bhid, [MarshalAs(UnmanagedType.LPStruct)] Guid iid);
}
[ComImport, Guid("F04061AC-1659-4a3f-A954-775AA57FC083"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IPrograma {
  [return: MarshalAs(UnmanagedType.LPWStr)] string GetName();
  [return: MarshalAs(UnmanagedType.LPWStr)] string GetUIName();
  void GetIconLocation([MarshalAs(UnmanagedType.LPWStr)] out string path, out int index);
  [PreserveSig] int IsRecommended();
  void MakeDefault([MarshalAs(UnmanagedType.LPWStr)] string description);
  void Invoke([MarshalAs(UnmanagedType.IUnknown)] object data);
}
[ComImport, Guid("973810ae-9599-4b88-9e4d-6ee98c9552da"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IProgramas {
  [PreserveSig] int Next(uint n, out IPrograma p, out uint got);
}
public static class AbrirCon {
  [DllImport("shell32.dll", CharSet = CharSet.Unicode, PreserveSig = false)]
  static extern IElemento SHCreateItemFromParsingName(string path, IntPtr bc, [MarshalAs(UnmanagedType.LPStruct)] Guid iid);
  [DllImport("shell32.dll", CharSet = CharSet.Unicode, PreserveSig = false)]
  static extern IProgramas SHAssocEnumHandlers(string ext, int filter);
  // Abre el archivo con el programa de ese nombre. Devuelve los nombres de la lista.
  public static string Abrir(string programa, string path) {
    var names = new List<string>();
    var all = SHAssocEnumHandlers(".pdf", 0);
    IPrograma p, hit = null; uint got;
    while (all.Next(1, out p, out got) == 0 && got == 1) {
      names.Add(p.GetUIName());
      if (p.GetUIName() == programa) hit = p;
    }
    if (hit != null) {
      var item = SHCreateItemFromParsingName(path, IntPtr.Zero, new Guid("43826d1e-e718-42ee-bc55-a1e261c37bfe"));
      hit.Invoke(item.BindToHandler(IntPtr.Zero, new Guid("B8C0BD9F-ED24-455c-83E6-D5390C4FE8C4"), new Guid("0000010e-0000-0000-C000-000000000046")));
    }
    return string.Join(", ", names);
  }
}
"@

function Rastro($que) {
  "=== $que"
  $seen = @{}
  $fin = (Get-Date).AddSeconds(9)
  while ((Get-Date) -lt $fin) { Get-CimInstance Win32_Process -Filter "Name='Modiffica.exe' or Name='pythonw.exe'" | ForEach-Object { $seen["$($_.ProcessId) $($_.CommandLine)"] = 1 } }
  $seen.Keys | ForEach-Object { "  $_" }
  Get-Process pythonw -ErrorAction SilentlyContinue | ForEach-Object { "  VENTANA $($_.Id) $($_.MainWindowTitle)" }
  Add-Type -AssemblyName System.Windows.Forms, System.Drawing
  $b = [Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object Drawing.Bitmap $b.Width, $b.Height
  [Drawing.Graphics]::FromImage($bmp).CopyFromScreen(0, 0, 0, 0, $bmp.Size)
  $bmp.Save("$tmp\c.jpg", [Drawing.Imaging.ImageFormat]::Jpeg)
  "CAPTURA " + [Convert]::ToBase64String([IO.File]::ReadAllBytes("$tmp\c.jpg"))
}
function Cerrar { Get-Process pythonw -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep 2 }
$exe = (powershell -NoProfile -Command "(Get-AppxPackage '$($id.nombre)').InstallLocation").Trim() + "\Modiffica.exe"
$pub = "C:\Users\Public\Documents\prueba de ñandú.pdf"; Copy-Item $pdf $pub
[AbrirCon]::Abrir("Modiffica", (Get-Item $pdf).FullName); Rastro "abierto ya, Temp, Abrir con"
Cerrar; [AbrirCon]::Abrir("Modiffica", (Get-Item $pdf).FullName); Rastro "cerrado, Temp, Abrir con"
Cerrar; [AbrirCon]::Abrir("Modiffica", $pub); Rastro "cerrado, Public, Abrir con"
[AbrirCon]::Abrir("Modiffica", $pub); Rastro "abierto, Public, Abrir con"
Cerrar; try { Start-Process $exe -ArgumentList "`"$pub`"" } catch { "$_" }; Rastro "cerrado, Public, exe directo"
Get-Content "$env:LOCALAPPDATA\Packages\$family\LocalCache\Roaming\Modiffica\errores.log" -ErrorAction SilentlyContinue
exit 1
