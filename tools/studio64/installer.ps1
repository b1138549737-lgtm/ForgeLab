$ErrorActionPreference="Stop"
$preview=(Get-Content -LiteralPath PREVIEW -Raw).Trim()
$version=(Get-Content -LiteralPath VERSION -Raw).Trim()
if($preview -notmatch '^[0-9]+$' -or $version -notmatch '^[0-9]+\.[0-9]+\.[0-9]+$'){throw 'Invalid version'}
if((Resolve-Path -LiteralPath "$PSScriptRoot/../..").ProviderPath -ne $PWD.ProviderPath){throw 'Run at the ForgeLab repository root.'}
$root=Join-Path $PWD "dist/Studio$preview"
$web=Join-Path $PWD ".forgelab-build/web$preview"
$stage=Join-Path $root 'ForgeLab'
foreach($path in 'dist','.forgelab-build',$root,$web,$stage){
    if((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw "No linked build folders: $path"}
}
foreach($item in "ForgeLab-Setup.exe","ForgeLab-Windows-x64.zip","SHA256SUMS.json"){
    if(Test-Path -LiteralPath (Join-Path $root $item)){throw "Preserving existing release file: $item"}
}
$run=[guid]::NewGuid().ToString('N')
$zip=Join-Path $web "studio$preview-$run.zip"
$setup=Join-Path $web "Setup-$run.cs"
$trial=Join-Path $web "Installer-$run.exe"
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::CreateFromDirectory($stage,$zip)
$hash=(Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash
(Get-Content tools/studio64/Setup.cs -Raw -Encoding UTF8).Replace('__VERSION__',$version).Replace('__BUILD__',$preview).Replace('__ZIP_HASH__',$hash) | Set-Content -LiteralPath $setup -Encoding UTF8
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /utf8output /codepage:65001 /win32icon:tools\studio64\ForgeLab.ico "/out:$trial" /reference:System.IO.Compression.dll /reference:System.IO.Compression.FileSystem.dll /reference:Microsoft.CSharp.dll "/resource:$zip,studio$($preview).zip" $setup
if($LASTEXITCODE){throw "Compile failed"}
foreach($mode in '--verify','--verify-lifecycle'){
    $process=Start-Process -FilePath $trial -WindowStyle Hidden -ArgumentList $mode -PassThru
    if(!$process.WaitForExit(180000)){throw "Timed out in installer self-check $mode"}
    if($process.ExitCode){throw "Installer self-check failed: $mode"}
    Write-Output "PASS installer $mode"
}
[IO.File]::Copy($trial,(Join-Path $root 'ForgeLab-Setup.exe'),$false)
[IO.File]::Copy($zip,(Join-Path $root 'ForgeLab-Windows-x64.zip'),$false)
Get-FileHash -LiteralPath (Join-Path $root 'ForgeLab-Setup.exe') -Algorithm SHA256 | Format-List Hash
