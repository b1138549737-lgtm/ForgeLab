// Geometry is in the units of the export. A bottom view mirrors X exactly once.
function frame66(pads,layer,std,fit,aspect=1){
 const visible=pads.filter(p=>p[1]===12||p[1]===layer)
 if(!visible.length)return null
 let l=Infinity,t=Infinity,r=-Infinity,d=-Infinity
 for(const [,side,px,py,,w,h,angle=0] of visible){
   const rad=angle*Math.PI/180,cs=Math.abs(Math.cos(rad)),sn=Math.abs(Math.sin(rad))
   const dx=(w*cs+h*sn)/2,dy=(h*cs+w*sn)/2
   const x=layer===2?-px:px,y=std?py:-py
   l=Math.min(l,x-dx);r=Math.max(r,x+dx);t=Math.min(t,y-dy);d=Math.max(d,y+dy)
 }
 const a=Math.max(.25,Math.min(5,aspect))
 const maxH=Math.max(fit[2]/a,fit[3])
 const h=Math.min(maxH,Math.max((r-l)/a*1.85,(d-t)*2.15,maxH*.30))
 const width=a*h
 if(![l,t,r,d,width,h].every(Number.isFinite)||width<=0||h<=0)return null
 return [(l+r-width)/2,(t+d-h)/2,width,h]
}
function flight66(from,to,t){
 if(t>=1)return to
 if(t<=0)return from
 const p=t*t*t*(t*(t*6-15)+10)
 const a=from.map((x,i)=>i<2?x+from[i+2]/2:x)
 const z=to.map((x,i)=>i<2?x+to[i+2]/2:x)
 const distance=Math.hypot(z[0]-a[0],z[1]-a[1])
 // Keep nearby groups at the same scale. Pull back slightly for long moves.
 const span=Math.max(a[2],z[2],a[3],z[3])
 const arc=Math.min(.24,Math.max(0,distance/span-.8)*.18)
 const [x,y,w,h]=a.map((n,i)=>i<2?n+(z[i]-n)*p:n*Math.pow(z[i]/n,p)*(1+4*p*(1-p)*arc))
 return [x-w/2,y-h/2,w,h]
}
