// Intent is explicit. The model never supplies coordinates or marks a physical step complete.
let geometry68=null,coach68=null
function direction68(p){
 const pin=p.pads.filter(x=>String(x[0])==='1')
 const fpc=/^(FPC|FFC)\d/i.test(p.ref)||/\b(?:FPC|FFC)[- ]/.test(p.label||'')
 const ic=/^(?:U|IC|Q|LDO)\d/i.test(p.ref)
 const diode=/^(?:D|LED)\d/i.test(p.ref)
 const smd=p.pads.every(x=>x[1]!==12)
 const anchor=pin.length===1?'点「查 1 脚」，把高亮焊盘和封装图的 1 脚标记对齐。':'焊盘 1 未唯一标出，请打开同版封装图核对。'
 return {pin:pin.length===1,rows:[
   ['认清器件',p.ref+' 位于 PCB '+p.side+'，共有 '+p.pads.length+' 个焊盘。按 BOM 和料袋核型号，固定焊脚也可能计入焊盘数。'],
   ['核对方向',anchor+(fpc?'对照手册的插入口、锁扣和触点图，再查排线两端线序。板面不能决定排线触点朝向。':ic?'对照实物圆点或缺口与手册的顶视图，注意底视图会反向。':diode?'查具体型号的极性标记和原理图，不能只凭焊盘编号判断正负。':'先确认是否有极性或机械定位要求。')],
   ['断电试放','断开电源和电池，在放大视野下试放，逐脚对齐，检查相邻器件和外壳的空间。'+(fpc?'暂不插排线，确认插入口无遮挡。':'')+'方向或型号未确认就停在这里。'],
   ['固定与焊接',smd?(ic?'先核对是否有底部隐藏焊盘。若有，按器件手册的回流工艺处理，勿只焊外圈。':'')+'仅对可手焊的外露引脚，少量助焊剂辅助，先点固一端，复查对齐后固定另一端，再逐脚少量补锡。'+(fpc?'避开塑料锁扣，按手册核对固定脚要求。':''):'核对插入方向和高度。仅对确定的通孔脚，从焊接面先固定一个脚，检查贴合后再焊其余脚。混合封装另查贴片脚。'],
   ['放大复查','断电检查相邻脚有无连锡、漏焊和偏移，对照原理图核对异常导通。'+(fpc?'确认锁扣完好和排线方向再装排线。':'')+'看不清或有疑点时先不要上电。']
 ]}
}
function hideCoach68(){
 coach68=null;$('coach68')?.remove()
 $('dock').classList.remove('coaching68')
}
function coachPage68(i){
 if(!coach68||i<0||i>4)return
 const {p,guide,desc}=coach68;coach68.i=i
 const node=$('coach68'),row=guide.rows[i]
 node.innerHTML='<div class="head68"><b>'+esc(p.ref)+'　'+esc(row[0])+'</b><small>装配参考　'+(i+1)+' / 5</small></div>'+
 '<div class="meter68">'+guide.rows.map((r,j)=>'<button title="'+esc(r[0])+'" class="'+(j<=i?'lit':'')+'" onclick="coachPage68('+j+')"></button>').join('')+'</div>'+
 '<p>'+esc(row[1])+'</p><details '+(i===coach68.initial?'open':'')+'><summary>助手答复与工程依据</summary><p>'+esc(desc)+'</p><small>'+esc(p.label||p.bom||'型号待核')+'</small></details>'+
 '<div class="actions68">'+(i?btn('上一步','coachPage68('+(i-1)+')'):'')+(guide.pin?btn('查 1 脚','pinOne68()'):'')+btn('追问','askMore68()')+btn(i===4?'结束预习':'下一步',i===4?'hideCoach68()':'coachPage68('+(i+1)+')','next68')+'</div>'
 node.scrollTop=0
}
function pinOne68(){
 if(!coach68)return
 const p=coach68.p
 close3D66();layer=side66(p);mirror=layer===2;part=p
 dock(true);center()
 const one=[...$('svg').querySelectorAll('[data-ref]')].filter(el=>el.dataset.ref===p.ref&&el.querySelector('title')?.textContent===p.ref+' · 1')
 if(one.length===1){
   one[0].setAttribute('fill','#19e6ff')
   $('stamp66').textContent=p.ref+'  /  青色为焊盘 1 · '+p.side
 }else toast('当前面无法唯一定位焊盘 1')
}
function askMore68(){
 if(coach68)host.ask((m.materials[0]?.name||'当前板')+' 的 '+coach68.p.ref+'，')
}
async function teach68(p,desc,q){
 if(!lookup64(p.ref)||!side66(p))return
 hideCoach68()
 pick(p,true,desc)
 const initial=desc.startsWith('本地工程定位')?1:/方向|朝向|极性|1\s*脚|正反|插入/.test(q)?1:/焊|装配|安装/.test(q)?2:0
 coach68={p,desc,guide:direction68(p),i:initial,initial}
 const owner=coach68
 const node=document.createElement('section');node.id='coach68'
 $('dock').append(node);$('dock').classList.add('coaching68')
 coachPage68(initial)
 if(m.ev?.origin66!=='live'||/只看\s*2D|仅用二维|不要三维|不要\s*3D/i.test(q))return
 await open3D66()
 if(owner!==coach68||!scene66||!$('load67'))return
 await real67(true)
 if(owner!==coach68)return
 if(!$('stepRefs67')?.value){
   const reason=$('modelLabel66').textContent
   close3D66();center()
   toast('已定位到 2D 焊盘。'+reason.slice(0,56))
 }
}
