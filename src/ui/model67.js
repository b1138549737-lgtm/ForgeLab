async function decodeStep67(wasm,blob){
 window.state67='busy'
 try{
  function encode(data){
    const bytes=new Uint8Array(data.buffer)
    let s=''
    for(let i=0;i<bytes.length;i+=8192)s+=String.fromCharCode(...bytes.subarray(i,i+8192))
    return btoa(s)
  }
  const bytes=s=>Uint8Array.from(atob(s),a=>a.charCodeAt(0))
  const oc=await window.reader67({wasmBinary:bytes(wasm)})
  const body=await new Response(new Blob([bytes(blob)]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
  const result=oc.ReadStepFile(new Uint8Array(body),null)
  if(!result.success||!result.meshes.length||result.meshes.length>5000)throw Error()
  let faces=0,positions=0
  const meshes=result.meshes.map(m=>{
    faces+=m.index.array.length/3;positions+=m.attributes.position.array.length
    if(faces>700000||positions>2800000)throw Error()
    return {points:encode(new Float32Array(m.attributes.position.array)),indices:encode(new Uint32Array(m.index.array)),color:m.color}
  })
  const nodes=[]
  function visit(node,depth){
    if(!node||depth>30||nodes.length>10000)return
    const name=String(node.name||'').split('~')[0].trim()
    const indices=[...(node.meshes||[])]
    for(const child of node.children||[])indices.push(...(visit(child,depth+1)||[]))
    if(/^[A-Za-z][A-Za-z0-9_.+-]*[0-9]$/.test(name)&&indices.length)nodes.push([name,indices])
    return indices
  }
  visit(result.root,0)
  window.model67=JSON.stringify({meshes,faces,nodes})
  window.state67='ready'
 }catch{window.state67='failed'}
}
// VIEW67
let job67=null
function hasModel95(){
 return !!m.ev?.fingerprint57&&geometry68?.fp===m.ev.fingerprint57&&geometry68.id===m.id
}
async function real67(){
 if(job67||!scene66||!$('load67'))return
 const ticket=sceneTicket66,fp=m.ev?.fingerprint57,job=new AbortController()
 job67=job
 const busy=$('modelLabel66'),button=$('load67')
 const valid=()=>job===job67&&ticket===sceneTicket66&&fp===m.ev?.fingerprint57
 button.disabled=true;busy.textContent=hasModel95()?'正在显示已加载模型':'正在从嘉立创 EDA 读取器件模型，请保持 PCB 页打开'
 try{
  const cached=hasModel95()
  const raw=cached?{}:await host.step67(fp)
  if(!valid())return
  if(raw.error){busy.textContent=raw.error;return}
  const result=cached?geometry68.result:JSON.parse(raw.result)
  const bytes=s=>Uint8Array.from(atob(s),a=>a.charCodeAt(0)).buffer
  if(!cached)for(const mesh of result.meshes){
    mesh.points=new Float32Array(bytes(mesh.points));mesh.indices=new Uint32Array(bytes(mesh.indices))
  }
  geometry68={id:m.id,fp,result}
  const box=$('scene66'),old=scene66,previous=box.querySelector('canvas')
  scene66=window.ForgeScene66.real(box,result.meshes,layer,()=>{if(ticket===sceneTicket66)close3D66()},still66,b,$('svg').querySelector('path')?.getBBox())
  old.dispose();previous?.remove()
  busy.textContent='专业版 STEP · '+result.meshes.length+' 个网格 · '+result.faces.toLocaleString()+' 个三角面'
  const layers=scene66.snapshot().skins
  if(!globalThis.pcb110){
  $('steps66').innerHTML='<div class="row66">'+btn('重置视角','scene66.reset()')+btn('装配示意','open3D66(true)')+btn('返回 2D','close3D66()','blue')+'</div><small>库模型可能缺件 · 没有验证每个器件的实物尺寸和装配间隙</small>'
  if(layers){
    const tools=document.createElement('div');tools.id='skin71'
    for(const [mode,label] of ['原模型','线路与丝印','透视器件'].entries()){
      const button=document.createElement('button')
      button.textContent=label
      button.setAttribute('aria-pressed',String(mode===1))
      button.onclick=()=>{
        scene66.display71(mode)
        for(const item of tools.children)item.setAttribute('aria-pressed',String(item===button))
      }
      tools.append(button)
    }
    $('steps66').append(tools)
  }
  }
  const names=new Map()
  for(const [key,indices] of result.nodes){
    if(!lookup64(key))continue
    const id=key.toUpperCase()
    names.set(id,names.has(id)?null:indices)
  }
  const refs=[...names.keys()].filter(key=>names.get(key)?.length).sort((a,b)=>a.localeCompare(b,'en',{numeric:true}))
  const zoomIn=()=>{if(coach68?.meter){show73();return}if(picker.value)select(true);else toast('先选择位号')}
  if(globalThis.pcb110)pcb110.model($('steps66'),{refs,layers:!!layers,zoom:zoomIn,reset:()=>scene66.reset(),
    sketch:()=>open3D66(true),close:close3D66,display:i=>scene66.display71(i)})
  const picker=globalThis.pcb110?$('stepRefs67'):document.createElement('select')
  if(!globalThis.pcb110){
  picker.id='stepRefs67';picker.setAttribute('aria-label','定位真实 STEP 器件')
  picker.add(new Option('全部 · '+refs.length+' 个位号',''))
  for(const key of refs)picker.add(new Option(key,key))
  }
  const select=(closeUp=false)=>{
    const key=picker.value,indices=names.get(key)||[]
    if(coach68?.meter){coach68.meter=null;coachPage68(coach68.i)}
    if(coach68?.path){coach68.path=null;coachPage68(coach68.i)}
    const hit=lookup64(key)
    if(batch104){batch104=null;draw(false);assist90()}
    scene66.highlight(indices,false,hit?[[key,indices,side66(hit)||layer]]:[])
    if(hit){
      if(part?.ref!==hit.ref){infoAI66='';part=hit;hideCoach68();layer=side66(hit)||layer;mirror=layer===2;draw();center()}
      scene66.focus(indices,side66(hit)||layer,false,closeUp===true)
      if(coach68&&hit.ref===coach68.p.ref){
        coach68.map=contacts69(hit,indices,result.meshes)
        coach68.pin='';pins69()
      }
    }else{scene66.reset();hideCoach68()}
    busy.textContent=key?'工程模型  /  '+key+' · '+lookup64(key).side:'专业版 STEP · '+result.meshes.length+' 个网格 · '+result.faces.toLocaleString()+' 个三角面'
  }
  scene66.batch104=refs=>{
    const hits=refs.map(r=>[r,names.get(r.toUpperCase()),layer]).filter(x=>x[1]?.length)
    if(hits.length!==refs.length)return false
    picker.value=''
    const indices=hits.flatMap(x=>x[1])
    scene66.highlight(indices,false,hits)
    scene66.focus(indices,layer)
    return true
  }
  scene66.focus73=(ref,side)=>scene66.focus(names.get(ref)||[],side||layer)
  scene66.net72=(row,refs,play,side=layer)=>scene66.trace72(row,refs.flatMap(ref=>names.get(ref)||[]),side,play)
  picker.onchange=select
  if(!globalThis.pcb110){
  const zoom=document.createElement('button')
  zoom.textContent='局部放大';zoom.onclick=zoomIn
  $('steps66').querySelector('.row66').prepend(zoom)
  $('steps66').querySelector('small').textContent='已加载工程模型'+' · '+refs.length+' 个位号可定位 · '+(layers?'工程图层增强色':'未匹配板面，查看 2D 线路')
  $('steps66').querySelector('.row66').prepend(picker)
  }
  if(batch104)locateGroup104()
  else if(part&&refs.includes(part.ref.toUpperCase())){picker.value=part.ref.toUpperCase();select()}
  else if(part)busy.textContent=part.ref+' 无唯一模型，请返回 2D 核对焊盘'
 }catch(e){if(valid())busy.textContent='无法解析 STEP，保留示意图。请检查模型大小和桌面专业版。'}
 finally{if(job67===job)job67=null;button.disabled=false}
}
