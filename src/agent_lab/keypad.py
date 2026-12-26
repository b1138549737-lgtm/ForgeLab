"""Read QMK layout evidence without executing project code."""
import json
import re
from src.intake.bom_file import _archive


def layout(lib):
    try:
        return _read(lib)
    except Exception:
        return None


def _read(lib):
    for name,blob in getattr(lib,'fw_blobs',{}).items():
        if not name.lower().endswith('.zip'):continue
        with _archive(blob) as z:
            paths=[s for s in z.namelist() if s.split('/')[-1]=='info.json']
            if len(paths)!=1:continue
            base=paths[0][:-9]
            def text(path):
                m=z.getinfo(base+path)
                if m.file_size>250000:raise ValueError('size')
                return z.read(m).decode('utf-8-sig')
            info=json.loads(text('info.json'))
            keys=info['layouts']['LAYOUT']['layout']
            if not 1<=len(keys)<=150:continue
            matrix={','.join(map(str,k['matrix'])):(k.get('w',1),k.get('h',1)) for k in keys}
            if len(matrix)!=len(keys):continue
            via=[s for s in z.namelist() if s.startswith(base) and s.endswith('_via.json')]
            if len(via)!=1:continue
            mapping={}
            for row in json.loads(text(via[0][len(base):]))['layouts']['keymap']:
                size={}
                for key in row:
                    if isinstance(key,dict):
                        size=key
                    else:
                        if key in mapping:return None
                        mapping[key]=(size.get('w',1),size.get('h',1))
                        size={}
            if matrix!=mapping:continue
            config=text('config.h')
            led=re.findall(r'^\s*#define\s+RGB_MATRIX_LED_COUNT\s+(\d+)\b',config,re.M)
            author=' '.join(v for k,v in lib.blocks.items() if k.startswith('P'))
            return dict(matrix=matrix,led=int(led[0]) if len(led)==1 else None,
                        plate='定位板卫星轴' in author,reverse='反贴' in author and '3332' in author,
                        inserts='M2*3.5*3' in author)
