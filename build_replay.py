"""Build a small, allowlisted replay; no third-party projects, application binaries or credentials."""
from pathlib import Path
import subprocess, sys, tempfile, zipfile
ROOT=Path(__file__).resolve().parent
FILES=['judge.py','examples/public/make_demo.py','examples/eda/interface.json','src/check/compatibility.py','src/eda/diagram.py','src/package/manifest.py','src/help/summary.py','src/providers/compatible.py','src/providers/vault.py']
def build(path):
    with tempfile.TemporaryDirectory(prefix='ForgeLab 离线验收 ') as tmp:
        area=Path(tmp)
        with zipfile.ZipFile(area/'review.zip','x',compression=zipfile.ZIP_DEFLATED) as z:
            for name in FILES:z.write(ROOT/name,name)
            z.write(ROOT/'docs/replay55.md','README.md')
            for d in ('examples','examples/public','src','src/eda','src/package','src/check','src/providers','src/help'):
                z.writestr(d+'/__init__.py','')
        with zipfile.ZipFile(area/'review.zip') as z:z.extractall(area/'test')
        subprocess.run([sys.executable,'-B','-S','-X','utf8','judge.py','--report','result.json'],cwd=area/'test',check=True)
        with Path(path).open('xb') as f:f.write((area/'review.zip').read_bytes())
if __name__=='__main__':build(sys.argv[1])