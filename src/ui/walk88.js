const more88=(title,body)=>'<details class="fold88"><summary>'+title+'</summary>'+body+'</details>'
const row88=(label,info,action)=>'<div class="row88"><div><strong>'+esc(label)+'</strong><small>'+esc(info)+'</small></div>'+action+'</div>'
const name88=()=>m.ev?.board66||m.materials?.[0]?.name||m.name||'当前板'
const isPlus88=()=>/^https:\/\/oshwhub\.com\/kakaka\/3plus\/?(?:[?#]|$)/i.test(m.url)
const hasSource101=()=>/^https?:\/\//i.test(m.url||'')
const source101=(label,cls='')=>hasSource101()?btn(label,'host.source()',cls):tool('查看项目资料','details',cls)
function quote101(kind){
 const lines=(m.author101?.[kind]||[]).filter(x=>typeof x==='string'&&x.trim()).slice(0,2)
 const names={program:'程序',purchase:'选料',assembly:'装配',version:'版本'}
 if(!lines.length||!names[kind])return ''
 return '<div class="authorNote101"><b>作者原文 · '+names[kind]+'</b><span>'+esc(lines[0])+'</span>'+
   (lines.length>1?'<details><summary>再看一条</summary>'+esc(lines[1])+'</details>':'')+'</div>'
}
function highlights101(){
 const brief=m.author101||{}
 const pieces=[...(brief.features||[]).slice(0,3),...(brief.tools||[]).slice(0,2)]
 return pieces.length?'<div class="labels101" aria-label="正文提到">'+pieces.map(t=>'<span>'+esc(t)+'</span>').join('')+'</div>':''
}
function version88(){
 const t=m.metrics||{},intro=m.author101?.intro?.trim()
 const text=network105()?'<p>把 Wi-Fi 和网线两边的设备连起来。具体转换方向取决于作者设置的模式。</p>':intro?'<p class="quote101">'+esc(intro.slice(0,165))+(intro.length>165?'…':'')+'</p>':''
 const versions=m.author101?.versions||[]
 const authorVersions=(m.author101?.version||[]).slice(0,2)
 const version=authorVersions.length?'作者写道「'+authorVersions.join('」「')+'」。请按手里的工程选择板件和附件。':versions.length>1?'正文提到 '+versions.join('、')+'。不同版本可能指向不同工程，请对照主板丝印和更新说明。':versions.length?'正文提到 '+versions[0]+'，请对照工程、附件和主板丝印，确认是同一版本。':'请对照板名、主控型号和作者说明，确认工程与附件属于同一版本。'
 const evidence=[t.chars?Number(t.chars).toLocaleString()+' 字符':'',t.links!=null?t.links+' 个附件入口':'',t.partial?'资料可能不完整':''].filter(Boolean).join(' · ')
 return '<section class="hero88">'+(m.cover?'<img alt="" src="'+esc(m.cover)+'">':'')+'<div><small>'+(intro?'作者原文摘录':hasSource101()?'项目来源':'本机项目')+'</small><h2>'+esc(m.title)+'</h2>'+text+highlights101()+source101('查看作者原页 ↗','blue')+'</div></section>'+
 row88('核对要做的版本',version,tool(m.ai?'更新 AI 教程':'生成 AI 教程','lesson'))+
 (m.materials.length?'<div class="chips88">'+m.materials.map(x=>'<span>'+esc(role92(x))+' · '+esc(x.refs)+' 个位号</span>').join('')+'</div>':'')+
 more88('查看分析依据'+(evidence?' · '+esc(evidence):''),evidence66())
}
function boards88(){
 if(!b&&!m.ev)return boardPanel66()
 const withPads=b&&m.points.some(p=>p.pads?.length)
 const boards=m.materials.length?m.materials:[{name:name88(),refs:m.points.length,groups:m.lines.length}]
 const items=boards.map((x,i)=>{
  const origin=({live:'EDA 读取',snapshot:'板图快照',file:'补充资料'})[x.origin]
  const info=[origin,x.refs+' 个位号',x.groups?x.groups+' 组物料':'物料表待补',!i&&!withPads?(b?'焊盘待补':'缺少板图'):''].filter(Boolean).join(' · ')
  return row88(role92(x)+(i?'':' · 当前板'),info,i?btn('切到此板','host.pickBank66('+i+')'):b?btn('打开 PCB','dock(true)',withPads?'blue':''):'')
 }).join('')
 return items+(!withPads?boardPanel66():'')+(m.points.length?more88('按位号核对 · '+m.points.length,locations66()):'')+
 more88('更换板图与工程',(withPads?boardPanel66():'')+tool('多板与版本配置','boards'))
}
async function zip88(button,index){
 const current=m.boards[index]
 if(!current)return
 button.disabled=true
 try{toast(await host.save88(m.id,current.tag))}catch{toast('未能保存，请重试')}finally{button.disabled=false}
}
function role92(x){
 const id=String(x.name||x.board66||'')
 const label=/^(?:pcb[_ -])?(?:main|mother)(?:[_ -]?pcb)?$/i.test(id)?'主板':/^(?:pcb[_ -])?(?:disp|display|screen)(?:[_ -]?pcb)?$/i.test(id)?'显示板':''
 return label?label+' · '+id:id||x.tag||'板名待核'
}
function part92(g){
 const refs=g.refs||[],prefix=refs[0]?.match(/^[a-z]+/i)?.[0]?.toUpperCase()
 const name=({C:'电容',R:'电阻',L:'电感',D:'二极管',LED:'发光二极管',U:'芯片 / 模块',J:'接口',FPC:'排线连接器',SW:'开关',Q:'晶体管',Y:'晶振'})[prefix]
 return name&&refs.every(r=>r.toUpperCase().match(/^[A-Z]+/)?.[0]===prefix)?'<span class="kind92" title="按位号推测类别，以实际型号为准">'+name+'</span>':''
}
function fab88(){
 const hasPack=m.boards.some(x=>m.fab88?.[x.tag])
 const fallback=!b&&!hasPack
 const items=m.boards.map((x,i)=>{
  const v=m.fab88?.[x.tag]
  return '<section><h3>'+esc(role92(x))+'</h3><div class="photo92" data-index="'+i+'">暂无工程板图，请对照 EDA 中的 PCB</div>'+
   (v?btn('保存 Gerber ZIP','zip88(this,'+i+')',!b&&m.boards.findIndex(x=>m.fab88?.[x.tag])===i?'blue':''):'<small>未取得制板包</small>')+'</section>'
 }).join('')
 const path='<div class="path92"><span>文件</span> → <span>导出</span> → <b>PCB/FPC 一键打样</b></div>'
 const action=fallback?btn('去工程核对','host.next(1)','blue'):b?btn('查看当前板图','dock(true)','blue'):''
 return row88(b?'当前板 · '+name88():hasPack?'核对制板包':'先准备同版 PCB',fallback?'还没有可预览的板图或制板包。先选工程，核对板名和版本。':'板图只用于认板。逐块核对板框、钻孔和开槽，再看制板预览。',action)+
 (!fallback?'<small>嘉立创 EDA 专业版 · 打开目标 PCB 后</small>'+path:'<div class="path92">工程核对 → 板厂预览 → 核对工艺</div>')+
 (items?'<div class="fab88">'+items+'</div>':'')+
 '<small>在板厂预览中对照作者要求检查层数、板厚、工艺和数量。参数不清楚时先别下单。</small>'+
 (fallback?more88('已有工程，如何预览打样？','<p>在嘉立创 EDA 专业版打开目标 PCB 后，按以下菜单操作。</p>'+path):'')
}
function photos92(){
 for(const el of document.querySelectorAll('.photo92')){
  const x=m.boards[+el.dataset.index]
  const ev=x.tag?.startsWith('local-')?m.fabViews92?.[+el.dataset.index]:x.tag&&m.fabViews92?.find(e=>e.tag87===x.tag)
  const view=ev?.view59||(!ev&&x.tag&&m.tag===x.tag?m.board:null)
  if(view?.outlineWarning||view?.warning?.includes('虚拟范围')){
    el.textContent='焊盘范围示意 · 缺真实板框，请在 EDA 核对外形与开槽'
    continue
  }
  if(!view?.border||!view.layers)continue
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
 if(!b||!groups.length||!m.points.some(p=>p.pads?.length))return solder66()
 const remain=groups.findIndex(g=>g.refs.some(ref=>canTick101(ref)&&!m.tick[ref]))
 const byRef=new Map(m.points.map((p,i)=>[p.ref,i]))
 const rows=groups.map((g,j)=>'<details class="fold88 joints88" '+(j===Math.max(0,remain)?'open':'')+'><summary tabindex="-1">'+part92(g)+esc(g.label||'型号待核')+' · '+g.refs.length+' 个位置</summary>'+
 (g.refs.length?'<button class="all104" onclick="group104('+j+')">全部高亮</button>':'')+
 g.refs.map(ref=>solderLine101(ref,byRef.get(ref))).join('')+
 (!g.refs.length?'<p>这组缺少明确位号，请核对物料表。</p>':'')+'</details>').join('')
 const unlisted=m.points.filter(p=>!groups.some(g=>g.refs.includes(p.ref)))
 const pending=groups.filter((g,i)=>canStock101(i)&&!m.stock[i]).length
 const stockHint=pending?'<div class="stockHint101"><span>还有 '+pending+' 组未标记备齐。可先对照板图，装配前请核对实物。</span>'+btn('查看缺件','host.next(3)')+'</div>':''
 return quote101('assembly')+stockHint+'<div class="row66"><button id="nextJoint101" class="blue" onclick="goJoint101()" hidden></button>'+btn('查看板面','dock(true)')+btn('3D 装配','open3D66()')+tool('照片对照','coach')+'</div><p id="checked66" aria-live="polite"></p><div class="joint88">'+rows+
 (unlisted.length?more88('表外位号 · 先核对是否装配',unlisted.map(p=>solderLine101(p.ref,byRef.get(p.ref))).join('')):'')+'</div>'
}
function firmware95(files,extra=[]){
 const rows=files.map(v=>({name:String(v.name||v).replaceAll('\\','/'),boot102:v.boot102,zip:v.package||'',chip:v.chip||'',status:v.status||'',env:v.env95||[],paired:v.local101&&v.paired101}))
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
 const paired=cfg?.paired?{name:'src/main.cpp'}:cfg&&entries.find(x=>x.zip===cfg.zip&&x.name.toLowerCase()===(dir+'src/main.cpp').toLowerCase())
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
 const chips=new Set(model.fit101?.hardware?.length?model.fit101.hardware:(labels.toUpperCase().replace(/ESP32[ _]([CS]\d)/g,'ESP32-$1').match(/\b(?:ESP32(?:[-_][CS]\d+)?|STM32|CH32|AT32|STC\d+|RP2040|RP2350)/g)||[]))
 const probes=[...hints].filter(x=>/^(WCHLINK|STLINK|ATLINK|STCISP)/.test(x))
 const file=q.images[0], name=file?.name||''
 const source=q.configs.length||q.entries.length||q.extraFiles.length||model.files84?.source?.length
 if(hints.has('skip')&&!q.rows.length&&!q.images.length&&!source&&!model.clues95?.length&&!chips.size&&hints.size===1)
  return ['可能无需安装程序','原文提到无需烧录。确认适用于当前版本后，直接进入功能验收。']
 if(q.images.length>1)return ['先选与这块板对应的程序','有多个文件，可能分属不同版本、功能或分区。先对照作者说明，别按顺序全部写入。']
 if(file&&/异常|空文件|不能单独/.test(file.status))return ['重新获取程序文件','文件检查未通过。请从作者原页重新下载，并确认压缩包完整。']
 if(file?.chip&&chips.size&&!model.fit101&&!chips.has(file.chip))
  return ['程序与当前板的芯片不一致','文件标记为 '+file.chip+'，板上识别到 '+[...chips].join('、')+'。先检查是否选错板或下载包，请勿写入。']
 if(!file&&source)return null
 if(chips.size>1||probes.length>1||hints.has('skip')&&(file||source||hints.size>1))
  return ['先确认要写哪块板','存在多个目标或不同下载说明，先按板上主控和功能核对，暂不写入。']
 if(file&&/\.uf2$/i.test(name)){
  if(model.fit101&&model.fit101.level!=='match')return ['核对 UF2 对应的板型','还没有唯一对应的板型与程序，请先核对项目版本。']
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
 if(file&&/\.bin$/i.test(name)&&model.esp&&(!model.fit101||model.fit101.level==='match')&&!/^https:\/\/oshwhub\.com\/kakaka\/3plus\/?(?:[?#]|$)/i.test(model.url)&&/\bESP32[-_][CS]3\b/i.test(labels))
  return ['先核对 ESP32 写入清单','请确认芯片、分区布局和每个文件的地址。只有应用 BIN 时不要当完整包写入。','esp']
 return null
}
function companions101(rows){
 const roles=[[/bootloader/i,'引导程序'],[/partitions?/i,'分区表'],[/littlefs|spiffs/i,'文件系统'],[/boot_app|ota_data/i,'启动配置']]
 const parts=[]
 for(const row of rows){
   const filename=row.name.split('/').pop()
   if(!/\.bin$/i.test(filename))continue
   const role=roles.find(([pattern],i)=>i===0&&row.boot102!=null?row.boot102:pattern.test(filename))
   if(role)parts.push(role[1]+' · '+filename)
 }
 return parts
}
function flash88(){
 const q=firmware95(m.files,m.known95||m.files84?.programs101?.length?[]:m.files84?.attachments)
 const {images,configs,cfg,dir,paired,entries,extraFiles}=q
 const route=route97(q,m)
 const missing=!route&&!images.length&&!configs.length&&!entries.length
 const action=(op,label,primary=missing&&op===(hasSource101()?'public':'source'))=>'<button class="'+(primary?'blue':'')+'" onclick="host.acquire84(&quot;'+op+'&quot;)" id="find95-'+op+'">'+label+'</button>'
 const link=source101('打开作者原页 ↗',missing?'':'blue')
 const search=hasSource101()?action('public','查找公开源码'):''
 const add=action('source',missing?'补充固件或源码':'更换程序文件')
 const fit=m.fit101
 const extra=companions101(q.rows)
 if(fit?.level==='conflict'){
  const message=fit.message||'程序和硬件的目标不一致，请核对版本。'
  return '<section class="program95 conflict101" data-tip="'+esc(message)+'"><strong>程序核对未通过，暂停写入</strong><div class="row66">'+
    action('source','补充固件或源码',true)+btn('去核对板件','host.next(1)')+source101('核对作者说明 ↗')+'</div></section>'+
    more88('查看程序候选与资料',tool('查看项目文件','details')+list(q.rows.map(x=>[x.zip,x.name].filter(Boolean).join(' / '))))
 }
 const source=cfg||entries[0]
 const zip=source?.zip
 const save=zip&&/\.zip$/i.test(zip)&&m.packs95?.includes(zip)?'<button class="blue" data-pack="'+esc(zip)+'" onclick="save95(this)">保存源码包</button>':''
 let title,tip,rows=''
 if(route){
  title=route[0]
  tip=route[1]
  const candidate=images.length?images.slice(0,2).map(x=>[x.zip,x.name].filter(Boolean).join(' / ')).join('、')+(images.length>2?' 等 '+images.length+' 件':''):'查看当前版本的下载说明'
  rows=row88(images.length?'程序候选':'作者说明',candidate,link)
 }else if(images.length){
  title='找到 '+images.length+' 个主程序候选'+(extra.length?'，另有 '+extra.length+' 个配套文件':'，先核对版本')
  tip='先看作者指定的芯片、文件用途和烧录地址，文件名相似也可能不配套。'
  rows=row88('主程序候选',images.map(x=>x.name).join('、'),link)+
    (extra.length?row88('配套文件 · 按文件名识别',extra.slice(0,4).join('　')+(extra.length>4?' 等':'')+'。不能当作主程序单独写入。',''):
      row88('确认写入方式','核对是否还需要引导程序和分区表。参数不全时先不要写入。',''))
 }else if(configs.length>1){
  title='有多份源码，先核对板件版本'
  tip='请从作者说明找到对应的工程目录，先别选最新的文件。'
  rows=row88('核对这些工程',configs.map(x=>[x.zip,x.name].filter(Boolean).join(' / ')).join('、'),link)
 }else if(cfg){
  const env=cfg.env||[]
  const chips=[...new Set((m.ev?.groups61||[]).flatMap(g=>g.label?.match(/\b(?:ESP32(?:[-_][A-Z0-9]+)*|STM32[A-Z0-9]+|CH32[A-Z0-9]+|RP2040)\b/ig)||[]))]
  const check=env.length?'工程环境有 '+env.join('、')+'。'+(chips.length?'当前板物料含 '+chips.join('、')+'。':'')+(chips.some(x=>/^ESP32-C3/i.test(x))&&env.includes('esp32s3')?'C3 主板不要选 esp32s3。':'')+'先按作者说明核对主控与板号，无法确认就先别上传。':'按作者说明确认开发板环境。'
  title='找到 PlatformIO 工程，先核对环境'
  tip='编译就是把源码变成板子能运行的程序。不要把 ZIP 或 .cpp 直接写进板子。'
  rows=row88('1　'+(zip?(save?'保存并解压 ':'下载并解压 ')+zip:'找到作者的工程目录'),'先对照作者说明确认主板版本。'+(paired?'程序入口是 '+paired.name+'。':''),save||link)+
    row88('2　用 VS Code 打开工程文件夹','安装 PlatformIO IDE 扩展。选择「文件 → 打开文件夹」，打开'+(dir?' '+dir+' ':'')+'包含 platformio.ini 的那一层。','')+
    row88('3　核对板件，选择编译环境',check,'')+row88('4　编译并核对输出','点底栏 ✓ 编译。SUCCESS 仅表示编译成功。写入前仍需核对版本、下载模式、接口和备份。','')
  if(save){
   title='在本机检查编译条件'
   tip='先在电脑上生成程序，无需接线。编译成功后再检查能否写入。'
   rows='<div id="build96" data-pack="'+esc(zip)+'" aria-live="polite">正在检查环境…</div><details id="manual96"><summary>查看源码包与手动步骤</summary>'+rows+'</details>'
  }
 }else if(source||extraFiles.length||m.files84?.source?.length){
  title='有源码线索，还要确认怎么编译'
  tip='先确认作者使用的开发工具和主板版本，再找对应的上传步骤。'
  rows=row88('找作者的编译说明',entries.map(x=>[x.zip,x.name].filter(Boolean).join(' / ')).join('、')||'已读到源码片段，尚未找到工程入口。',link)
 }else{
  title='先找这块板要用的程序'
  tip=hasSource101()?'还没找到能确认的主程序。先查公开附件，或补充已有文件。':'请补充对应版本的固件、源码或 ZIP，并核对作者的下载说明。'
  rows=row88('从项目附件开始找',(m.clues95?.length?'附件线索 · '+m.clues95.slice(0,3).join('、')+'。':'')+(hasSource101()?'只检查公开文件。若下载需要登录，请在原页下载后手动补充。':'请核对程序适用的目标板与版本。'),link)
 }
 const tools=(m.author101?.tools||[]).slice(0,4)
 const chips=m.fit101?.hardware||[]
 const environment=[chips.length?'当前板主控线索 · '+chips.join('、'):'',tools.length?'作者提及 · '+tools.join('、'):''].filter(Boolean)
 if(!missing)rows+='<div class="programAction101"><small role="status">'+(m.known95?'已读取本机文件，请核对来源和版本。':'也可按当前板件另选文件。')+'</small>'+add+'</div>'
 if(missing&&tools.length===1&&tools[0]==='PlatformIO')tip='作者提到 PlatformIO。优先在附件找包含 platformio.ini 的完整工程，确认版本后再编译。'
 if(environment.length)rows='<div class="labels101">'+environment.map(x=>'<span>'+esc(x)+'</span>').join('')+'</div>'+rows
 rows+=quote101('program')
 if(extraFiles.length)rows+='<small>补充资料 · '+esc(extraFiles.join('、'))+'</small>'
 const detail=[...new Set([...q.rows.map(x=>[x.zip,x.name].filter(Boolean).join(' / ')),...(m.files84?.attachments||[])])]
 return '<section class="program95" data-tip="'+esc(tip)+'"><strong>'+esc(title)+'</strong>'+(fit?.message?'<small>'+esc(fit.message)+'</small>':'')+rows+
  (missing?'<div class="row66">'+search+add+'</div>':'')+'</section>'+
  more88('文件与其他工具','<div class="row66">'+(save&&!route&&!images.length?link:'')+(missing||m.known95?'':search)+tool('查看项目文件','details')+
   (m.esp&&route?.[2]==='esp'?tool('ESP 烧录助手','espEntry'):'')+'</div>'+list(detail))
}
function bad90(){
 return [...document.querySelectorAll('.result90 input[value="异常"]:checked')].map(n=>n.closest('fieldset').getAttribute('aria-label').split(' · ')[0])
}
function acceptanceRows101(){
 // These indices are also used by saved checks88 records. Keep their meaning stable.
 return isPlus88()?['屏幕 · 对照作者演示检查显示内容','按键 · 逐个验证输入响应','旋钮 · 核对旋转方向与功能','升级模式 · 仅在已确认适用时验证']:
 ['启动 · 与作者写明的初始状态对照','主要功能 · 对照本版说明逐项记录实际表现','复测 · 确认同一条件下结果能否重现']
}
function acceptanceState101(){
 const rows=acceptanceRows101()
 const selected=[...document.querySelectorAll('.result90 input:checked')]
 const untested=rows.length-selected.filter(n=>n.value!=='未测试').length
 const normal=selected.filter(n=>n.value==='正常').length
 const failed=bad90()
 const reason=failed.length?failed.join('、')+'异常。先暂停通电测试，记录现象并逐项排查。':
  untested?'还有 '+untested+' 项未测试。请按实测记录，不适用的项目可单独标记。':
  !normal?'没有正常实测项。请核对本版适用的功能和真实运行结果。':''
 return {reason,normal,failed,untested,total:rows.length}
}
function checkChanged101(i,value){
 if(host.check88(i,value)===false){
   toast('验收记录已变化，请重新核对')
   host.refresh()
   return
 }
 if($('check64'))$('check64').checked=false
 assist90();guard()
}
function accept88(){
 const rows=acceptanceRows101()
 const quotes=(m.author101?.checks||[]).filter(x=>typeof x==='string'&&x.trim()).slice(0,3)
 const evidence=quotes.length?'<details class="alternatives101"><summary>对照作者原文 · '+quotes.length+' 条线索</summary>'+quotes.map(q=>'<p>'+esc(q.slice(0,120))+'</p>').join('')+'<small>请先核对版本和适用条件。</small></details>':'<small>尚未取得明确验收说明。请先核对本版预期效果。</small>'
 const features=m.author101?.features||[]
 const focus=features.length?'<p class="focus101">按作者描述逐项对照 · '+esc(features.join('、'))+'</p>':''
 const head=focus+'<div class="row66 acceptance101"><b id="testCount101" role="status"></b>'+source101('对照作者演示 ↗')+'</div>'+evidence
 return head+rows.map((x,i)=>row88(x.split(' · ')[0],x.split(' · ')[1]+(isPlus88()?'':checks105()[i]),'<fieldset class="result90" aria-label="'+esc(x)+'">'+['未测试','正常','异常','不适用'].map(v=>'<label><input type="radio" name="test90-'+i+'" value="'+v+'" '+((m.checks88?.[i]||'未测试')===v?'checked':'')+' onchange="checkChanged101('+i+',this.value)"><span>'+v+'</span></label>').join('')+'</fieldset>')).join('')
}
function selected90(){
 if(!part||$('dock').hidden||![3,4].includes(m.pos))return ''
 return m.points.some(p=>p.ref===part.ref)?part.ref:''
}
function assist90(){
 if(!$('tip90'))return
 const k=m.pos, groups=m.ev?.groups61||[],left=groups.filter((g,i)=>canStock101(i)&&!m.stock[i])
 const bad=bad90()
 const g=selected90()&&groups.find(g=>g.refs.includes(part.ref))
 let hint=$('tip90').dataset.base, action='帮我规划下一步'
 const card=$('tip90')
 const {plan,conflict}=host.focus98?.()||{}
 card.dataset.ask=''
 card.querySelector('b').textContent='本步提示'
 if(k===1&&b)hint=m.points.some(p=>p.pads?.length)?'当前 '+name88()+' · '+m.points.length+' 个位号。先对照板名、板框和丝印确认版本。':'已取得板图，尚未取得可定位的焊盘。请补读同版 PCB。'
 if(k===2&&b)hint='在 EDA 中选好当前板再预览打样。快捷入口不需要先下载 ZIP。'
 if(k===3&&$('stock89')){
  const blocked=groups.filter((g,i)=>!canStock101(i)).length
  hint=left.length?'还有 '+left.length+' 组未标记。先核对 '+countedRefs101(left[0]).slice(0,3).join('、')+' 的型号、用量和实物库存。':blocked?'另有 '+blocked+' 组不计入备齐进度。请核对留空标记和待核原因。':'已标记全部物料。别忘了核对外壳、线材等表外配件。'
  action='核对缺件'
  if(conflict){
   hint='不同板上都有 '+conflict+'，型号标记不同。先分板核对，再决定怎么买。'
   action='对照 '+conflict
   card.dataset.ask='请按板核对 '+conflict+'，两块板能买同款吗？'
  }
 }
 if(k===4&&groups.length){
  const current=document.querySelector('.joints88[open]')
  const ref=current?.querySelector('input:enabled:not(:checked)')?.nextElementSibling?.dataset.part66
  if(ref)hint='下一处 '+ref+'。先断电，点位号对照焊盘、丝印和方向。'
  else if(current)hint=current.querySelector('input:disabled')?'本组含不能直接确认的位置。请查看原因，核对装配条件。':'本组已核对。查看其他组，并另行检查实物焊接情况。'
 }
 if([3,4].includes(k)&&g&&$('dock')&&!$('dock').hidden){
  const review=m.parts101?.byRef[part.ref]
  const group=m.parts101?.groups[groups.indexOf(g)]
  const qty=group?group.count:g.qty
  hint=part.ref+' · '+(part.side||'板面待核')+' · '+(g.label||'型号待核')+(k===3?(qty==null?'，用量待核。':'，每板同组 '+qty+' 件。'):'。先断电，对照实物标记和丝印确认方向。')
  if(k===3&&group?.reason)hint=part.ref+' · '+group.reason
  if(review?.reason&&(k===3?review.status!=='计入':!review.canTick))hint=part.ref+' · '+review.reason
  action=k===3?'核对型号':'问焊接方向'
  card.dataset.ask=''
  if(k===3&&conflict===part.ref){
   action='对照两块板'
   card.dataset.ask='请核对 '+part.ref+'，不同板上能买同款吗？'
  }
 }
 if(k===4&&g&&typeof batch104!=='undefined'&&batch104){
  hint=groupText104()+'。箭头只标位置，装配条件请逐项核对。'
 }
 if(k===6){
  const state=acceptanceState101()
  hint=state.reason||'已逐项记录。请在下方写明预期效果和实际表现。'
  if(bad.length)action='帮我排查'
  if($('testCount101'))$('testCount101').textContent='已记录 '+(state.total-state.untested)+' / '+state.total+' 项 · '+state.normal+' 项正常'+(bad.length?' · '+bad.length+' 项异常':'')
 }
 if(k===5){
  hint=document.querySelector('.program95')?.dataset.tip||hint
  action='帮我核对程序'
 }
 if(k===3&&$('left89')?.checked&&!left.length)action='核对额外配件'
 if(!g&&!bad.length&&!(k===5&&m.fit101?.level==='conflict')&&plan?.step===k&&plan.action&&(!conflict||plan.ref98===conflict)){
  hint=plan.action
  card.querySelector('b').textContent='AI 建议'
  action='反馈进展'
  card.dataset.ask='请根据反馈重新规划下一步。我现在'
 }
 card.classList.toggle('alert90',!!bad.length||k===5&&m.fit101?.level==='conflict')
 card.querySelector('span').textContent=hint
 card.querySelector('button').textContent=action
}
function focus92(){
 if(!b||$('dock').hidden||document.body.classList.contains('chat'))return
 const group=document.querySelector('.joints88[open]')
 const ref=(group?.querySelector('input:enabled:not(:checked) + button')||group?.querySelector('input:enabled + button'))?.dataset.part66
 const target=ref&&lookup64(ref)
 if(!target||!side66(target))return false
 pick(target)
 return true
}
function goJoint101(){
 const candidate=$('nextJoint101')?.dataset.ref
 const target=candidate&&lookup64(candidate)
 if(!target||m.tick[candidate]||!canTick101(candidate)){
   toast('位号已更新，请重新核对本组')
   return
 }
 showRef101(candidate)
 pick(target)
}
function suggestJoint101(){
 const button=$('nextJoint101')
 if(!button)return
 const current=document.querySelector('.joints88[open] input:enabled:not(:checked) + button')
 const next=current||document.querySelector('.joints88 input:enabled:not(:checked) + button')
 button.hidden=!next
 button.dataset.ref=next?.dataset.part66||''
 button.textContent=next?'定位 '+button.dataset.ref:''
}
function pager90(){
 const items=[...document.querySelectorAll('.joints88')]
 if(!items.length)return
 const active=part?items.findIndex(d=>[...d.querySelectorAll('[data-part66]')].some(n=>n.dataset.part66===part.ref)):-1
 let index=active>=0?active:Math.max(0,items.findIndex(d=>d.open))
 const page=document.createElement('div')
 page.className='pager90'
 if(window.walk110)walk110.pager(page)
 else page.innerHTML='<button aria-label="上一组">← 上一组</button><select aria-label="按物料组跳转"></select><button aria-label="下一组">下一组 →</button>'
 const select=page.querySelector('select')
 items.forEach((item,i)=>{
   const option=document.createElement('option')
   option.value=i
   option.textContent=(i+1)+' / '+items.length+'　'+(m.ev.groups61[i].label||'型号待核')
   select.append(option)
   for(const button of item.querySelectorAll('[data-part66]'))button.dataset.group101=i
 })
 select.onchange=()=>show(+select.value)
 page.show101=i=>show(i,true)
 items[0].parentNode.before(page)
 function show(j,fromBoard=false){
  if(j<0||j>=items.length)return
  const prior=document.activeElement
  const changed=j!==index
  if(changed)batch104=null
  index=j
  items.forEach((d,i)=>{d.hidden=i!==j;d.open=i===j})
  page.firstChild.disabled=!j
  page.lastChild.disabled=j===items.length-1
  select.value=String(j)
  select.title=select.selectedOptions[0].textContent
  if(page.contains(prior)&&prior.disabled)select.focus({preventScroll:true})
  items[0].parentNode.scrollTop=0
  if(changed&&!fromBoard&&!focus92()&&part){
   halt66();hideCoach68();part=null;infoAI66='';$('reticle66').hidden=true
   if(!$('dock').hidden){close3D66();dock(true,false,true)}
  }
  suggestJoint101()
  assist90()
 }
 items.forEach(d=>{d.querySelector('summary').onclick=e=>e.preventDefault()})
 page.firstChild.onclick=()=>show(index-1)
 page.lastChild.onclick=()=>show(index+1)
 show(index)
}
function showRef101(ref){
 if(m.pos!==4)return
 const page=document.querySelector('.pager90')
 const hits=[...document.querySelectorAll('.joint88 [data-part66]')].filter(node=>node.dataset.part66===ref)
 if(!page||hits.length!==1)return
 const button=hits[0]
 if(button.dataset.group101!=null){
   if(button.closest('.joints88').hidden)page.show101(+button.dataset.group101)
 }else button.closest('details').open=true
 const list=button.closest('.joint88')
 const gap=button.getBoundingClientRect().top-list.getBoundingClientRect().top
 if(gap<0||gap+button.offsetHeight>list.clientHeight)list.scrollTop+=gap-(list.clientHeight-button.offsetHeight)/2
}
function tabs90(){
 const select=$('boardSel')
 $('boards90')?.remove()
 if(!select.hidden&&select.options.length<=3&&select.options.length>1&&m.materials.length){
  const bar=document.createElement('div')
  bar.id='boards90'
  select.after(bar)
  if(window.walk110)walk110.boards(bar,Array.from(select.options,(o,i)=>({name:role92(m.materials[i]),title:o.textContent})),i=>host.pickBank66(i))
  else Array.from(select.options).forEach((o,i)=>{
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
 if(window.walk110)return walk110.tabs(bar,panels,m.ai&&!m.step?.local)
 panels.forEach(d=>{
  const a=document.createElement('button')
  const index=bar.children.length
  d.id=d.id||'sub101-'+index
  a.id='open101-'+index
  a.setAttribute('aria-controls',d.id)
  d.setAttribute('aria-labelledby',a.id)
  a.textContent=d.querySelector('summary').textContent
  a.setAttribute('aria-expanded','false')
  a.onclick=()=>{
   const open=!d.open
   panels.forEach(p=>p.open=false)
   for(const button of bar.children)button.setAttribute('aria-expanded','false')
   a.setAttribute('aria-expanded',String(open))
   d.open=open
   if(open)d.scrollIntoView({block:'nearest',behavior:'instant'})
  }
  if(d.querySelector('#notes')&&m.ai&&!m.step?.local){
   a.textContent='查看本步 AI 建议与笔记'
  }
  d.classList.add('sub90')
  bar.parentNode.insertBefore(d,document.querySelector('#content > .end'))
  bar.append(a)
 })
}
function step88(k){
 const purchase=()=>{
   const compare=overview80()+focusPanel80()
   return quote101('purchase')+purchase66()+(compare?more88('对照其他板件与选配',compare):'')
 }
 const main=[version88,boards88,fab88,purchase,joint88,flash88,accept88][k]()
 const s=m.step||{}
 const info=(m.ai&&!s.local?'<div class="source"><b>助手建议</b><p>'+esc(s.action)+'</p>'+esc(s.check)+'</div>':'')+planPanel83()+tasks84()+tool('全部资料','details')+tool('补充资料','supply')+tool('详细检查','note')+
 (m.group.length?more88('资料摘录',m.group.map(x=>'<p>'+esc(x.text)+'</p>').join('')):'')+(k<5?'<label class="note91">本步笔记<textarea id="notes" maxlength="800" placeholder="记录结果或疑问" oninput="note(this.value)"></textarea></label>':'')
 const previous=m.previousNotes101?more88('查看更换程序前的记录','<p>'+esc(m.previousNotes101)+'</p>'):''
 const options=[['pending','还没写入'],['failed','写入失败'],['written','已写入'],['notNeeded','无需烧录']]
 const result=k===5?'<fieldset class="result102"><legend>实际烧录结果</legend>'+options.map(([key,label])=>
   '<label><input type="radio" name="flash102" value="'+key+'" '+((m.flashResult102||'pending')===key?'checked ':'')+(m.verified===5?'':'disabled ')+'onchange="host.flashResult102(this.value);guard()">'+label+'</label>').join('')+'</fieldset>':''
 const record='<textarea id="notes" maxlength="800" placeholder="'+(k===5?'记录固件版本、实际运行现象，或无需烧录的依据':'写下预期效果和实际表现，没测过就留空')+'" oninput="note(this.value)"></textarea>'
 return '<div class="main88">'+main+learn105(k)+result+(k>=5?'<label class="note91">'+(k===5?'程序记录':'实测记录')+' · 确认前填写'+record+'</label>'+previous:'')+'</div>'+more88(k>=5?'助手建议与资料':'助手建议、资料与笔记',info)
}
function hint89(k,modelOnly=false){
 const tips=['先看项目用途和版本。找到目标板名后，再核对工程。',m.ev?'已读到部分资料。还需要与该版本对应的 PCB 板图。':'先在本地 EDA 打开目标 PCB，再读取工程。','先核对工程与版本，再准备制板预览。','先找同版物料表，再按位号核对缺件。',b?'先断电。点位号放大焊盘，核对实物方向。':'先核对同版板图和焊盘，再看装配位置。','先匹配主控和固件版本，再选择写入工具。','按实测结果记录。遇到异常，先暂停并排查。']
 const tip=tips[k]
 if(modelOnly)return tip
 return '<div id="tip90" data-base="'+esc(tip)+'"><b>本步提示</b><span aria-live="polite"></span>'+btn('询问这一步','ask89()')+'</div>'
}
function ask89(){
 const card=$('tip90')
 if(card?.dataset.ask){host.ask(card.dataset.ask);return}
 const board=m.ev?.board66
 const ref=selected90()
 const prefix=(board?'当前板 '+board+'。':'')+(ref?'当前定位 '+ref+'。':'')
 const bad=bad90()
 const pending=m.pos===3&&$('stock89')?m.ev.groups61.filter((g,i)=>canStock101(i)&&!m.stock[i]):[]
 const next=m.pos===4&&!ref?document.querySelector('.joints88[open] input:enabled:not(:checked)')?.nextElementSibling?.dataset.part66:''
 const focus=next?'正在核对 '+next+'。':''
 const context=pending.length&&!ref?'还有 '+pending.length+' 组未标记备齐，优先核对 '+pending.slice(0,3).map(g=>countedRefs101(g)[0]).join('、')+'。未标记不代表必买。':''
 const questions=['请根据作者说明区分版本，告诉我先核对哪个标记。','如何根据板名、丝印和电路确定我选对了板？','请核对现有制板资料，还缺什么信息才能打样？',ref?'请核对这个位号的型号、封装、同组用量和选装条件。':'哪些物料需要额外采购，哪些可能是选装？',ref?(host.look?.sheet70?'请根据焊盘和手册说明这个器件的方向和焊接顺序。':'请查物料和焊盘，指出安装面、如何判断方向，以及焊前要核对什么。'):'我应该先核对哪一组器件的方向？','请区分应用源码、依赖示例和成品固件，告诉我还缺哪些烧录信息。',bad.length?'异常项目为'+bad.join('、')+'。请先给出一个断电检查步骤。':'请给我本项目逐项验收的预期现象。']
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
 return '<div class="media93">'+(code&&m.photos103!==true?'<span class="pic93">'+code+'</span>':code?'<button type="button" class="pic93" data-code="'+code+'" onclick="expand93(this)" aria-label="查看 '+code+' 商品图">商品图</button>':'<span class="pic93">无料号</span>')+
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
 if(!root||m.photos103!==true)return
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
async function fetchPic93(button,retry=false){
 if(m.photos103!==true)return
 const row=button.closest('[data-row89]')
 if(!row||!button.isConnected)return
 const group=m.ev?.groups61?.[+row.dataset.row89]
 if(!group||!group.label?.trim().endsWith(' '+button.dataset.code))return
 const code=button.dataset.code,label=group.label.trim()
 const key=code+' '+label
 if(retry)images93.delete(key)
 if(!images93.has(key)){
  if(!button.isConnected)return
  while(images93.size>=90)images93.delete(images93.keys().next().value)
  images93.set(key,Promise.resolve().then(()=>host.photo93(code,label,m.id)).catch(()=>({status:'unavailable'})))
 }
 button.disabled=true;button.textContent='加载中'
 const result=await images93.get(key)
 if(!button.isConnected)return
 button.disabled=false
 if(result?.status==='ok'&&result.code===code&&result.photo?.startsWith('data:image/jpeg;base64,')){
  const img=document.createElement('img')
  img.alt=code+' 商品参考图';img.src=result.photo
  button.replaceChildren(img)
  delete button.dataset.unavailable
  button.title=result.model+' · 点击放大'
  button.setAttribute('aria-label','放大 '+code+' 商品图')
 }else{
  const different=result?.status==='different'
  button.dataset.unavailable=different?'different':'offline'
  button.textContent=different?'型号待核':code
  button.title=different?'商城型号和原表不完全一致，按原表核对。点此重试。':'暂未加载到商品图，点此重试。'
  button.setAttribute('aria-label',code+' · '+button.title)
 }
}
function expand93(button){
 const img=button.querySelector('img')
 if(!img){fetchPic93(button,true);return}
 const row=button.closest('[data-row89]'),group=m.ev.groups61[+row.dataset.row89]
 const dialog=document.createElement('dialog')
 dialog.className='zoom93'
 if(window.walk110)return walk110.zoom(dialog,img,group.label,[...row.querySelectorAll('button[data-part66]')],()=>host.link93(button.dataset.code))
 dialog.innerHTML='<button class="close93" autofocus>关闭</button><b>立创商城 · LCSC</b><div class="hero93"></div><strong>'+esc(group.label)+'</strong><p>商品图用于认外形。请按包装标签核对型号和规格。</p><div class="row66"></div>'
 const enlarged=new Image();enlarged.alt=img.alt;enlarged.src=img.src
 dialog.querySelector('.hero93').append(enlarged)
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
 const motion=!still66()&&document.documentElement.dataset.motion!=='reduce'
 target.scrollIntoView({behavior:motion?'smooth':'instant',block:'center'})
 if(motion)target.animate([{outline:'3px solid #4468ff',outlineOffset:'4px'},
   {outline:'3px solid transparent',outlineOffset:'7px'}],{duration:1800})
 else{
   target.classList.add('target101')
   clearTimeout(target.timer101)
   target.timer101=setTimeout(()=>target.classList.remove('target101'),1600)
 }
 return true
}

function network105(){return /网络转换器|Wi-?Fi.{0,8}以太网/i.test(m.title)}
function checks105(){
 return ['。断电核对电源规格、极性和焊点。按作者说明启动，对照指示灯或日志。',network105()?'。按作者首次使用说明选模式，核对网口链路、地址分配和终端能否访问目标网络。':'。一次只试一个输入，记录它对应的输出与作者演示的差异。','。使用相同接线与设置重复一次，记录两次是否一致。异常时暂停，选「异常」后向助手描述现象。']
}
function learn105(k,modelOnly=false){
 const u=m.points.find(p=>/^U\d+$/i.test(p.ref)&&p.pads?.length)
 const tips=[
  ['版本怎么比', (network105()?'probe 是探测，PHY ID 是网络收发芯片的标识，镜像指可写入的程序文件。':'')+'把原文的更新说明、工程里的板名和附件名并排看。日期相近也不能直接判为同版。'],
  ['先认位号和封装','位号是板上地址，例如 U1；封装是器件脚位和尺寸。先对照作者原理图与 BOM 的主控完整型号，再看实板接口方向、脚数和间距。'],
  ['打样前核对','Gerber 是制板图层，拼板是把多块板排到一起。先在作者原页查“板厚、层数、拼板”，再在 EDA 打样预览逐项对照外形、开槽和钻孔。未说明的工艺先问作者。'],
  ['如何判断替代件','0603 常指英制贴片尺寸，先核对尺寸制式。C 加数字通常是商城料号。替换前要同时核对规格、额定值、封装和引脚定义，不能只看外观。'],
  ['如何检查焊接','普通片阻通常无极性。LED 核对阴极标记，芯片用圆点或缺口核对 1 脚，排线座核对触点面。断电放大检查每脚是否润湿、相邻焊盘是否意外连锡。'],
  ['如何选程序','固件是编译产物，源码需要配套环境。先核对板号和芯片，再查作者的烧录工具、连接图、下载模式、文件名和地址。仅找到 BIN 不代表能直接写。'+(network105()?' 在原页找“Windows 串口烧录”和“首次使用”，若作者明确提供同版成品可跳过编译。':'')],
  ['怎样算通过','先写下作者描述的预期现象，再记录实测。异常时暂停测试，记录供电条件、指示灯和报错原文，不确定就保留未测试。']
 ][k]
 if(modelOnly)return tips
 const seen=m.reports105||[]
 const brief=seen.map(r=>esc(r.name)+' · '+r.rows+' 行物料 · '+r.programs.length+' 个程序候选 · '+r.symbols.length+' 条源码标记').join('<br>')
 return '<div class="help105"><strong>'+tips[0]+'</strong><p>'+tips[1]+'</p>'+
 (seen.length&&[0,3,5].includes(k)?'<p>'+brief+' · 同版待核</p>':'')+
 (k===1&&u?btn('查看 '+u.ref,'pick(m.points['+m.points.indexOf(u)+'])'):'')+
 tool(k===0?'对照板名与资料':'查看项目资料','files')+'</div>'
}
function files105(kind){
 const d=document.createElement('dialog')
 d.id='files105';d.className='modal66'
 if(window.walk110)return walk110.files(d,m,kind,host,part?.ref,hasSource101())
 const close=()=>d.close()
 d.onclose=()=>{d.remove()}
 const add=(type,text)=>{const e=document.createElement(type);e.textContent=text;d.append(e);return e}
 const action=(label,fn)=>{const e=add('button',label);e.onclick=()=>{close();fn()};return e}
 add('h2',kind==='coach'?'照片复核 · 仅本机':m.pos===3&&kind==='details'?'采购与选配':'项目资料')
 action('返回本步',()=>{}).className='back105'
 if(kind==='coach'){
  add('p',(part?.ref||'当前板')+' · 与右侧板图对照丝印、极性及焊点。照片仅用于目视复核，不上传、不自动判定。')
  const input=add('input','');input.type='file';input.accept='image/png,image/jpeg,image/webp'
  const img=add('img','');img.hidden=true;img.alt='实物照片'
  input.onchange=()=>{
   const file=input.files[0];if(!file)return
   if(d.reader)d.reader.abort()
   img.hidden=true
   if(!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>12*1024*1024){add('p','请选择 12 MiB 内的 PNG、JPEG 或 WebP');return}
   const reader=d.reader=new FileReader()
   reader.onload=()=>{if(d.isConnected&&reader===d.reader){img.src=reader.result;img.hidden=false}}
   reader.readAsDataURL(file)
  }
 }else{
  add('p','作者原页 · '+m.title+'　'+(m.author101?.versions||[]).join(' / '))
  if(hasSource101())action('打开作者说明 ↗',()=>host.source())
  add('p','当前工程 · '+(m.ev?.board66||m.name)+'　'+m.points.length+' 个位号')
  const chips=(m.ev?.groups61||[]).filter(g=>g.refs.some(r=>/^U\d+$/i.test(r)))
  for(const g of chips.slice(0,4))add('small',g.refs.join(' / ')+' · '+g.label)
  action('核对工程',()=>host.next(1))
  action('读取 EDA',()=>host.boards66('list'))
  action('导入 BOM 对照',()=>host.acquire84('table105'))
  action('导入工程摘要',()=>host.acquire84('circuit'))
  if(m.pos===3){
   add('h3','选配依据')
   add('p',(m.author101?.purchase||[]).join('；')||'没有明确选装说明。请对照作者 BOM 和装配说明，先核对未装、选装和替代料。')
   for(const g of m.parts101?.groups||[])if(g.reason)add('small',g.reason)
  }
  add('h3','程序与附件')
  action('导入 ZIP 或程序',()=>host.acquire84('source'))
  action('去核对程序',()=>host.next(5))
  add('p','本地 ZIP 最大 32 MiB，展开最多 64 MiB。超过时请拆分，单个程序不超过 8 MiB。导入新程序将重新核对烧录和验收。')
  for(const r of m.reports105||[]){
    add('strong',r.name+' · '+(r.size/1048576).toFixed(2)+' MiB · 版本待核')
    add('p','已解析物料 '+r.rows+' 行 · 程序候选 '+r.programs.length+' · 源码标记 '+r.symbols.length+'。目录不代表已解析，未执行工具。')
    if(r.bom?.length){
      const table=add('details','')
      const title=document.createElement('summary');title.textContent='对照附件 BOM · 前 '+r.bom.length+' 行（不自动合并采购）';table.append(title)
      for(const row of r.bom){const line=document.createElement('small');line.textContent=row.join(' · ');table.append(line)}
    }
    for(const [category,file,state] of r.items)add('small',category+' · '+file+' · '+state)
    if(r.total>r.items.length)add('small','仅列前 '+r.items.length+' 项')
  }
  for(const row of m.files||[])add('small','已识别 · '+row.name+' · '+(row.status||'未核版'))
  for(const clue of m.clues95||[])add('small','原页线索 · '+clue)
  if(!m.files.length&&!m.reports105?.length)add('small','尚未读取本地程序。附件可能需要登录后从原页下载。')
 }
 document.body.append(d);d.showModal()
}
