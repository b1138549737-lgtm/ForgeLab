"""用项目的 pywebview 页面和模拟数据离线测 UI，不连接原生宿主或真实项目。"""
import os, sys, json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
os.environ.update({f'FL{i}':'1' for i in range(46,57)})
os.environ.update(PYDANTIC_AI_NO_BANNER='1',PYDANTIC_AI_NO_VERSION_CHECK='1',FORGELAB_OFFICIAL_ONLY='1')
from src.ui.workshop import desktop_page, Bridge
from src.eda.standard63 import combine
from playwright.sync_api import sync_playwright
form='LIB~0~0~package{q}QFN{q}Manufacturer Part{q}ESP32-C3{q}Supplier Part{q}C12345{q}#@$TEXT~P~~~~~~~~~U1#@$PAD~RECT~20~20~2~3~1~N~1~0~~90#@$PAD~RECT~27~20~2~3~1~N~2~0~~90'.format(q=chr(96))
ev=combine([('main.json',json.dumps(dict(head={'docType':'3'},shape=[form])).encode())],allow_single=True)
ev.update(board66="主板 V1",origin66="standard")
classic='--classic' in sys.argv
os.environ['FORGELAB_CLASSIC_UI']='1' if classic else '0'
slot='' if classic else '[data-slot=button]'
page_source=desktop_page()
print('bytes',len(page_source.encode('utf8')),len(page_source.encode('utf-16-le')))
item=dict(key="demo",title="开源旋钮键盘 · 离线样例",pos=3,verified=3,date="12 月 29 日",hasEvidence=True)
state=dict(id=1,title=item['title'],url='https://oshwhub.com/test/board',groups=[[] for _ in range(5)],logs=[],firmware=dict(entries=[]))
ui=dict(seq=1,done=[],notes=['']*7,guided=True,pos=3,stage=0,verified=3,cart=dict(values={},sources={},material46=dict(evidence=ev),bank66=[]))
def note(*args): print(*args,flush=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge',headless=True,chromium_sandbox=True)
 ctx=b.new_context(viewport=dict(width=1190,height=790),offline=True)
 ctx.route('**/*',lambda r:r.abort())
 p=ctx.new_page()
 p.set_default_timeout(4500)
 errors=[]
 p.on('pageerror',lambda exc:(errors.append(exc.stack[:480]),note('JS',exc.stack[:480])))
 p.set_content(page_source)
 p.evaluate("""({item,data,ui,bundle})=>{
  window.logReview=[];window.savedReview=false;window.uiReview=ui;window.reviewData=data
  const methods={diagnostic_report107:async()=>'本地会话',diagnostic_clear107:async()=>'已清空',frontend107:async()=>bundle,
     workspace_list:async()=>({items:window.savedReview?[item]:[]}),
     workspace_open:async()=>({data,ui}),workspace_save:async()=>({key:item.key}),
     preference64:async()=>false, has_saved_go:async()=>false, title65:async()=>false,labels56:async()=>[],
     appearance66:async()=>true,photo93:async(code,label)=>{logReview.push(['photo',code,label]);return {status:'unavailable'}}
  }
  window.pywebview={api:methods};window.dispatchEvent(new Event('pywebviewready'))
 }""",dict(item=item,data=state,ui=ui,bundle=object.__new__(Bridge).frontend107()))
 f=p.frame_locator('#studio64')
 try:
  f.locator('#rail button'+slot).first.wait_for()
  assert bool(f.locator('#rail [data-slot=button]').count()) != classic
  f.get_by_text("还没有复刻记录",exact=True).wait_for()
  f.get_by_role('button',name='使用指南').click()
  p.keyboard.press('Escape')
  f.get_by_role('button',name='备份与恢复',exact=True).click()
  f.get_by_role('button',name='本地诊断').click()
  f.get_by_text('本地会话',exact=True).wait_for()
  f.get_by_role('button',name='清空统计').click()
  f.get_by_text('已清空',exact=True).wait_for()
  p.keyboard.press('Escape')
  p.evaluate('''async()=>{window.savedReview=true;await window.studio64.refresh()}''')
  f.get_by_role('button',name='我的项目',exact=True).first.click()
  search=f.get_by_placeholder('按名称或分类筛选')
  search.fill('不存在的项目')
  assert '没有匹配' in f.locator('#cards').inner_text()
  search.fill('')
  f.get_by_role('button',name='列表视图').click()
  f.locator('#cards.list .card'+slot).click()
  f.locator('#step101-3'+slot).focus()
  p.keyboard.press('ArrowDown')
  f.locator('#step101-4:focus').wait_for()
  f.locator('#fold101').click()
  f.locator('#fold101[aria-expanded=false]').wait_for()
  f.locator('#fold101').click()
  f.locator('#fold101[aria-expanded=true]').wait_for()
  for step in range(7):
   button=f.locator('#step101-'+str(step)+slot)
   button.click()
   f.locator('#step101-'+str(step)+'[aria-current=step]').wait_for()
  f.locator('#step101-3').click()
  p.set_viewport_size(dict(width=880,height=610))
  f.get_by_role('button',name='查看 PCB',exact=True).click()
  f.locator('#dock').wait_for()
  f.locator('#pin').click()
  p.evaluate('async()=>{await studio64.home()}')
  f.locator('#url').wait_for()
  assert not errors,errors
  note('PASS 107','classic' if classic else 'React')
 finally:b.close()
