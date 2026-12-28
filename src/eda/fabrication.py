"""Read only the simple EasyEDA rectangular GKO format. No order approval."""
import re
from pathlib import PurePosixPath
from src.ui.board_files import _archive

def board_preview(blob):
    with _archive(blob) as archive:
        entries=[m for m in archive.infolist() if not m.is_dir()]
        names=[PurePosixPath(m.filename).name.lower() for m in entries]
        outline=[m for m in entries if m.filename.lower().endswith('.gko')]
        if len(outline)!=1 or outline[0].file_size>200000:
            return {}
        text=archive.read(outline[0]).decode('ascii',errors='replace')
        if '%FSLAX45Y45*%' not in text or '%MOMM*%' not in text:
            return {}
        segments=[line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith('G04')]
        lines=[line for line in segments if re.search('[XYIJ]',line) and not line.startswith('%')]
        if len(lines)!=5 or any(s.startswith(('%SR','%OF','%SF','%MI','%IR','%LR','%LS')) for s in segments):
            return {}
        pts=[]
        for i,line in enumerate(lines):
            match=re.fullmatch(r'G01X(-?\d{1,9})Y(-?\d{1,9})D0([12])\*',line)
            if not match or match[3]!=('2' if i==0 else '1'):
                return {}
            pts.append((int(match[1]),int(match[2])))
        xs,ys=zip(*pts)
        if (pts[0]!=pts[-1] or len(set(pts))!=4 or len(set(xs))!=2 or len(set(ys))!=2
                or any(x!=u and y!=v for (x,y),(u,v) in zip(pts,pts[1:]))):
            return {}
        simple={'gerber_toplayer.gtl','gerber_bottomlayer.gbl','gerber_topsilkscreenlayer.gto',
                'gerber_bottomsilkscreenlayer.gbo','gerber_topsoldermasklayer.gts','gerber_bottomsoldermasklayer.gbs',
                'gerber_toppastemasklayer.gtp','gerber_bottompastemasklayer.gbp','gerber_boardoutlinelayer.gko',
                'gerber_documentlayer.gdl','gerber_drilldrawinglayer.gdd'}
        copper=all(names.count('gerber_'+side+'layer.'+suffix)==1 for side,suffix in [('top','gtl'),('bottom','gbl')])
        return dict(width=(max(xs)-min(xs))/100000,height=(max(ys)-min(ys))/100000,
                    double_hint=copper and all(n in simple or n.endswith(('.txt','.json','.drl','.gko')) for n in names))

def outlines88(batch):
    result={}
    for tag,(_,files,_,_,summary,*_) in batch.items():
        if not files.get('gerber'):continue
        item=result[tag]=dict(size=len(files['gerber']),layers=[n for _,names in summary.get('layers',[]) for n in names])
        try:
            with _archive(files['gerber']) as z:
                layer,=[p for p in z.infolist() if p.filename.lower().endswith('.gko') and p.file_size<200000]
                text=z.read(layer).decode('ascii',errors='ignore')
            if '%FSLAX45Y45*%' not in text or '%MOMM*%' not in text:continue
            import math
            path=[]
            for line in text.splitlines():
                line=line.strip()
                if not line or line.startswith(('G04','%')) or not re.search('[XYIJ]',line):continue
                m=re.fullmatch(r'G0([123])X(-?\d{1,9})Y(-?\d{1,9})(?:I(-?\d{1,9})J(-?\d{1,9}))?D0([12])\*',line)
                if not m:raise ValueError
                g,x,y,i,j,d=m.groups()
                op='M' if d=='2' else 'L'
                if g!='1':
                    radius=math.hypot(int(i),int(j))
                    a=math.atan2(-int(j),-int(i))
                    b=math.atan2(int(y)-py-int(j),int(x)-px-int(i))
                    sweep=(b-a if g=='3' else a-b)%(2*math.pi)
                    if not sweep:raise ValueError
                    op=f'A{radius} {radius} 0 {int(sweep>math.pi)} {int(g=="2")} '
                px,py=int(x),int(y)
                path.append(f'{op}{px} {-py}')
            if path and path[0].startswith('M'):item['path']=' '.join(path)
        except Exception:
            continue
    return result
