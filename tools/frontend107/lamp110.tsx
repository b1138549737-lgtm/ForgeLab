import {Button} from './button'
import {NativeSelect} from './controls108'
import {mount110} from './mount110'

type Coordinates = [number,string][]
function Orientation({values}:{values:Coordinates}){
  return <>
    <b>1　先确认朝向</b>
    <p>以下只看已有灯板导出。选择两个角对准实物正面，或先按图纸预习。</p>
    <div className="lampFields">
      {['照片左上角','照片右上角'].map(label=><label key={label}>{label}
        <NativeSelect aria-label={label}><option value="">待核对</option>
          {values.map(([i,ref])=><option key={i} value={i}>{ref}</option>)}
        </NativeSelect></label>)}
    </div>
    <div className="lampButtons">
      <Button className="primary" data-lamp-action="practice">按图纸预习</Button>
      <Button variant="ghost" data-lamp-action="align">按两角对齐</Button>
    </div>
    <p className="lampNote"/>
  </>
}

function LampRange(){
  return <>
    <b>2　标出要核对的范围</b>
    <div className="lampFields">
      <label>方向<NativeSelect aria-label="方向"><option value="行">按行</option><option value="列">按列</option></NativeSelect></label>
      {['从','到'].map(label=><label key={label}>{label}<NativeSelect aria-label={label}>
        {[1,2,3,4,5,6,7,8].map(n=><option key={n}>{n}</option>)}
      </NativeSelect></label>)}
    </div>
    <div className="lampButtons">
      <Button variant="ghost" data-lamp-action="single">查单颗</Button>
      <Button variant="ghost" data-lamp-action="pair">对照交界</Button>
    </div>
    <p className="lampNote"/>
    <div className="lampButtons">
      <Button variant="ghost" data-lamp-action="clear">清除范围</Button>
      <Button variant="ghost" data-lamp-action="reset">重新对齐</Button>
    </div>
  </>
}

export function installLamp110(){
  Object.assign(window,{lamp110:{
    head(head:HTMLElement,tag:string,panel:HTMLDialogElement){
      mount110(head,<><h2 id="lampTitle44">{tag} · 灯板位置对照</h2>
        <Button variant="ghost" className="lampClose" onClick={()=>panel.close()}>返回向导</Button></>)
    },
    controls(first:HTMLElement,second:HTMLElement,values:Coordinates){
      mount110(first,<Orientation values={values}/>)
      mount110(second,<LampRange/>)
    },
    memory(host:HTMLElement,version:string,label:string,recall:(()=>void)|null,keep:(()=>void)|null){
      mount110(host,<>{label&&<>
        <b>上次对照 · {version} · 仅本机</b><p>{label}</p><small>已记录查图位置，没有确认焊接或电路状态。</small>
        {recall&&<Button variant="ghost" data-lamp-action="recall" onClick={recall}>回看上次位置</Button>}
      </>}{keep&&<Button variant="ghost" data-lamp-action="keep" onClick={keep}>在本机记下对照位置</Button>}</>)
    }
  }})
}
