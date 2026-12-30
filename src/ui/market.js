function parseOffers(text,rows){
 const keys=rows.flatMap(({line:l},i)=>[l.code,l.model].filter(x=>x&&x.length>=4).map(x=>[x.toUpperCase(),i]))
 const lines=text.normalize('NFKC').replace(/\r/g,'').split('\n').map(s=>s.trim()).filter(Boolean)
 const out=[]
 for(const raw of lines){
  const s=raw.toUpperCase().replace(/(?<=\d)\s*[·。]\s*(?=\d)/g,'.').replace(/\s*\.\s*/g,'.')
  const short=s.replace(/\s/g,'')
  const matches=[...new Set(keys.filter(([k])=>new RegExp('(?:^|[^A-Z0-9-])'+k.replace(/[.*+?^${}()|[\]\\]/g,'\\short.includes(k)')+'(?=$|[^A-Z0-9-]|X[0-9])').test(short)||s.split(/[|｜\t\s]+/).includes(k)).map(x=>x[1]))]
  const direct=raw.split(/[|｜\t]/).map(s=>s.trim())
  const quantity=short.match(/(?:[×*]|(?:数量|件数|实购)[:：]?|X(?=\d))(\d{1,6})(?=[件个只片包¥元]|$|实付|金额|小计|合计)/)
  const amount=short.match(/(?:实付|小计|合计|金额)[:：]?¥?(\d+(?:\.\d+)?)/)
  const money=[...short.matchAll(/¥(\d+(?:\.\d+)?)/g)]
  const fmt=direct.length===3&&/^\d+$/.test(direct[1])&&/^\d+(?:\.\d+)?$/.test(direct[2])
  const q=fmt?direct[1]:quantity?.[1]||''
  const cost=fmt?direct[2]:amount?.[1]||(!/单价|原价|运费|优惠|店铺|订单总/.test(short)&&money.length===1?money[0][1]:'')
  if(!matches.length&&out.length&&!fmt&&(q||cost)&&!/运费|总计|合计|优惠|订单/.test(short)){
   const prev=out.at(-1)
   if(prev.idx>=0&&(!q||!prev.qty)&&(!cost||!prev.total)){
    prev.qty=prev.qty||q;prev.total=prev.total||cost;prev.raw+=' / '+raw;continue
   }
  }
  if(matches.length||q||cost||fmt)out.push({raw,idx:matches.length===1?matches[0]:-1,qty:q,total:cost})
 }
 return out
}
function cheapest(state,entries){
 const paid=entries.filter(o=>o.paid),offers=entries.filter(o=>!o.paid)
 const sum=a=>a.reduce((v,o)=>v+o.cost,0)
 const unique=a=>[...new Map(a.map(o=>[o.shop,o])).values()]
 const spent=sum(paid)+sum(unique(paid).map(o=>({cost:o.ship})))
 const shops=unique(offers).map(o=>o.shop)
 if(shops.length>12)throw Error('最多同时对比 12 家店铺。')
 let dp=new Map([[0,{cost:0,cart:[]}]]),missing=[]
 for(const [idx,r] of state.rows.entries()){
  const need=Math.max(0,state.build*r.line.qty+r.extra-r.stock-paid.filter(o=>o.idx===idx).reduce((a,o)=>a+o.qty,0))
  if(!need)continue
  const opts=offers.filter(o=>o.idx===idx)
  if(!opts.length){missing.push(r.line.refs.join('/'));continue}
  const next=new Map()
  for(const [mask,node] of dp)for(const o of opts){
   const flag=1<<shops.indexOf(o.shop),key=mask|flag,n=Math.ceil(need/o.qty)
   const cost=node.cost+n*o.cost+((mask&flag)?0:o.ship)
   if(!next.has(key)||next.get(key).cost>cost)next.set(key,{cost,cart:[...node.cart,{...o,n,need}]})
  }
  dp=next
 }
 return {spent,missing,...[...dp.values()].sort((a,b)=>a.cost-b.cost)[0]}
}
function market(root,state,core){
 const section=el('section','','market')
 root.append(section)
 const ledger=state.ledger??=[]
 const amount=x=>/^\d{1,6}(\.\d{1,2})?$/.test(x.trim())?Math.round(Number(x)*100):NaN
 function add(shop,fee,paid,items){
  const name=shop.trim(),ship=amount(fee)
  const batch=items.map(x=>({idx:x.idx,qty:Number(x.qty),cost:amount(x.total),shop:name,ship,paid}))
  if(!name||!Number.isFinite(ship)||!batch.length||batch.some(x=>!Number.isInteger(x.idx)||x.idx<0||x.idx>=state.rows.length||!Number.isInteger(x.qty)||x.qty<1||x.qty>100000||!Number.isFinite(x.cost))){
   return '请填写店铺、明确运费、数量、整包总价，匹配位号并勾选已核对行。'}
  if(ledger.some(o=>o.shop===name&&o.paid===paid&&ship!==o.ship)){return '同一店铺运费不一致。分单请改用另一个订单名。'}
  if(ledger.length+batch.length>250||new Set([...ledger,...batch].filter(o=>!o.paid).map(o=>o.shop)).size>12){return '最多 250 条记录、12 家报价店。'}
  if(batch.some((o,i)=>[...ledger,...batch.slice(0,i)].some(v=>v.shop===name&&v.idx===o.idx&&v.paid===paid&&v.cost===o.cost&&v.qty===o.qty))){return '发现重复记录，请先检查或修改订单名。'}
  ledger.push(...batch)
 }
 async function recognize(f){
    if(f.size>8*1024*1024)throw Error()
    const src=await new Promise((yes,no)=>{let fr=new FileReader();fr.onload=()=>yes(fr.result);fr.onerror=no;fr.readAsDataURL(f)})
    const r=await window.pywebview.api.receipt_ocr(src)
    if(!r.text)throw Error()
    return r.text
 }
 const ids=state.rows.map(r=>[r.line.code,r.line.model,r.line.refs])
 async function read(f){
   if(f.size>300000)throw Error()
   const d=JSON.parse(await f.text())
   if(JSON.stringify(ids)!==JSON.stringify(d.ids)||!Array.isArray(d.items)||d.items.length>250)throw Error()
   const seen=new Map()
   const all=d.items.map(({idx,qty,cost,shop,ship,paid})=>{
    if(!Number.isInteger(idx)||idx<0||idx>=state.rows.length||!Number.isInteger(qty)||qty<1||qty>100000||typeof shop!=='string'||!shop.trim()||typeof paid!=='boolean'||![ship,cost].every(n=>Number.isInteger(n)&&n>=0&&n<100000000))throw Error()
    const k=paid+shop;if(seen.has(k)&&seen.get(k)!==ship)throw Error()
    seen.set(k,ship);return {idx,qty,cost,shop,ship,paid}
   })
   cheapest(state,all)
   return all
 }
 function save(){
  const a=el('a',''),url=URL.createObjectURL(new Blob([JSON.stringify({ids,items:ledger})],{type:'application/json'}))
  a.href=url;a.download='ForgeLab-market.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),10000)
 }
 if(globalThis.supply110)return supply110.market(section,{state,core,ledger,add,read,save,recognize,parseOffers,cheapest})
 const btn=(name,fn)=>{const b=el('button',name,'usage');b.onclick=fn;return b}
 const field=(tag,txt,v)=>{const x=el(tag,'');x.placeholder=txt;x.setAttribute('aria-label',txt);x.value=v;return x}
 const select=(values,i)=>{const s=el('select','');values.forEach((v,j)=>s.add(new Option(v,String(j))));s.selectedIndex=i;return s}
 const cash=c=>'¥'+(c/100).toFixed(2)
 const top=el('div','','costSummary'),list=el('div',''),suggest=el('div','')
 const bar=el('div','','wActions'),shop=field('input','平台和店铺，如淘宝·甲店',''),fee=field('input','本单运费（包邮填 0）','')
 const mode=select(['待买报价','已经买了'],0)
 bar.append(mode,shop,fee)
 const area=field('textarea','每行一件商品。如 CH32V003F4U6 | 1 | 1.55 或 C5252714 ×10 实付3.68','')
 const notice=el('p',''),preview=el('div',''),buttons=el('div','','wActions')
 const file=el('input','');file.type='file';file.accept='image/png,image/jpeg';file.multiple=true;file.hidden=true
 section.append(el('h3','跨店比价 · 已买记账'),el('small','截图仅本机 OCR，请先裁掉姓名和地址。支持粘贴图片到文字框。报价按人民币计算，合计只含元器件与各店运费。'),el('p','独立于上方示例价。沿用装配片数、库存和备损；不要把已买记录再填进库存。按店分批导入，每行写型号或立创编号、数量、这批商品总价（不含运费）。'),top,suggest,bar,area,buttons,notice,preview,list,file)
 section.append(el('small','按店名合并运费，已买和待买各算一次。不同订单请在店名后加序号。报价按整包重复购买，同种料只选一家。优惠后包价和运费请按结算页填。数据只在本机，本次使用后请导出。'))
 let draft=[]
 function draw(items){
  preview.replaceChildren();draft=[]
  for(const it of items){
   const row=el('div','','wActions'),pick=select(['未匹配，请选物料',...state.rows.map(r=>r.line.refs.join('/')+' '+r.line.model)],it.idx+1)
   const qty=field('input','数量',it.qty),cost=field('input','整包金额',it.total),ok=el('input','')
   ok.type='checkbox';ok.title='核对后勾选'
   const label=el('label','已核对');label.prepend(ok)
   row.append(pick,qty,cost,label)
   preview.append(el('small',it.raw),row)
   draft.push({pick,qty,cost,ok})
  }
  if(draft.length)preview.append(btn('确认加入勾选行',commit))
 }
 function commit(){
  const batch=draft.filter(x=>x.ok.checked).map(x=>({idx:x.pick.selectedIndex-1,qty:x.qty.value,total:x.cost.value}))
  const error=add(shop.value,fee.value,mode.selectedIndex===1,batch)
  if(error){notice.textContent=error;return}
  const remain=draft.filter(x=>!x.ok.checked).map(x=>({idx:x.pick.selectedIndex-1,qty:x.qty.value,total:x.cost.value,raw:x.pick.parentElement.previousElementSibling.textContent}))
  draw(remain);if(!remain.length)area.value=''
  notice.textContent='已录入 '+batch.length+' 项。';update()
 }
 const parse=()=>{const rows=parseOffers(area.value,state.rows);if(rows.length>100){notice.textContent='请分批处理，每批不超过 100 行。';return}
 draw(rows);notice.textContent=rows.length?'请核对原文，尤其是小数点、件数、商品总价与型号后缀。未勾选不入账。':'未识别到物料，请手填一行。'}
 async function scan(files){
  if(!window.pywebview?.api?.receipt_ocr){notice.textContent='截图识别请用 ForgeLab 桌面端或比价助手启动器。';return}
  if(files.length>8){notice.textContent='每批最多 8 张。';return}
  let failed=0
  for(const [i,f] of files.entries()){
   notice.textContent='本机识别 '+(i+1)+' / '+files.length
   try{
    const text=await recognize(f)
    area.value+=(area.value?'\n':'')+text
   }catch{failed++}
  }
  parse();if(failed)notice.textContent+=' 有 '+failed+' 张未识别，请裁剪后重试或粘贴文字。'
 }
 file.onchange=()=>{scan([...file.files]);file.value=''}
 area.onpaste=e=>{const files=[...e.clipboardData.files];if(files.length){e.preventDefault();scan(files)}}
 area.ondragover=e=>e.preventDefault()
 area.ondrop=e=>{e.preventDefault();scan([...e.dataTransfer.files])}
 buttons.append(btn('批量识别文字',parse),btn('选截图 · 支持粘贴和拖放',()=>file.click()),btn('手动添加',()=>draw([{raw:'自定义商品',idx:-1,qty:1,total:''}])))
 if(core)buttons.append(btn('查看公开报价样例',()=>{
  mode.selectedIndex=0;shop.value='云汉芯城';fee.value='';area.value='C2937625 | 50 | 5.64\nC455280 | 10 | 3.59\nC5252714 | 10 | 3.68';parse()
  notice.textContent='云汉公开首档，非实时结算。普通内地小额订单，广东 10 元、江浙沪 15 元、其他 18 元。请确认库存、运费和单价后勾选。'
 }))
 const restore=el('input','')
 restore.type='file';restore.accept='.json';restore.hidden=true;section.append(restore)
 restore.onchange=async()=>{
  try{
   const all=await read(restore.files[0])
   if(confirm('用文件中的 '+all.length+' 行替换本次比价和已购记录？')){ledger.splice(0,ledger.length,...all);update()}
  }catch{notice.textContent='账本格式错误或与当前板的物料不一致。'}finally{restore.value=''}
 }
 buttons.append(btn('导出本地账本',save),btn('恢复账本',()=>restore.click()))
 function update(){
  list.replaceChildren();suggest.replaceChildren()
  if(!state.valid){top.textContent='请先修正上方数量和费用。';return}
  const r=cheapest(state,ledger)
  top.textContent='已花 '+cash(r.spent)+' · '+(r.missing.length?'已覆盖部分最低追加 ':'最低追加 ')+cash(r.cost)+(r.missing.length?' · 缺 '+r.missing.length+' 组报价':' · 料款含运费共 '+cash(r.spent+r.cost))
  if(r.missing.length)suggest.append(el('p','未覆盖 · '+r.missing.join('、')+'。补齐前不估整板最低价。'))
  for(const name of new Set(r.cart.map(x=>x.shop))){
   const items=r.cart.filter(x=>x.shop===name)
   suggest.append(el('b',name+' · 运费 '+cash(items[0].ship)),el('p',items.map(x=>state.rows[x.idx].line.refs.join('/')+' 缺 '+x.need+'，买 '+x.n+' 包 × '+x.qty+' 件 '+cash(x.cost*x.n)).join(' ｜ ')))
  }
  for(const [i,v] of ledger.entries()){
   const row=el('div',(v.paid?'已买':'报价')+' · '+v.shop+' · '+state.rows[v.idx].line.refs.join('/')+' · '+v.qty+' 件 '+cash(v.cost)+' · 单运费 '+cash(v.ship))
   row.append(btn('移除',()=>{ledger.splice(i,1);update()}));list.append(row)
  }
 }
 state.repaint=update;update()
}
