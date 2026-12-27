$ErrorActionPreference='Stop'
$zip="$PWD\.forgelab-build\web64\studio74b.zip"
Add-Type -AssemblyName System.IO.Compression.FileSystem
if(Test-Path -LiteralPath $zip){throw 'Use a fresh build directory for the installer archive.'}
[IO.Compression.ZipFile]::CreateFromDirectory("$PWD\dist\Studio74b\ForgeLab", $zip)
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /utf8output /codepage:65001 /win32icon:tools\studio64\ForgeLab.ico /out:dist\Studio74b\ForgeLab-Setup.exe /reference:System.IO.Compression.dll /reference:System.IO.Compression.FileSystem.dll /reference:Microsoft.CSharp.dll "/resource:$zip,studio74b.zip" tools\studio64\Setup.cs
if($LASTEXITCODE){throw 'Compile failed'}
$p=Start-Process -FilePath "$PWD/dist/Studio74b/ForgeLab-Setup.exe" -WindowStyle Hidden -ArgumentList '--verify' -Wait -PassThru
if($p.ExitCode){throw 'Archive verification failed'}
Get-FileHash -LiteralPath 'dist/Studio74b/ForgeLab-Setup.exe' -Algorithm SHA256 |Format-List Hash