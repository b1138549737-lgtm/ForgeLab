import {createRoot, type Root} from 'react-dom/client'
import {flushSync} from 'react-dom'
import {Sparkles,ArrowUpRight,BookOpen,ShieldCheck} from 'lucide-react'
import {Button} from './button'
import {Input,Textarea,NativeSelect} from './controls108'
import {fragment108} from './fragment108'

const roots=new WeakMap<Element,Root>()
function mount(el:Element,content:React.ReactNode){
  let root=roots.get(el)
  if(!root){root=createRoot(el);roots.set(el,root)}
  flushSync(()=>root.render(content))
}

// The legacy actions create individual controls and attach native listeners.
// Use detached copies of the same rendered primitives, never move live React nodes.
const templates=new Map<string,HTMLElement>()
function control108(tag:string){
  if(!['input','textarea','button','select'].includes(tag))return document.createElement(tag)
  if(!templates.size){
    const holder=document.createElement('div')
    mount(holder,<><Input/><Textarea/><Button variant="ghost"/><NativeSelect/></>)
    for(const item of Array.from(holder.children)){
      const copy=item.cloneNode(false) as HTMLElement
      copy.removeAttribute('class')
      templates.set(item.localName,copy)
    }
    roots.get(holder)!.unmount()
  }
  return templates.get(tag)!.cloneNode(false)
}
function Conversation(){
  return <>
    <div className="row qaHead108"><span className="qaMark108"><Sparkles size={18} aria-hidden/></span><h2 className="grow" id="qatitle">AI 陪伴</h2>
      <Button variant="ghost" aria-label="关闭对话" onClick={e=>e.currentTarget.closest('dialog')?.close()}>关闭</Button></div>
    <div id="qaEvidence" hidden/><div id="qaout" role="log" aria-live="polite" aria-label="对话记录"/>
    <div className="prompts">{['下一步做什么？','还缺什么？','怎么确认成功？'].map(t=>
      <Button key={t} variant="ghost">{t}</Button>)}</div>
    <div className="composer108"><Textarea aria-label="你看到什么？已经试了什么？" id="question" maxLength={240} placeholder="问问这一步"/>
    <small>发送问题、同一步最近两轮有出处的对话与项目摘录给 Go。对话保存在本机，请勿输入隐私信息。</small>
    <div className="row qaActions108"><Button variant="ghost" id="clearChat">清空本步</Button><span className="grow"/><Button id="sendq" className="primary">发送 ↗</Button></div></div>
  </>
}
type Answer = {answer:string;action:string;follow:string}
function answer(target:HTMLElement,label:string,reply:Answer){
  mount(target,<><b className="answerType108"><BookOpen aria-hidden size={14}/>{label}</b>
    <p className="body108">{reply.answer}</p>
    <p className="next108"><ArrowUpRight aria-hidden size={16}/>先做一件事 · {reply.action}</p>
    <p className="follow44">{reply.follow}</p></>)
}
function preview(target:HTMLDialogElement,description:string,area:HTMLTextAreaElement){
  mount(target,<><h2><ShieldCheck aria-hidden size={21}/>确认本轮对话</h2>
    <p>{description}</p>
    <Textarea readOnly defaultValue={area.value} aria-label={area.getAttribute('aria-label')!}/>
    <Button variant="ghost" onClick={()=>target.close('cancel')}>返回修改</Button>
    <Button className="primary" onClick={()=>target.close('send')}>确认发送</Button></>)
}
function Settings({dialog}:{dialog:HTMLDialogElement}){
  return <>
    <h2>选择文字助手</h2>
    <p>通用七步教程和追问使用所选服务。配图识别和点阵专用指导始终使用 DeepSeek，发送前请核对接收方。更换后早先的对话和识图文字可能随预览发送。</p>
    <NativeSelect id="vendor46" aria-label="文字助手"/>
    <Input id="model47" placeholder="控制台模型 ID"/>
    <Input id="vendorKey108" type="password" autoComplete="off" placeholder="此厂商的 API Key，仅本次会话使用"/>
    <p id="vendorHint108" role="status"/>
    <Button variant="ghost" onClick={()=>dialog.close()}>取消</Button>
    <Button id="apply46" className="primary">应用到通用教程和问答</Button>
  </>
}
function Documents({dialog}:{dialog:HTMLDialogElement}){
  return <>
    <h2>补充复刻资料</h2>
    <p>按步骤补充作者勘误、料号、教程笔记或实际报错。只保存在进度中的资料不会自动发送。链接按文字留存，不会自动访问。</p>
    <NativeSelect id="docStep" aria-label="复刻步骤"/>{' '}<Input type="file" id="docFile" accept=".txt,.md,.csv,.log"/>
    <Textarea id="notes" maxLength={6000} style={{height:'28vh'}} placeholder="例如：作者置顶评论说明，V2 板使用另一个固件。请写明出处。"/>
    <p>七步合计 6000 字。重新分析时可选择是否发送给模型。请去除隐私、密钥和账号信息。</p>
    <Button className="primary" id="apply">保存并更新本机方案</Button><Button variant="ghost" id="smart28">保存并复核三项</Button>
    <Button variant="ghost" id="withDocs">重新调查全部资料</Button><Button variant="ghost" onClick={()=>dialog.close()}>取消</Button>
  </>
}
function desktop(){
  document.body.classList.add("shell108")
  // Scripts have been collected before this mount. The controller attaches once
  // afterwards, so it always holds the final form fields, canvas and dialog nodes.
  const targets=document.querySelectorAll<HTMLElement>('body > main,body > header,body > dialog')
  for(const el of targets){
    if(el.id==='settings')continue // Replaced by vendor selection after startup.
    const view=el.id==='qa'?<Conversation/>:el.id==='extra'?<Documents dialog={el as HTMLDialogElement}/>:fragment108(el.innerHTML)
    mount(el,view)
  }
}
function settings(dialog:HTMLDialogElement){
  mount(dialog,<Settings dialog={dialog}/>)
  return {s:document.getElementById('vendor46'),model:document.getElementById('model47'),
    input:document.getElementById('vendorKey108'),hint:document.getElementById('vendorHint108')}
}

type Look={accent:string;[key:string]:boolean|string}
type Host={look:Look;setLook66:(key:string,value:boolean|string)=>void}
function Appearance({host,dialog}:{host:Host,dialog:HTMLDialogElement}){
  const option=(key:string,id:string,label:string)=><label>
    <Input id={id} type="checkbox" defaultChecked={!!host.look[key]}
      onChange={e=>host.setLook66(key,e.currentTarget.checked)}/> {label}</label>
  return <>
    <div className="row66"><b>工作台外观</b><Button className="x66" variant="ghost" aria-label="关闭" onClick={()=>dialog.close()}>×</Button></div>
    <p>主页、向导、板图控件和标题栏保持同一套配色。</p>
    <section className="colors66">{[['blue','钴蓝'],['jade','松石'],['violet','鸢尾']].map(([key,text])=>
      <Button key={key} variant="ghost" data-key={key} aria-pressed={host.look.accent===key} onClick={()=>{
        host.setLook66('accent',key)
        for(const item of dialog.querySelectorAll<HTMLElement>('[data-key]'))item.setAttribute('aria-pressed',String(item.dataset.key===key))
      }}>{text}</Button>)}</section>
    {option('dark','night66','深色外观')}{option('motion','still66','减少动态效果')}{option('large101','large10169','放大阅读文字')}
    <p>减少动态效果时，镜头会直接到达目标位置。也会尊重系统动画设置。</p><p><b>助手与板图</b></p>
    {option('staychat','staychat69','保持对话，点击位号才打开板图')}
    {option('sheet70','sheet7069','定位后自动查厂商 PDF（按型号联网）')}
    {option('manual3d','manual3d69','优先看二维焊盘，按需加载三维')}
    <Button className="strong66" onClick={()=>dialog.close()}>完成</Button>
  </>
}
let opening=0
function appearance(dialog:HTMLDialogElement,host:Host){
  mount(dialog,<Appearance key={++opening} dialog={dialog} host={host}/>)
  dialog.showModal()
}
function toolbar(target:Element,palette:()=>void,present:()=>void){
  mount(target,<><Button variant="ghost" id="palette66" aria-label="工作台外观" title="主题和动效" onClick={palette}>
    <svg viewBox="0 0 24 24"><path d="M12 22a10 10 0 1 1 10-10c0 6-7 1-7 5 0 2 2 5-3 5Z"/><path strokeWidth="3.2" d="M7 10h.01M11 6.8h.01M16 9h.01M8 15h.01"/></svg>
  </Button><Button variant="ghost" id="rec66" title="切换演示视图 · F8" onClick={present}>
    <svg viewBox="0 0 24 24"><path d="M3 4h18v13H3ZM12 17v4m-4 0h8M10 8l4 2.5-4 2.5Z"/></svg><span/>
  </Button></>)
}
export function installShell108(){
  Object.assign(window,{control108,shell108:{desktop,settings,appearance,toolbar,answer,preview}})
}
