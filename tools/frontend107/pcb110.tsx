import { Fragment, useState, type ReactNode } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { flushSync } from 'react-dom'
import { Button } from './button'
import { Input, NativeSelect } from './controls108'

type Action = () => void
type IndexAction = (index: number) => void
const roots = new WeakMap<Element, Root>()
let revision = 0

// The same coaching surface serves several pages. Remount the page on each
// deliberate navigation so that draft measurements never leak between steps.
function mount(target: Element, page: ReactNode) {
  let root = roots.get(target)
  if (!root) {
    root = createRoot(target)
    roots.set(target,root)
  }
  flushSync(() => root.render(<Fragment key={++revision}>{page}</Fragment>))
}

type SketchProps = {
  labels: string[]
  phase: IndexAction
  explode: Action
  reset: Action
  close: Action
  load?: Action
  cached: boolean
}
function Sketch({labels,phase,explode,reset,close,load,cached}: SketchProps) {
  return <>
    <div className="row66">{labels.map((label,i)=>
      <Button key={label} variant="ghost" onClick={()=>phase(i)}>{label}</Button>)}</div>
    <div className="row66">
      {load && <Button id="load67" variant="ghost" onClick={load}>{cached?'查看已加载模型':'从 EDA 加载器件模型'}</Button>}
      <Button id="explode110" variant="ghost" onClick={explode}>展开分层</Button>
      <Button variant="ghost" onClick={reset}>重置视角</Button>
      <Button className="blue" onClick={close}>返回 2D</Button>
    </div>
    <small/>
  </>
}

type ModelProps = {
  refs: string[]
  layers: boolean
  reset: Action
  sketch: Action
  close: Action
  zoom: Action
  display: IndexAction
}
function Model({refs,layers,reset,sketch,close,zoom,display}: ModelProps) {
  const [skin,setSkin] = useState(1)
  return <>
    <div className="row66">
      <NativeSelect id="stepRefs67" aria-label="定位真实 STEP 器件">
        <option value="">全部 · {refs.length} 个位号</option>
        {refs.map(ref=><option key={ref} value={ref}>{ref}</option>)}
      </NativeSelect>
      <Button variant="ghost" onClick={zoom}>局部放大</Button>
      <Button variant="ghost" onClick={reset}>重置视角</Button>
      <Button variant="ghost" onClick={sketch}>装配示意</Button>
      <Button className="blue" onClick={close}>返回 2D</Button>
    </div>
    <small>已加载工程模型 · {refs.length} 个位号可定位 · {layers?'工程图层增强色':'未匹配板面，查看 2D 线路'}</small>
    {layers&&<div id="skin71">
      {['原模型','线路与丝印','透视器件'].map((label,i)=>
        <Button key={label} variant="ghost" aria-pressed={i===skin} onClick={()=>{display(i);setSkin(i)}}>{label}</Button>)}
    </div>}
  </>
}

type Guide = {
  i: number
  initial: number
  desc: string
  guide: {rows:[string,string][];pin:boolean}
  p: {ref:string;label?:string;bom?:string;ambiguous70?:boolean;manual70?:string;pair70?:Pair}
  manual?: {domain:string;status:string;modelPage?:number;pinPage?:number;pages:number[];lines:string[]}
  searching?:boolean
  failed?:boolean
}
type CoachProps = {coach:Guide;page:IndexAction;one:Action;ask:Action;finish:Action}
function Coach({coach:{i,initial,p,guide,desc},page,one,ask,finish}:CoachProps) {
  const [title,body]=guide.rows[i]
  return <>
    <div className="head68"><b>{p.ref}　{title}</b><small>装配参考　{i+1} / 5</small></div>
    <div className="meter68">{guide.rows.map(([label],j)=>
      <Button variant="ghost" key={j} title={label} aria-label={label} className={j<=i?'lit':''} onClick={()=>page(j)}/>)}</div>
    <div id="pins69"/><p>{body}</p><div id="source70"/>
    <details open={i===initial}><summary>助手答复与工程依据</summary><p>{desc}</p><small>{p.label||p.bom||'型号待核'}</small></details>
    <div className="actions68">
      {i>0&&<Button variant="ghost" onClick={()=>page(i-1)}>上一步</Button>}
      {guide.pin&&<Button variant="ghost" onClick={one}>二维 1 脚</Button>}
      <Button variant="ghost" onClick={ask}>追问</Button>
      <Button className="next68" onClick={()=>i===4?finish():page(i+1)}>{i===4?'结束预习':'下一步'}</Button>
    </div>
  </>
}

type Port = {ref:string;signals:string[];side:string;model:string;matched:number}
type Pair = {left:Port;right:Port;board:string;hits:number[];reverse:boolean}
type SourceProps = {coach:Guide;pin:(value:string)=>void;search:Action}
function Source({coach,pin,search}:SourceProps){
  const {p,manual}=coach, pair=p.pair70
  if(p.ambiguous70)return <small>有多组跨板候选，请先核实另一端的板名和接口。</small>
  if(pair){
    const {left:a,right:b,hits,reverse}=pair
    const n=a.signals.length
    const order=[...a.signals.map((_,i)=>i+1).filter(i=>!hits.includes(i)),...hits]
    return <details className="pair70" open={coach.i===4}>
      <summary>跨板核对 · {pair.board} / {b.ref}　{hits.length}/{n} 同名</summary>
      <small>本板 → 对端 · 差异优先 · 点击定位本板</small>
      <div className="grid70">{order.map(k=>{
        const other=reverse?n-k+1:k, same=hits.includes(k)
        return <Button variant="ghost" key={k} className={same?'same':'check'} onClick={()=>pin(String(k))}>
          <span>{k}　{a.signals[k-1]}</span><span>{other}　{b.signals[other-1]}</span><small>{same?'同名':'待核'}</small>
        </Button>
      })}</div>
      <p>{a.model} · {a.side} ↔ {b.model} · {b.side}</p>
      <small>原理图与 PCB 同名脚数　当前板 {a.matched} · 另一板 {b.matched}。未匹配不等于接错。</small>
    </details>
  }
  if(!p.manual70)return null
  return <div className="sheet70">{manual?<details open>
    <summary>{p.manual70} · {manual.domain}</summary>
    <small>{manual.status}{manual.modelPage?' · 型号 p.'+manual.modelPage:''}{manual.pinPage?' · 引脚 p.'+manual.pinPage:''}</small>
    {manual.pages.map((v,i)=><p key={i}>第 {v} 页　{manual.lines[i]}</p>)}
  </details>:<>
    <Button variant="ghost" onClick={search}>{coach.searching?'正在查找厂商 PDF…':'联网核对手册 · '+p.manual70}</Button>
    {coach.failed&&<small>未取得对应资料，请重新读取板图或稍后重试。</small>}
  </>}</div>
}

type Net = {name:string;pin:string}
type RouteProps = {
  title:string;list:Net[];index:number;supply:Net[];drawable:boolean
  note:string;head:string;count:number;nodes:string;desc:string;i:number;total:number
  choose:IndexAction;exit:Action;meter?:Action;ask:Action;show:IndexAction
}
function Route({title,list,index,supply,drawable,note,head,count,nodes,desc,i,total,choose,exit,meter,ask,show}:RouteProps){
  return <>
    <div className="head68"><b>{title}</b>
      <NativeSelect id="nets72" aria-label="选择网络" defaultValue={index} onChange={e=>choose(+e.currentTarget.value)}>
        {list.map((net,j)=><option key={j} value={j}>{net.pin} 脚 · {net.name.startsWith('$')?'内部网':net.name}</option>)}
      </NativeSelect>
    </div>
    {supply.length>1&&supply.includes(list[index])&&<div className="rails72">{supply.map(net=>
      <Button key={list.indexOf(net)} variant="ghost" aria-pressed={net===list[index]} onClick={()=>choose(list.indexOf(net))}>{net.pin} 脚 {net.name}</Button>)}</div>}
    <div className="legend72">{drawable?<><i style={{color:'#ffbf28'}}>●</i> 顶层　<i style={{color:'#39eaff'}}>●</i> 底层　<i style={{color:'#ff83df'}}>●</i> 过孔　·　透视展示</>:'仅列端点，未绘制路径'}</div>
    <p>{note}</p>
    <details><summary>{head} · {count} 个端点</summary><p>{nodes}</p><small>按几何邻近依次展示，含同网分支。未检查全部铺铜、导通或电流方向。</small></details>
    <details><summary>{desc.startsWith('本地工程定位')?'本机复核提示':'助手讲解'}</summary><p>{desc}</p></details>
    <div className="actions68">
      <Button variant="ghost" onClick={exit}>装配</Button>
      {meter&&<Button variant="ghost" onClick={meter}>万用表</Button>}
      <Button variant="ghost" onClick={ask}>追问</Button>
      {drawable&&<Button variant="ghost" onClick={()=>show(i)}>重播</Button>}
      {i>0&&<Button variant="ghost" onClick={()=>show(i-1)}>上段</Button>}
      {total>1&&<Button className="next68" onClick={()=>show((i+1)%total)}>{i===total-1?'回到开头':'下段'} {i+1}/{total}</Button>}
    </div>
  </>
}

type MeterProps = {
  i:number;why:string;rail:boolean;red:string;net:string;black:string;port:string
  gap:number;has:boolean;last:string;refs:string[];review:boolean;desc:string;canBack:boolean
  part:IndexAction;show:Action;exit:Action;back:Action;ask:Action
}
function Meter({i,why,rail,red,net,black,port,gap,has,last,refs,review,desc,canBack,part,show,exit,back,ask}: MeterProps){
  return <>
    <div className="head68"><b>万用表练习 · {why?'复核':(i+1)+'/2 '+(i?(rail?'输出支路':'升压输出'):'输入供电')}</b><small>模拟 · 不接实物</small></div>
    <div className="probe73"><b>红 ＋ {red} {net}</b><b>黑 − {black} GND</b><small>{port}</small></div>
    {!has&&<small>二维焊盘定位 · 无已配准 STEP。</small>}
    {last&&<strong>{last}</strong>}
    <p>{why||(i?(rail?'记录输出与输入的差异，目标电压以当前版资料为准。':'输入符合练习设定。比较输出与 10 V 目标，观察是否升压。'):'黑线接 COM，红线接 V，选直流电压 V⎓ 自动档或高于预期的量程，并联读数。不要用电流孔、电阻或通断档。')}</p>
    {refs.length>0&&<div className="actions68">断电外观复核 {refs.map((r,j)=><Button key={j} variant="ghost" onClick={()=>part(j)}>看 {r}</Button>)}
      <Button variant="ghost" onClick={show}>测点</Button></div>}
    {!why&&<form id="meterForm73">
      <Input aria-label="模拟直流电压" id="volts73" maxLength={18} inputMode="decimal" placeholder="模拟读数 · V 或 mV" required/>
      <Button className="next68" type="submit">记录读数</Button><small role="alert" id="err73"/>
    </form>}
    <details><summary>表笔与安全边界 · 间距 {gap.toFixed(2)} mm</summary>
      <p>仅作模拟。{rail?'未确认额定电压，':'场景假定屏幕应亮、VCC 约 3.3 V、升压目标 10 V，'}分支阈值仅用于练习。实板需另核板版、额定值、测试点可达性和绝缘条件。请勿直接探触细脚、开关节点或相邻小焊盘，无法可靠固定表笔就停止。断电再改接，异常发热立即停止。</p>
    </details>
    <details open={!!why&&review}><summary>助手说明</summary><p>{desc}</p></details>
    <div className="actions68"><Button variant="ghost" onClick={exit}>退出</Button>
      {canBack&&<><Button variant="ghost" onClick={back}>改读数</Button><Button className="next68" onClick={ask}>请 AI 复核</Button></>}
    </div>
  </>
}

type BuildProps = {
  caption:string;phase:string;size:number;busy:boolean;message:string;fix:string;advice?:string
  margin:number|null;done:boolean;ready:boolean;compat:boolean;actions:{verb:string;label:string;primary:boolean}[]
  dispatch:(verb:string)=>void
}
function Build({caption,phase,size,busy,message,fix,advice,margin,done,ready,compat,actions,dispatch}:BuildProps){
  return <>
    <small>{caption}</small><strong>{phase||'检查'}　{done?Math.ceil(size/1024)+' KiB':''}</strong>
    {busy&&<progress aria-label="构建中"/>}
    <div className="progress96">{message||'请重试'}</div>
    {compat&&<details><summary>兼容配置改了什么</summary><small>{fix}</small>
      {ready&&<Button variant="ghost" onClick={()=>dispatch('start')}>按作者配置尝试</Button>}</details>}
    {advice&&<div className="answer96">DeepSeek 建议 · {advice}</div>}
    {margin!==null&&margin<65536&&<strong style={{color:'#96500b',fontSize:14}}>应用分区只剩 {margin.toLocaleString('en-US')} 字节，修改代码后需重新检查大小。</strong>}
    {done&&<small>已打包 LittleFS 屏幕资源。此工程是双应用分区，暂不能交给单分区助手写入。请按作者说明核对下载方式，不要只写 firmware.bin。</small>}
    <div className="row66">{actions.map(({verb,label,primary})=>
      <Button key={verb} variant={primary?'default':'ghost'} className={primary?'blue':''} onClick={()=>dispatch(verb)}>{label}</Button>)}</div>
  </>
}

type PinsProps={list:string[];selected:string;model:boolean;label:(pin:string)=>string;select:(pin:string)=>void}
export function installPcb110(){
  Object.assign(window,{pcb110:{
    sketch:(root:Element,props:SketchProps)=>mount(root,<Sketch {...props}/>),
    model:(root:Element,props:ModelProps)=>mount(root,<Model {...props}/>),
    coach:(root:Element,props:CoachProps)=>mount(root,<Coach {...props}/>),
    source:(root:Element,props:SourceProps)=>mount(root,<Source {...props}/>),
    route:(root:Element,props:RouteProps)=>mount(root,<Route {...props}/>),
    meter:(root:Element,props:MeterProps)=>mount(root,<Meter {...props}/>),
    build:(root:Element,props:BuildProps)=>mount(root,<Build {...props}/>),
    status:(root:Element,message:string)=>mount(root,<strong>{message}</strong>),
    answer:(root:Element,ref:string,answer:string,ask:Action)=>mount(root,<>
      <b>复刻助手 · {ref}</b> {answer}<Button variant="ghost" onClick={ask}>返回对话</Button>
    </>),
    pins:(root:Element,{list,selected,model,label,select}:PinsProps)=>mount(root,<>
      <small>{model?'3D 引脚':'2D 焊盘'}</small>{list.map(n=>
        <Button key={n} variant="ghost" data-pin69={n} aria-pressed={selected===n}
          title={label(n)} onClick={()=>select(n)}>{n}</Button>)}
    </>),
    photo:(root:Element)=>mount(root,<><label>＋ 读表照片<Input type="file" accept="image/jpeg,image/png,image/webp" hidden/></label>
      <img hidden alt="待发送照片"/><Button type="button" variant="ghost" hidden>发送此图给 DeepSeek</Button><small role="status"/></>),
    candidate:(root:Element,use:Action)=>mount(root,<Button variant="ghost" type="button" onClick={use}>填入，待确认</Button>)
  }})
}
