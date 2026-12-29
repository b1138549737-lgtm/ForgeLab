$ErrorActionPreference="Stop"
$preview=(Get-Content -LiteralPath PREVIEW -Raw).Trim()
$version=(Get-Content -LiteralPath VERSION -Raw).Trim()
if($preview -notmatch '^[0-9]+$' -or $version -notmatch '^[0-9]+\.[0-9]+\.[0-9]+$'){throw 'Invalid version'}
$zip="$PWD\.forgelab-build\web${preview}\studio${preview}-$([guid]::NewGuid().ToString("N")).zip"
Add-Type -AssemblyName System.IO.Compression.FileSystem
if(Test-Path -LiteralPath $zip){throw "Use a fresh build directory for the installer archive."}
[IO.Compression.ZipFile]::CreateFromDirectory("$PWD\dist\Studio${preview}\ForgeLab", $zip)
$setup=Join-Path $PWD ".forgelab-build/web$preview/Setup.cs"
(Get-Content tools/studio64/Setup.cs -Raw -Encoding UTF8).Replace('__VERSION__',$version).Replace('__BUILD__',$preview) | Set-Content -LiteralPath $setup -Encoding UTF8
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /utf8output /codepage:65001 /win32icon:tools\studio64\ForgeLab.ico /out:dist\Studio${preview}\ForgeLab-Setup.exe /reference:System.IO.Compression.dll /reference:System.IO.Compression.FileSystem.dll /reference:Microsoft.CSharp.dll "/resource:$zip,studio${preview}.zip" ((Resolve-Path -LiteralPath $setup).ProviderPath)
if($LASTEXITCODE){throw "Compile failed"}
$p=Start-Process -FilePath "$PWD/dist/Studio${preview}/ForgeLab-Setup.exe" -WindowStyle Hidden -ArgumentList "--verify" -Wait -PassThru
if($p.ExitCode){throw "Archive verification failed"}
Copy-Item -LiteralPath $zip -Destination "dist/Studio${preview}/ForgeLab-Windows-x64.zip"
Get-FileHash -LiteralPath "dist/Studio${preview}/ForgeLab-Setup.exe" -Algorithm SHA256 |Format-List Hash