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
