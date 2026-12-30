import {useEffect,useRef,useState,type ReactNode} from 'react'
import {Button} from './button'
import {Input,NativeSelect,Textarea} from './controls108'
import {mount110,unmount110} from './mount110'

type Clip={step:number,start:number,end:number,title:string,action:string,check:string,caption:string,
  ref?:string,quote?:string,obs?:{wire:string},status?:string,labels?:string[],detail?:{seen?:string}}
type Scene={index:number,times:number[],title:string,checked:boolean,author:string,check:string,stop:string}
type Interval={index:number,start:number,end:number,label:string}
type Frame={image:string,at:number,focus:string}
type VisionResult={preview:string,frames:Frame[],ticket:string,tag:string,cards:Clip[],count:number,tokens:number}
type SeriesResult={images:string[],items:Interval[],times:number[],captions:{text:string}[],ticket:string,card:Scene}
type Stamp=(seconds:number)=>string
type View={
  book:{title:string,cards:Clip[],notes?:string[],online?:boolean,visionCount?:number}
  step:number,stamp:Stamp,ask:(s:string)=>void,missing:string,wire:(s:string)=>string
  read:(op:string,index:number)=>Promise<{image?:string,movie?:string,error?:string,opened?:boolean,at:number}>
  sequence?:{choices:(Clip&{i:number})[],current:Scene[],call:(op:string,arg:object)=>Promise<SeriesResult>,save:(c:Scene)=>void}
  vision?:{request:(op:string,arg:object)=>Promise<VisionResult>,save:(r:VisionResult)=>void,task?:{action:string,done:string,gap:string}}
}
function message(e:unknown){return e instanceof Error?e.message:'分析未完成，原教程已保留'}

function askDialog(cls:string,body:(dialog:HTMLDialogElement)=>ReactNode){
  const dialog=document.createElement('dialog')
  dialog.className=cls
  mount110(dialog,body(dialog))
  document.body.append(dialog)
  return new Promise<{confirmed:boolean,ids:number[]}>(resolve=>{
    dialog.onclose=()=>{
      const ids=Array.from(dialog.querySelectorAll<HTMLInputElement>('input[type=checkbox]')).flatMap((x,i)=>x.checked?[i]:[])
      unmount110(dialog)
      dialog.remove()
      resolve({confirmed:dialog.returnValue==='send',ids})
    }
    dialog.showModal()
  })
}
function Confirm({d,label}:{d:HTMLDialogElement,label:string}){
  return <>
    <Button variant="ghost" onClick={()=>d.close()}>取消</Button>
    <Button className="primary" onClick={()=>d.close('send')}>{label}</Button>
  </>
}

function Gallery({images,times,stamp}:{images:string[],times:number[],stamp:Stamp}){
  return <div className="strip51">{images.map((src,i)=>{
    const t=times[i],alt=stamp(Math.floor(t))+'.'+Math.floor((t+.00001)%1*10)
    return <Button key={i} variant="ghost" onClick={()=>askDialog('zoom51',d=><>
      <img alt={alt} src={src}/><Button variant="ghost" onClick={()=>d.close()}>关闭 · {alt}</Button></>)}>
      <img alt={alt} src={src}/><span>{alt}</span>
    </Button>
  })}</div>
}

function Comparison({seq,step,stamp}:{seq:NonNullable<View['sequence']>,step:number,stamp:Stamp}){
  const {choices,current,call,save}=seq
  const [selected,choose]=useState(current[0]),[images,setImages]=useState<string[]>()
  const [hint,setHint]=useState('提取本机画面中…'),[busy,setBusy]=useState(false)
  const [status,report]=useState(''),[options,suggest]=useState<Interval[]>([])
  const range=(c:Clip&{i:number})=>({index:c.i,start:Math.max(c.start-3,0).toFixed(1),end:Math.min(c.end+5,c.start+25).toFixed(1)})
  const [interval,update]=useState(()=>range(choices[0]))
  useEffect(()=>{
    if(!selected)return
    let active=true
    setImages(undefined);setHint('提取本机画面中…')
    call('frames',{index:selected.index,start:selected.times[0],end:selected.times[3]})
      .then(r=>{if(active)setImages(r.images)}).catch(e=>{if(active)setHint(message(e))})
    return ()=>{active=false}
  },[selected,call])
  async function recommend(){
    if(busy)return
    setBusy(true)
    try{
      const r=await call('suggest',{step})
      suggest(r.items);report(r.items.length?'点击一个片段预览，预览阶段不外发。':'未找到明确动作，可手动调整区间。')
    }catch(e){report(message(e))}finally{setBusy(false)}
  }
  async function preview(row=interval){
    if(busy)return
    setBusy(true);report('正在取帧…')
    try{
      const r=await call('preview',{index:row.index,start:+row.start,end:+row.end})
      const {confirmed}=await askDialog('preview51',d=><>
        <b>发送下方四帧和邻近字幕给 DeepSeek 官方？</b>
        <Gallery images={r.images} times={r.times} stamp={stamp}/>
        <p>{r.captions.map(c=>c.text).join(' / ')}</p>
        <small>按量计费，最多 3 次请求，含一张局部复读。相同区间的旧对照将被更新。</small>
        <Confirm d={d} label="开始对照"/>
      </>)
      report(confirmed?'对比中，请停留在本页…':'已取消，未发送。')
      const result=await call(confirmed?'read':'cancel',{ticket:r.ticket})
      if(confirmed)save(result.card)
    }catch(e){report(message(e))}finally{setBusy(false)}
  }
  return <section className="flow51">
    <b>连续画面  /  第 {step} 步</b>
    <div className="rail51">{current.map((s,i)=><Button variant="ghost" className={s===selected?'on':''}
      key={i} onClick={()=>choose(s)}>{stamp(s.times[0])} {s.title}</Button>)}</div>
    <div>{selected&&<>
      <div>{images?<Gallery images={images} times={selected.times} stamp={stamp}/>:hint}</div>
      <small>{selected.checked?'已人工对照原帧 · 仅针对视频示范':'AI 对照 · 未经人工核实'}</small>
      <p>{selected.author}</p><b>你来核对 · {selected.check}</b><p>先停下 · {selected.stop}</p>
    </>}</div>
    <details><summary>选一段视频，对比前后变化</summary>
      <NativeSelect aria-label="视频片段" value={interval.index}
        onChange={e=>{const c=choices.find(x=>x.i===+e.target.value);if(c)update(range(c))}}>
        {choices.map(c=><option key={c.i} value={c.i}>{stamp(c.start)} {c.title}</option>)}
      </NativeSelect>
      {' 起始秒 '}<Input type="number" aria-label="起始秒" min={0} step="0.1" value={interval.start}
        onChange={e=>update({...interval,start:e.target.value})}/>
      {' 结束秒 '}<Input type="number" aria-label="结束秒" min={0} step="0.1" value={interval.end}
        onChange={e=>update({...interval,end:e.target.value})}/>
      <Button variant="ghost" disabled={busy} onClick={recommend}>按字幕推荐片段</Button>
      <Button variant="ghost" disabled={busy} onClick={()=>preview()}>本机预览 4 帧</Button>
      <small role="status">{status}</small>
      <div className="rail51 suggestions51">{options.map((x,i)=><Button variant="ghost" key={i} disabled={busy} onClick={()=>{
        const row={index:x.index,start:String(x.start),end:String(x.end)}
        update(row);preview(row)
      }}>{stamp(Math.floor(x.start))} {x.label}</Button>)}</div>
    </details>
  </section>
}

let analyzing=false
function Vision({model:m}:{model:View}){
  const [note,setNote]=useState(m.book.visionCount?'已分析 '+m.book.visionCount+' 个关键画面 · 识图结果需对照原视频':'让 AI 从整段转写挑选画面，核对工具、器件和操作。')
  const [busy,setBusy]=useState(false)
  const {request,save}=m.vision!
  async function run(){
    if(analyzing)return
    analyzing=true;setBusy(true)
    try{
      const title=m.book.title
      const {preview}=await request('preview',{title})
      const review=await askDialog('vision50',d=><>
        <h3>DeepSeek 官方 · 先用以下文本选帧，按量计费</h3>
        <Textarea readOnly aria-label="选帧文字" defaultValue={preview}/><Confirm d={d} label="发送文字"/>
      </>)
      if(!review.confirmed)return
      setNote('正在挑选关键画面…')
      const {frames,ticket}=await request('plan',{title,preview})
      const {confirmed,ids}=await askDialog('vision50',d=><>
        <h3>仅发勾选的画面 · 最多 3 张另做局部复读，最后对照字幕</h3>
        <div className="grid50">{frames.map((f,i)=><label key={i}><img src={f.image} alt=""/>
          <Input type="checkbox" defaultChecked/>{m.stamp(f.at)} · {f.focus}</label>)}</div>
        <Confirm d={d} label="发送到 DeepSeek 官方"/>
      </>)
      if(!confirmed||!ids.length){await request('cancel',{ticket});setNote('没有发送画面。');return}
      setNote('正在读图并对照字幕，请保留本页…')
      save(await request('read',{ticket,ids}))
    }catch(e){setNote(message(e))}finally{analyzing=false;setBusy(false)}
  }
  return <><Button variant="ghost" disabled={busy} onClick={run}>{m.book.visionCount?'重新分析画面':'分析关键画面'}</Button>
    <small role="status">{note}</small></>
}

function Segment({c,m}:{c:Clip,m:View}){
  const [src,image]=useState<string>(),[status,report]=useState('正在提取本地画面…')
  const [movie,play]=useState<string>(),[busy,setBusy]=useState(false)
  const index=m.book.cards.indexOf(c),media=useRef<HTMLVideoElement>(null)
  useEffect(()=>{
    let active=true
    m.read('frame',index).then(r=>{
      if(!active)return
      image(r.image);report(r.error||('画面 '+m.stamp(r.at)+' · 转写定位，版本待核'))
    })
    return ()=>{active=false}
  },[index,m])
  useEffect(()=>{if(movie)media.current?.play().catch(()=>{})},[movie])
  return <div className="s49body">
    <div className="s49media">{movie?<><video ref={media} src={movie} controls/><small>片段起点 {m.stamp(c.start)} · 播放条为片内时间</small></>:<>
      <img alt={'教程画面 '+m.stamp((c.start+c.end)/2)} src={src}/>
      <small role="status">{busy?'正在本地处理…':status}</small>
      {c.obs&&<><div className="evidence50">AI 读图 · {c.status}{c.labels?.length?'　'+c.labels.join(' / '):''}</div>
        <small>接线 · {m.wire(c.obs.wire)}</small>
        {c.detail?.seen&&c.detail.seen!=='未见'&&<small>局部复读 · {c.detail.seen}</small>}</>}
    </>}</div>
    <div>
      <strong>{c.title}</strong><p>{c.action}</p><p>核对 · {c.check}</p>
      {!movie&&<Button className="primary" disabled={busy} onClick={async()=>{
        setBusy(true)
        const r=await m.read('play',index);setBusy(false)
        if(r.error)report(r.error)
        else play(r.movie)
      }}>▶ 从 {m.stamp(c.start)} 试看 18 秒</Button>}
      {m.book.online&&<Button variant="ghost" onClick={async()=>{const r=await m.read('jump',index);if(!r.opened)report(r.error||'浏览器未打开')}}>B 站看完整段 ↗</Button>}
      <Button variant="ghost" onClick={()=>m.ask('视频 '+m.stamp(c.start)+'「'+c.title+'」与当前工程有哪些版本差异？我还需核对什么？')}>问这一步</Button>
      <details><summary>对照字幕与项目原文</summary><p>转写待校对 · {c.caption}</p><p>{c.ref?c.ref+' · '+c.quote:'本段缺少项目正文对照。'}</p></details>
    </div>
  </div>
}

function Story({model:m}:{model:View}){
  const {step,book,stamp,sequence,vision}=m
  const list=book.cards.filter(c=>c.step===step),task=vision?.task
  const [index,select]=useState(0)
  return <>
    {task&&<div className="evidence50 task50"><b>本步任务 · {task.action}</b><p>完成条件 · {task.done}</p><small>先停下 · {task.gap}</small></div>}
    {sequence&&<Comparison seq={sequence} step={step} stamp={stamp}/>}
    {book.notes?.[step-1]&&<p>{book.notes[step-1]}</p>}
    <b>视频对照   /   {book.title}</b>
    <div className="s49nav">{list.map((c,i)=><Button key={i} variant="ghost" className={i===index?'selected':''}
      onClick={()=>select(i)}>{stamp(c.start)}{c.obs?' · 图 ':'  '}{c.title}</Button>)}</div>
    {list[index]?<Segment key={index} c={list[index]} m={m}/>:<p>{m.missing}</p>}
    {vision&&<Vision model={m}/>}
    <small>DeepSeek 官方 · 视频仅辅助理解，不能证明同版。播放不会标记为已完成。</small>
  </>
}

export function installFrames110(){
  Object.assign(window,{frames110:{
    changed(host:HTMLElement){mount110(host,<p>资料已变更，请在补充资料里重新关联视频。</p>)},
    story(host:HTMLElement,model:View){mount110(host,<Story model={model}/>)}
  }})
}
