"""Offline, time-bounded sampling. Input is a validated local clip."""
import cv2 as cv, numpy as np, math, sys,json
def measure(im):
    g=cv.cvtColor(cv.resize(im,(480,270)),cv.COLOR_BGR2GRAY)
    edges=cv.Canny(g,40,120)
    best=0
    for c in cv.findContours(cv.dilate(edges,None),cv.RETR_LIST,cv.CHAIN_APPROX_SIMPLE)[0]:
        area=cv.contourArea(c)
        if not 1400<area<75000:continue
        (x,y),(w,h),a=cv.minAreaRect(c)
        if min(w,h)<30 or not 1.45<max(w,h)/min(w,h)<3.1:continue
        if area/(w*h)<.7:continue
        score=min(1,area/14000)*area/(w*h)*max(0,1-abs(max(w,h)/min(w,h)-2.1)*.8)
        best=max(best,score)
    small=cv.resize(g,(24,14),interpolation=cv.INTER_AREA)
    return round(float(best),3),round(float(cv.Laplacian(g,cv.CV_32F).var()),1),small
def scan(path):
    cv.setNumThreads(2)
    cap=cv.VideoCapture(path)
    fps=cap.get(cv.CAP_PROP_FPS)
    if not 1<=fps<=120:raise ValueError('fps')
    frames=[];i=0;prev=None
    while i<fps*3600 and cap.grab():
        if i%round(fps*2)==0:
            ok,im=cap.retrieve()
            if ok:
                shape,sharp,small=measure(im)
                diff=0 if prev is None else float(cv.absdiff(small,prev).mean())
                prev=small
                frames.append([round(i/fps,2),shape,sharp,round(diff,2),small[::2,::2].flatten().tolist()])
        i+=1
    cap.release()
    return frames
if __name__=='__main__':print(json.dumps(scan(json.load(sys.stdin)['path'])))
