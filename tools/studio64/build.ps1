$ErrorActionPreference="Stop"
$preview=(Get-Content -LiteralPath PREVIEW -Raw).Trim()
$version=(Get-Content -LiteralPath VERSION -Raw).Trim()
if($preview -notmatch '^[0-9]+$' -or $version -notmatch '^[0-9]+\.[0-9]+\.[0-9]+$'){throw 'Invalid version'}
if((Resolve-Path -LiteralPath "$PSScriptRoot/../..").ProviderPath -ne $PWD.ProviderPath){throw 'Run at the ForgeLab repository root.'}
foreach($parent in 'dist','.forgelab-build'){
    if((Test-Path -LiteralPath $parent) -and ((Get-Item -LiteralPath $parent -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Build parent must be a regular directory.'}
}
$buildFolders=@("dist/Studio$preview",".forgelab-build/web$preview",".forgelab-build/app$preview")
foreach($path in $buildFolders){
    if(Test-Path -LiteralPath $path){throw "Preserve existing build: $path. Use a fresh preview number or a separate clean checkout."}
}
$python=if($env:FORGELAB_BUILD_PYTHON){$env:FORGELAB_BUILD_PYTHON}else{".forgelab-build/agent020/Scripts/python.exe"}
$cad="$PWD/.forgelab-build/cad67/node_modules/occt-import-js/dist"
if(!(Test-Path -LiteralPath "$cad/occt-import-js.wasm")){
    npm.cmd install --prefix .forgelab-build/cad67 --ignore-scripts --no-audit --no-fund occt-import-js@0.0.23
    if($LASTEXITCODE){throw "STEP decoder unavailable"}
}
$guideArgs=@()
if(Test-Path -LiteralPath ".forgelab-build/web64/guide85/step2.png"){
    $guideArgs=@("--add-data","$PWD/.forgelab-build/web64/guide85/step[012].png;src/ui/guide85")
}
foreach($path in $buildFolders){
    New-Item -ItemType Directory -Path $path -ErrorAction Stop | Out-Null
}
& $python -m PyInstaller @guideArgs --add-data "$PWD/VERSION;." --add-data "$PWD/PREVIEW;." --add-data "$PWD/examples/eda/interface.json;examples/eda" --add-data "$cad;src/ui/cad67" --log-level ERROR --windowed --onedir --name ForgeLab --paths . --add-data "$PWD/src/ui/ForgeLab.ico;src/ui" --icon "$PWD/tools/studio64/ForgeLab.ico" --specpath .forgelab-build/web${preview} --workpath .forgelab-build/app${preview} --distpath dist/Studio${preview} --add-data "$PWD/src/ui/*.html;src/ui" --add-data "$PWD/src/ui/*.js;src/ui" --add-data "$PWD/src/ui/*.css;src/ui" --add-data "$PWD/src/ui/components64.NOTICE;src/ui" --recursive-copy-metadata pydantic-ai-slim --exclude-module playwright --exclude-module matplotlib --exclude-module pandas --exclude-module scipy --exclude-module pytest --exclude-module IPython tools/studio64/desktop.py
if($LASTEXITCODE){throw "Packaging failed"}
# Keep Python distribution metadata, not provider development instructions.
if (Test-Path -LiteralPath "dist/Studio${preview}/ForgeLab/_internal/pydantic_ai/.agents"){throw "Unexpected development assets"}
if ($guideArgs.Count) {
    foreach ($n in 0,1,2) {
        $original = ".forgelab-build/web64/guide85/step$n.png"
        if (!(Test-Path -LiteralPath $original)) {continue}
        $inputImage = Get-FileHash -LiteralPath $original -Algorithm SHA256
        $stagedImage = Get-FileHash -LiteralPath "dist/Studio${preview}/ForgeLab/_internal/src/ui/guide85/step$n.png" -Algorithm SHA256
        if ($inputImage.Hash -ne $stagedImage.Hash) {throw "Bundled help image mismatch"}
    }
}
foreach($sourceFile in Get-ChildItem -LiteralPath "src/ui" -File){
    if($sourceFile.Extension -notin '.js','.html','.css','.ico' -and $sourceFile.Name -ne 'components64.NOTICE'){continue}
    $item=$sourceFile.Name
    $source=(Get-FileHash -LiteralPath "src/ui/$item" -Algorithm SHA256).Hash
    $packed=(Get-FileHash -LiteralPath "dist/Studio${preview}/ForgeLab/_internal/src/ui/$item" -Algorithm SHA256).Hash
    if($source -ne $packed){throw "Bundled UI mismatch: $item"}
}
$licenses="dist/Studio${preview}/ForgeLab/ThirdParty"
New-Item -ItemType Directory -Force -Path $licenses | Out-Null
Copy-Item -LiteralPath "src/ui/frontend107.NOTICE" -Destination "$licenses/frontend107.NOTICE"
$venv=Split-Path (Split-Path (Resolve-Path $python))
foreach($package in Get-ChildItem "$venv/Lib/site-packages/*.dist-info" -Directory){
    foreach($item in Get-ChildItem -LiteralPath $package.FullName | Where-Object { $_.Name -match "^(LICENSE|COPYING|NOTICE)" }){
        $folder=New-Item -ItemType Directory -Force -Path "$licenses/$($package.Name)"
        Copy-Item -LiteralPath $item.FullName -Destination $folder.FullName -Recurse
    }
}
Copy-Item -LiteralPath "LICENSE" -Destination "$licenses/ForgeLab-LICENSE.txt"
$base=& $python -c "import sys;print(sys.base_prefix)"
if($LASTEXITCODE){throw "Python license location unavailable"}
Copy-Item -LiteralPath "$base/LICENSE.txt" -Destination "$licenses/Python-LICENSE.txt"