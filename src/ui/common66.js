// This script shares the srcdoc context of the dashboard and the replication guide.
const guideMode66=!!$('content')
const still66=()=>host.look.motion||matchMedia('(prefers-reduced-motion: reduce)').matches
function applyLook66(look){
 const body=document.body
 body.classList.toggle('dark',look.dark)
 body.classList.toggle('still66',still66())
 body.classList.toggle('large101',!!look.large101)
 if(!guideMode66)window.syncHome101?.(look)
 body.classList.toggle('present66',look.present)
 body.dataset.palette=look.accent
 document.documentElement.style.colorScheme=look.dark?'dark':'light'
 body.style.setProperty('--wa-color-brand-fill-loud',({blue:'#3955e5',jade:'#047b70',violet:'#7842d8'})[look.accent])
 if($('rec66')){
   $('rec66').setAttribute('aria-pressed',String(look.present))
   $('rec66').lastElementChild.textContent=look.present?'结束演示':'演示视图'
 }
 if(guideMode66){
   if(still66())halt66(true)
   if(m)rail()
 }
}
function lookPanel66(){
 let d=$('lookPanel66')
 if(!d){
   d=document.createElement('dialog');d.id='lookPanel66';d.className='modal66'
   document.body.append(d)
 }
 if(window.shell108)return shell108.appearance(d,host)
 d.innerHTML='<div class="row66"><b>工作台外观</b><button class="x66" aria-label="关闭" onclick="this.closest(\'dialog\').close()">×</button></div>'+
 '<p>主页、向导、板图控件和标题栏保持同一套配色。</p><section class="colors66"></section>'+
 '<label><input id="night66" type="checkbox"> 深色外观</label><label><input id="still66" type="checkbox"> 减少动态效果</label>'+
 '<label><input id="large10169" type="checkbox"> 放大阅读文字</label>'+
 '<p>减少动态效果时，镜头会直接到达目标位置。也会尊重系统动画设置。</p>'+
 '<p><b>助手与板图</b></p>'+
 '<label><input id="staychat69" type="checkbox"> 保持对话，点击位号才打开板图</label>'+
 '<label><input id="sheet7069" type="checkbox"> 定位后自动查厂商 PDF（按型号联网）</label>'+
 '<label><input id="manual3d69"  type="checkbox"> 优先看二维焊盘，按需加载三维</label>'+
 '<button class="strong66" onclick="this.closest(\'dialog\').close()">完成</button>'
 for(const [k,text] of [['blue','钴蓝'],['jade','松石'],['violet','鸢尾']]){
   const btn=document.createElement('button')
   btn.textContent=text;btn.dataset.key=k;btn.setAttribute('aria-pressed',String(k===host.look.accent))
   btn.onclick=()=>{host.setLook66('accent',k);for(const node of d.querySelectorAll('[data-key]'))node.setAttribute('aria-pressed',String(node===btn))}
   d.querySelector('section').append(btn)
 }
 for(const k of ['staychat','manual3d','sheet70','large101']){
   $(k+'69').checked=host.look[k]
   $(k+'69').onchange=e=>host.setLook66(k,e.target.checked)
 }
 $('night66').checked=host.look.dark
 $('night66').onchange=e=>host.setLook66('dark',e.target.checked)
 $('still66').checked=host.look.motion
 $('still66').onchange=e=>host.setLook66('motion',e.target.checked)
 d.showModal()
}
function present66(){
 const on=!host.look.present
 host.setLook66('present',on)
 toast(on?'演示视图 · F8 退出。仅录制应用窗口，原页与对话请先检查隐私。':'已还原工作视图')
}
function mountLook66(){
 const bar=guideMode66?document.querySelector('header'):$('top')
 if(!bar||$('rec66'))return
 const wrap=document.createElement('div')
 wrap.className='controls66'
 if(window.shell108)shell108.toolbar(wrap,lookPanel66,present66)
 else wrap.innerHTML='<button id="palette66" aria-label="工作台外观" title="主题和动效" onclick="lookPanel66()"><svg viewBox="0 0 24 24"><path d="M12 22a10 10 0 1 1 10-10c0 6-7 1-7 5 0 2 2 5-3 5Z"/><path stroke-width="3.2" d="M7 10h.01M11 6.8h.01M16 9h.01M8 15h.01"/></svg></button>'+
 '<button id="rec66" title="切换演示视图 · F8" onclick="present66()"><svg viewBox="0 0 24 24"><path d="M3 4h18v13H3ZM12 17v4m-4 0h8M10 8l4 2.5-4 2.5Z"/></svg><span></span></button>'
 bar.append(wrap);applyLook66(host.look)
}
function hero66(art){
 const hero=art.closest('.hero')
 if(!hero)return
 const control=window.control108?.('button')||document.createElement('button')
 control.className='heroControl66';control.textContent='分层示意  ↗';control.setAttribute('aria-pressed','false')
 control.onclick=()=>{
   const open=hero.classList.toggle('open66')
   control.textContent=open?'收拢图层  ↙':'分层示意  ↗';control.setAttribute('aria-pressed',String(open))
 }
 const legend=document.createElement('div')
 legend.className='legend66';legend.innerHTML='<span>丝印与器件</span><span>铜层与基板</span><span>装配参考</span>'
 hero.append(legend,control)
}
document.addEventListener('keydown',e=>{
 if(e.key==='F8'&&!e.repeat&&!document.querySelector('dialog[open]')){e.preventDefault();present66()}
})
matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change',()=>applyLook66(host.look))
