// Render only numeric geometry extracted from JLCEDA. No imported HTML.
function mount59(card,ev,plan,store,save,step){
 const board=ev.view59
 if(!board)return
 const root=el('section','','mount59'),actions=el('div','','actions59'),info=el('div',''),keys=el('div','','actions59')
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg')
 const button=(host,text,cb)=>{const b=el('button',text);b.type='button';b.onclick=cb;host.append(b);return b}
 const node=(parent,name,attrs={})=>{
   const n=document.createElementNS(svg.namespaceURI,name)
   for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v)
   parent.append(n);return n
 }
 const side=plan&&store?.digest===ev.fingerprint57?store.side:''
 let choice=plan?.branches[side],focus='',face=2
 const title=el('strong',plan?'从底面看，主控所在板在另一块板的哪一侧？':'嘉立创 PCB · 焊盘与丝印')
 root.append(title,actions,info,keys,svg)
 const caption=el('p','')
 root.append(caption,el('small','仅供定位 · 板底水平翻转。'+(choice?'数字为 PCB 焊盘号，箭头指向所选方案的 +5V 焊盘，不代表器件一脚。':'')+'请与器件手册和实物标记交叉核对。'))
 if(board.warning)root.append(el('p',board.warning,'gap46'))
 card.prepend(root)
 if(plan){
   if(!globalThis.commands110)for(const name of ['左','右','']){
     const btn=button(actions,name?'主控在'+name+'侧':'待确认',()=>save(name))
     btn.dataset.side=name;btn.setAttribute('aria-pressed',String(side===name))
   }
   info.append(el('p','两组不能混装。全部装上 0 Ω 跳线会将 +5V 和 GND 相连。确认前暂停焊接与上电。','gap46'))
   if(choice){
     const omit=plan.branches[side==='左'?'右':'左'].refs
     info.append(el('b','每板选装 '+choice.refs.join('、')+'　·　另一组留空 '+omit.join('、')),
       el('p','两板一组 · 0 Ω 每板 '+choice.refs.length+' 颗，共 '+2*choice.refs.length+' 颗。灯珠 '+plan.leds.join('、')+' 相对丝印'+(choice.rotate?'旋转 180°':'保持原方向')+'。依据 '+choice.source))
     if(step===3){
       const list=el('details','');list.open=true
       list.append(el('summary','按本次选择查看单板清单 · 仅调整跳线，其他组仍是设计数量'))
       ev.lines.forEach((line,i)=>list.append(el('p',i===plan.group?line.split(' · 表列')[0]+' · 本次 '+choice.refs.length+' 颗 · '+choice.refs.join('、'):line)))
       info.append(list)
     }
   }else info.append(el('p','请先与作者底面照片对照。未选位置时不计算跳线数量。'))
 }
 const draw=()=>{
   svg.replaceChildren()
   const mirror=face===2?-1:1
   const g=node(svg,'g',{transform:'scale('+mirror+' -1)'})
   const edge=node(g,'path',{d:board.border,fill:board.warning?'none':'#0d413f',stroke:'#79c6b3','stroke-width':.6})
   let {x,y,width:w,height:h}=edge.getBBox()
   for(const layer of [face,face+2,12]){
     const color=layer===face?'#23605a':layer===12?'#081c28':'#b8d4cb'
     const paths=new Map()
     for(const [size,d] of board.layers[layer]||[]){
       if(size<0)node(g,'path',{d,fill:color,'fill-rule':'evenodd'})
       else paths.set(size,(paths.get(size)||'')+d)
     }
     for(const [size,d] of paths)node(g,'path',{d,stroke:color,fill:'none','stroke-width':Math.max(.1,size)})
   }
   const labels=[]
   for(const [ref,pads] of Object.entries(board.pads)){
     const on=choice?.refs.includes(ref),lamp=plan?.leds.includes(ref),skip=choice&&!on&&board.circuit.routes[ref]
     const shown=pads.filter(p=>p[1]===face||p[1]===12)
     if(!shown.length)continue
     const cx=shown.reduce((s,p)=>s+p[2],0)/shown.length,cy=shown.reduce((s,p)=>s+p[3],0)/shown.length
     const group=node(g,'g',{'data-ref':ref,cursor:'pointer'})
     group.onclick=()=>locate(ref)
     for(const [pin,,u,v,kind,pw,ph,angle] of shown){
       const attrs={fill:on?'#ffce51':skip?'#684554':lamp?'#59dfde':ref===focus?'#fff':'#b6a77f',transform:'translate('+u+' '+v+') rotate('+angle+')'}
       if(kind==='ELLIPSE')node(group,'ellipse',{...attrs,rx:pw/2,ry:ph/2})
       else node(group,'rect',{...attrs,x:-pw/2,y:-ph/2,width:pw,height:ph,rx:kind==='OVAL'?Math.min(pw,ph)/2:0})
       if(lamp&&choice&&pin===choice.pads['+5V']){
         const sign=u>cx?1:-1
         node(group,'path',{d:'M '+(u+sign*11)+' '+v+' h '+(-sign*7)+' m '+(sign*2)+' -2 l '+(-sign*2)+' 2 l '+(sign*2)+' 2',stroke:'#ffed72','stroke-width':1,fill:'none','data-rail':pin})
       }
       if(ref===focus&&lamp)labels.push([u,v,pin,2.2,'#052934'])
     }
     if(ref===focus||on||lamp&&choice){
       const radius=Math.max(...shown.map(p=>Math.hypot(p[2]-cx,p[3]-cy)+Math.max(p[5],p[6])/2))+1
       node(group,'circle',{cx,cy,r:radius,fill:'none',stroke:ref===focus?'white':on?'#ffce51':'#50dadb','stroke-width':.72})
       labels.push([cx,cy+radius+2.4,ref,3.5,'white'])
       if(ref===focus){w=h=Math.max(48,radius*3.6);x=cx-w/2;y=cy-h/2}
     }
   }
   for(const [u,v,label,size,color] of labels)node(svg,'text',{x:mirror*u,y:-v,'font-size':size,fill:color,'text-anchor':'middle','font-weight':700,'pointer-events':'none'}).textContent=label
   svg.setAttribute('viewBox',[(mirror<0?-x-w:x)-5,-y-h-5,w+10,h+10].join(' '))
   caption.textContent=(face===2?'底面':'顶面')+' · '+(focus||'全板')+(choice?'　黄色选装 / 暗红留空 / 青色灯珠　·　灯珠焊盘 '+choice.pads['+5V']+' 对应 +5V，'+choice.pads.GND+' 对应 GND':'')
 }
 function locate(ref){
   if(!board.pads[ref])return
   focus=ref;face=ev.links57.find(p=>p.ref===ref)?.side==='顶面'?1:2;draw()
 }
 if(globalThis.commands110)commands110.board(plan?actions:null,keys,{side,save,refs:choice?[...choice.refs,...plan.leds]:[],locate,
   reset:()=>{focus='';face=2;draw()},flip:()=>{focus='';face=3-face;draw()}})
 else{
 button(keys,'全板',()=>{focus='';face=2;draw()})
 button(keys,'翻面',()=>{focus='';face=3-face;draw()})
 if(choice)for(const ref of [...choice.refs,...plan.leds])button(keys,ref,()=>locate(ref))
 }
 svg.setAttribute('aria-label','真实 PCB 焊盘定位')
 draw()
 return locate
}
