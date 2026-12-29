import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'

// Only the actual board outline, layer exports and land patterns are authoritative.
// Package envelopes and stack-up are explanatory approximations in board units.
function surface(board,box,side,limit,contrast=false) {
  const canvas=document.createElement('canvas')
  const scale=limit/Math.max(box.width,box.height)
  canvas.width=Math.max(2,Math.ceil(box.width*scale));canvas.height=Math.max(2,Math.ceil(box.height*scale))
  const c=canvas.getContext('2d')
  const sy=board.std?1:-1
  c.setTransform(scale,0,0,sy*scale,-box.x*scale,board.std?-box.y*scale:(box.y+box.height)*scale)
  const border=new Path2D(board.border)
  c.fillStyle=contrast?'#083d39':'#0d584b';c.fill(border,'evenodd');c.clip(border,'evenodd')
  function paint(k,color){
    c.lineJoin='round';c.lineCap='round';c.fillStyle=c.strokeStyle=color
    for(const [size,d] of board.layers[k]||[]){
      const path=new Path2D(d)
      if(size<0)c.fill(path,'evenodd')
      else {c.lineWidth=Math.max(size,.11);c.stroke(path)}
    }
  }
  paint(side,contrast?'#279678':'#247667');paint(side+2,contrast?'#fffefa':'#e7f6e6');paint(12,'#132738')
  for(const p of board.points)for(const [,layer,x,y,kind,w,h,angle,hole] of p.pads){
    if(layer!==12&&layer!==side)continue
    c.save();c.translate(x,y);c.rotate(angle*Math.PI/180)
    c.fillStyle='#efb966';c.beginPath()
    c.roundRect(-w/2,-h/2,w,h,kind==='RECT'?0:Math.min(w,h)*.48);c.fill()
    if(hole){c.fillStyle='#09211e';c.beginPath();c.arc(0,0,hole[1]/20,0,2*Math.PI);c.fill()}
    c.restore()
  }
  const tex=new T.CanvasTexture(canvas)
  tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4
  return tex
}

function edges(board,box,z){
  const xyz=[],path=document.createElementNS('http://www.w3.org/2000/svg','path')
  const cx=box.x+box.width/2,cy=box.y+box.height/2
  for(const d of board.border.split(/(?=[Mm])/).slice(0,60)){
    if(!d.trim())continue
    path.setAttribute('d',d)
    const length=path.getTotalLength()
    if(!Number.isFinite(length)||!length)continue
    const n=Math.min(1400,Math.max(12,Math.ceil(length*420/Math.max(box.width,box.height))))
    let last
    for(let i=0;i<=n;i++){
      const pt=path.getPointAtLength(length*i/n)
      const x=pt.x-cx,y=(pt.y-cy)*(board.std?-1:1)
      if(last){
        const [a,b]=last
        xyz.push(a,b,z,a,b,-z,x,y,-z,a,b,z,x,y,-z,x,y,z)
      }
      last=[x,y]
    }
  }
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute(xyz,3));g.computeVertexNormals()
  return g
}

function envelope(p,box,z,std){
  const pads=p.pads
  const side=/底|背|^B$/i.test(p.side)?-1:/顶|正|^T$/i.test(p.side)?1:0
  if(!side||!pads.length||!pads.some(a=>a[1]===12||a[1]===(side===1?1:2)))return
  const cx=box.x+box.width/2,cy=box.y+box.height/2,sy=std?-1:1
  let l=Infinity,r=-Infinity,t=-Infinity,b=Infinity
  for(const [,,x,y,,w,h,a] of pads){
    const theta=a*Math.PI/180,c=Math.abs(Math.cos(theta)),s=Math.abs(Math.sin(theta))
    const dx=(w*c+h*s)*.5,dy=(h*c+w*s)*.5
    l=Math.min(l,x-dx);r=Math.max(r,x+dx);t=Math.max(t,y+dy);b=Math.min(b,y-dy)
  }
  const x=(l+r)/2-cx,y=sy*((b+t)/2-cy),w=r-l,h=t-b
  const ref=p.ref.toUpperCase()
  if(!Number.isFinite(x+y+w+h)||w<=0||h<=0||/^(TP|MH|FID)\d/.test(ref))return
  const tiny=/^(R|C|L|FB|D|LED)\d/.test(ref)&&pads.length<=3
  const ic=/^(Q|U|IC|LDO)\d/.test(ref)
  const category=tiny?1:ic?2:3,depth=Math.max(.6,Math.min(w,h)*(.42+(category-1)*.09))
  const metal=0xd4dbe1,dark=0x192433,gold=0xe7b568
  const cubes=[]
  const add=(col,x,y,offset,dx,dy,dz)=>cubes.push([col,x,y,side*(z+offset),dx,dy,dz,p.ref])
  const color=tiny?(/^C/.test(ref)?0xbf9060:/^LED/.test(ref)?0xffdb70:dark):/^(USB|TYPE)/.test(ref)?metal:dark
  add(color,x,y,depth/2,w*(ic?.82:.74),h*(ic?.82:.74),depth)
  if(tiny||ic){
    for(const [,,u,v,,pw,ph] of pads){
      add(metal,u-cx,sy*(v-cy),depth*.24,pw*.65,ph*.65,depth*.45)
    }
    if(ic)add(0xa9b7c9,x-w*.3,y+h*.29,depth*1.01,w*.06,h*.06,depth*.04)
  }else{
    if(/^SW/.test(ref))add(0xb6bdc9,x,y,depth*1.2,w*.36,h*.36,depth*.5)
    else add(gold,x,y,depth*1.02,w*.58,h*.16,depth*.08)
  }
  return {category,side,cubes}
}
// Project cached object centres after camera updates, including exploded layers.
function pointers104(host,camera,anchors){
 if(!host.pointers104)return
 const points=[]
 for(const [ref,{center,mesh,sign}] of anchors){
  if(mesh&&!mesh.visible||sign&&camera.position.z*sign<0)continue
  const v=center.clone()
  if(mesh)v.z+=mesh.position.z
  v.project(camera)
  if(Math.abs(v.z)<=1)points.push([ref,(1+v.x)/2,(1-v.y)/2])
 }
 host.pointers104(points)
}
export function mount(host,board,box,side,still,lost){
 const renderer=new T.WebGLRenderer({alpha:true,antialias:true})
 renderer.setPixelRatio(Math.min(devicePixelRatio,1.7))
 host.append(renderer.domElement)
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(37,1,.01,100000)
 const group=new T.Group(),size=Math.max(box.width,box.height),z=size*.006
 scene.add(group,new T.HemisphereLight(0xffffff,0xb5d6ff,1.85))
 const sun=new T.DirectionalLight(0xfff0d8,2);sun.position.set(2,5,4);scene.add(sun)
 group.add(new T.Mesh(edges(board,box,z),new T.MeshStandardMaterial({color:0x175248,side:T.DoubleSide})))
 for(const i of [1,2]){
  const tex=surface(board,box,i,2048)
  const mesh=new T.Mesh(new T.PlaneGeometry(box.width,box.height),new T.MeshBasicMaterial({map:tex,alphaTest:.42,side:i===1?T.FrontSide:T.BackSide}))
  mesh.position.z=i===1?z:-z;group.add(mesh)
 }
 const parts=board.points.map(p=>envelope(p,box,z,board.std)).filter(Boolean)
 const layers=[]
 for(const sign of [1,-1])for(const n of [1,2,3]){
  const list=parts.filter(p=>p.category===n&&p.side===sign).flatMap(p=>p.cubes)
  if(!list.length)continue
  const mesh=new T.InstancedMesh(new T.BoxGeometry(),new T.MeshStandardMaterial({metalness:.22,roughness:.58}),list.length)
  list.forEach(([color,x,y,h,w,d,t],i)=>{mesh.setMatrixAt(i,new T.Matrix4().makeScale(w,d,t).setPosition(x,y,h));mesh.setColorAt(i,new T.Color(color))})
  layers.push({mesh,n,sign,list});group.add(mesh)
 }
 const ctl=new OrbitControls(camera,renderer.domElement)
 let step=3,spread=false,job=0,disposed=false
 const anchors=new Map()
 const paint=()=>{if(!disposed){renderer.render(scene,camera);pointers104(host,camera,anchors)}}
 const reset=()=>{
  camera.position.set(0,-.65,side===2?-1:1).normalize().multiplyScalar(Math.max((box.height*.53+size*.13),box.width*.56/camera.aspect)/Math.tan(.5*camera.fov*Math.PI/180)+box.height*.27+size*.07)
  camera.up.set(0,1,0);ctl.target.set(0,0,0);ctl.update();paint()
 }
 function resize(){const w=host.clientWidth,h=host.clientHeight;if(!w||!h)return
 renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();reset()}
 ctl.addEventListener('change',paint)
 const ro=new ResizeObserver(resize);ro.observe(host);resize()
 renderer.domElement.addEventListener('webglcontextlost',lost)
 function animate(){
  cancelAnimationFrame(job)
  const start=performance.now()
  for(const l of layers)l.start=l.mesh.position.z
  function draw(t){
   const a=still()?1:Math.min(1,Math.max(0,(t-start)/570))
   for(const l of layers){
    const visible=l.n<=step
    const end=size*l.sign*(visible?(spread?.052*l.n:0):.45)
    l.mesh.visible=visible||a<1&&l.mesh.visible
    l.mesh.position.z=end+(l.start-end)*(1-a)**3
   }
   paint();if(a<1)job=requestAnimationFrame(draw)
  }
  draw(start)
 }
 let selected95='',flight95=0
 function stop95(){cancelAnimationFrame(flight95);flight95=0}
 ctl.addEventListener('start',stop95)
 function locate95(ref,refs=[ref]){
   anchors.clear()
   const wanted=new Set(refs)
   stop95()
   let hit
   for(const l of layers){
     l.list.forEach(([color,x,y,h,w,d,t,key],i)=>{
       const match=wanted.has(key)
       if(match&&!anchors.has(key))anchors.set(key,{center:new T.Vector3(x,y,h+l.sign*t/2),mesh:l.mesh,sign:l.sign})
       if(match&&!hit)hit={x,y,sign:l.sign}
       l.mesh.setColorAt(i,new T.Color(match?0xffc21f:color))
     })
     l.mesh.instanceColor.needsUpdate=true
   }
   selected95=hit?ref:''
   if(!hit){paint();return false}
   if(step<3){step=3;animate()}
   const bounds=new T.Box3().setFromPoints([...anchors.values()].map(a=>a.center))
   const target=bounds.getCenter(new T.Vector3()),span=bounds.getSize(new T.Vector3())
   const distance=Math.max(size*.22,span.x*.74,span.y*.85)/Math.tan(camera.fov*Math.PI/360)/Math.min(1,camera.aspect)
   const end=target.clone().add(new T.Vector3(0,-.65,hit.sign).normalize().multiplyScalar(distance))
   const from=camera.position.clone(),origin=ctl.target.clone(),start=performance.now()
   function frame(now){
     if(disposed)return
     const a=still()?1:Math.min(1,Math.max(0,(now-start)/540)),k=a*a*(3-2*a)
     camera.position.lerpVectors(from,end,k);ctl.target.lerpVectors(origin,target,k);ctl.update();paint()
     flight95=a<1?requestAnimationFrame(frame):0
   }
   frame(start);return true
 }
 const snapshot=()=>({marked104:anchors.size,selected95,step,spread,total:parts.length,count:parts.filter(p=>p.category<=step).length})
 return {snapshot,locate95,reset(){stop95();reset()},stage(n){step=n;animate();return snapshot()},explode(){spread=!spread;animate();return spread},
 dispose(){stop95();disposed=true;ro.disconnect();cancelAnimationFrame(job);ctl.dispose();renderer.domElement.removeEventListener('webglcontextlost',lost)
 group.children.forEach(m=>{m.geometry.dispose();m.material.map?.dispose();m.material.dispose();m.dispose?.()})
 renderer.dispose();renderer.forceContextLoss()}}
}

export function real(host,meshes,side,lost,still=()=>false,board=null,artBox=null){
 const world=new T.Scene(),camera=new T.PerspectiveCamera(34,1,.01,100000),group=new T.Group()
 world.add(group,new T.HemisphereLight(0xffffff,0xbfd7f9,1.85))
 const sun=new T.DirectionalLight(0xfff5e3,2);sun.position.set(-2,5,6);world.add(sun)
 const meshData=meshes.map((item,i)=>{
   const g=new T.BufferGeometry()
   g.setAttribute('position',new T.BufferAttribute(item.points,3));g.setIndex(new T.BufferAttribute(item.indices,1))
   g.computeVertexNormals()
   const color=item.color?new T.Color().fromArray(item.color).convertSRGBToLinear():new T.Color(i?0xb1bfd0:0x116458)
   const mesh=new T.Mesh(g,new T.MeshStandardMaterial({color,side:T.DoubleSide,roughness:.58,metalness:.13}))
   group.add(mesh);return mesh
 })
 const box=new T.Box3().setFromObject(group),size=box.getSize(new T.Vector3())
 if(!(size.length()>0&&size.length()<1e6))throw Error('bounds')
 group.position.copy(box.getCenter(new T.Vector3())).negate()
 const renderer=new T.WebGLRenderer({alpha:true,antialias:true})
 renderer.setPixelRatio(Math.min(devicePixelRatio,1.75))
 host.append(renderer.domElement)
 const ctl=new OrbitControls(camera,renderer.domElement)
 const anchors=new Map()
 const draw=()=>{renderer.render(world,camera);pointers104(host,camera,anchors)}
 let coat=null,mode=0
 try{coat=coat71(board,artBox,meshData,group,renderer);if(coat)mode=1}catch{}
 function display71(value){if(coat){mode=value;coat.show(mode);draw()}}
 let probes73=0,path72=null,frame72=0,shown72=0
 let flying=0,selection=[],face=side,detail=false
 const stop=()=>{cancelAnimationFrame(flying);flying=0}
 ctl.addEventListener('start',stop)
 const reset=()=>{
  stop();detail=false
  const zoom=Math.max((size.y+size.z)*.57,size.x*.56/camera.aspect)/Math.tan(camera.fov*Math.PI/360)+size.y*.38
  camera.position.set(0,-.62,side===2?-1:1).normalize().multiplyScalar(zoom)
  ctl.target.set(0,0,0);ctl.update();draw()
 }
 function resize(){
   const w=host.clientWidth,h=host.clientHeight
   if(!w||!h)return
   renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix()
   if(detail)focus(selection,face,true);else reset()
 }
 ctl.addEventListener('change',draw);renderer.domElement.addEventListener('webglcontextlost',lost)
 const ro=new ResizeObserver(resize);ro.observe(host);resize()
 function focus(indices=selection,layer=face,instant=false,closeUp=false){
  stop();selection=indices;face=layer
  if(!indices.length&&!path72){reset();return}
  const bounds=new T.Box3()
  group.updateMatrixWorld(true)
  for(const id of indices){
    if(!meshData[id])return
    bounds.expandByObject(meshData[id])
  }
  if(path72)bounds.expandByObject(path72)
  const dim=bounds.getSize(new T.Vector3()),target=bounds.getCenter(new T.Vector3())
  if(!Number.isFinite(dim.length())||!dim.length())return
  const fill=probes73 ? .89 : path72 ? .62 : .83
  const dist=Math.max((dim.y+dim.z)*fill,dim.x*fill/camera.aspect,size.length()*(closeUp||path72||probes73 ? .023:.16),probes73?Math.max(2.9,size.z*.46):0)/Math.tan(camera.fov*Math.PI/360)+dim.z
  const end=target.clone().add(new T.Vector3(0,-.63,layer===2?-1:1).normalize().multiplyScalar(dist))
  const from=camera.position.clone(),origin=ctl.target.clone(),start=performance.now()
  detail=true
  function frame(now){
   const t=instant||still()?1:Math.min(1,Math.max(0,(now-start)/720))
   const k=t*t*(3-2*t)
   ctl.target.lerpVectors(origin,target,k)
   camera.position.lerpVectors(from,end,k)
   ctl.update();draw()
   flying=t<1?requestAnimationFrame(frame):0
  }
  frame(start)
 }
 // Translucent contact silhouette keeps buried leads legible.
 const ink=new T.MeshBasicMaterial({color:0x00eeff,transparent:true,opacity:.62,depthTest:false,depthWrite:false})
 let ghost=null,highlighted=0
 function clear72(){
  cancelAnimationFrame(frame72);shown72=0;probes73=0;coat?.shade(1)
  if(!path72)return
  group.remove(path72)
  for(const o of path72.children){o.material.dispose();o.geometry.dispose()}
  path72=null
 }
 function trace72(row,indices,layer,play=true){
  highlight(indices)
  if(!coat||!row)return
  coat.shade(.32)
  const z=meshData[coat.index].geometry.boundingBox
  const spread=new T.Box2()
  for(const [,,s,x,y] of row.ends)spread.expandByPoint(new T.Vector2(x,y))
  const mag=Math.max(1,Math.min(4,spread.getSize(new T.Vector2()).length()/105))
  const root=path72=new T.Group()
  group.add(root)
  function add(geometry,side,color,opacity=1){
    const obj=new T.Mesh(geometry,new T.MeshBasicMaterial({color,transparent:true,opacity,depthTest:false,depthWrite:false,side:T.DoubleSide}))
    obj.position.z=side===1?z.max.z+.02:z.min.z-.02
    obj.renderOrder=opacity<1?51:52
    root.add(obj)
    return obj
  }
  for(const [s,pts] of row.areas){
    const shape=new T.Shape(pts.map(([x,y])=>new T.Vector2(x*.254,y*.254)))
    add(new T.ShapeGeometry(shape),s,s===1?0xffbf28:0x39eaff,.7)
  }
  for(const [s,x,y,u,v] of row.lines){
    const len=Math.hypot(u-x,v-y)*.254
    const line=add(new T.PlaneGeometry(len+.07*mag,.21*mag),s,s===1?0xffbf28:0x39eaff)
    line.position.x=(x+u)*.127;line.position.y=(y+v)*.127
    line.rotation.z=Math.atan2(v-y,u-x)
  }
  const count=root.children.length
  for(const [x,y] of row.vias){
    const via=add(new T.RingGeometry(.11*mag,.34*mag,16),1,0xff83df)
    via.position.x=x*.254;via.position.y=y*.254;via.renderOrder=53
  }
  if(row.meter){
    for(const [i,[,,s,x,y]] of row.ends.entries()){
      const color=i?0x10192d:0xff2846
      for(const [a,b,ink] of [[.22,.52,0xffffff],[.26,.47,color]]){
        const ring=add(new T.RingGeometry(a,b,48),layer,ink)
        ring.position.x=x*.254;ring.position.y=y*.254;ring.renderOrder=ink===color?56:55
      }
      for(let j=0;j<(i?1:2);j++){
        const mark=add(new T.PlaneGeometry(j?.07:.38,j?.38:.07),layer,0xffffff)
        mark.position.x=x*.254;mark.position.y=y*.254;mark.renderOrder=57
      }
      probes73++
    }
  }
  for(const [,,s,x,y] of row.meter?[]:row.ends){
    const pad=add(new T.RingGeometry(.21*mag,.37*mag,20),s,0xffffff)
    pad.position.x=x*.254;pad.position.y=y*.254;pad.renderOrder=54
  }
  focus(row.meter?[]:indices,layer)
  const start=performance.now()
  function step(now){
    const amount=still()||!play?1:Math.min(1,Math.max(0,(now-start-450)/Math.min(3900,Math.max(800,count*138))))
    shown72=Math.min(count,1+Math.floor(amount*count))
    for(let i=0;i<count;i++)root.children[i].visible=i<shown72
    draw()
    if(shown72<count)frame72=requestAnimationFrame(step)
  }
  step(start)
 }
 function highlight(indices,pin=false,targets=[]){
  anchors.clear()
  for(const [ref,ids,layer] of targets){
   const bounds=new T.Box3()
   for(const id of ids)if(meshData[id])bounds.expandByObject(meshData[id])
   if(!bounds.isEmpty())anchors.set(ref,{center:bounds.getCenter(new T.Vector3()),sign:layer===2?-1:1})
  }
  clear72()
  if(ghost){group.remove(ghost);ghost=null}
  if(pin&&indices.length===1&&meshData[indices[0]]){
    ghost=new T.Mesh(meshData[indices[0]].geometry,ink);ghost.renderOrder=50;group.add(ghost)
  }
  const chosen=new Set(indices)
  highlighted=chosen.size
  meshData.forEach((mesh,i)=>{
   const on=chosen.has(i)
   mesh.material.emissive.setHex(on?(pin?0x00eaff:0xff8a0a):0)
   mesh.material.emissiveIntensity=on?(pin?1.4:.39):0
   if(!mesh.userData.orig)mesh.userData.orig=mesh.material.color.clone()
   mesh.material.color.copy(mesh.userData.orig).multiplyScalar(!highlighted||on?1:.42)
  })
  draw()
 }
 return {reset,highlight,focus,display71,trace72,snapshot:()=>({real:true,mode,shown72,probes73,skins:coat?.sides||0,detail,travel:!!flying,distance:camera.position.distanceTo(ctl.target),highlighted,meshes:meshes.length,size:size.toArray()}),dispose(){
   stop();ro.disconnect();renderer.domElement.removeEventListener('webglcontextlost',lost);ctl.dispose()
   clear72();coat?.dispose();ink.dispose()
   for(const m of meshData){m.material.dispose();m.geometry.dispose()}
   renderer.dispose();renderer.forceContextLoss()
 }}
}

// Live Pro export uses a common origin, XY in 10 mil for the artwork, mm for STEP.
function boardIndex71(bounds,box){
 const limits=[box.x,box.y,box.x+box.width,box.y+box.height].map(v=>v*.254)
 const ok=bounds.map((b,i)=>b&&b[5]-b[2]>.12&&b[5]-b[2]<6&&
    [0,1,3,4].every((j,k)=>Math.abs(b[j]-limits[k])<.13)?i:-1).filter(i=>i>=0)
 return ok.length===1?ok[0]:-1
}
function coat71(data,box,parts,group,renderer){
 if(!data||!box||data.std||data.warning||!data.layers)return null
 const bounds=parts.map(m=>{m.geometry.computeBoundingBox();const b=m.geometry.boundingBox;return [...b.min.toArray(),...b.max.toArray()]})
 const index=boardIndex71(bounds,box)
 if(index<0)return null
 const [x,y,z,r,t,h]=bounds[index],g=parts[index].geometry,xyz=g.attributes.position,tri=g.index.array
 const uv=new Float32Array(xyz.count*2)
 for(let j=0;j<xyz.count;j++){
   uv[2*j]=(xyz.getX(j)/.254-box.x)/box.width
   uv[2*j+1]=(xyz.getY(j)/.254-box.y)/box.height
 }
 const overlays=[]
 for(const side of [1,2]){
   if(!(data.layers[side]?.length||data.layers[side+2]?.length))continue
   const plane=side===1?h:z,ids=[]
   for(let j=0;j<tri.length;j+=3){
     const a=tri[j],b=tri[j+1],c=tri[j+2]
     if(Math.abs(xyz.getZ(a)-plane)<.002&&Math.abs(xyz.getZ(b)-plane)<.002&&Math.abs(xyz.getZ(c)-plane)<.002)ids.push(a,b,c)
   }
   if(ids.length<3)continue
   const geom=new T.BufferGeometry()
   geom.setAttribute('position',xyz);geom.setAttribute('uv',new T.BufferAttribute(uv,2))
   geom.setIndex(ids)
   const tex=surface(data,box,side,Math.min(4096,renderer.capabilities.maxTextureSize),true)
   const mat=new T.MeshBasicMaterial({map:tex,side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1})
   const skin=new T.Mesh(geom,mat)
   skin.position.z=side===1?.004:-.004
   group.add(skin);overlays.push(skin)
 }
 if(!overlays.length)return null
 return {index,sides:overlays.length,shade(v){for(const o of overlays)o.material.color.setScalar(v)},show(mode){
   overlays.forEach(o=>o.visible=mode!==0)
   parts.forEach((m,i)=>{
     if(i===index)return
     const fade=mode===2
     m.material.transparent=fade;m.material.opacity=fade?.17:1
     m.material.depthWrite=!fade;m.material.needsUpdate=true
   })
 },dispose(){
   for(const o of overlays){o.geometry.dispose();o.material.map.dispose();o.material.dispose()}
 }}
}
