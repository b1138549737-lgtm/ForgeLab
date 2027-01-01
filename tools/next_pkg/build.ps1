param(
    [ValidatePattern('^v\d+\.\d+\.\d+(?:-[a-zA-Z0-9-]+)?$')]
    [string]$ReleaseTag = 'v0.4.0-next',
    [switch]$SkipFrontendBuild,
    [switch]$Clean
)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$out = Join-Path $root "dist/NextRelease-$ReleaseTag"
$work = Join-Path $root ".forgelab-build/next-$ReleaseTag"
$python = if ($env:FORGELAB_BUILD_PYTHON) { $env:FORGELAB_BUILD_PYTHON } else {
    Join-Path $root '.forgelab-build/agent020/Scripts/python.exe'
}
function Assert-PlainPath([string]$path) {
    while ($path) {
        $item = Get-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
        if ($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "拒绝链接路径 $path"
        }
        $path = Split-Path -Parent $path
    }
}
function Assert-PlainTree([string]$path) {
    Assert-PlainPath $path
    if (Test-Path -LiteralPath $path) {
        foreach ($item in Get-ChildItem -LiteralPath $path -Force -Recurse) {
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "拒绝链接 $item" }
        }
    }
}
function Assert-Exit([string]$step) {
    if ($LASTEXITCODE -ne 0) { throw "$step 失败，退出码 $LASTEXITCODE" }
}
Push-Location $root
try {
    Assert-PlainPath $PSScriptRoot
    foreach ($file in 'src/api/launcher.py','frontend/package.json','tools/studio64/ForgeLab.ico','VERSION','PREVIEW') {
        if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "仓库缺少 $file" }
        Assert-PlainPath (Join-Path $root $file)
    }
    Assert-PlainTree (Join-Path $root 'frontend/dist')
    foreach ($path in $out,$work) {
        Assert-PlainTree $path
        if ($Clean -and (Test-Path -LiteralPath $path)) {
            if ((Split-Path $path -Parent) -notin @((Join-Path $root 'dist'),(Join-Path $root '.forgelab-build'))) {
                throw "清理路径越界 $path"
            }
            Remove-Item -LiteralPath $path -Recurse -Force
        }
    }
    & $python -B -c "import sys,sysconfig; sys.exit(sysconfig.get_platform() != 'win-amd64')"
    Assert-Exit 'Python x64'
    if (!$SkipFrontendBuild) {
        & npm --prefix frontend run build
        Assert-Exit '前端构建'
    }
    Assert-PlainTree (Join-Path $root 'frontend/dist')
    if (!(Test-Path frontend/dist/index.html -PathType Leaf)) { throw '前端入口缺失' }
    $env:PYTHONHASHSEED = '0'
    $env:SOURCE_DATE_EPOCH = '1704067200'
    $env:PYINSTALLER_CONFIG_DIR = Join-Path $work 'cache'
    & $python -B -X utf8 -m PyInstaller --noconfirm --log-level WARN --distpath $out --workpath $work tools/next_pkg/forgelab_next.spec
    Assert-Exit 'PyInstaller'
    $bundle = Join-Path $out 'ForgeLab-Next'
    $prefix = "ForgeLab-Next-$ReleaseTag"
    $zip = Join-Path $out "$prefix-Windows-x64.zip"
    $setup = Join-Path $out "$prefix-Setup.exe"
    Assert-PlainTree $bundle
    & $python -B -X utf8 -c "from tools.next_pkg.verify_bundle import package; import sys; package(*sys.argv[1:])" $bundle $zip
    Assert-Exit '文件与许可核对、ZIP'
    $version = (Get-Content VERSION -Raw).Trim()
    $preview = (Get-Content PREVIEW -Raw).Trim()
    if ($version -notmatch '^\d+\.\d+\.\d+$' -or $preview -notmatch '^\d+$') { throw '版本格式异常' }
    $hash = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant()
    $src = Join-Path $work 'SetupNext.cs'
    (Get-Content "$PSScriptRoot/SetupNext.cs" -Raw).Replace('__RELEASE__',$ReleaseTag).Replace('__VERSION__',$version).Replace('__PREVIEW__',$preview).Replace('__ZIP_HASH__',$hash) |
        Set-Content -LiteralPath $src -Encoding utf8BOM
    & 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe' /nologo /target:winexe /platform:x64 /optimize+ /win32icon:tools/studio64/ForgeLab.ico /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll "/resource:$zip,next.zip" "/out:$setup" $src
    Assert-Exit 'Setup'
    # Framework csc predates /deterministic. Normalize only its timestamp and
    # random module ID before hashing this unsigned build, never the payload.
    $stream = [IO.File]::Open($setup, 'Open', 'ReadWrite', 'None')
    try {
        $pe = [System.Reflection.PortableExecutable.PEReader]::new($stream)
        $reader = [System.Reflection.Metadata.PEReaderExtensions]::GetMetadataReader($pe)
        $heap = [System.Reflection.Metadata.Ecma335.MetadataReaderExtensions]::GetHeapMetadataOffset(
            $reader, [System.Reflection.Metadata.Ecma335.HeapIndex]::Guid)
        $index = [System.Reflection.Metadata.Ecma335.MetadataTokens]::GetHeapOffset($reader.GetModuleDefinition().Mvid)
        if ($index -lt 1 -or $pe.PEHeaders.PEHeader.CheckSum -ne 0 -or
            $pe.PEHeaders.PEHeader.CertificateTableDirectory.Size -ne 0) { throw '非预期的安装器格式' }
        $mvid = $pe.PEHeaders.MetadataStartOffset + $heap + 16 * ($index - 1)
        $stream.Position = $pe.PEHeaders.CoffHeaderStartOffset + 4
        $stream.Write([BitConverter]::GetBytes([int]$env:SOURCE_DATE_EPOCH), 0, 4)
        $stream.Position = $mvid
        $stream.Write([byte[]]::new(16), 0, 16)
        $stream.Position = 0
        $id = [Security.Cryptography.SHA256]::HashData($stream)
        $stream.Position = $mvid
        $stream.Write($id, 0, 16)
    } finally {
        if ($pe) { $pe.Dispose() }
        $stream.Dispose()
    }
    $zip,$setup | ForEach-Object {
        (Get-FileHash $_ -Algorithm SHA256).Hash.ToLowerInvariant() + '  ' + (Split-Path $_ -Leaf)
    } | Set-Content -LiteralPath (Join-Path $out 'SHA256SUMS.txt') -Encoding utf8
    & $python -B -X utf8 tools/next_pkg/verify_bundle.py --release-dir $out --release-tag $ReleaseTag
    Assert-Exit '隔离验收'
} finally {
    Pop-Location
}
