"""Compile a disposable installer containing harmless placeholder files and test it in isolation."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]


def main():
    compiler=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    source=(ROOT/'tools/studio64/Setup.cs').read_text('utf8')
    required=re.findall(r'@?"([^"]+)"',source.split('foreach(var required in new [] {')[1].split('}) {')[0])
    if len(required)<15 or 'ForgeLab.exe' not in required:
        raise RuntimeError('missing fixtures')
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        code,exe,archive=(folder/n for n in ['Setup.cs','Trial.exe','test.zip'])
        with zipfile.ZipFile(archive,'w') as payload:
            for name in required:
                payload.writestr(name.replace('\\','/'),b'Placeholder - never execute')
            payload.writestr('_internal/VERSION','0.0.0')
            payload.writestr('_internal/PREVIEW','9999')
        digest=hashlib.sha256(archive.read_bytes()).hexdigest()
        text=source.replace('__VERSION__','0.0.0').replace('__BUILD__','9999').replace('__ZIP_HASH__',digest)
        code.write_text(text,encoding='utf-8-sig')
        flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
        subprocess.run([str(compiler),'/nologo','/target:exe','/utf8output','/codepage:65001',
                        '/reference:System.IO.Compression.dll','/reference:System.IO.Compression.FileSystem.dll',
                        '/reference:Microsoft.CSharp.dll','/out:'+str(exe),'/resource:'+str(archive)+',studio9999.zip',
                        str(code)],cwd=folder,check=True,timeout=60,creationflags=flags)
        for arg,expected in [('--verify',0),('--verify-lifecycle',0),('--not-an-operation',2)]:
            test=subprocess.run([str(exe),arg],cwd=folder,timeout=60,capture_output=True,creationflags=flags)
            if test.returncode!=expected:
                detail=test.stderr.decode('utf8','replace')[:240]
                raise RuntimeError(f'{arg}: {test.returncode} {detail}')
        print('PASS isolated installer: two self-checks, install/repair, real temporary shortcut, rollback, modified/locked target, removal, unknown flag')


if __name__=='__main__':
    main()
