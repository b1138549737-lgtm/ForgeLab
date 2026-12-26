"""Offline OpenCV helper; stdin pixels/anchors only. No project or credentials."""
import sys,json,base64,itertools,math
import cv2 as cv
import numpy as np

def shape(p):
    a,b,c,d=p
    u=b-a;v=c-a
    w,h=np.linalg.norm(u),np.linalg.norm(v)
    if w<58 or h<85:return False
    if not cv.isContourConvex(np.float32([a,b,d,c])):return False
    return (u[0]*v[1]-u[1]*v[0]>.5*w*h and 1.35<h/w<3.3 and
            np.linalg.norm(d-b-c+a)<.36*w and
            .7<np.linalg.norm(d-c)/w<1.45)

def refine(im,guess):
    H,W=im.shape
    p=np.float32(guess)*[W/1000,H/1000]
    if np.cross(np.r_[p[1]-p[0],0],np.r_[p[2]-p[0],0])[2]<0:p=p[[1,0,3,2]]
    width=(np.linalg.norm(p[1]-p[0])+np.linalg.norm(p[3]-p[2]))*.5
    if width<48:return None
    rad=max(25,min(90,int(width*.5)))
    candidates=[]
    for x,y in p:
        left=max(0,int(x)-rad);top=max(0,int(y)-rad)
        tile=im[top:int(y)+rad,left:int(x)+rad]
        opts=[]
        for threshold in (32,65,100,145,190,225):
            _,mask=cv.threshold(tile,threshold,255,cv.THRESH_BINARY)
            contours,_=cv.findContours(mask,cv.RETR_LIST,cv.CHAIN_APPROX_SIMPLE)
            for cont in contours:
                area=cv.contourArea(cont)
                if area<8:continue
                u,v,w,h=cv.boundingRect(cont)
                if min(u,v)<1 or u+w>=tile.shape[1] or v+h>=tile.shape[0]:continue
                if not .047*width<=max(w,h)<=.17*width or min(w,h)<.52*max(w,h):continue
                circ=4*math.pi*area/(cv.arcLength(cont,True)**2)
                if circ<.54:continue
                X=left+u+(w-1)/2;Y=top+v+(h-1)/2
                d=math.hypot(X-x,Y-y)
                score=d/rad+abs(max(w,h)/width-.10)*4+(1-circ)*.52
                opts.append((score,X,Y,max(w,h)))
        best=[]
        for t in sorted(opts):
            if not any(math.dist(t[1:3],a[1:3])<3 for a in best):best.append(t)
            if len(best)==7:break
        if not best:return None
        candidates.append(best)
    results=[]
    for combo in itertools.product(*candidates):
        a,b,c,d=q=np.array([t[1:3] for t in combo])
        if not shape(q):continue
        sizes=[t[-1] for t in combo]
        if max(sizes)>min(sizes)*1.85:continue
        err=np.linalg.norm(a+d-b-c)/width
        aspect=np.linalg.norm(c-a)/np.linalg.norm(b-a)
        score=sum(t[0] for t in combo)/4+err*1.55+np.std(sizes)/np.mean(sizes)*.7+abs(aspect-2.12)*.1
        results.append((score,q))
    if not results:return None
    score,q=min(results,key=lambda x:x[0])
    if score>1.0:return None
    return q

def track(im,previous):
    before=cv.imdecode(np.frombuffer(base64.b64decode(previous['data']),np.uint8),cv.IMREAD_GRAYSCALE)
    if im.shape!=before.shape:return None
    size=np.array(im.shape[::-1])
    src=np.float32(np.array(previous['anchors'])*size)
    kw=dict(winSize=(25,25),maxLevel=3)
    dst,status,err=cv.calcOpticalFlowPyrLK(before,im,src,None,**kw)
    rev,ok,_=cv.calcOpticalFlowPyrLK(im,before,dst,None,**kw)
    if not (status.all() and ok.all()) or np.max(np.linalg.norm(rev-src,axis=1))>1.8 or err.max()>24:return None
    if not shape(dst) or np.max(np.linalg.norm(dst-src,axis=1))>.45*np.linalg.norm(src[1]-src[0]):return None
    q=refine(im,dst/size*1000)
    if q is None or np.max(np.linalg.norm(q-dst,axis=1))>4:return None
    return q

def pose(source,p,size,edge):
    W,H=size
    xyz=np.column_stack((np.float64(source)*.0254,np.zeros(4)))
    uv=np.float64(p)
    poses=[]
    for ratio in (.65,.9,1.2,1.6,2.2,3.):
        f=max(size)*ratio
        K=np.float64([[f,0,W/2],[0,f,H/2],[0,0,1]])
        ok,r,t=cv.solvePnP(xyz,uv,K,None,flags=cv.SOLVEPNP_IPPE)
        if not ok or t[2,0]<=0:continue
        rot=cv.Rodrigues(r)[0]
        if rot[2,2]>=0:continue
        def proj(pts):
            return cv.projectPoints(np.float64(pts),r,t,K,None)[0].reshape(-1,2)
        err=float(np.sqrt(np.mean(np.sum((proj(xyz)-uv)**2,axis=1))))
        if not math.isfinite(err):continue
        track={k:proj([[x*.0254,y*.0254,-z] for z in (2,4,6)]) for k,(x,y) in edge.items()}
        if not all(np.isfinite(m).all() for m in track.values()):continue
        poses.append((err,track,math.degrees(math.acos(np.clip(-rot[2,2],0,1)))))
    if not poses:return None
    err,track,tilt=min(poses,key=lambda o:o[0])
    width=np.linalg.norm(uv[0]-uv[1])
    if err>max(2.5,width*.035):return None
    spread={k:round(max(float(np.linalg.norm(pt-track[k][1])) for e,paths,_ in poses if e<=err+1.5 for pt in paths[k]),1) for k in track}
    return dict(errorPx=round(err,2),tilt=round(tilt),spread=spread,paths={k:(m/size).tolist() for k,m in track.items()})

def run(req):
    im=cv.imdecode(np.frombuffer(base64.b64decode(req['data']),np.uint8),cv.IMREAD_GRAYSCALE)
    H,W=im.shape
    p=track(im,req["previous"]) if req.get("previous") else np.float32(req['points'])*[W/1000,H/1000] if req['manual'] else refine(im,req['points'])
    if p is None or not shape(p):return dict(error='四角不可靠，无法自动对齐。请在正面照上依次标四颗螺丝。')
    mat=cv.getPerspectiveTransform(np.float32(req['source']),np.float32(p))
    xy=cv.perspectiveTransform(np.float32(list(req['items'].values()))[None],mat)[0]
    pos={r:q for r,q in zip(req['items'],(xy/[W,H]).tolist()) if all(0<=n<=1 for n in q)}
    # Board-outline proxies, not calibrated case depth. Keep PCB coordinates separate.
    edge={}
    items=req['items']
    for ref,xy in items.items():
        if ref.startswith('SW'):edge[ref]=[-984.25,xy[1]]
        elif ref=='USB1':edge[ref]=[xy[0],-1968.5]
    def project(xy):
        return cv.perspectiveTransform(np.float32([[xy]]),mat)[0,0]
    u=(project([850,0])-project([-850,0]))/1700
    down=(project([0,-1800])-project([0,1800]))/3600
    basis=np.column_stack((u,down))
    # Estimate projected depth under weak perspective. Choose visible side
    # using change in scale; this is only a hypothesis for a single photo.
    axes,sv,_=np.linalg.svd(basis)
    depth=axes[:,1]*math.sqrt(max(0,sv[0]**2-sv[1]**2))
    grad=np.array([-mat[2,0],mat[2,1]])
    if np.dot(depth,basis@grad)<0:depth=-depth
    side={}
    for ref,xy in edge.items():
        loc=project(xy)+depth*155
        if 0<=loc[0]<W and 0<=loc[1]<H:side[ref]=(loc/[W,H]).tolist()
    return dict(pose=pose(req['source'],p,[W,H],edge),side=side,anchors=(p/[W,H]).tolist(),positions=pos,size=[W,H])

if __name__=='__main__':
    print(json.dumps(run(json.load(sys.stdin))))
