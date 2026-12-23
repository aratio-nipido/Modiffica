# Crea dist-tienda\Modiffica-tienda.msix, el paquete para subir a Microsoft Store, con la carpeta ya preparada build\Modiffica.
# No va firmado: lo firma Microsoft al publicarlo. Para probarlo antes hay que firmarlo con un certificado propio (lo hace compilar.yml).
$ErrorActionPreference = "Stop"
$sdk = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\10.*\x64\makeappx.exe" | Sort-Object { [version]$_.Directory.Parent.Name } | Select-Object -Last 1
$bin = $sdk.DirectoryName
$id = Get-Content -Raw -Encoding utf8 instalador\tienda\identidad.json | ConvertFrom-Json
$version = (Select-String -Path modiffica\core.py -Pattern '^VERSION = "(.+)"').Matches[0].Groups[1].Value
# La Store pide cuatro números y que el último sea 0.
$parts = @($version.Split(".")) + "0", "0"
$full = ($parts[0..2] + "0") -join "."
if ($version.Split(".").Count -gt 3) { throw "La Store solo admite versiones de tres números: $version" }

# Primero solo las imágenes y el manifiesto: resources.pri le dice a Windows qué tamaño de icono usar en cada sitio.
$pkg = "build\tienda"
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $pkg
New-Item -ItemType Directory -Force $pkg, dist-tienda | Out-Null
Copy-Item -Recurse instalador\tienda\imagenes "$pkg\imagenes"
$xml = Get-Content -Raw -Encoding utf8 instalador\tienda\AppxManifest.xml
$xml = $xml.Replace("@NOMBRE@", $id.nombre).Replace("@EDITOR@", $id.editor).Replace("@EDITOR_VISIBLE@", $id.editor_visible).Replace("@VERSION@", $full)
[IO.File]::WriteAllText("$PWD\$pkg\AppxManifest.xml", $xml)
& "$bin\makepri.exe" createconfig /cf build\priconfig.xml /dq es /o | Out-Null
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& "$bin\makepri.exe" new /pr $pkg /cf build\priconfig.xml /mn "$pkg\AppxManifest.xml" /of "$pkg\resources.pri" /o | Out-Null
if ($LASTEXITCODE) { exit $LASTEXITCODE }

Copy-Item -Recurse build\Modiffica\* $pkg
Set-Content "$pkg\tienda.txt" "Version de Microsoft Store: la actualiza Windows."      # core.TIENDA
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /win32icon:modiffica.ico /out:"$pkg\Modiffica.exe" instalador\tienda\Modiffica.cs
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& "$bin\makeappx.exe" pack /d $pkg /p dist-tienda\Modiffica-tienda.msix /o | Select-Object -Last 3
if ($LASTEXITCODE) { exit $LASTEXITCODE }
"Paquete para la Store: $($id.nombre) $full, {0:N0} MB" -f ((Get-Item dist-tienda\Modiffica-tienda.msix).Length / 1MB)
