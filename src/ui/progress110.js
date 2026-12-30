// The existing guide, checklist and board controllers read the same live bindings.
// Only dispatch110 writes progress. Browsing, evidence changes and confirmation
// deliberately have separate transitions. No confirmation is inferred from a view.
function normalized110(value) {
 const {pos,verified,stage,notes,done,guided=true}=value
 if(!Number.isInteger(pos)||pos<0||pos>6||!Number.isInteger(verified)||verified<0||verified>7||
    !Number.isInteger(stage)||stage<0||stage>5||typeof guided!=='boolean'||
    !Array.isArray(notes)||notes.length>7||notes.some(v=>v!=null&&typeof v!=='string')||
    !Array.isArray(done)||done.some(v=>typeof v!=='string'))throw Error('进度格式异常')
 return {pos,verified,stage,guided,notes:Array.from(notes,v=>v??''),checked:new Set(done)}
}
function reduce110(state,event,steps) {
 const {type,value}=event
 const step=n=>Number.isInteger(n)&&n>=0&&n<7
 switch(type){
  case 'load':return normalized110(value)
  case 'reset':return normalized110({pos:0,verified:0,stage:0,notes:[],done:[]})
  case 'browse':
   if(!step(value))return state
   return {...state,pos:value,stage:steps[value][5]}
  case 'section':
   if(!Number.isInteger(value)||value<0||value>5)return state
   return {...state,stage:value}
  case 'guided':
   if(typeof value!=='boolean')return state
   return {...state,guided:value,stage:value?steps[state.pos][5]:state.stage}
  case 'confirm': {
   if(!step(value)||state.pos!==value||state.verified!==value||event.allowed!==true)return state
   const pos=Math.min(6,value+1)
   return {...state,verified:value+1,pos,stage:steps[pos][5]}
  }
  case 'invalidate':
   return step(value)&&value<state.verified?{...state,verified:value}:state
  case 'board':
   return normalized110({...state,done:[...state.checked],verified:value.verified,notes:value.notes})
  case 'note': {
   if(typeof value!=='string'||event.step!==state.pos)return state
   const notes=state.notes.slice()
   notes[state.pos]=value
   return {...state,notes}
  }
  case 'check': {
   if(typeof value!=='string'||typeof event.on!=='boolean')return state
   const checked=new Set(state.checked)
   if(event.on)checked.add(value);else checked.delete(value)
   return {...state,checked}
  }
  default:return state
 }
}
function dispatch110(type,value,options={}){
 const state={pos,verified,stage,guided,notes,checked}
 const next=reduce110(state,{...options,type,value},route)
 if(next===state)return false
 ;({pos,verified,stage,guided,notes,checked}=next)
 if(!['load','reset','board'].includes(type))spaceChanged()
 return true
}
function invalidateProgress110(first){return dispatch110('invalidate',first)}
function showSection110(index){dispatch110('section',index);render()}
function progressFile110(input){
 const d=input?.data
 if(!d||!Array.isArray(d.groups)||d.groups.length!==5||
   !d.groups.every(g=>Array.isArray(g)&&g.every(x=>x&&typeof x.name==='string'))||
   typeof d.url!=='string'||typeof d.title!=='string'||
   (d.logs!=null&&(!Array.isArray(d.logs)||d.logs.some(x=>typeof x!=='string'))))throw Error('资料格式异常')
 const arrays=(item,keys)=>keys.every(k=>item[k]==null||Array.isArray(item[k]))
 if(!arrays(d,['additions','logs','guide39'])||
    !arrays(d.coverage||{},['boards','failed'])||!arrays(d.firmware||{},['entries','packages'])||
    !arrays(d.kit||{},['boards','lines','materials','holds'])||
    !d.groups.flat().every(x=>arrays(x,['links','bom','inventory'])&&
      (x.bom||[]).every(Array.isArray)&&(x.links||[]).every(Array.isArray)))throw Error('资料结构异常')
 const p={stage:input.stage,done:input.done??[],notes:input.notes??[],pos:input.pos??0,verified:0,guided:true}
 normalized110(p)
 p.notes=Array.from(p.notes,v=>(v??'').slice(0,800))
 // Public JSON contains reading notes, never live session capabilities.
 return {data:{...d,busy:false,hasBoard:false},progress:p}
}
