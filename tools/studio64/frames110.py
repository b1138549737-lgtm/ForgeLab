"""Synthetic video, subtitles, cropping controls and confirmations in offline Edge."""
from pathlib import Path
from playwright.sync_api import sync_playwright

UI = Path(__file__).resolve().parents[2] / "src/ui"
SETUP = """
const host=document.querySelector('main'),requests=[],asks=[],el=(tag,text='',cls='')=>{
 const n=document.createElement(tag);n.textContent=text;n.className=cls;return n}
const liveButton110=node=>node.tagName==='BUTTON'?node:node.querySelector('button')
const command=globalThis.commands110?.action||((name,run,cls)=>{const node=el('button',name,cls);node.onclick=run;return node})
let pos=2,liveId=7,changes=0,redraws=0,hold
const data={url:'sample'},cart={story49:{url:'sample',rev:1,online:true,title:'离线 <演示>',tag:'fixture',notes:['','','待核对'],
 cards:[{step:3,start:10,end:16,title:'方向',action:'检查丝印',check:'对齐',caption:'这是模拟字幕',obs:{wire:'USB 线缆'},status:'待核'},
        {step:3,start:20,end:23,title:'板框',action:'选择板框',check:'尺寸',caption:'第二条字幕',ref:'A1',quote:'项目说明'}],
 steps50:[{},{},{action:'读图',done:'匹配',gap:'缺图'}]}}
const img='data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=='
const scene={index:0,times:[7,10,11,14],title:'示例',author:'核对方向',check:'丝印',stop:'不明'}
const show=(revision=1)=>{host.replaceChildren();showStory49(host,revision,el,command,q=>asks.push(q))}
const spaceChanged=()=>changes++,wizard=()=>{redraws++;show()}
const api={
 story49:async(id,tag,op,index)=>{
  requests.push([op,index])
  if(op==='play')return {error:'模拟视频不可用'}
  if(op==='jump')return {opened:false,error:'没有打开外部链接'}
  return {image:img,at:12}
 },
 sequence51:async(id,tag,op,arg)=>{
  requests.push(['s:'+op,arg])
  if(op==='suggest')return {items:[{index:0,start:7,end:14,label:'首选片段'}]}
  return {images:Array(4).fill(img),times:scene.times,ticket:'preview',card:scene,captions:[{text:'片段文字'}]}
 },
 vision50:async(id,tag,op,arg)=>{
  requests.push(['v:'+op,arg])
  if(op==='preview')return {preview:'<确认文本> & A'}
  if(op==='plan')return {frames:[{image:img,at:10,focus:'U1'},{image:img,at:20,focus:'R1'}],ticket:'frames'}
  return {tag:'fixture',cards:cart.story49.cards,steps:cart.story49.steps50,count:1,tokens:0}
 }
}
"""


def run(browser, classic):
    ctx=browser.new_context(offline=True, service_workers='block')
    errors, external=[],[]
    ctx.route('**/*', lambda r:(external.append(r.request.method),r.abort()))
    try:
        page=ctx.new_page()
        page.set_default_timeout(4000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_content('<main></main>')
        if not classic:
            page.add_script_tag(content=(UI/'frontend107.js').read_text('utf8'))
        page.add_script_tag(content=SETUP)
        for name in ['story49','sequence51','vision50']:
            page.add_script_tag(content=(UI/(name+'.js')).read_text('utf8'))
            page.add_style_tag(content=(UI/(name+'.css')).read_text('utf8'))
        js,find=page.evaluate,page.locator

        def click(label):
            page.get_by_role('button',name=label,exact=True).click()

        def ready(selector):
            find(selector).first.wait_for()
            assert not errors,errors
            if not classic:
                assert not find(':is(button,select,input,textarea):not([data-slot])').count()

        js('show(0)')
        assert '资料已变更' in find('main').inner_text()
        js('show()')
        ready('.s49media img[src]')
        assert '本帧无法独立确认线序' in find('.s49media').inner_text()
        find('.s49nav button').last.click()
        click('问这一步')
        assert '板框' in js('asks[0]')
        click('▶ 从 00:20 试看 18 秒')
        page.get_by_text('模拟视频不可用').wait_for()
        click('B 站看完整段 ↗')
        page.get_by_text('没有打开外部链接').wait_for()
        find('.flow51 summary').click()
        find('.flow51 select').select_option('1')
        assert float(find('.flow51 input').first.input_value())==17
        click('本机预览 4 帧')
        ready('.preview51 .strip51 button')
        assert find('.preview51 .strip51 button').count()==4
        find('.strip51 button').first.click()
        ready('.zoom51[open]')
        page.keyboard.press('Escape')
        click('取消')
        page.wait_for_function("requests.some(x=>x[0]==='s:cancel')")
        assert js("changes===0&&!requests.some(x=>x[0]==='s:read')")
        click('按字幕推荐片段')
        click('00:07 首选片段')
        click('开始对照')
        ready('.flow51 .strip51 button')
        assert js("changes===1 && redraws===1 && requests.filter(x=>x[0]==='s:read').length===1")
        click('分析关键画面')
        ready('dialog.vision50 textarea')
        assert find('dialog.vision50 textarea').input_value()=='<确认文本> & A'
        click('取消')
        assert not js("requests.some(x=>x[0]==='v:plan')")
        click('分析关键画面')
        click('发送文字')
        ready('.grid50 input')
        click('取消')
        page.wait_for_function("requests.some(x=>x[0]==='v:cancel')")
        assert not js("requests.some(x=>x[0]==='v:read')")
        click('分析关键画面')
        click('发送文字')
        find('.grid50 input').first.uncheck()
        click('发送到 DeepSeek 官方')
        page.wait_for_function('changes===2')
        assert js("requests.filter(x=>x[0]==='v:read').map(x=>x[1])")==[{'ticket':'frames','ids':[1]}]
        js("() => {api.vision50=()=>new Promise(r=>hold=r)}")
        click('重新分析画面')
        js("pos++;hold({preview:'迟到的数据'})")
        page.get_by_text('请返回原项目重试').wait_for()
        assert not find('dialog[open]').count()
        assert not errors and not external,(errors,external)
        print('PASS frames110','classic' if classic else 'React','segments, transcript, zoom, selective preview, cancel, stale result')
    finally:
        ctx.close()


if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True,chromium_sandbox=True)
        try:
            for classic in (True,False):
                run(browser,classic)
        finally:
            browser.close()
