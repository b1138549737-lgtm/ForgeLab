$ErrorActionPreference='Stop'
$python='.forgelab-build/agent020/Scripts/python.exe'
$cad="$PWD/.forgelab-build/cad67/node_modules/occt-import-js/dist"
if(!(Test-Path -LiteralPath "$cad/occt-import-js.wasm")){
    npm.cmd install --prefix .forgelab-build/cad67 --ignore-scripts --no-audit --no-fund occt-import-js@0.0.23
    if($LASTEXITCODE){throw 'STEP decoder unavailable'}
}
& $python -m PyInstaller --add-data "$cad;src/ui/cad67" --noconfirm --log-level ERROR --windowed --onedir --name ForgeLab --paths . --add-data "$PWD/src/ui/ForgeLab.ico;src/ui" --icon "$PWD/tools/studio64/ForgeLab.ico" --specpath .forgelab-build/web64 --workpath .forgelab-build/app64 --distpath dist/Studio67B --add-data "$PWD/src/ui/*.html;src/ui" --add-data "$PWD/src/ui/*.js;src/ui" --add-data "$PWD/src/ui/*.css;src/ui" --add-data "$PWD/src/ui/components64.NOTICE;src/ui" --recursive-copy-metadata pydantic-ai-slim --collect-data pydantic_ai --exclude-module playwright --exclude-module matplotlib --exclude-module pandas --exclude-module scipy --exclude-module pytest --exclude-module IPython tools/studio64/desktop.py
if($LASTEXITCODE){throw 'Packaging failed'}