const more88=(title,body)=>'<details class="fold88"><summary>'+title+'</summary>'+body+'</details>'
const row88=(label,info,action)=>'<div class="row88"><div><strong>'+esc(label)+'</strong><small>'+esc(info)+'</small></div>'+action+'</div>'
const name88=()=>m.ev?.board66||'当前板'
const isPlus88=()=>/^https:\/\/oshwhub\.com\/kakaka\/3plus\/?$/i.test(m.url)
function version88(){
 return '<section class="hero88">'+(m.cover?'<img src="'+m.cover+'">':'')+'<div><small>立创开源硬件平台</small><h2>'+esc(m.title)+'</h2>'+btn('查看作者原页 ↗','host.source()','blue')+'</div></section>'+
 row88('核对要做的版本',isPlus88()?'作者另有 2.0 版。先对照原页和主板丝印，确认手里的板与附件同版。':'先核对作者的更新说明、板名与适用版本。',tool(m.ai?'更新 AI 教程':'生成 AI 教程','lesson'))+
 '<div class="chips88">'+m.materials.map(x=>'<span>'+esc(role92(x))+' · '+x.refs+' 个位号</span>').join('')+'</div>'
}
function boards88(){
 if(!m.ev)return boardPanel66()
 return m.materials.map((x,i)=>row88(role92(x)+(i?'':' · 当前板'),x.refs+' 个位号 · '+(x.groups||0)+' 组物料',i?btn('切到此板','host.pickBank66('+i+')'):btn('打开 PCB','dock(true)','blue'))).join('')+
 more88('按位号核对 · '+m.points.length,locations66())+more88('更换板图与工程',boardPanel66()+tool('多板与版本配置','boards'))
}
async function zip88(button,index){
 const current=m.boards[index]
 if(!current)return
 button.disabled=true
 try{toast(await host.save88(m.id,current.tag))}catch{toast('未能保存，请重试')}finally{button.disabled=false}
}
function role92(x){
 const id=String(x.name||x.board66||'')
 const label=/^pcb_main$/i.test(id)?'主板':/^pcb_disp$/i.test(id)?'显示板':''
 return label?label+' · '+id:id
}
function part92(g){
 const refs=g.refs||[],prefix=refs[0]?.match(/^[a-z]+/i)?.[0]?.toUpperCase()
 const name=({C:'电容',R:'电阻',L:'电感',D:'二极管',LED:'发光二极管',U:'芯片 / 模块',J:'接口',FPC:'排线连接器',SW:'开关',Q:'晶体管',Y:'晶振'})[prefix]
 return name&&refs.every(r=>r.toUpperCase().match(/^[A-Z]+/)?.[0]===prefix)?'<span class="kind92" title="按位号推测类别，以实际型号为准">'+name+'</span>':''
}
function fab88(){
 const items=m.boards.map((x,i)=>{
  const v=m.fab88[x.tag]
  return '<section><h3>'+esc(role92(x))+'</h3><div class="photo92" data-index="'+i+'">暂无工程板图，请对照 EDA 中的 PCB</div>'+
   (v?btn('备用 · 保存 Gerber ZIP','zip88(this,'+i+')'):'<small>未导出制板包</small>')+'</section>'
 }).join('')
 return '<strong>在嘉立创 EDA 专业版打开要打样的 PCB</strong><div class="path92"><span>文件</span> → <span>导出</span> → <b>PCB/FPC 一键打样</b></div>'+
 (items?'<div class="fab88">'+items+'</div><small>工程板图只用于认板。每次选中一块 PCB，按需分别打样。提交前核对版号、孔位、层数、板厚、数量和费用。</small>':boardPanel66())
}
function photos92(){
 for(const el of document.querySelectorAll('.photo92')){
  const x=m.boards[+el.dataset.index]
  const ev=x.tag&&m.fabViews92?.find(e=>e.tag87===x.tag)
  const view=ev?.view59||(!ev&&x.tag&&m.tag===x.tag?m.board:null)
  if(!view?.border||!view.layers||view.outlineWarning)continue
  const points=ev?(ev.links57||[]).map(p=>({ref:p.ref,pads:view.pads?.[p.ref]||[]})):m.points
  if(!points?.some(p=>p.pads?.length))continue
  const side=[1,2].sort((u,v)=>points.reduce((n,p)=>n+p.pads.filter(a=>a[1]===v).length-p.pads.filter(a=>a[1]===u).length,0))[0]
  const root=svg('svg',{'aria-label':role92(x)+' 工程板图',role:'img'},el)
  try{
   render92(root,{...view,points},true,side,side===2,true,true,null,[],new Set(),new Set(),true)
   if(!root.querySelector('.pad')){root.remove();continue}
   el.replaceChildren(root)
   const label=document.createElement('small')
   label.textContent=side===1?'正面':'背面'
   el.append(label)
  }catch{root.remove()}
 }
}
function joint88(){
 const groups=m.ev?.groups61||[]
 if(!groups.length)return solder66()
 const remain=groups.findIndex(g=>g.refs.some(ref=>!m.tick[ref]))
 const byRef=new Map(m.points.map((p,i)=>[p.ref,i]))
 const rows=groups.map((g,j)=>'<details class="fold88 joints88" '+(j===Math.max(0,remain)?'open':'')+'><summary>'+part92(g)+esc(g.label)+' · '+g.refs.length+' 个位置</summary>'+
 g.refs.map(ref=>{
  const i=byRef.get(ref),p=m.points[i]
  return p?.pads?.length?'<div class="solderLine66"><input type="checkbox" aria-label="已核对 '+esc(ref)+'" '+(m.tick[ref]?'checked':'')+' onchange="ticked66('+i+',this.checked)"><button data-part66="'+esc(ref)+'" onclick="showPick66('+i+')">'+esc(ref)+' · '+esc(p.side)+' · '+p.pads.length+' 焊盘 ↗</button></div>':'<p>'+esc(ref)+' · 位置未核对</p>'
 }).join('')+'</details>').join('')
 const unlisted=m.points.filter(p=>!groups.some(g=>g.refs.includes(p.ref)))
 return '<div class="row66">'+btn('查看板面','dock(true)')+btn('3D 装配','open3D66()')+tool('照片复核','coach')+'</div><p id="checked66"></p><div class="joint88">'+rows+(unlisted.length?more88('表外位号 · 先核对是否装配',unlisted.map(pinChip66).join(' ')):'')+'</div>'
}
function firmware95(files,extra=[]){
 const rows=files.map(v=>({name:String(v.name||v).replaceAll('\\','/'),zip:v.package||'',chip:v.chip||'',status:v.status||'',env:v.env95||[]}))
 for(const item of extra){
  const match=String(item).match(/^([^/\\]+?\.(?:ini|cpp|ino|c|py)) · \d+ 字节$/i)
  if(match)rows.push({name:match[1],zip:'',added:true})
 }
 const skip=/(?:^|\/)(?:\.pio|libdeps|libraries|examples?|demos?|tests?|node_modules|third_party|__MACOSX)(?:\/|$)/i
 const clean=rows.filter(x=>!skip.test(x.name))
 const images=clean.filter(x=>/\.(bin|hex|uf2)$/i.test(x.name)&&!/(bootloader|partition|boot_app|ota_data|littlefs|spiffs)/i.test(x.name))
 const configs=clean.filter(x=>/(^|\/)platformio\.ini$/i.test(x.name))
 const entries=clean.filter(x=>/(?:^|\/)(?:main\.(?:cpp|c|py)|[^/]+\.ino)$/i.test(x.name))
 const cfg=configs.length===1?configs[0]:null
 const dir=cfg?.name.slice(0,-'platformio.ini'.length)
 const paired=cfg&&entries.find(x=>x.zip===cfg.zip&&x.name.toLowerCase()===(dir+'src/main.cpp').toLowerCase())
 const extraFiles=extra.filter(x=>/\.(ini|ino|cpp|c|py) · \d+ 字节$/i.test(x))
 return {rows,images,configs,cfg,dir,paired,entries,extraFiles}
}
async function save95(button){
 const id=m.id
 button.disabled=true
 try{
  const text=await host.save95(id,button.dataset.pack)
  if(m.id===id&&button.isConnected)toast(text)
 }catch{toast('无法保存，请从作者原页下载')}
 finally{button.disabled=false}
}
function route97(q,model){
 const hints=new Set(model.routes97||[])
 const labels=(model.ev?.groups61||[]).map(g=>g.label||'').join(' ')
 const chips=new Set((labels.toUpperCase().replace(/ESP32[ _]([CS]\d)/g,'ESP32-$1').match(/\b(?:ESP32(?:[-_][CS]\d+)?|STM32|CH32|AT32|STC\d+|RP2040|RP2350)/g)||[]))
 const probes=[...hints].filter(x=>/^(WCHLINK|STLINK|ATLINK|STCISP)/.test(x))
 const file=q.images[0], name=file?.name||''
 const source=q.configs.length||q.entries.length||q.extraFiles.length||model.files84?.source?.length
 if(hints.has('skip')&&!q.rows.length&&!q.images.length&&!source&&!model.clues95?.length&&!chips.size&&hints.size===1)
  return ['可能无需安装程序','原文提到无需烧录。确认适用于当前版本后，直接进入功能验收。']
 if(q.images.length>1)return ['先选与这块板对应的程序','有多个文件，可能分属不同版本、功能或分区。先对照作者说明，别按顺序全部写入。']
 if(file&&/异常|空文件|不能单独/.test(file.status))return ['重新获取程序文件','文件检查未通过。请从作者原页重新下载，并确认压缩包完整。']
 if(file?.chip&&chips.size&&!chips.has(file.chip))
  return ['程序与当前板的芯片不一致','文件标记为 '+file.chip+'，板上识别到 '+[...chips].join('、')+'。先检查是否选错板或下载包，请勿写入。']
 if(!file&&source)return null
 if(chips.size>1||probes.length>1||hints.has('skip')&&(file||source||hints.size>1))
  return ['先确认要写哪块板','存在多个目标或不同下载说明，先按板上主控和功能核对，暂不写入。']
 if(file&&/\.uf2$/i.test(name)){
  if(!file.status.startsWith('UF2')||file.chip!=='RP2040'||!chips.has('RP2040'))
   return ['核对 UF2 对应的板型','单凭扩展名无法确认目标。请查作者指定的开发板和下载模式。']
  return ['用 USB 下载盘安装','确认固件与板型匹配并备份后，按作者说明进入 BOOTSEL 模式。只把对应 UF2 复制到新出现的下载盘，重启后测试实际功能。']
 }
 if(hints.has('web')&&!probes.length&&!hints.has('dfu')&&!source&&!file)
  return ['查看作者的网页烧录入口','先核对网页支持的板型，关闭占用串口的工具。确认备份和覆盖范围后再在作者页面操作。']
 if(probes.length||hints.has('dfu')){
  const probe=({STLINK:'ST-Link',WCHLINKE:'WCH-LinkE',WCHLINK:'WCH-Link',ATLINK:'AT-Link',STCISP:'STC-ISP'})[probes[0]]||probes[0]||''
  return ['核对下载方式 · '+[probe,hints.has('dfu')?'USB DFU':''].filter(Boolean).join(' / '),
   (file?'先核对程序版本。':'先从作者原页找配套程序。')+(probe?'按原文确认工具和接口，断电对照接线，USB 供电口未必能下载。':'按作者说明进入 DFU 模式，确认电脑识别到目标设备。')]
 }
 if(file&&/\.bin$/i.test(name)&&model.esp&&!/^https:\/\/oshwhub\.com\/kakaka\/3plus\/?(?:[?#]|$)/i.test(model.url)&&/\bESP32[-_][CS]3\b/i.test(labels))
  return ['先核对 ESP32 写入清单','请确认芯片、分区布局和每个文件的地址。只有应用 BIN 时不要当完整包写入。','esp']
 return null
}
function flash88(){
 const q=firmware95(m.files,m.known95?[]:m.files84?.attachments)
 const {images,configs,cfg,dir,paired,entries,extraFiles}=q
 const action=(op,label)=>'<button class="'+(!images.length&&!cfg&&!entries.length&&op==='public'?'blue':'')+'" onclick="host.acquire84(&quot;'+op+'&quot;)" id="find95-'+op+'">'+label+'</button>'
 const link=btn('打开作者原页 ↗','host.source()')
 const search=action('public','查找公开源码')
 const add=action('source','导入源码或 ZIP')
 const source=cfg||entries[0]
 const zip=source?.zip
 const save=zip&&/\.zip$/i.test(zip)&&m.packs95?.includes(zip)?'<button class="blue" data-pack="'+esc(zip)+'" onclick="save95(this)">保存源码包</button>':''
 let title,tip,rows=''
 const route=route97(q,m)
 if(route){
  title=route[0]
  tip=route[1]
  const candidate=images.length?images.slice(0,2).map(x=>[x.zip,x.name].filter(Boolean).join(' / ')).join('、')+(images.length>2?' 等 '+images.length+' 件':''):'查看当前版本的下载说明'
  rows=row88(images.length?'程序候选':'作者说明',candidate,link)
 }else if(images.length){
  title='找到 '+images.length+' 个程序文件，先核对版本'
  tip='先看作者指定的芯片、文件用途和烧录地址，文件名相似也可能不配套。'
  rows=row88('1　对照作者的下载说明',images.map(x=>x.name).join('、'),link)+row88('2　确认写入方式','核对是否还需要引导程序和分区表。参数不全时先不要写入。','')
 }else if(configs.length>1){
  title='有多份源码，先选主板版本'
  tip='请从作者说明找到对应的工程目录，先别选最新的文件。'
  rows=row88('核对这些工程',configs.map(x=>[x.zip,x.name].filter(Boolean).join(' / ')).join('、'),link)
 }else if(cfg){
  const env=cfg.env||[]
  const chips=[...new Set((m.ev?.groups61||[]).flatMap(g=>g.label?.match(/\b(?:ESP32(?:[-_][A-Z0-9]+)*|STM32[A-Z0-9]+|CH32[A-Z0-9]+|RP2040)\b/ig)||[]))]
  const check=env.length?'工程环境有 '+env.join('、')+'。'+(chips.length?'当前板物料含 '+chips.join('、')+'。':'')+(chips.some(x=>/^ESP32-C3/i.test(x))&&env.includes('esp32s3')?'C3 主板不要选 esp32s3。':'')+'先按作者说明核对主控与板号，无法确认就先别上传。':'按作者说明确认开发板环境。'
  title='找到了源码，需要先编译'
  tip='编译就是把源码变成板子能运行的程序。不要把 ZIP 或 .cpp 直接写进板子。'
  rows=row88('1　'+(zip?(save?'保存并解压 ':'下载并解压 ')+zip:'找到作者的工程目录'),'先对照作者说明确认主板版本。'+(paired?'程序入口是 '+paired.name+'。':''),save||link)+
    row88('2　用 VS Code 打开工程文件夹','安装 PlatformIO IDE 扩展。选择「文件 → 打开文件夹」，打开'+(dir?' '+dir+' ':'')+'包含 platformio.ini 的那一层。','')+
    row88('3　核对主板，选择编译环境',check,'')+row88('4　编译并上传','点底栏 ✓ 编译。看到 SUCCESS 后再接主板，核对串口、下载模式和备份，确认可以覆盖再点 → 上传。','')
  if(save){
   title='编译主板程序'
   tip='先在电脑上生成程序，无需接线。编译成功后再检查能否写入。'
   rows='<div id="build96" data-pack="'+esc(zip)+'" aria-live="polite">正在检查环境…</div><details id="manual96"><summary>查看源码包与手动步骤</summary>'+rows+'</details>'
  }
 }else if(source||extraFiles.length||m.files84?.source?.length){
  title='有源码线索，还要确认怎么编译'
  tip='先确认作者使用的开发工具和主板版本，再找对应的上传步骤。'
  rows=row88('找作者的编译说明',entries.map(x=>[x.zip,x.name].filter(Boolean).join(' / ')).join('、')||'已读到源码片段，尚未找到工程入口。',link)
 }else{
  title='先找这块板要用的程序'
  tip='还没找到能确认的主程序。先查公开附件，或者从作者原页下载源码包。'
  rows=row88('从项目附件开始找',(m.clues95?.length?'附件线索 · '+m.clues95.slice(0,3).join('、')+'。':'')+'只检查公开文件。若下载需要登录，请在原页下载后导入 ZIP。',link)
 }
 if(m.known95)rows+='<small>导入文件与项目原包一致，已合并。</small>'
 if(extraFiles.length)rows+='<small>补充资料 · '+esc(extraFiles.join('、'))+'</small>'
 const detail=[...new Set([...q.rows.map(x=>[x.zip,x.name].filter(Boolean).join(' / ')),...(m.files84?.attachments||[])])]
 return '<section class="program95" data-tip="'+esc(tip)+'"><strong>'+esc(title)+'</strong>'+rows+
  (!route&&!images.length&&!source&&!configs.length?'<div class="row66">'+search+'</div>':'')+'</section>'+
  more88('文件与其他工具','<div class="row66">'+(save&&!route&&!images.length?link:'')+(route||images.length||source||configs.length?search:'')+add+tool('查看项目文件','details')+
   (m.esp&&(route?.[2]==='esp'||(!route&&!images.length&&!source&&!isPlus88()))?tool('ESP 烧录助手','espEntry'):'')+'</div>'+list(detail))
}
function bad90(){
 return [...document.querySelectorAll('.result90 input[value="异常"]:checked')].map(n=>n.closest('fieldset').getAttribute('aria-label').split(' · ')[0])
}
function accept88(){
 const rows=isPlus88()?['屏幕 · 对照作者演示检查显示内容','按键 · 逐个验证输入响应','旋钮 · 核对旋转方向与功能','升级模式 · 仅在已确认适用时验证']:['启动 · 核对指示状态','主要功能 · 与作者演示逐项比较','复测 · 记录异常和复现条件']
 return rows.map((x,i)=>row88(...x.split(' · '),'<fieldset class="result90" aria-label="'+esc(x)+'">'+['未测试','正常','异常','不适用'].map(v=>'<label><input type="radio" name="test90-'+i+'" value="'+v+'" '+((m.checks88[i]||'未测试')===v?'checked':'')+' onchange="host.check88('+i+',this.value);assist90();guard()"><span>'+v+'</span></label>').join('')+'</fieldset>')).join('')
}
function selected90(){
 if(!part||$('dock').hidden||![3,4].includes(m.pos))return ''
 return m.points.some(p=>p.ref===part.ref)?part.ref:''
}
function assist90(){
 if(!$('tip90'))return
 const k=m.pos, groups=m.ev?.groups61||[],left=groups.filter((g,i)=>!m.stock[i])
 const bad=bad90()
 const g=selected90()&&groups.find(g=>g.refs.includes(part.ref))
 let hint=$('tip90').dataset.base, action='帮我规划下一步'
 const card=$('tip90')
 const {plan,conflict}=host.focus98?.()||{}
 card.dataset.ask=''
 card.querySelector('b').textContent='本步提示'
 if(k===1&&m.materials.length)hint='当前 '+m.materials[0].name+' · '+m.materials[0].refs+' 个位号。先对照板上丝印，确认版本。'
 if(k===2)hint='在 EDA 里选好板再打样。走快捷入口时，不用先下载 ZIP。'
 if(k===3&&$('stock89')){
  hint=left.length?'还有 '+left.length+' 组未标记。先核对 '+left[0].refs.slice(0,3).join('、')+' 是否需要装配。':'已标记全部物料。别忘了核对外壳、线材等表外配件。'
  action='核对缺件'
  if(conflict){
   hint='不同板上都有 '+conflict+'，型号标记不同。先分板核对，再决定怎么买。'
   action='对照 '+conflict
   card.dataset.ask='请按板核对 '+conflict+'，两块板能买同款吗？'
  }
 }
 if(k===4&&groups.length){
  const current=document.querySelector('.joints88[open]')
  const ref=current?.querySelector('input:not(:checked)')?.nextElementSibling?.dataset.part66
  if(ref)hint='下一处 '+ref+'。先断电，点位号对照焊盘、丝印和方向。'
  else if(current)hint='本组没有未勾选的焊盘。核对缺位提示后再看下一组。'
 }
 if([3,4].includes(k)&&g&&$('dock')&&!$('dock').hidden){
  hint=part.ref+' · '+(part.side||'板面待核')+' · '+g.label+(k===3?'，每板同组 '+(g.qty??'待核')+' 件。':'。先断电，对照实物标记和丝印确认方向。')
  action=k===3?'核对型号':'问焊接方向'
  card.dataset.ask=''
  if(k===3&&conflict===part.ref){
   action='对照两块板'
   card.dataset.ask='请核对 '+part.ref+'，不同板上能买同款吗？'
  }
 }
 if(k===6){
  const n=document.querySelectorAll('.result90 input[value="未测试"]:checked').length
  if(bad.length){hint=bad.join('、')+'异常。先暂停通电测试，记录现象，再逐项排查。';action='帮我排查'}
  else hint=n?'还有 '+n+' 项未记录。按实测选择结果，没测的保留原状。':'记录已填完。请对照实物复核各项结果。'
 }
 if(k===5){
  hint=document.querySelector('.program95')?.dataset.tip||hint
  action='帮我核对程序'
 }
 if(k===3&&$('left89')?.checked&&!left.length)action='核对额外配件'
 if(!g&&!bad.length&&plan?.step===k&&plan.action&&(!conflict||plan.ref98===conflict)){
  hint=plan.action
  card.querySelector('b').textContent='AI 建议'
  action='反馈进展'
  card.dataset.ask='请根据反馈重新规划下一步。我现在'
 }
 card.classList.toggle('alert90',!!bad.length)
 card.querySelector('span').textContent=hint
 card.querySelector('button').textContent=action
}
function focus92(){
 if(!b||$('dock').hidden||document.body.classList.contains('chat'))return
 const group=document.querySelector('.joints88[open]')
 const ref=(group?.querySelector('input:not(:checked) + button')||group?.querySelector('[data-part66]'))?.dataset.part66
 const target=ref&&lookup64(ref)
 if(!target||!side66(target))return false
 pick(target)
 return true
}
function pager90(){
 const items=[...document.querySelectorAll('.joints88')]
 if(!items.length)return
 const active=part?items.findIndex(d=>[...d.querySelectorAll('[data-part66]')].some(n=>n.dataset.part66===part.ref)):-1
 let index=active>=0?active:Math.max(0,items.findIndex(d=>d.open))
 const page=document.createElement('div')
 page.className='pager90'
 page.innerHTML='<button aria-label="上一组">←</button><strong></strong><button aria-label="下一组">→</button>'
 items[0].parentNode.before(page)
 function show(j){
  const changed=j!==index
  index=j
  items.forEach((d,i)=>{d.hidden=i!==j;d.open=i===j})
  page.firstChild.disabled=!j
  page.lastChild.disabled=j===items.length-1
  page.querySelector('strong').textContent='物料组 '+(j+1)+' / '+items.length
  items[0].parentNode.scrollTop=0
  if(changed&&!focus92()&&part){
   halt66();hideCoach68();part=null;infoAI66='';$('reticle66').hidden=true
   if(!$('dock').hidden){close3D66();dock(true,false,true)}
  }
  assist90()
 }
 items.forEach(d=>{d.querySelector('summary').onclick=e=>e.preventDefault()})
 page.firstChild.onclick=()=>show(index-1)
 page.lastChild.onclick=()=>show(index+1)
 show(index)
}
function tabs90(){
 const select=$('boardSel')
 $('boards90')?.remove()
 if(!select.hidden&&select.options.length<=3&&select.options.length>1&&m.materials.length){
  const bar=document.createElement('div')
  bar.id='boards90'
  select.after(bar)
  Array.from(select.options).forEach((o,i)=>{
   const button=document.createElement('button')
   button.textContent=role92(m.materials[i])
   button.title=o.textContent
   button.setAttribute('aria-pressed',String(i===0))
   button.onclick=()=>{if(i)host.pickBank66(i)}
   bar.append(button)
  })
  select.hidden=true
 }
 const root=document.querySelector('.main88')
 const panels=[...root.querySelectorAll(':scope > .fold88,:scope > .box > details')].concat([...document.querySelectorAll('#content > .fold88')])
 const bar=document.createElement('div')
 bar.className='tabs90'
 root.after(bar)
 panels.forEach(d=>{
  const a=document.createElement('button')
  a.textContent=d.querySelector('summary').textContent
  a.setAttribute('aria-expanded','false')
  a.onclick=()=>{
   const open=!d.open
   panels.forEach(p=>p.open=false)
   for(const button of bar.children)button.setAttribute('aria-expanded','false')
   a.setAttribute('aria-expanded',String(open))
   d.open=open
   if(open)d.scrollIntoView({block:'nearest'})
  }
  if(d.querySelector('#notes')&&m.ai&&!m.step?.local){
   a.textContent='查看本步 AI 建议与笔记'
  }
  d.classList.add('sub90')
  bar.after(d)
  bar.append(a)
 })
}
function step88(k){
 const main=[version88,boards88,fab88,()=>purchase66()+more88('对照其他板件与选配',overview80()+focusPanel80()),joint88,flash88,accept88][k]()
 const s=m.step||{}
 const info=(m.ai&&!s.local?'<div class="source"><b>助手建议</b><p>'+esc(s.action)+'</p>'+esc(s.check)+'</div>':'')+planPanel83()+tasks84()+tool('全部资料','details')+tool('补充资料','supply')+tool('详细检查','note')+
 (m.group.length?more88('资料摘录',m.group.map(x=>'<p>'+esc(x.text)+'</p>').join('')):'')+(k<5?'<textarea id="notes" placeholder="记录结果或疑问" oninput="note(this.value)"></textarea>':'')
 const record='<textarea id="notes" placeholder="'+(k===5?'记录固件版本、实际运行现象，或无需烧录的依据':'写下预期效果和实际表现，没测过就留空')+'" oninput="note(this.value)"></textarea>'
 return '<div class="main88">'+main+(k>=5?'<label class="note91">实测记录'+record+'</label>':'')+'</div>'+more88(k>=5?'助手建议与资料':'助手建议、资料与笔记',info)
}
function hint89(k){
 const tips=['先对照作者原文，确认要做哪一版。',m.ev?'打开板图，核对板名和丝印，再进入打样。':'先在本地 EDA 打开目标 PCB，再读取工程。','分别核对要打样的板件，再保存对应文件。','先查库存，再按位号核对缺件。','点位号放大焊盘，核对实物朝向后再焊。','先匹配主控和固件版本，再选择写入工具。','按实测结果记录。遇到异常，先暂停并排查。']
 const tip=tips[k]
 return '<div id="tip90" data-base="'+esc(tip)+'"><b>本步提示</b><span aria-live="polite"></span>'+btn('询问这一步','ask89()')+'</div>'
}
function ask89(){
 const card=$('tip90')
 if(card?.dataset.ask){host.ask(card.dataset.ask);return}
 const board=m.ev?.board66
 const ref=selected90()
 const prefix=(board?'当前板 '+board+'。':'')+(ref?'我选中了 '+ref+'。':'')
 const bad=bad90()
 const pending=m.pos===3&&$('stock89')?m.ev.groups61.filter((g,i)=>!m.stock[i]):[]
 const next=m.pos===4&&!ref?document.querySelector('.joints88[open] input:not(:checked)')?.nextElementSibling?.dataset.part66:''
 const focus=next?'正在核对 '+next+'。':''
 const context=pending.length&&!ref?'还有 '+pending.length+' 组未标记备齐，优先核对 '+pending.slice(0,3).map(g=>g.refs[0]).join('、')+'。未标记不代表必买。':''
 const questions=['请根据作者说明区分版本，告诉我先核对哪个标记。','如何根据板名、丝印和电路确定我选对了板？','请核对现有制板资料，还缺什么信息才能打样？',ref?'请核对这个位号的型号、封装、同组用量和选装条件。':'哪些物料需要额外采购，哪些可能是选装？',ref?'请根据焊盘和手册说明这个器件的方向和焊接顺序。':'我应该先核对哪一组器件的方向？','请区分应用源码、依赖示例和成品固件，告诉我还缺哪些烧录信息。',bad.length?'异常项目为'+bad.join('、')+'。请先给出一个断电检查步骤。':'请给我本项目逐项验收的预期现象。']
 const path97=m.pos===5?'当前向导显示「'+(document.querySelector('.program95>strong')?.textContent||'待核对')+'」。请先按作者资料核对这条路线，别猜地址。':''
 host.ask((prefix+focus+context+path97+(!ref?'请规划下一步。':'')+questions[m.pos]+' 证据不足时请指出需要补充什么。').slice(0,480))
}
function fit88(){
 if(m.pos===5&&$("build96"))build96()
 tabs90();pager90();assist90()
 const search=document.querySelector('.raw87 input[type=search]')
 if(search)filterBom87(search)
 photos92();startPics93()
}
let observer93
const images93=new Map()
function preview93(g,j){
 const code=g.label?.trim().match(/ (C[1-9][0-9]{0,9})$/)?.[1]
 const ref=g.refs.find(r=>m.points.some(p=>p.ref===r&&p.pads?.length))
 const can3d=ref&&m.ev?.origin66==='live'
 return '<div class="media93">'+(code?'<button type="button" class="pic93" data-code="'+code+'" onclick="expand93(this)" aria-label="查看 '+code+' 商品图">商品图</button>':'<span class="pic93">无料号</span>')+
 (can3d?btn('◇ 3D','view93('+j+')','cad93'):'')+'</div>'
}
async function view93(j){
 const ev=m.ev,group=ev.groups61[j]
 const chosen=selected90()
 const ref=chosen&&group.refs.includes(chosen)?chosen:group.refs.find(r=>lookup64(r))
 const hit=ref&&lookup64(ref)
 if(!hit){toast('没有唯一定位，请先核对板件和焊盘');return}
 pick(hit)
 if(part!==hit)return
 if(scene66){if($('load67'))await real67();return}
 await open3D66()
 if(m.ev!==ev||m.pos!==3||!scene66||part?.ref!==hit.ref||!$('load67'))return
 await real67(true)
}
function startPics93(){
 observer93?.disconnect()
 const root=document.querySelector('.raw87')
 if(!root)return
 observer93=new IntersectionObserver(items=>{
  for(const item of items)if(item.isIntersecting){
   observer93.unobserve(item.target)
   fetchPic93(item.target)
  }
 },{root:root.querySelector('.orders66'),rootMargin:'120px'})
 for(const button of root.querySelectorAll('.pic93[data-code]')){
  observer93.observe(button)
 }
}
async function fetchPic93(button){
 const group=m.ev.groups61[+button.closest('[data-row89]').dataset.row89]
 const code=button.dataset.code,label=group.label.trim()
 const key=code+' '+label
 if(!images93.has(key)){
  if(!button.isConnected)return
  while(images93.size>=90)images93.delete(images93.keys().next().value)
  images93.set(key,host.photo93(code,label).catch(()=>({status:'unavailable'})))
 }
 button.disabled=true;button.textContent='加载中'
 const result=await images93.get(key)
 if(!button.isConnected)return
 button.disabled=false
 if(result?.status==='ok'&&result.code===code&&result.photo?.startsWith('data:image/jpeg;base64,')){
  const img=document.createElement('img')
  img.alt=code+' 商品参考图';img.src=result.photo
  button.replaceChildren(img)
  button.title=result.model+' · 点击放大'
 }else{
  images93.delete(key)
  button.textContent=result?.status==='different'?'型号待核':'重试'
 }
}
function expand93(button){
 const img=button.querySelector('img')
 if(!img){fetchPic93(button);return}
 const row=button.closest('[data-row89]'),group=m.ev.groups61[+row.dataset.row89]
 const dialog=document.createElement('dialog')
 dialog.className='zoom93'
 dialog.innerHTML='<button class="close93" autofocus>关闭</button><b>立创商城 · LCSC</b><div class="hero93"></div><strong>'+esc(group.label)+'</strong><p>商品图用于认外形。请按包装标签核对型号和规格。</p><div class="row66"></div>'
 dialog.querySelector('.hero93').append(img.cloneNode())
 dialog.querySelector('button').onclick=()=>dialog.close()
 for(const pin of row.querySelectorAll('button[data-part66]')){
  const btn=document.createElement('button')
  btn.textContent='定位 '+pin.dataset.part66
  btn.onclick=()=>{dialog.close();if(pin.isConnected)pin.click()}
  dialog.querySelector('.row66').append(btn)
 }
 const code=button.dataset.code,link=document.createElement('button')
 link.textContent='商品页 ↗';link.onclick=()=>host.link93(code)
 dialog.querySelector('.row66').append(link)
 document.body.append(dialog);dialog.onclose=()=>dialog.remove();dialog.showModal()
}

// Local targets only. The model never supplies selectors, URLs or executable actions.
function targets100(){
 const root=$('content')
 const selected=root.querySelector('.result90 input[value="异常"]:checked')
 const byPage=[
  {version:root.querySelector('.hero88 + .row88')},
  {board:b&&$('dock'),boards:root.querySelector('.main88 .row88')},
  {fab:root.querySelector('.path92')},
  {stock:root.querySelector('.bar89')},
  {joints:root.querySelector('.joints88[open] summary')||root.querySelector('.joint88')},
  {program:root.querySelector('.program95')},
  {issue:selected?.closest('.row88'),checks:root.querySelector('.result90')}
 ]
 const map=byPage[m.pos]||{}
 if(b&&[3,4].includes(m.pos)&&m.ev?.board66)map.pin=$('dock')
 return Object.fromEntries(Object.entries(map).filter(([,v])=>v))
}
function display100(job){
 const targets=targets100()
 if(!Object.hasOwn(targets,job.target))return false
 const target=targets[job.target]
 if(!target?.isConnected)return false
 if(job.target==='pin'){
   if(job.board!==m.ev?.board66)return false
   const p=lookup64(job.ref)
   if(!p||!side66(p))return false
   showing100=true
   try{pick(p)}finally{showing100=false}
   return !$('dock').hidden&&part===p
 }
 if(job.target==='board'){
   showing100=true
   try{dock(true)}finally{showing100=false}
   return !$('dock').hidden
 }
 if(!target.getClientRects().length)return false
 const motion=!matchMedia('(prefers-reduced-motion: reduce)').matches
 target.scrollIntoView({behavior:motion?'smooth':'instant',block:'center'})
 target.animate([{outline:'3px solid #4468ff',outlineOffset:'4px'},
   {outline:'3px solid transparent',outlineOffset:'7px'}],{duration:motion?2600:1300})
 return true
}
