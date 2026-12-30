// Offline diagnostic rehearsal. Only matched low-voltage topology and board coordinates.
function symptom73(q){return (typeof diagnosis74==="function"&&diagnosis74(q))||/屏幕不亮|黑屏|不显示|万用表|电压排查|测点/.test(q)}
function plan73(data,ref){
 if(!data?.nets?.GND||!/^FPC\d+$/.test(ref))return null
 const ends=k=>data.nets[k]?.ends||[]
 const at=k=>ends(k).filter(x=>x[0]===ref)
 const paths=data.boost.filter(t=>t.vin==='VCC'&&t.out==='+10V'&&at(t.out).length===1&&at(t.vin).length===1&&at('GND').length)
 if(paths.length!==1)return null
 const t=paths[0]
 function pair(net){
   const options=[]
   for(const red of ends(net)){
     const [r,p,l,x,y]=red
     if(!/^(C|P|J|TP)\d+$/.test(r)||![1,2,12].includes(l)||!Number.isFinite(x+y)||!/^\d+$/.test(p))continue
     const blacks=ends('GND').filter(v=>v[0]===r&&v[1]!==p&&v[2]===l&&/^\d+$/.test(v[1]))
     if(blacks.length!==1||ends(net).filter(v=>v[0]===r).length!==1)continue
     const black=blacks[0],gap=Math.hypot(x-black[3],y-black[4])*.254
     if(!(gap>=1.25&&gap<30))continue
     options.push({net,red,black,gap,port:at(net)[0][1],face:l===12?1:l})
   }
   return options.sort((a,b)=>Math.round(b.gap*100)-Math.round(a.gap*100)||a.red[0].localeCompare(b.red[0],'en',{numeric:true}))[0]
 }
 const points=[pair(t.vin),pair(t.out)]
 return points.every(Boolean)?{points,t}:null
}
function read73(s){
 const m=String(s).trim().match(/^([+-]?(?:\d{1,6}(?:\.\d{1,5})?|\.\d{1,5}))\s*(mV|V|伏|毫伏)?$/i)
 return m?Number((Number(m[1])/(/^(mv|毫伏)$/i.test(m[2])?1000:1)).toFixed(8)):null
}
function branch73(values,t){
 const [a,b]=values
 if(values.some(v=>!Number.isFinite(v)||v<0||v>12))return '停止练习。读数超出场景或极性相反，核对表孔、直流档、单位和地参考。'
 if(a==null)return ''
 if(a<.2)return '输入接近零。先核对地参考和供电状态，再检查上游电源与开关，不判断屏幕损坏。'
 if(a<3||a>3.6)return '输入偏离练习设定。先核对板版、额定电压和输入供电，不继续推断升压级。'
 if(b==null)return ''
 if(b<4)return '输入存在，输出没有明显升高。优先核对使能条件、'+t.ind+' 与 '+t.diode+' 的装配和输出负载。还不能判定 '+t.ic+' 损坏。'
 if(b<9||b>11)return '输出偏离练习范围。暂停，复核反馈分压、负载及测点。不能据此调整电阻。'
 return '两个测点与练习预期接近。仍需核对接口到屏端的排线方向、接触、复位和固件初始化。万用表不能验证 SPI 时序。'
}
function begin73(c,q){
 if(!symptom73(q))return false
 const p=plan74(b.routes72,c.p.ref)||plan73(b.routes72,c.p.ref)
 if(!p)return false
 c.path=null
 const match=q.match(/模拟读数 VCC=(-?[\d.]+)V(?:，输出=(-?[\d.]+)V)?。/)
 p.values=[]
 if(p.rail)restore74(p,q)
 else if(match){
   const a=read73(match[1])
   if(a!==null)p.values.push(a)
   const v=read73(match[2])
   if(p.values.length&&!branch73(p.values,p.t)&&v!==null)p.values.push(v)
 }
 p.review=p.review||!!match;c.meter=p
 show73()
 return true
}
function show73(){
 const c=coach68,s=c?.meter
 if(!s)return
 const {points,values,t}=s,why=s.rail?judge74(values,s):branch73(values,t)
 const i=why?values.length-1:values.length
 const {red,black,net,port,face,gap}=points[i]
 const pos=x=>x[0]+'.'+x[1]
 const box=$('coach68'),has=!!scene66?.snapshot?.().skins
 if(has){
   const select=$('stepRefs67')
   if(select&&Array.from(select.options).some(o=>o.value===red[0]))select.value=red[0]
   scene66.net72({ends:[red,black],areas:[],lines:[],vias:[],meter:true},[red[0]],false,face)
   $('modelLabel66').textContent='模拟测点 · '+(face===1?'顶面':'底面')+'　'+pos(red)+' / '+pos(black)
 }
 else flat74(red,black,face)
 const refs=s.rail?(why?s.rail.refs:[]):values.length===2&&values[1]>=0&&values[1]<4?[t.ind,t.diode,t.ic]:values.length===2&&values[1]>=9&&values[1]<=11?[c.p.ref]:[]
 s.refs=has?refs.filter(r=>Array.from($('stepRefs67')?.options||[]).some(o=>o.value===r)):[]
 const last=values.map((v,j)=>points[j].net+' '+v+' V').join('　→　')
 if(globalThis.pcb110)pcb110.meter(box,{i,why,rail:!!s.rail,red:pos(red),black:pos(black),net,
   port:s.rail?t.ic+' · '+t.kind+'候选':c.p.ref+' 第 '+port+' 脚同网',
   gap,has,last,refs:s.refs,review:s.review,desc:c.desc,canBack:!!values.length,
   part:part73,show:show73,exit:end73,back:back73,ask:review73})
 else box.innerHTML='<div class="head68"><b>万用表练习 · '+(why?'复核':(i+1)+'/2 '+(i?(s.rail?'输出支路':'升压输出'):'输入供电'))+'</b><small>模拟 · 不接实物</small></div>'+
 '<div class="probe73"><b>红 ＋ '+esc(pos(red))+' '+esc(net)+'</b><b>黑 − '+esc(pos(black))+' GND</b><small>'+(s.rail?esc(t.ic+' · '+t.kind+'候选'):esc(c.p.ref)+' 第 '+esc(port)+' 脚同网')+'</small></div>'+
 (has?'':'<small>二维焊盘定位 · 无已配准 STEP。</small>')+
 (last?'<strong>'+esc(last)+'</strong>':'')+
 '<p>'+esc(why||(i?(s.rail?'记录输出与输入的差异，目标电压以当前版资料为准。':'输入符合练习设定。比较输出与 10 V 目标，观察是否升压。'):'黑线接 COM，红线接 V，选直流电压 V⎓ 自动档或高于预期的量程，并联读数。不要用电流孔、电阻或通断档。'))+'</p>'+
 (s.refs.length?'<div class="actions68">断电外观复核 '+s.refs.map((r,j)=>btn('看 '+r,'part73('+j+')')).join('')+btn('测点','show73()')+'</div>':'')+
 (why?'':'<form id="meterForm73"><input aria-label="模拟直流电压" id="volts73" maxlength="18" inputmode="decimal" placeholder="模拟读数 · V 或 mV" required><button class="next68">记录读数</button><small role="alert" id="err73"></small></form>')+
 '<details><summary>表笔与安全边界 · 间距 '+gap.toFixed(2)+' mm</summary><p>仅作模拟。'+(s.rail?'未确认额定电压，':'场景假定屏幕应亮、VCC 约 3.3 V、升压目标 10 V，')+'分支阈值仅用于练习。实板需另核板版、额定值、测试点可达性和绝缘条件。请勿直接探触细脚、开关节点或相邻小焊盘，无法可靠固定表笔就停止。断电再改接，异常发热立即停止。</p></details>'+
 '<details '+(why&&s.review?'open':'')+'><summary>助手说明</summary><p>'+esc(c.desc)+'</p></details>'+
 '<div class="actions68">'+btn('退出','end73()')+(values.length?btn('改读数','back73()')+btn('请 AI 复核','review73()','next68'):'')+'</div>'
 box.scrollTop=0
 if(!why)photo74(s)
 if(!why)$('meterForm73').onsubmit=e=>{
   e.preventDefault()
   if(c!==coach68||s!==c.meter)return
   const v=read73($('volts73').value)
   if(v===null){$('err73').textContent='请填写一个数值，如 3.28 V';return}
   values.push(v);s.review=false;show73()
 }
}
function back73(){
 const s=coach68.meter;s.values.pop();s.review=false;coach68.desc='读数已修改，请重新复核。';show73()
}
function end73(){
 const select=$('stepRefs67')
 if(select)select.value=coach68.p.ref
 if(!scene66){$('modelLabel66').textContent='二维焊盘';draw();center()}
 coach68.meter=null;exit72()
}
function review73(){
 const c=coach68,[a,v]=c.meter.values
 if(c.meter.rail)return review74(c,c.meter)
 const name=m.materials[0]?.name||'当前板'
 host.ask(name+' 的 '+c.p.ref+' 屏幕不亮，电压排查练习。模拟读数 VCC='+a+'V'+(v==null?'':'，输出='+v+'V')+'。假设应为3.3V和10V。只解释本轮现象与下一项核对，不操作实物。')
}

function part73(i){
 const r=coach68?.meter?.refs[i],hit=r&&lookup64(r)
 if(!hit||!scene66)return
 scene66.net72(null,[r],false)
 const picker=$('stepRefs67')
 picker.value=r
 scene66.focus73(r,side66(hit))
 $('modelLabel66').textContent='外观复核 · '+r+' · '+hit.side+'（非带电测点）'
}
