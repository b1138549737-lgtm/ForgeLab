// Simulation only. A network name or model reply never sets a voltage target.
function diagnosis74(q){return /排查|输出不正常|万用表|供电结构|没有输出|无输出|测点|模拟读数/.test(q)}
function plan74(data,ref){
 const rail=data?.rails74?.find(r=>r.ic===ref)
 if(!rail||rail.points.length!==2)return null
 return {rail,t:rail,points:rail.points.map((p,j)=>({...p,net:j?'输出':'输入'})),values:[]}
}
function judge74(values,s){
 const [a,v]=values
 if(values.some(n=>!Number.isFinite(n)||n<0||n>30))return '暂停，核对极性、单位和表档。仅演示 0 至 30 V 直流。'
 if(a==null)return ''
 if(a<.1)return '输入接近零。先核对地参考、输入接口与上游来源，暂不判断稳压器。'
 if(v==null)return ''
 const k=s.rail.kind
 if(v<.1)return '输出接近零。断电外观复核输出支路、器件方向和负载，不能据此判定芯片损坏。'
 if(s.rail.target&&Math.abs(v-s.rail.target)>s.rail.target*.1)return '输出与网络名提示的 '+s.rail.target+' V 差异较大。先核对板版与目标值，再检查'+(k==='升压'?'启动条件、整流和负载。':k==='降压'?'使能、反馈和负载。':'输入余量、型号和负载。')
 if(k==='升压'&&v<=a)return '未观察到升压。核对启动条件、电感、整流支路及负载。'
 if(k!=='升压'&&v>=a)return '未观察到降压。先核对测点、输入余量及旁路情况，暂停后续操作。'
 return '变化方向符合'+k+'候选。还需对照作者目标、电源余量和负载条件，不能据此判定输出合格。'
}
function review74(c,s){
 const [a,v]=s.values
 host.ask((m.materials[0]?.name||'当前板')+' 的 '+c.p.ref+' 电压排查。模拟输入='+a+'V'+(v==null?'':'，输出='+v+'V')+'。请比较本轮读数和网络名的电压线索，说明差异与待核项。')
}
function restore74(s,q){
 const m=q.match(/模拟输入=(-?\d+(?:\.\d+)?)V(?:，输出=(-?\d+(?:\.\d+)?)V)?。/)
 if(!m)return
 const a=read73(m[1]),v=read73(m[2])
 if(a!==null)s.values.push(a)
 if(a!==null&&v!==null&&!judge74(s.values,s))s.values.push(v)
 s.review=true
}
function photo74(s){
 const form=$('meterForm73')
 if(!form)return
 const line=document.createElement('div')
 line.className='photo74'
 if(globalThis.pcb110)pcb110.photo(line)
 else line.innerHTML='<label>＋ 读表照片<input type="file" accept="image/jpeg,image/png,image/webp" hidden></label><img hidden alt="待发送照片"><button type="button" hidden>发送此图给 DeepSeek</button><small role="status"></small>'
 form.after(line)
 const reveal=()=>requestAnimationFrame(()=>{
   if(line.isConnected)line.scrollIntoView({block:'nearest'})
 })
 const [file,img,send,msg]=[line.querySelector('input'),line.children[1],line.children[2],line.children[3]]
 let rev=0
 const current=id=>line.isConnected&&coach68?.meter===s&&rev===id
 file.onchange=async()=>{
  const id=++rev,f=file.files[0]
  send.hidden=img.hidden=true
  if(!f||f.size>10000000||!/^image\/(jpeg|png|webp)$/.test(f.type)){msg.textContent='请选小于 10 MB 的表盘截图';return}
  try{
   const raw=await createImageBitmap(f)
   if(!current(id)){raw.close();return}
   const canvas=document.createElement('canvas'),scale=Math.min(1,1100/Math.max(raw.width,raw.height))
   canvas.width=raw.width*scale;canvas.height=raw.height*scale
   canvas.getContext('2d').drawImage(raw,0,0,canvas.width,canvas.height);raw.close()
   img.onload=reveal
   img.src=canvas.toDataURL('image/jpeg',.9)
   send.hidden=img.hidden=false;send.disabled=false
   msg.textContent='将发送整张预览图。请先自行裁掉人脸和私人信息，保留直流标识、负号和单位。'
  }catch{msg.textContent='无法读取，请换用表盘截图。'}
 }
 send.onclick=async()=>{
  const id=rev
  if(!current(id)||send.hidden||send.disabled)return
  send.disabled=true;msg.textContent='正在读取表盘…'
  try{
   const r=await host.meter74(m.ev.fingerprint57,img.src)
   if(!current(id))return
   msg.textContent=r.error||'候选 '+r.candidate+' · 请核对单位与小数点'
   if(r.candidate&&read73(r.candidate)!==null){
    const fill=()=>{
     if(!current(id))return
     $('volts73').value=r.candidate
     $('volts73').focus()
     form.scrollIntoView({block:'nearest'})
    }
    if(globalThis.pcb110){
      const button=document.createElement('span')
      msg.append(button)
      pcb110.candidate(button,fill)
    }else{
      const use=document.createElement('button')
      use.textContent='填入，待确认';use.type='button';use.onclick=fill
      msg.append(use)
    }
   }
  }catch{if(current(id))msg.textContent='识读失败，请手动输入。'}
  finally{if(current(id)){send.disabled=false;reveal()}}
 }
}

function flat74(red,black,face){
 const root=$('svg')
 if(!root||!b)return
 halt66()
 layer=face;mirror=layer===2;draw()
 $('modelLabel66').textContent='二维测点 · '+red[0]+'.'+red[1]+' / '+black[0]+'.'+black[1]
 const g=root.querySelector('g')
 if(!g)return
 for(const [j,[,,l,x,y]] of [red,black].entries()){
   svg('circle',{cx:x,cy:y,r:2.3,fill:j?'#132034':'#ed1648',stroke:'white','stroke-width':.5,'data-probe74':j},g)
   svg('path',{d:'M'+(x-1.2)+' '+y+'h2.4'+(j?'':'m-1.2 -1.2v2.4'),stroke:'white','stroke-width':.5},g)
 }
 const a=root.clientWidth/Math.max(root.clientHeight,1)
 const h=Math.max(25,Math.abs(red[4]-black[4])+16,(Math.abs(red[3]-black[3])+16)/Math.max(.2,a))
 viewport([(mirror?-1:1)*(red[3]+black[3])/2-h*a/2,(b.std?1:-1)*(red[4]+black[4])/2-h/2,h*a,h])
}
