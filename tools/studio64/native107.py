"""Hidden WebView2 smoke with a real bridge, temporary workspace and no imports."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ.update({f'FL{i}':'1' for i in range(46,57)})
os.environ.update(PYDANTIC_AI_NO_BANNER='1',PYDANTIC_AI_NO_VERSION_CHECK='1',FORGELAB_OFFICIAL_ONLY='1')
from src.ui.smoke110 import check_desktop


if __name__=='__main__':
    classic='--classic' in sys.argv
    check_desktop(classic)
    print('PASS WebView2 startup, practice A/B, diagnostics', 'classic' if classic else 'React')
