const examples={
 C14445:[100,.010305,'大联芯城 · 100+'],C60474:[100,.01],C315248:[50,.071802,'大联芯城 · 50+ 库存待查'],
 C7379998:[20,.17843,'华秋 · 20+'],C2840012:[2,.6],C2937625:[1,.25],
 C434448:[10,.1],C25905:[100,.005],C60490:[100,.005],C17168:[100,.005],
 C455280:[10,.3587,'云汉 · 10+'],C5299908:[1,2],C5252714:[10,.4156,'立创 · 10+ 原价'],C47773:[1,1]
}
function budgetFor(board,core){
 const rows=board.lines.map(line=>{
  const sample=core&&Object.hasOwn(examples,line.code)?examples[line.code]:null
  return {line,stock:0,extra:0,min:sample?.[0]??1,pack:1,unit:sample?.[1]??'',source:sample?(sample[2]||'假设'):'待填'}
 })
 return {rows,build:1,pcb:0,ship:9,tools:0,consumables:0}
}
function priceRow(row,n){
 const need=row.line.qty*n,short=Math.max(0,need+row.extra-row.stock)
 const order=short?Math.ceil(Math.max(short,row.min)/row.pack)*row.pack:0
 return {need,order,cost:order*Number(row.unit),missing:order>0&&row.unit===''}
}
function pcbAdvice(root,board,core){
 const info=board.preview||{},w=info.width,h=info.height
 const p=t=>root.append(el('p',t))
 p('优先方案 · 领券打 5 片裸板，先买料装 1 片。其余留作练习。不开通代贴。')
 p(w&&h?'板框中心线约 '+w.toFixed(2)+' × '+h.toFixed(2)+' mm · '+(Math.min(w,h)>=10&&Math.max(w,h)<=100?'符合尺寸项，仍需核验其他条件。':'不在普通免费券尺寸范围。'):'未确认板框尺寸，请在板厂预览核对长宽，普通券每边 10–100 mm。')
 p(info.double_hint?'文件仅见顶、底铜，按双层板核对。':'层数待核实，勿按默认值减少铜层。')
 p('① 先查券。持 EDA 专用券时从嘉立创 EDA 原生工程发起，勿假定单传 ZIP 可抵扣。通用券再按页面要求上传 Gerber。')
 p('② 按券试填 · 单片出货、不拼板、5 片、正常交期。常规 FR-4 可先核对 1.6 mm、绿油、无铅 OSP 券。板厚和材质是建议，非工程实测。')
 p('③ 预览板边、孔和接口，再核对实际板厚、铜厚及设计规则。若有阻抗或特殊工艺要求，保留设计要求并重新计价。')
 p('④ 看结算明细。板费抵到 0 元才按免费算，运费另计。优惠变化以账户和审核结果为准。')
 if(core)p('这块板有 0402 和 0.4 mm 间距的 QFN。先确认能借到放大、回流及检查工具。只用普通烙铁无法目视确认底部焊点。')
}
function budgetQuote110(state){
  const invalid=!state.valid,cash=v=>'¥'+v.toFixed(2)
  let total=0,missing=0,used=0,parts=0
  const estimates=state.rows.map(r=>{
   const q=priceRow(r,state.build)
   total+=q.cost;missing+=Number(q.missing);used+=Number(r.unit)*r.line.qty;parts+=q.order
   return [q.need,invalid?'—':q.order,invalid||q.missing?'待核':cash(q.cost),r.source,invalid?'—':r.stock+q.order-q.need-r.extra]
  })
  const gross=total+state.pcb+state.ship+state.tools+state.consumables
  const summary=invalid?'请修正空白或超范围数量。':missing?'还有 '+missing+' 组缺价，已知购料小计 '+cash(total)+'，暂不计算总额。':'需买 '+parts+' 件 · 购料 '+cash(total)+' · 本次预算 '+cash(gross)+' · 每片分摊 '+cash(gross/state.build)+(state.rows.some(r=>r.unit==='')?'':' · 单板净用料 '+cash(used))
  return {estimates,summary}
}
function saveBudget110(state,summary){
  const clean=v=>String(v??'').replace(/[\r\n\t]/g,' ').replace(/^\s*[=+@-]/,m=>"'"+m)
  const rows=[['位号','型号','立创编号','封装','单板','需用','库存','备损','起购','倍数','单价','应买','余料','小计','依据']]
  for(const r of state.rows){
   const l=r.line,q=priceRow(r,state.build)
   rows.push([l.refs.join('、'),l.model||l.spec,l.code,l.pkg,l.qty,q.need,r.stock,r.extra,r.min,r.pack,r.unit,q.order,r.stock+q.order-q.need-r.extra,q.missing?'待核':q.cost.toFixed(2),r.source])
  }
  rows.push([],['装配片数','板费','运费','工具','耗材'],[state.build,state.pcb,state.ship,state.tools,state.consumables],[summary],['预算示例，非订单。核对小批量价格、库存和运费。'])
  const a=el('a',''),url=URL.createObjectURL(new Blob(['\ufeff'+rows.map(row=>row.map(clean).join('\t')).join('\r\n')],{type:'text/tab-separated-values;charset=utf-8'}))
  a.href=url;a.download='ForgeLab-budget.tsv';a.click();setTimeout(()=>URL.revokeObjectURL(url),10000)
}
function shopping(root,state,core){
 if(globalThis.supply110){
  const host=el('div','');root.append(host)
  supply110.budget(host,{state,core,quote:budgetQuote110,save:saveBudget110})
  return market(root,state,core)
 }
 const row=el('div','','costGrid'),summary=el('div','','costSummary'),wrap=el('div','','bomwrap budgetWrap')
 const table=el('table',''),head=el('tr','')
 const fields=[]
 function input(obj,key,title,limit,small=false){
  const field=el('input','');field.required=key!=='unit';field.type='number';field.min=['min','pack','build'].includes(key)?'1':'0';field.max=String(limit)
  field.step=small?'any':'1';field.value=obj[key];field.setAttribute('aria-label',title)
  fields.push([field,obj,key])
  field.oninput=()=>{if(field.checkValidity()&&field.value!=='')obj[key]=Number(field.value)
   else if(key==='unit')obj[key]=''
   if(obj.line&&['min','unit','pack'].includes(key))obj.source='手填'
   paint()}
  return field
 }
 for(const [k,label] of [['build','实际装几片'],['pcb','券后板费'],['ship','合计运费'],['tools','工具和下载器'],['consumables','耗材及其他']]){
  const f=el('label',label);f.append(input(state,k,label,k==='build'?5:100000,k!=='build'));row.append(f)
 }
 root.append(el('p','默认自己买料并焊接。金额均为人民币。运费暂填 9 元，工具、耗材和板费暂按已有或已抵扣。请改为实际金额。'),row,summary)
 root.append(el('p',core?'演算示例 · 标有商家的行采用公开价格梯度，其余为假设。不同商家不能合并结算，未计实际分包运费。起购栏为试算起点，非统一最低起订量。':'单价留空代表待询价。请填写小批量单价、最少购买量和包装倍数。'))
 for(const t of ['位号 / 型号 / 编号','需用','已有','备损','起购','倍数','单价','应买','余料','小计','依据'])head.append(el('th',t))
 table.append(head)
 const cells=state.rows.map(r=>{
  const l=r.line,tr=el('tr',''),label=el('td',l.refs.join('、'))
  label.append(el('div',l.model||l.spec),el('small',(l.code||'待查')+' · '+l.pkg))
  const a=el('td',''),b=el('td',''),c=el('td',''),s=el('td','')
  tr.append(label,a)
  for(const key of ['stock','extra','min','pack','unit']){
   const td=el('td','');td.append(input(r,key,l.refs.join('、')+key,100000,key==='unit'));tr.append(td)
  }
  const balance=el('td','');tr.append(b,balance,c,s);table.append(tr);return [a,b,c,s,balance]
 })
 function paint(){
  const invalid=fields.some(([f,o,k])=>!f.checkValidity()||(f.value===''&&k!=='unit'))
  state.valid=!invalid;state.repaint?.()
  const result=budgetQuote110(state)
  result.estimates.forEach((row,i)=>row.forEach((value,j)=>cells[i][j].textContent=value))
  summary.textContent=result.summary
 }
 wrap.append(table);root.append(wrap);paint()
 const download=el('button','导出备料试算表（TSV）','primary')
 download.onclick=()=>{
  if(fields.some(([f])=>!f.checkValidity())){summary.textContent='请先修正输入。';return}
  saveBudget110(state,summary.textContent)
 }
 root.append(download)
 root.append(el('p','应买量先扣库存并加备损，再按起购量与包装倍数上取整。买够一板的剩余物料可继续使用。改装配数量后要复查对应价格档。余料已扣除备损。预算未随进度保留，请单独导出。'))
 const spare=el('details','')
 spare.append(el('summary','可选代贴范围 · 默认不选'),el('p',core?'U1、U3、D1、LED、按钮和阻容是表贴候选。U2 需核实固定脚与工艺。H1、H2、H3 是通孔排针，优先自己焊。':'按实际封装区分表贴和插件，先查物料匹配。'),el('p','只有平台确认料号、库存、方向、工艺和报价后才能扣掉代贴物料。本表按全自焊计算，未计代贴费。'))
 root.append(spare)
 market(root,state,core)
}