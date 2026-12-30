// The wizard owns verification. This view never advances it or sends data.
;window.guide63=(()=>{
 const titles=['项目概览','工程核对','制板准备','物料采购','焊接装配','程序烧录','功能验收']
 const icons=['M3 5h7l2 3h9v12H3Z','M4 4h16v16H4z M8 8h8v8H8z M2 9h2m16 6h2','M2 8l10-5 10 5-10 5z M3 13l9 5 9-5M3 17l9 5 9-5','M3 4h3l3 12h10l2-8H7M10 20h1m6 0h1','M4 20l5-2 12-12-4-4L5 14z M12 7l5 5','M12 2v13m-5-5 5 5 5-5M4 15v6h16v-6','M21 12a9 9 0 1 1-9-9M8 11l4 4 9-10']
 let collapsed=false
 try{collapsed=localStorage.getItem('forge.rail63')==='1'}catch{}
 const prefs=new WeakMap()
 function mount(body,rail,btn,tools,open,details,connect,board,foot){
   window.guide63.actions={details,connect,open}
   const root=rail.parentNode
   if(globalThis.commands110){
     function draw(){
       root.classList.toggle('folded63',collapsed)
       commands110.rail(rail,{titles,icons,pos,verified,collapsed,go:goStep,toggle:()=>{
         collapsed=!collapsed;draw();try{localStorage.setItem('forge.rail63',collapsed?'1':'0')}catch{}
       }})
     }
     draw()
   }else{
   const toggle=btn('',()=>{collapsed=!collapsed;layout();try{localStorage.setItem('forge.rail63',collapsed?'1':'0')}catch{}},'fold63')
   function layout(){
     root.classList.toggle('folded63',collapsed)
     toggle.textContent=collapsed?'»':'«'
     toggle.title=collapsed?'展开向导':'收起向导'
     toggle.setAttribute('aria-label',toggle.title)
     toggle.setAttribute('aria-expanded',String(!collapsed))
   }
   rail.querySelectorAll('button').forEach((node,k)=>{
     const svg=document.createElementNS('http://www.w3.org/2000/svg','svg')
     const path=document.createElementNS(svg.namespaceURI,'path')
     svg.setAttribute('viewBox','0 0 24 24');path.setAttribute('d',icons[k]);svg.append(path)
     node.title=titles[k]+(k<verified?' · 已确认':k===verified?' · 当前待办':' · 预习')
     node.setAttribute('aria-label',node.title)
     node.replaceChildren(svg,el('b',titles[k]),el('i',k<verified?'✓':k===verified?'●':''))
   })
   rail.prepend(toggle);layout()
   }
   const panel=el('section','','guide63'),head=el('div','','line63'),row=el('div','','line63')
   const ev=cart.material46?.evidence,links=ev?.links57||[]
   const source=proof55(data,publicTag,linkedBoard,cart,pos,verified,localDocs())
   const files=data.firmware?.entries||[]
   const label=data.title?.split(' - 立创')[0]||'当前项目'
   const refs=board?.points||[],parts=links.length?links:refs
   const summary=el('div','','summary63')
   function focus(node){
     if(!node)return
     for(let e=node;e;e=e.parentElement)if(e.tagName==='DETAILS')e.open=true
     node.scrollIntoView({block:'center',behavior:'instant'})
   }
   function more(){if(tools.isConnected){tools.open=true;focus(tools)}else focus(body.querySelector('.evidenceCard'))}
   function supply(){const pick=$('pick47')||body.querySelector('.kit46');if(pick)focus(pick);else $('plus').click()}
   const eda=()=>{const live=$('scan63');if(live){focus(live);live.click()}else connect()}
   const state=prefs.get(cart)||{auto:true};prefs.set(cart,state)
   const geo=ev?.view59
   const hasPlan=!!body.querySelector('#lesson45 .mount59')
   if(hasPlan){
     const existing=body.querySelector('#lesson45 .mount59')
     const plan=el('details','','plan63')
     plan.append(el('summary','查看装配选择与定位图'))
     existing.before(plan);plan.append(existing)
     plan.open=state.auto&&pos===4
     plan.ontoggle=()=>{if(plan.isConnected&&!plan.open)state.auto=false}
   }
   const drawer=el('section','','drawer63'),ask=txt=>{drawer.hidden=true;liveButton110(pin).textContent='查看 PCB';window.coach44.open(txt)}
   const pin=btn('查看 PCB',()=>display(drawer.hidden))
   const closeForChat=()=>{drawer.hidden=true;liveButton110(pin).textContent='查看 PCB'}
   panel.addEventListener('click',event=>{
     if(event.target.closest('button')&&$('qa').open)closeForChat()
   })
   function display(on){
     if(!on){state.auto=false;drawer.hidden=true;liveButton110(pin).textContent='查看 PCB';return}
     if(hasPlan){
       const plan=body.querySelector('.plan63')
       plan.open=true;focus(plan);return
     }
     if(!geo){connect();return}
     if($('qa').open)$('qa').close()
     drawer.hidden=false;liveButton110(pin).textContent='收起 PCB'
     if(!drawer.locate){
       drawer.locate=mount59(drawer,ev,null,null,()=>{},pos)
       const queryNode=btn('询问选中位号',()=>{},'primary'),query=liveButton110(queryNode)
       query.disabled=true
       drawer.querySelector('svg').addEventListener('click',event=>{
         const ref=event.target.closest('[data-ref]')?.dataset.ref
         if(ref)enable(ref)
       })
       function enable(ref){
         const a=links.find(item=>item.ref===ref)
         if(!a)return
         query.textContent='询问 '+ref;query.disabled=false
         query.onclick=()=>ask(('核对 '+ref+' · '+a.side+'。'+a.label+'。装配前还需要确认什么？').slice(0,400))
       }
       drawer.append(queryNode)
       const locate=drawer.locate
       drawer.locate=ref=>{locate(ref);enable(ref)}
       drawer.querySelectorAll('.mount59 button').forEach(button=>button.addEventListener('click',()=>{
         query.disabled=true;query.textContent='询问选中位号'
       }))
       drawer.prepend(btn('收起 ×',()=>display(false),'shut63'))
     }
   }
   drawer.hidden=true
   head.append(el('strong',titles[pos],'grow'),btn('问复刻助手',()=>ask(''),'primary'),pin)
   const meter=el('div','','segments63')
   titles.forEach((title,k)=>{let n=el('i','',k===pos?'now':k<verified?'past':'');n.title=title;meter.append(n)})
   const completion=el('div','','line63')
   const sourceButton=btn('核对条件与进度',()=>{if(tools.isConnected)tools.open=true;focus(foot)})
   completion.append(sourceButton)
   if(pos<6)completion.append(btn('预习下一步 →',()=>goStep(pos+1)))
   const detail=(title,value)=>{const item=el('div','');item.append(el('small',title),el('b',String(value)));summary.append(item)}
   const list=el('div','','lookup63')
   const actions=(...entries)=>entries.forEach(([name,cb])=>row.append(btn(name,cb)))
   const mark=()=>focus(body.querySelector('.stepNote')||foot)
   const activePCB=()=>{if(geo)display(true);else connect()}
   if(pos===0){
     detail('目标项目',label);detail('设计入口',data.coverage?.boards?.length||'需核对')
     actions(['核对作者原页',open],['预览 AI 教程',()=>$('make45')?$('make45').click():more()])
   }else if(pos===1){
     detail('工程范围',ev?.head||source.name);detail('板图定位',geo?'焊盘图已读':board?'关联板图':'缺少几何数据')
     actions(['读取已打开的嘉立创 EDA',eda],['补充工程或 BOM',supply],['打开设计图',open])
   }else if(pos===2){
     detail('制板包',source.items[1][1]);detail('核对内容','板框 · 钻孔 · 层数')
     actions(['核对并导出文件',more],['检查板图',activePCB],['记录工艺',mark])
   }else if(pos===3||pos===4){
     detail('工程位号',parts.length||'待补');detail('物料组',ev?.groups61?.length||board?.lines?.length||source.items[2][1])
     detail('资料疑点',ev?.issues?.length||'仍需核实')
     const unlisted=links.filter(x=>x.issue?.includes('表内未找到'))
     if(unlisted.length)list.append(el('p','仅 PCB 出现 '+unlisted.length+' 个位号。先核对选装和测试点，不自动加购。'))
     actions(['补充工程或 BOM',supply],[pos===3?'选配与采购明细':'打开焊接教练',pos===3?details:connect])
     if(parts.length&&globalThis.commands110){
       const refs=el('div','');refs.style.display='contents';list.append(refs)
       commands110.find(refs,{parts,unlisted,title:titles[pos],ask,
         known:name=>geo&&Object.hasOwn(geo.pads,name)&&geo.pads[name].length,
         locate:name=>{display(true);if(hasPlan)$('lesson45')?.locate59?.(name);else{drawer.locate(name);focus(drawer)}}})
     }else if(parts.length){
       const input=el('input',''),out=el('div','','refs63')
       input.placeholder='搜索位号、封装或型号';input.setAttribute('aria-label',input.placeholder)
       let gaps=false
       const redraw=()=>{
         out.replaceChildren()
         const query=input.value.toLowerCase().trim()
         const results=(gaps?unlisted:parts).filter(a=>[a.ref,a.label,a.bom,a.issue].join(' ').toLowerCase().includes(query))
         if(!results.length)out.append(el('small','没有匹配项，检查板卡与版本。'))
         for(const a of results.slice(0,40)){
           const name=String(a.ref),line=el('div','','line63')
           const info=[a.side,a.label||a.bom,a.issue].filter(Boolean).join(' · ')
           const canLocate=geo&&Object.hasOwn(geo.pads,name)&&geo.pads[name].length
           line.append(el('b',name),el('small',info,'grow'))
           if(canLocate)line.append(btn('定位',()=>{display(true);if(hasPlan){$('lesson45')?.locate59?.(name)}else{drawer.locate(name);focus(drawer)}}))
           line.append(btn('询问',()=>ask('当前步骤为'+titles[pos]+'。请核对 '+name+'，'+info.slice(0,125)+'。依据是什么？还需要哪些资料？')))
           out.append(line)
         }
         if(results.length>40)out.append(el('small','仅显示前 40 项，输入位号缩小范围。'))
       }
       if(unlisted.length){
         const filter=btn('只看未匹配',()=>{gaps=!gaps;filter.textContent=gaps?'显示全部':'只看未匹配';input.value='';redraw()})
         list.append(filter)
       }
       input.oninput=redraw;redraw();list.append(input,out)
     }
   }else if(pos===5){
     detail('程序资料',source.items[3][1]);detail('烧录前','核对主控 · 版本 · 下载器')
     for(const a of files.slice(0,6))list.append(el('div',a.name||'未命名候选'))
     actions(['核对程序与工具',more],['记录烧录结果',mark])
     if(!$('espEntry').hidden&&/ESP32/i.test(label+' '+source.name))actions(['ESP 串口与备份',()=>$('espEntry').click()])
   }else{
     detail('核对顺序','预期现象 → 实际观察 → 差异');detail('已确认步骤',verified+' / 7')
     actions(['记录真实现象',mark],['排查差异',()=>ask('验收时的预期现象和实际表现不同，请先帮我确定需要哪些观察记录。')],['查看复刻记录',()=>focus(body.querySelector('.proof55 details'))])
   }
   panel.append(head,meter,el('p',source.next),summary,row,list,drawer,completion)
   if(!ev&&pos===1)panel.append(el('small','标准版可同时导入 PCB JSON 与 BOM CSV。专业版先打开目标 PCB，再选择工程窗口。'))
   const evidence=el('details','','extra63')
   evidence.append(el('summary','项目资料、教程来源与补件记录'))
   const old=body.querySelector('.proof55')
   if(old)evidence.append(old)
   body.prepend(panel);panel.append(evidence)
   if(data.coverage?.hazard){
     evidence.open=true
   }
   if(!hasPlan&&pos===4&&state.auto&&geo&&!$('qa').open)display(true)
 }
 return {mount}
})()
