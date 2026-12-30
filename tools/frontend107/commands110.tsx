import {useState} from 'react'
import {Button} from './button'
import {Input, NativeSelect, Textarea} from './controls108'
import {mount110} from './mount110'

type Run=()=>void
type Pick=(n:number)=>void
type Reference={ref:string,side:string,label:string,bom:string,issue?:string}
type LookupProps={
  parts:Reference[],unlisted:Reference[],title:string,
  locate:(name:string)=>void, known:(name:string)=>boolean, ask:(q:string)=>void
}
function FindParts({parts,unlisted,title,locate,known,ask}:LookupProps){
  const [gaps,toggle]=useState(false),[term,search]=useState('')
  const results=(gaps?unlisted:parts).filter(a=>[a.ref,a.label,a.bom,a.issue].join(' ').toLowerCase().includes(term.toLowerCase().trim()))
  return <>
    {!!unlisted.length&&<Button variant="ghost" onClick={()=>{toggle(!gaps);search('')}}>{gaps?'显示全部':'只看未匹配'}</Button>}
    <Input aria-label="搜索位号、封装或型号" placeholder="搜索位号、封装或型号" value={term} onChange={e=>search(e.target.value)}/>
    <div className="refs63">
      {!results.length&&<small>没有匹配项，检查板卡与版本。</small>}
      {results.slice(0,40).map((a,k)=>{
        const name=String(a.ref),info=[a.side,a.label||a.bom,a.issue].filter(Boolean).join(' · ')
        return <div className="line63" key={k}>
          <b>{name}</b><small className="grow">{info}</small>
          {!!known(name)&&<Button variant="ghost" onClick={()=>locate(name)}>定位</Button>}
          <Button variant="ghost" onClick={()=>ask('当前步骤为'+title+'。请核对 '+name+'，'+info.slice(0,125)+'。依据是什么？还需要哪些资料？')}>询问</Button>
        </div>
      })}
      {results.length>40&&<small>仅显示前 40 项，输入位号缩小范围。</small>}
    </div>
  </>
}

// A command may be interleaved with an existing native canvas, a file picker
// or a controller-owned status line. Keep its JSX mounted for its entire life.
function action(label:string,run:Run,className='',type?:'button'){
  const host=document.createElement('span')
  host.style.display='contents'
  mount110(host,<Button type={type} className={className} variant={className==='primary'?'default':'ghost'} onClick={run}>{label}</Button>)
  return host
}

type RailProps={titles:string[],icons:string[],pos:number,verified:number,collapsed:boolean,go:Pick,toggle:Run}
function Rail({titles,icons,pos,verified,collapsed,go,toggle}:RailProps){
  const label=collapsed?'展开向导':'收起向导'
  return <>
    <Button variant="ghost" className="fold63" title={label} aria-label={label} aria-expanded={!collapsed} onClick={toggle}>{collapsed?'»':'«'}</Button>
    <strong>复刻向导</strong><small>已确认 {verified} / 7</small>
    <progress max={7} value={verified} aria-label="已确认步骤"/>
    {titles.map((title,k)=>{
      const hint=title+(k<verified?' · 已确认':k===verified?' · 当前待办':' · 预习')
      return <Button key={k} variant="ghost" className={pos===k?'here':''} title={hint} aria-label={hint}
          aria-current={pos===k?'step':undefined} onClick={()=>go(k)}>
        <svg viewBox="0 0 24 24"><path d={icons[k]}/></svg>
        <b>{title}</b><i>{k<verified?'✓':k===verified?'●':''}</i>
      </Button>
    })}
  </>
}
function flashTabs(host:HTMLElement,step:number,go:Pick){
  mount110(host,['文件','连接','参数','结果'].map((name,i)=>
    <Button key={name} variant="ghost" className={step===i?'current':''} onClick={()=>go(i)}>{i+1} {name}</Button>))
}
type BoardActions={side:string,save:(name:string)=>void,refs:string[],locate:(ref:string)=>void,reset:Run,flip:Run}

export function installCommands110(){
  Object.assign(window,{commands110:{
    action,
    rail(host:HTMLElement,m:RailProps){mount110(host,<Rail {...m}/>)},
    find(host:HTMLElement,m:LookupProps){mount110(host,<FindParts {...m}/>)},
    proof(host:HTMLElement,items:[string,string,number][],pick:Pick){
      mount110(host,items.map(([key,value,i],n)=><Button key={n} variant="ghost" onClick={()=>pick(i)}>
        <b>{key}  ↗</b><small>{value}</small></Button>))
    },
    progress(panel:HTMLElement){
      mount110(panel,<><div className="pulse-head"><i/><strong/><time/><Button variant="ghost">收起</Button></div>
        <div className="pulse-stream" role="status"/><p/></>)
    },
    decisions(tools:HTMLElement,options:string[],picked:string,choose:(v:string)=>void){
      mount110(tools,[...options,''].map((v,i)=><Button type="button" key={i} variant="ghost" data-pick60={v}
        aria-pressed={picked===v} onClick={()=>choose(v)}>{v||'未决定'}</Button>))
    },
    board(actions:HTMLElement|null,keys:HTMLElement,m:BoardActions){
      if(actions)mount110(actions,['左','右',''].map(side=>
        <Button key={side} type="button" variant="ghost" data-side={side} aria-pressed={m.side===side}
          onClick={()=>m.save(side)}>{side?'主控在'+side+'侧':'待确认'}</Button>))
      mount110(keys,<><Button variant="ghost" onClick={m.reset}>全板</Button><Button variant="ghost" onClick={m.flip}>翻面</Button>
        {m.refs.map((ref,i)=><Button key={i} variant="ghost" onClick={()=>m.locate(ref)}>{ref}</Button>)}</>)
    },
    network(host:HTMLElement,local:{net:string,hints:string[],ends:unknown[]}[]){
      mount110(host,<NativeSelect aria-label="选择网络"><option value="-1">整板概览 · {local.length} 条可对照网络</option>
        {local.map((r,i)=><option key={i} value={i}>{r.net} · {r.hints.join(' / ')||r.ends.length+' 个端点'}</option>)}</NativeSelect>)
    },
    symptom(host:HTMLElement,names:string[]){
      mount110(host,<NativeSelect aria-label="按现象查找功能"><option value="">遇到问题？选择现象</option>
        {names.map(name=><option key={name} value={name}>{name}</option>)}</NativeSelect>)
    },
    part(host:HTMLElement,items:{tag:string,ref:string,model:string}[]){
      mount110(host,<NativeSelect aria-label="选择器件位号">{items.map((x,i)=>
        <option key={i} value={x.ref}>{x.tag} · {x.ref}　{x.model}</option>)}</NativeSelect>)
    },
    flashTabs,
    flashLog(host:HTMLElement){mount110(host,<Textarea aria-label="报错原文"/>)},
    flashCheck(host:HTMLElement,text:string,value:boolean,check:(value:boolean)=>void){
      mount110(host,<><Input type="checkbox" defaultChecked={value} onChange={e=>check(e.target.checked)}/>{text}</>)
    },
    flashChip(host:HTMLElement,target:string,select:(target:string)=>void){
      mount110(host,<>实物丝印 · <NativeSelect defaultValue={target} onChange={e=>select(e.target.value)}>
        {['','ESP32-C3','ESP32-S3','ESP32','RP2040','其他'].map(name=>
          <option key={name} value={name}>{name||'尚未确认'}</option>)}</NativeSelect></>)
    },
    flashAddress(host:HTMLElement,row:string,initial:string){
      mount110(host,<><span>{row}</span><Input type="text" maxLength={10} placeholder="输入 0x 地址" defaultValue={initial}/><strong/></>)
    }
  }})
}
