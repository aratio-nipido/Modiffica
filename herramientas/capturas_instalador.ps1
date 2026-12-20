# TEMPORAL: recorre el asistente del instalador y escribe capturas en base64 en el registro de Actions.
param([string]$Exe = "dist\Instalar-Modiffica.exe", [string]$Modo = "claro")
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing, System.Windows.Forms
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W {
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  public struct RECT { public int L, T, R, B; }
}
"@
[W]::SetProcessDPIAware() | Out-Null
$v = if ($Modo -eq "oscuro") { 0 } else { 1 }
New-Item -Force "HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize" | Out-Null
Set-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize" AppsUseLightTheme $v -Type DWord

Get-Process | Where-Object { $_.MainWindowTitle -like "Instalar*" } | Stop-Process -Force -ErrorAction SilentlyContinue
$u = "$env:LOCALAPPDATA\Programs\Modiffica\unins000.exe"
if (Test-Path $u) { Start-Process $u -ArgumentList "/VERYSILENT" -Wait; Start-Sleep -Seconds 3 }
Start-Sleep -Seconds 2
$p = Start-Process $Exe -ArgumentList "/LANG=es" -PassThru
$sh = New-Object -ComObject WScript.Shell
function Ventana {
  for ($i = 0; $i -lt 60; $i++) {
    $w = Get-Process | Where-Object { $_.MainWindowTitle -like "Instalar*" } | Select-Object -First 1
    if ($w) { return $w.MainWindowHandle }
    Start-Sleep -Milliseconds 500
  }
  throw "No aparece la ventana del instalador"
}
function Captura($nombre) {
  Start-Sleep -Milliseconds 1500
  $h = Ventana
  [W]::SetForegroundWindow($h) | Out-Null
  $r = New-Object W+RECT
  [W]::GetWindowRect($h, [ref]$r) | Out-Null
  $bmp = New-Object System.Drawing.Bitmap ($r.R - $r.L), ($r.B - $r.T)
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen($r.L, $r.T, 0, 0, $bmp.Size)
  $ms = New-Object System.IO.MemoryStream
  $bmp.Save($ms, [System.Drawing.Imaging.ImageFormat]::Png)
  Write-Output "===CAPTURA $Modo-$nombre==="
  Write-Output ([Convert]::ToBase64String($ms.ToArray()))
  Write-Output "===FIN==="
}
function Tecla($k) { [W]::SetForegroundWindow((Ventana)) | Out-Null; Start-Sleep -Milliseconds 300; [System.Windows.Forms.SendKeys]::SendWait($k) }

Start-Sleep -Seconds 4
Captura "1-bienvenida"
Tecla "{ENTER}"; Captura "2-licencia"
Tecla "{TAB}"; Tecla "{UP}"; Tecla "{ENTER}"; Captura "3-carpeta"
Tecla "{ENTER}"; Captura "4-tareas"
Tecla "{ENTER}"; Captura "5-listo"
Tecla "{ENTER}"
Start-Sleep -Seconds 25
Captura "6-final"
Tecla " "          # quita «Ejecutar Modiffica»
Tecla "{ENTER}"
$p.WaitForExit(30000) | Out-Null
Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
