let request96=0
async function build96(op='status'){
 const el=$('build96')
 if(!el||m.pos!==5)return
 const id=m.id,ticket=++request96
 const valid=()=>ticket===request96&&el.isConnected&&m.id===id&&m.pos===5
 if(op==='help'&&!confirm('只将以下错误摘要发给 DeepSeek 官方，不发送源码和路径。\n'+el.dataset.brief))return
 const call=verb=>host.build96(id,el.dataset.pack,verb)
 if(op!=='status')renderGuide108(el,'<strong>'+({help:'正在请 AI 排查…',save:'请选择保存位置…',cancel:'正在停止…'}[op]||'正在准备编译…')+'</strong>')
 try{
  let state=await call(op)
  if(!valid())return
  if(state.note)toast(state.note)
  const advice=state.advice
  if(op==='save'||op==='help')state=await call('status')
  if(!valid())return
  const button=(verb,label,css='')=>btn(label,'build96(&quot;'+verb+'&quot;)',css)
  const s=state,failed=s.phase==='需要处理',done=s.phase==='完成'
  if(done||failed||s.phase==='已停止')s.busy=false
  const margin=done&&s.known?0x160000-s.size:null
  el.dataset.brief=s.brief||''
  const caption=s.version?'PlatformIO '+s.version+'　·　'+s.env+'　·　声明 '+s.count+' 项依赖':'检查本机工具与工程'
  const fix='临时副本使用随包 Button2，固定 GFX 1.2.8、PNGdec 1.0.1、NimBLE 1.4.3 和蓝牙键盘库 0.3.2，排除未引用的 MIDI 库，补充 U8g2 字体路径并调整依赖扫描。'
  let actions=''
  const ready=s.phase==='就绪'
  if(s.busy){
    if(!['检查','等待'].includes(s.phase))actions=button('cancel','停止')
  }else if(done)actions=button('save','保存编译结果','blue')
  else if(ready)actions=button('retry','安装依赖并编译','blue')
  else if(s.fix)actions=button('retry','用兼容配置重试','blue')
  else if(s.known&&s.version)actions=button(s.compat?'retry':'start','重新编译','blue')
  else actions=button('inspect','重新检查')+(s.known?'':btn('查看手动步骤','document.querySelector(&quot;#manual96&quot;).open=true'))
  if(failed)actions+=button('help','请 AI 排查')
  const message=ready?'建议使用兼容配置。原包有两项依赖无法按声明版本安装。编译只在临时目录进行，不接触开发板。':s.msg
  if(s.busy&&el.dataset.phase===s.phase&&el.querySelector('.progress96')){
   el.querySelector('.progress96').textContent=message
   setTimeout(()=>{if(valid())build96()},800)
   return
  }
  el.dataset.phase=s.phase
  renderGuide108(el,'<small>'+esc(caption)+'</small><strong>'+esc(s.phase||'检查')+'　'+(done?Math.ceil(s.size/1024)+' KiB':'')+'</strong>'+
    (s.busy?'<progress aria-label="构建中"></progress>':'')+'<div class="progress96">'+esc(message||'请重试')+'</div>'+
    (ready||s.fix||s.compat?'<details><summary>兼容配置改了什么</summary><small>'+fix+'</small>'+(ready?button('start','按作者配置尝试'):'')+'</details>':'')+
    (advice?'<div class="answer96">DeepSeek 建议 · '+esc(advice)+'</div>':'')+
    (margin!==null&&margin<65536?'<strong style="color:#96500b;font-size:14px">应用分区只剩 '+margin.toLocaleString('en-US')+' 字节，修改代码后需重新检查大小。</strong>':'')+
    (done?'<small>已打包 LittleFS 屏幕资源。此工程是双应用分区，暂不能交给单分区助手写入。请按作者说明核对下载方式，不要只写 firmware.bin。</small>':'')+
    '<div class="row66">'+actions+'</div>')
  if(s.busy)setTimeout(()=>{if(valid())build96()},650)
 }catch{if(valid())el.textContent='检查中断，请切回本步重试。'}
}
