// Draw exported objects only. Display order is not a proof of connectivity.
function pathQuestion72(q){
 return (typeof symptom73==='function'&&symptom73(q))||/供电|电源|电压|信号|走线|路径|哪里来|去哪|到哪|升压|反馈|MOSI|SCLK|VCC/i.test(q)
}
function order72(row,seed){
 const lines=row.lines.slice()
 if(!seed||lines.length>350)return row
 let [, ,layer,x,y]=seed
 const sorted=[]
 while(lines.length){
   let best=Infinity,idx=0,flip=false
   for(let i=0;i<lines.length;i++){
     const [s,a,b,u,v]=lines[i]
     const l=Math.hypot(x-a,y-b),r=Math.hypot(x-u,y-v)
     const distance=Math.min(l,r)+(s===layer?0:.01)
     if(distance<best){best=distance;idx=i;flip=r<l}
   }
   const seg=lines.splice(idx,1)[0]
   sorted.push(seg);layer=seg[0];x=seg[flip?1:3];y=seg[flip?2:4]
 }
 return {...row,lines:sorted}
}
function pathStart72(q){
 const c=coach68,data=b?.routes72
 if(!c||!data||!pathQuestion72(q))return false
 if(typeof begin73==='function'&&begin73(c,q))return true
 const list=[]
 for(const [name,row] of Object.entries(data.nets)){
   for(const [r,pin] of row.ends)if(r===c.p.ref)list.push({name,pin})
 }
 if(!list.length)return false
 list.sort((a,b)=>a.pin.localeCompare(b.pin,'en',{numeric:true}))
 const requested=pinRequest69(q)
 let i=list.findIndex(o=>requested?o.pin===requested:o.name.length>=3&&q.toUpperCase().includes(o.name.toUpperCase()))
 if(!requested&&i<0&&/电源|供电|升压|反馈/.test(q))i=list.findIndex(o=>data.boost.some(t=>t.out===o.name))
 if(requested&&i<0){toast('此脚未取得可展示的同网端点');return false}
 if(i<0&&/信号/.test(q))i=list.findIndex(o=>/MOSI|SCLK|SDA|SCL|TX|RX/i.test(o.name))
 if(i<0&&/信号|升压|反馈/.test(q)&&!/电源|供电/.test(q))return false
 if(i<0)i=list.findIndex(o=>data.boost.some(t=>t.out===o.name)||/^(VCC|VDD|VBUS|\+\d+V)$/.test(o.name))
 if(i<0&&/电源|供电/.test(q))return false
 c.path={list,data,q}
 choose72(Math.max(i,0))
 return true
}
function choose72(i){
 const c=coach68,s=c.path,o=s.list[i],nets=s.data.nets
 s.index=i
 const choices=s.data.boost.filter(t=>t.out===o.name)
 const t=choices.length===1?choices[0]:null
 const port=c.p.ref+'.'+o.pin
 const ends=nets[o.name].ends
 const labels=ends.filter(a=>a[0]!==c.p.ref).map(a=>a[0]+'.'+a[1])
 const control=labels.filter(x=>/^U\d+\./.test(x))
 const signal=/^(MOSI|SCLK|SCK|MISO|OLED_CS\d*)$/i.test(o.name)
 const note=signal?'同网器件 '+([ ...control,...labels.filter(x=>!control.includes(x))].slice(0,5).join('、')||'待核')+'。'+(/MOSI/i.test(o.name)?'按 SPI 惯例为主机发出的数据。':/SCL?K/i.test(o.name)?'通常是同步时钟。':'信号作用请查手册。')+'实际方向待核固件。':'仅表示同网，电源来源和实测电压需另核。'
 s.steps=t?[
   [t.vin,'输入与储能',t.ind,[t.ic,t.ind],t.vin+' 接电感 '+t.ind+' 和 '+t.ic+' 的 VIN。先看输入分支。'],
   [t.sw,'开关节点',t.ind,[t.ind,t.ic,t.diode],t.ic+' 的 SW 脚与 '+t.ind+'、'+t.diode+' 同网。开关闭合时电感储能，SW 不是直流输出。'],
   [t.out,'输出至 '+port,t.diode,[t.diode,c.p.ref,t.high],'开关断开时电感经 '+t.diode+' 向输出侧供能。'+t.out+' 是网络名，未实测电压。'],
   [t.fb,'反馈调节',t.high,[t.high,t.low,t.ic],t.high+' 和 '+t.low+' 分压到 '+t.ic+' 的 FB 脚，用来调节输出。此处是反馈支路。']
 ]:[[o.name,port+' 的同网分支',c.p.ref,[...new Set(ends.map(x=>x[0]))],note]]
 show72(t&&/反馈/.test(s.q)?3:0)
}
function show72(i,play=true){
 const c=coach68,s=c?.path
 if(!s||!s.steps[i])return
 s.page=i
 const [net,title,seed,refs,note]=s.steps[i],row=s.data.nets[net],sel=s.list[s.index]
 const name=n=>n.startsWith('$')?'内部网':n
 const live=!!scene66?.snapshot?.().skins
 const drawable=live&&row.lines.length+row.areas.length>0&&row.lines.length+row.areas.length<1000
 const head=(s.steps.length>1?'升压路径':c.p.ref)+' · '+(net.startsWith('$')?title:name(net))
 const supply=s.list.filter(x=>/^(?:VCC|VDD|VBUS|VUSB|VSYS|\+?\d+(?:\.\d+)?V)$/i.test(x.name))
 const nodes=row.ends.map(([r,n])=>r+'.'+n).join('　')
 const box=$('coach68')
 if(globalThis.pcb110)pcb110.route(box,{title,list:s.list,index:s.index,supply,drawable,note,head,count:row.ends.length,
   nodes,desc:c.desc,i,total:s.steps.length,choose:choose72,exit:exit72,ask:askMore68,show:show72,
   meter:plan73(s.data,c.p.ref)?()=>begin73(c,'万用表'):null})
 else {
 const list=s.list.map((o,k)=>'<option value="'+k+'" '+(s.index===k?'selected':'')+'>'+esc(o.pin+' 脚 · '+name(o.name))+'</option>').join('')
 const summary=supply.length>1&&supply.includes(sel)?'<div class="rails72">'+supply.map(x=>'<button aria-pressed="'+(x===sel)+'" onclick="choose72('+s.list.indexOf(x)+')">'+esc(x.pin+' 脚 '+x.name)+'</button>').join('')+'</div>':''
 box.innerHTML='<div class="head68"><b>'+esc(title)+'</b><select id="nets72" aria-label="选择网络" onchange="choose72(+this.value)">'+list+'</select></div>'+summary+
 '<div class="legend72">'+(drawable?'<i style="color:#ffbf28">●</i> 顶层　<i style="color:#39eaff">●</i> 底层　<i style="color:#ff83df">●</i> 过孔　·　透视展示':'仅列端点，未绘制路径')+'</div>'+
 '<p>'+esc(note)+'</p><details><summary>'+esc(head)+' · '+row.ends.length+' 个端点</summary><p>'+esc(nodes)+'</p><small>按几何邻近依次展示，含同网分支。未检查全部铺铜、导通或电流方向。</small></details>'+
 '<details><summary>'+(c.desc.startsWith('本地工程定位')?'本机复核提示':'助手讲解')+'</summary><p>'+esc(c.desc)+'</p></details>'+
 '<div class="actions68">'+btn('装配','exit72()')+(plan73(s.data,c.p.ref)?btn('万用表','begin73(coach68,\'万用表\')'):'')+btn('追问','askMore68()')+(drawable?btn('重播','show72('+i+')'):'')+(i?btn('上段','show72('+(i-1)+')'):'')+
 (s.steps.length>1?btn((i===s.steps.length-1?'回到开头':'下段')+' '+(i+1)+'/'+s.steps.length,'show72('+((i+1)%s.steps.length)+')','next68'):'')+'</div>'
 }
 box.scrollTop=0
 if(live){
   const start=row.ends.find(x=>x[0]===seed&&(seed!==c.p.ref||x[1]===sel.pin))
   scene66.net72(drawable?order72(row,start):null,refs,play)
   $('modelLabel66').textContent=head+(drawable?'　'+row.lines.length+' 段 · '+row.areas.length+' 处铜面 · '+row.vias.length+' 过孔':'　未绘制铜线')
 }
}
function exit72(){
 if(!coach68)return
 coach68.path=null
 coachPage68(coach68.i)
 if(scene66&&$('stepRefs67'))$('stepRefs67').onchange()
}
