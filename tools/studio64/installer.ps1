$ErrorActionPreference='Stop'
$zip="$PWD\.forgelab-build\web101\studio101-$([guid]::NewGuid().ToString('N')).zip"
Add-Type -AssemblyName System.IO.Compression.FileSystem
if(Test-Path -LiteralPath $zip){throw 'Use a fresh build directory for the installer archive.'}
[IO.Compression.ZipFile]::CreateFromDirectory("$PWD\dist\Studio101\ForgeLab", $zip)
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /utf8output /codepage:65001 /win32icon:tools\studio64\ForgeLab.ico /out:dist\Studio101\ForgeLab-Setup.exe /reference:System.IO.Compression.dll /reference:System.IO.Compression.FileSystem.dll /reference:Microsoft.CSharp.dll "/resource:$zip,studio101.zip" tools\studio64\Setup.cs
if($LASTEXITCODE){throw 'Compile failed'}
$p=Start-Process -FilePath "$PWD/dist/Studio101/ForgeLab-Setup.exe" -WindowStyle Hidden -ArgumentList '--verify' -Wait -PassThru
if($p.ExitCode){throw 'Archive verification failed'}
Copy-Item -LiteralPath $zip -Destination 'dist/Studio101/ForgeLab-Windows-x64.zip'
Get-FileHash -LiteralPath 'dist/Studio101/ForgeLab-Setup.exe' -Algorithm SHA256 |Format-List Hash