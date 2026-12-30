import {Button} from './button'
import {Input, NativeSelect, Textarea} from './controls108'
import {mount110, unmount110} from './mount110'

type Run=()=>void
type Pin={label:string,run:Run,disabled?:boolean,title?:string}
type Preview={title:string,description:string,text:string,notice?:string,button:string,result:string,height?:string}

function ConfirmData({dialog,m}:{dialog:HTMLDialogElement,m:Preview}){
  return <>
    {m.notice&&<p>{m.notice}</p>}
    <h3>{m.title}</h3>
    <p>{m.description}</p>
    <Textarea readOnly defaultValue={m.text} aria-label="本轮发送内容" style={m.height?{width:'100%',height:m.height}:undefined}/>
    <Button variant="ghost" onClick={()=>dialog.close()}>取消</Button>
    <Button variant={m.height?'default':'ghost'} className={m.height?'primary':''}
      onClick={()=>dialog.close(m.result)}>{m.button}</Button>
  </>
}

function Bounds({span,busy}:{span:string[],busy:boolean}){
  const numbers=[1,2,3,4,5,6,7,8]
  return <>
    <NativeSelect aria-label="按行或列" defaultValue={span[3]} disabled={busy}><option>行</option><option>列</option></NativeSelect>
    <NativeSelect aria-label="从第几行或列" defaultValue={span[1]} disabled={busy}>
      {numbers.map(n=><option key={n}>{n}</option>)}
    </NativeSelect>
    <span>至</span>
    <NativeSelect aria-label="到第几行或列" defaultValue={span[2]} disabled={busy}>
      {numbers.map(n=><option key={n}>{n}</option>)}
    </NativeSelect>
  </>
}
function videoIndex(link:HTMLElement,query:HTMLElement,hits:HTMLElement,time:HTMLElement) {
  mount110(link,<><span data-video-links=""/><Input id="bv48" placeholder="粘贴 B 站完整链接或 BV 号，可指定 ?p=2"/></>)
  mount110(query,<Input placeholder="按字幕关键词筛选，或输入你想找的操作"/>)
  mount110(hits,<NativeSelect id="hits48" aria-label="字幕时间索引"/>)
  mount110(time,<Input type="number" min={0} step="0.01" placeholder="时间（秒）"/>)
}
function videoLinks(host:HTMLElement,links:string[],select:(v:string)=>void){
  mount110(host,<NativeSelect aria-label="作者视频链接" onChange={e=>select(e.target.value)}>
    {links.map((link,i)=><option key={i} value={link}>{link}</option>)}
  </NativeSelect>)
}
function materialFields(notes:HTMLElement,observations:HTMLElement,gallery:HTMLElement,ids:string[]){
  mount110(notes,<><Input type="file" aria-label="补充资料" accept=".txt,.md,.csv,.tsv"/>
    <Textarea id="note46" maxLength={3000} placeholder="粘贴作者补充说明、BOM 行或你的试装反馈，勿填个人信息"/></>)
  mount110(observations,<Textarea id="vision46" readOnly placeholder="识图是待核对线索，不能代替原理图或 BOM。"/>)
  mount110(gallery,ids.map(id=><label key={id}>
    <Input type="checkbox" value={id}/>{id}<img loading="lazy" alt={id} data-id={id}/>
  </label>))
}

export function installAssistant110(){
  Object.assign(window,{assistant110:{
    clear:unmount110,
    videoIndex,videoLinks,materialFields,
    confirmation(dialog:HTMLDialogElement,m:Preview){mount110(dialog,<ConfirmData dialog={dialog} m={m}/>)},
    videoNotes(host:HTMLElement){mount110(host,<Textarea readOnly placeholder="提取的字幕与画面说明仅留在这里。关闭前可复制到对应的复刻项目。"/>)},
    videoTitle(host:HTMLElement){mount110(host,<Input maxLength={100} placeholder="视频标题（缓存缺失时请补充，方便识别改版）"/>)},
    lookup(host:HTMLElement){mount110(host,<Input data-locate="yes" placeholder="搜索位号、型号或封装"/>)},
    bounds(host:HTMLElement,span:string[],busy:boolean){mount110(host,<Bounds span={span} busy={busy}/>)},
    prompts(host:HTMLElement,samples:[string,string][],busy:boolean,draft:(text:string)=>void){
      mount110(host,samples.map(([title,text],i)=><Button variant="ghost" key={i}
        title="只填入草稿，请核对后再预览" disabled={busy} onClick={()=>draft(text)}>{title}</Button>))
    },
    pins(host:HTMLElement,pins:Pin[]){
      mount110(host,pins.map(({label,run,disabled,title},i)=>
        <Button variant="ghost" key={i} title={title} disabled={disabled} onClick={run}>{label}</Button>))
    }
  }})
}
