import {useState} from 'react'
import {Button} from './button'
import {Input, Textarea, NativeSelect} from './controls108'
import {mount110, unmount110} from './mount110'

type Run = () => void
type Project = {key:string,title:string,url?:string,pos:number,verified:number,date:string,hasBoard:boolean,hasEvidence:boolean}
type Item = {
  name:string, ai?:boolean, hold?:boolean, text:string, source:string, visual?:string, design?:boolean,
  package?:string, tableName?:string, related?:string[], inventory?:string[], links?:number[][], bom?:string[][]
}
type Options = {
  groups:Item[][], stage:number, names:string[], pictures:Record<string,string>, checked:Set<string>,
  canRead:boolean, canCompare:boolean, loaded:boolean, go:(stage:number,index?:number)=>void,
  locate:Run, save:(name:string)=>void, zoom:(src:string)=>void, compare:(id:string)=>void,
  jump:(name:string,index:number)=>void, check:(name:string,checked:boolean)=>void,
  locateRow:(table:number,row:number)=>void
}
type Row = {label:string, run:Run, primary?:boolean, disabled?:boolean, title?:string}
type Coverage = {images?:number,search?:string[],weak?:string[],failed?:string[],missing?:string[],links?:string[],
                 files?:string[],rows?:string[]}

function Checklist({m}:{m:Options}){
  const tables=m.groups[0].filter(t=>Array.isArray(t.bom))
  const columns=['名称','型号','规格','封装','编码','数量','位号','状态','相关步骤']
  if(!m.groups[m.stage]?.length)return <div className="empty">{m.loaded?'本步骤缺少资料，请向作者确认。':'项目载入后，这里会列出具体任务和出处。'}</div>
  return m.groups[m.stage].map((item,index)=>{
    const id=item.visual, src=id&&m.pictures[id]
    const related=(row:number)=>{
      const hits=m.groups.flatMap((group,s)=>group.flatMap((task,k)=>
        task.links?.some(pair=>pair?.[0]===tables.indexOf(item)&&pair?.[1]===row)?
          [<Button variant="ghost" className="usage" key={s+'-'+k} title={task.name}
            onClick={()=>m.go(s,k)}>{m.names[s]} {k+1}</Button>]:[]))
      return hits.length?hits:'待核实'
    }
    return <article className={item.hold?'pending':''} key={index}>
      <label>{(item.ai||item.hold)&&<small className="chip">{item.hold?'待核':'建议'}</small>}
        <Input type="checkbox" defaultChecked={m.checked.has(item.name)} onChange={e=>m.check(item.name,e.currentTarget.checked)}/>
        <span className="grow">{item.name}</span>
        {item.ai&&!id&&<span className="chip">{item.source}</span>}
        {id&&<small className="muted">{item.source}</small>}
      </label>
      <details open={!item.ai||!!id}><summary>{item.ai?'查看原文依据':item.source}</summary><p>{item.text}</p>
        {Array.isArray(item.bom)&&<div className="bomwrap"><table>
         <thead><tr>{columns.map(h=><th key={h}>{h}</th>)}</tr></thead>
         <tbody>{item.bom.slice(0,100).map((row,j)=>Array.isArray(row)&&<tr key={j}>
           {row.slice(0,8).map((cell,k)=><td key={k}>{String(cell)}</td>)}<td>{related(j)}</td>
         </tr>)}</tbody>
        </table></div>}
        {Array.isArray(item.inventory)&&<ul>{item.inventory.slice(0,90).map((line,i)=><li key={i}>{String(line)}</li>)}</ul>}
      </details>
      {item.design&&m.canRead&&<Button variant="ghost" className="usage" onClick={m.locate}>定位原页设计入口 ↗</Button>}
      {item.package&&m.canRead&&<Button variant="ghost" className="usage" onClick={()=>m.save(item.package!)}>保存 {item.package} 原包</Button>}
      {item.tableName&&<Button variant="ghost" className="usage" onClick={()=>m.jump(item.tableName!,0)}>查看同板件物料表 ↗</Button>}
      {item.related?.map((name,j)=><Button className="usage" variant="ghost" key={j} onClick={()=>m.jump(name,1)}>{name}</Button>)}
      {src&&m.canCompare&&<Button className="usage" variant="ghost" onClick={()=>m.compare(id!)}>对照我的实物照片</Button>}
      {id&&(src?<img alt="点击放大原页配图" className="eimg" src={src} onClick={()=>m.zoom(src)}/>:<small>进度文件不含图片，请重新打开原页核对。</small>)}
      {!!item.links?.length&&<div className="matches">
       <small>{new Set(item.links.map(pair=>pair?.[0])).size>1?'多表命中 · 请先选板版，勿合计':'原文命中 · 对照表格核实用途'}</small>
       {item.links.slice(0,12).map((pair,k)=>{
         if(!Array.isArray(pair)||!pair.every(Number.isInteger))return null
         const [i,j]=pair,table=tables[i],row=table?.bom?.[j]
         if(!Array.isArray(row))return null
         return <Button key={k} variant="ghost" title={table.name} onClick={()=>m.locateRow(i,j)}>
           表 {i+1} · {[row[6],row[1],row[2],row[4]].filter(v=>v&&v!=='—').join(' / ')} · 数量 {row[5]} ↗</Button>
       })}
      </div>}
    </article>
  })
}

function Library({items,route,initial,filter,onQuery,onOpen}:{
  items:Project[],route:string[][],initial:string,filter:string,onQuery:(term:string,value:string)=>void,onOpen:(key:string)=>Promise<void>
}){
  const [term,setTerm]=useState(initial),[mode,setMode]=useState(filter),[limit,show]=useState(6)
  const found=items.filter(x=>(x.title+' '+(x.url||'')).toLowerCase().includes(term.trim().toLowerCase())&&
    (mode==='all'||(mode==='done')===(x.verified===7)))
  function change(t:string,f:string){setTerm(t);setMode(f);show(6);onQuery(t,f)}
  return <>
    <div className="toolbar56">
      <strong className="grow">我的复刻项目  ·  {found.length} / {items.length}</strong>
      <Input type="search" aria-label="搜索本机项目" placeholder="搜索项目、作者或链接" value={term} onChange={e=>change(e.target.value,mode)}/>
      <NativeSelect aria-label="按进度筛选" value={mode} onChange={e=>change(term,e.target.value)}>
       <option value="all">全部项目</option><option value="todo">尚未完成</option><option value="done">已完成自查</option>
      </NativeSelect>
    </div>
    <div className="recentGrid46">
      {!found.length&&<p>{items.length?'没有匹配记录，请调整筛选。':'粘贴项目链接开始。资料会保存在本机。'}</p>}
      {found.slice(0,limit).map(x=><Button variant="ghost" className="recentItem46" key={x.key} onClick={async e=>{
        const b=e.currentTarget
        b.disabled=true
        try{await onOpen(x.key)}finally{b.disabled=false}
      }}>
        <div className="row"><small className="grow">{x.date}   ·   {x.hasBoard?'关联板图':x.hasEvidence?'工程补件':'网页资料'}</small><b>↗</b></div>
        <strong>{x.title.replace(/\s*-\s*立创开源硬件平台/,'')}</strong>
        <small>上次查看  /  {route[x.pos]?.[0]}</small>
        <progress max={7} value={x.verified} aria-label="手动确认进度"/>
        <small>手动确认 {x.verified}/7  ·  {x.verified<7?'下一步 '+route[x.verified]?.[0]:'自查完成'}</small>
      </Button>)}
      {found.length>limit&&<Button variant="ghost" onClick={()=>show(limit+6)}>再显示 6 个项目</Button>}
    </div>
  </>
}

function CoverageReport({headline,info,add}:{headline:string,info?:Coverage,add:Run}){
 const sections=[
   ['主动补查记录',info?.search],['摘录缺少关键词 · 需人工核对',info?.weak],['未完成的调查',info?.failed],
   ['需补齐',info?.missing],['外链或文件入口 · 内容未核实',info?.links],['文件处理记录',info?.files],['摘录与调查轮次',info?.rows]
 ] as const
 return <>
   <summary>{headline}　查看资料缺口</summary>
   <p>段数只统计成功提取的摘录。模型收到文字并不代表已采纳，视频、工程和外链要另行核对。</p>
   {info?.images!=null&&<p>发现正文配图 {info.images} 张，只有预览时勾选的图片才会交给 AI。</p>}
   {sections.map(([title,rows])=>Array.isArray(rows)&&!!rows.length&&<details key={title}>
     <summary>{title} · {rows.length}</summary>{rows.map((s,i)=><div key={i}>{String(s)}</div>)}
   </details>)}
   <Button variant="ghost" onClick={add}>补充资料</Button>
 </>
}

type Candidate={key:string,title:string,boards:string[],active:string}
let revision=0
export function installChecklist110(){
  Object.assign(window,{checklist110:{
    clear:unmount110,
    tasks(nav:HTMLElement,list:HTMLElement,m:Options){
      mount110(nav,m.names.map((name,i)=><Button key={i} variant="ghost" className={m.stage===i?'active':''}
          onClick={()=>m.go(i)}><span className="num">0{i+1}</span><span className="grow">{name}</span>
          <small>{m.groups[i].length||'–'}</small></Button>))
      mount110(list,m.stage===5?null:<Checklist key={++revision} m={m}/>)
    },
    library(host:HTMLElement,params:React.ComponentProps<typeof Library>){
      mount110(host,<Library key={++revision} {...params}/>)
    },
    journey(host:HTMLElement,rows:Row[]){
      mount110(host,rows.map(({primary,label,run},i)=><Button key={i} className={primary?'primary':''}
        variant={primary?'default':'ghost'} onClick={run}>{label}</Button>))
    },
    photos(host:HTMLElement,items:[string,string,string][],zoom:(src:string)=>void){
      mount110(host,items.map(([id,src,title])=><Button variant="ghost" title={title} key={id} onClick={()=>zoom(src)}>
        {id}<img alt="点击放大原页配图" src={src} className="eimg"/></Button>))
    },
    choose(host:HTMLElement,pics:Record<string,string>,flash:string[],disabled:boolean,zoom:(src:string)=>void){
      mount110(host,Object.entries(pics).map(([id,src])=><label key={id}>
        <img alt="点击放大原页配图" className="eimg" src={src} onClick={e=>{e.preventDefault();zoom(src)}}/>
        <Input type="checkbox" value={id} disabled={disabled}/>{id}{flash.includes(id)?' · 烧录截图候选':''}
      </label>))
    },
    sources(host:HTMLElement,headline:string,info:Coverage,add:Run){
      mount110(host,<CoverageReport key={++revision} headline={headline} info={info} add={add}/>)
    },
    candidates(host:HTMLElement,items:Candidate[],select:(key:string)=>void){
      mount110(host,items.map(item=><section key={item.key}
        style={{background:'white',color:'#20344d',padding:12,borderRadius:10,marginTop:10}}>
        <b>{item.title} · 当前 {item.active}</b>
        <p>将读取 {item.boards.length} 块 PCB · {item.boards.join('、')}。网页版本未自动核实。</p>
        <Button type="button" className="primary" onClick={()=>select(item.key)}>确认是这个副本，读取 {item.boards.length} 块板</Button>
      </section>))
    },
    note(host:HTMLElement,value:string,placeholder:string){
      mount110(host,<Textarea className="stepNote" rows={2} maxLength={800} defaultValue={value} placeholder={placeholder}/>)
    },
    count(label:HTMLElement,text:string,qty:number,disabled:boolean){
      mount110(label,<>{text}<Input type="number" min={0} max={50} step={1} style={{width:'5em'}} disabled={disabled} defaultValue={qty}/> 块</>)
    }
  }})
}
