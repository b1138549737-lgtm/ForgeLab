"""Offline Edge verification of real supply controls using synthetic board data only."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

UI = Path(__file__).resolve().parents[2] / 'src/ui'
HTML = """<!doctype html><html lang="zh-CN"><body>
<div id="budget"></div><div id="sheet"></div><div id="parts"></div></body></html>"""
SAMPLE = r"""
function el(tag,text,cls){const n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;return n}
const records=[],requests=[],questions=[]
let allow=false
window.confirm=s=>{questions.push(s);return allow}
Object.defineProperty(navigator,'clipboard',{value:{writeText:async()=>{throw Error('No clipboard')}}})
const urls=new Map()
URL.createObjectURL=blob=>{const id='blob:fake/'+urls.size;urls.set(id,blob);return id}
HTMLAnchorElement.prototype.click=function(){records.push([this.download,urls.get(this.href)])}
window.pywebview={api:{
 receipt_ocr:async src=>{requests.push('local');return {text:'C5252714 | 2 | 1.20'}},
 part_photo:async src=>{requests.push('mock');return {labels:[],families:['芯片']}}
}}
const line=(code,model,refs,pkg)=>({refs,code,model,pkg,qty:refs.length})
const lines=[line('C5252714','MCU-1',['U1'],'QFN'),line('C2937625','100nF',['C0','C1'],'0402'),
 line('C455280','100R',['R1'],'0603'),line('C10001','=DEMO',['H1'],'DIP')]
const points=['U1','C1','R1','H1'].map((ref,i)=>({ref,pads:[['1',1,3*i,0,'rect',2,2,0]]}))
const board={lines,points}, state=budgetFor({lines:lines.slice(0,2)},false)
const img=document.createElement('canvas')
img.width=96;img.height=96
const picture=img.toDataURL()
for(const [i,title] of ['主控芯片','瓷片电容','测试电阻'].entries()){
 const l=lines[i]
 partSources[l.code]={model:l.model,pkg:l.pkg,title,pic:picture,back:!i?picture:'',rank:i,
   group:i?'阻容':'芯片',url:'https://example.invalid/',hint:'型号提示',look:'看标签',warn:'检查封装',use:'模拟元件'}
}
partSources.C10001={model:'WRONG',pkg:'DIP'}
const root=id=>document.getElementById(id)
const card=el('div','')
let last=''
card.locate59=ref=>last=ref
const ev={head:'样例',duplicates62:{J1:2},links57:points.map(p=>({...p,label:p.ref,
 linked:true,side:'顶面',value60:p.ref==='R1'?'DNP':''})),groups61:[
 {group:1,label:'芯片',qty:1,refs:['U1'],valid:true},
 {group:2,label:'阻值',qty:1,refs:['R1'],valid:true}]}
shopping(root('budget'),state,true)
sheet61(root('sheet'),ev,[],{},[{name:'外壳',key:'K',quote:'另查'}],card)
componentGuide(root('parts'),board,ref=>last=ref)
"""


def exercise(browser, bundle):
    context = browser.new_context(offline=True, service_workers='block',
                                  viewport=dict(width=1250, height=900))
    errors, urls = [], []
    context.route('**/*', lambda route: route.abort())
    try:
        page = context.new_page()
        page.set_default_timeout(4000)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda req: urls.append(req.url) if req.url.startswith(('http:', 'https:')) else None)
        page.set_content(HTML)
        for name in ('market.css', 'parts.css'):
            page.add_style_tag(content=(UI / name).read_text('utf8'))
        if bundle:
            page.add_script_tag(content=bundle)
        for name in ('market.js', 'budget.js', 'parts.js', 'ledger61.js'):
            source = (UI / name).read_text('utf8').replace('/*PART_DATA*/ null', '{}')
            page.add_script_tag(content=source)
        page.add_script_tag(content=SAMPLE)
        assert not errors, errors
        find, run = page.locator, page.evaluate
        def button(label):
            return page.get_by_role('button', name=label, exact=True)

        def check_components():
            present = run("""()=>Array.from(document.querySelectorAll('input,textarea,select,button'),
                        el=>el.getAttribute('data-slot'))""")
            assert present and all(bool(x) == bool(bundle) for x in present), present

        check_components()
        summary = find('#budget .costSummary').first
        assert '还有 2 组缺价' in summary.inner_text()
        page.get_by_label('实际装几片', exact=True).fill('2')
        for label, value in [('U1stock', '1'), ('U1min', '3'), ('U1pack', '2'), ('U1unit', '1.1'),
                             ('C0、C1extra', '1'), ('C0、C1unit', '0.2')]:
            page.get_by_label(label, exact=True).fill(value)
        assert '需买 9 件 · 购料 ¥5.40 · 本次预算 ¥14.40 · 每片分摊 ¥7.20' in summary.inner_text()
        page.get_by_label('U1pack', exact=True).fill('0')
        assert '修正' in summary.inner_text() and '修正' in find('.market .costSummary').inner_text()
        button('导出备料试算表（TSV）').click()
        assert not run('records.length')
        page.get_by_label('U1pack', exact=True).fill('2')
        button('导出备料试算表（TSV）').click()
        assert run('records[0][0]') == 'ForgeLab-budget.tsv'
        tsv = run('records[0][1].text()')
        assert '14.40' in tsv and 'U1\tMCU-1\tC5252714\tQFN\t1\t2\t1\t0\t3\t2\t1.1\t4\t3\t4.40\t手填' in tsv
        shop = page.get_by_placeholder('平台和店铺，如淘宝·甲店')
        fee = page.get_by_placeholder('本单运费（包邮填 0）')
        shop.fill('本地甲店')
        area = find('.market textarea')
        area.fill('C5252714 | 2 | 1.20\nC2937625 | 10 | 0.50')
        button('批量识别文字').click()
        check_components()
        checks = find('.market input[type=checkbox]')
        assert checks.count() == 2
        checks.first.check()
        button('确认加入勾选行').click()
        assert not run('state.ledger.length') and '明确运费' in find('.market').inner_text()
        fee.fill('3')
        button('确认加入勾选行').click()
        assert run('state.ledger.length') == 1 and checks.count() == 1
        checks.first.check()
        fee.fill('1')
        button('确认加入勾选行').click()
        assert '运费不一致' in find('.market').inner_text()
        fee.fill('3')
        button('确认加入勾选行').click()
        totals = find('.market .costSummary')
        assert '料款含运费共 ¥4.70' in totals.inner_text(), totals.inner_text()
        button('手动添加').click()
        find('.market select').last.select_option('1')
        page.get_by_placeholder('数量', exact=True).fill('2')
        page.get_by_placeholder('整包金额', exact=True).fill('1.20')
        checks.check()
        button('确认加入勾选行').click()
        assert '重复记录' in find('.market').inner_text()
        find('.market select').first.select_option('1')
        button('确认加入勾选行').click()
        assert '已花 ¥4.20' in totals.inner_text() and '含运费共 ¥7.70' in totals.inner_text()
        button('导出本地账本').click()
        assert run('records[1][0]') == 'ForgeLab-market.json'
        saved = json.loads(run('records[1][1].text()'))
        button('移除').last.click()
        assert '已花 ¥0.00' in totals.inner_text()
        def restore(data):
            find('.market input[accept=".json"]').set_input_files(
                dict(name='simulated.json', mimeType='application/json', buffer=json.dumps(data).encode()))
        restore(dict(saved, ids=[]))
        page.get_by_text('账本格式错误或与当前板的物料不一致。', exact=True).wait_for()
        assert run('state.ledger.length') == 2 and not run('questions.length')
        restore(saved)
        page.wait_for_function('questions.length===1')
        assert run('state.ledger.length') == 2
        run('allow=true')
        restore(saved)
        page.wait_for_function('state.ledger.length===3')
        assert run('state.ledger') == saved['items']
        button('查看公开报价样例').click()
        assert checks.count() == 3 and shop.input_value() == '云汉芯城'
        area.fill('')
        run("""async()=>{const image=await new Promise(r=>img.toBlob(r))
            window.pasteTo=el=>{
              const dt=new DataTransfer()
              dt.items.add(new File([image],'mock.png',{type:'image/png'}))
              el.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))
            }
            pasteTo(document.querySelector('.market textarea'))
        }""")
        page.wait_for_function("document.querySelector('.market textarea').value.includes('C5252714')")
        assert checks.count() == 1 and run('requests') == ['local']

        assert 'J1 重号' in find('.sheet61').inner_text()
        for label, count in [('待核', 1), ('留空', 1), ('计入', 1), ('全部', 3)]:
            find('.sheet61').get_by_role('button', name=label, exact=True).click()
            assert find('.list61 details').count() == count, label
        find('.list61 summary').first.click()
        button('U1 · 顶面 · 计入').click()
        assert run('last') == 'U1'
        button('复制整表和装配核对单').click()
        sheet = find('.sheet61 textarea')
        assert 'J1 重号' in sheet.input_value() and '外壳 · K' in sheet.input_value()
        assert sheet.evaluate('el=>el.readOnly&&el.selectionEnd===el.value.length')
        check_components()

        search = find('.partsGuide input[type=search]')
        cards = find('.materialCard')
        assert cards.count() == 4
        button('阻容').click()
        assert cards.count() == 2
        search.fill('U1')
        assert not cards.count() and '没有匹配的物料' in find('.partGrid').inner_text()
        find('.partsGuide').get_by_role('button', name='全部', exact=True).click()
        cards.first.click()
        check_components()
        button('正面 / 背面').click()
        assert find('.partDialog img').get_attribute('alt') == '主控底部焊盘'
        button('找 U1').click()
        find('.partDialog').wait_for(state='detached')
        search.fill('H1')
        assert '暂无核实图片' in cards.first.inner_text()
        cards.first.click()
        assert run('last') == 'H1'
        search.fill('')
        button('开始认件练习').click()
        for name, ref, answer in [('主控芯片', 'U1', '核对完整型号、一脚标记和底部焊盘'),
                                  ('瓷片电容', 'C1', '核对料袋上的容量、耐压和封装'),
                                  ('测试电阻', 'R1', '核对阻值、封装和选装要求')]:
            if ref == 'U1':
                button('提示').click()
                button('瓷片电容').click()
                assert '再看看' in find('.labMsg').inner_text()
            button(name).click()
            if ref == 'U1':
                find('[data-spot=R1]').press('Enter')
                assert '再找 U1' in find('.labMsg').inner_text()
                button('给我方位提示').click()
                button('高亮给我看').click()
            find('[data-spot=' + ref + ']').press('Enter')
            button('下一步 · 装前检查').click()
            button(answer).click()
            button('下一组').click()
        assert '首次独立答对 2 组。提示 3 次，答错或点错 2 次。' in find('.labPractice').inner_text()
        page.keyboard.press('Escape')
        find('.partDialog').wait_for(state='detached')
        button('实物与料袋识别').click()
        lookup = page.get_by_placeholder('输入或粘贴料袋编号、完整型号，例如 C5299908')
        lookup.fill('C5252714')
        lookup.press('Enter')
        assert '编号或型号命中' in find('.labPractice').inner_text()
        run("()=>{allow=false; pasteTo(document.querySelector('.labPractice'))}")
        button('本机读标签').click()
        page.get_by_text('编号或型号命中，请核对料袋和封装。', exact=True).wait_for()
        button('确认后用 AI 识别').click()
        assert run('requests') == ['local', 'local']
        run('allow=true')
        button('确认后用 AI 识别').click()
        assert '仅为外形候选' in find('.labPractice').inner_text()
        assert run('requests') == ['local', 'local', 'mock']
        run("""()=>{pywebview.api.receipt_ocr=()=>new Promise(r=>window.finish=r)}""")
        button('本机读标签').click()
        lookup.fill('手动补充')
        run("()=>finish({text:'C5252714'})")
        assert lookup.input_value() == '手动补充'
        check_components()
        button('关闭 ×').click()
        run("""()=>{const box=el('div','');document.body.append(box);componentGuide(box,board)}""")
        cards.last.evaluate("el=>el.closest('.partsGuide').querySelector('.materialCard').click()")
        assert find('.partMap rect').count() == len(run('points'))
        button('练习这一组').click()
        assert '这是什么元件' in find('.labPractice').inner_text()
        button('关闭 ×').click()
        assert not errors and not urls, (errors, urls)
        print('PASS', 'React' if bundle else 'classic', 'budget, offers, receipts, ledger, parts, drill, photo, 0 HTTP')
        return tsv, saved
    finally:
        context.close()


if __name__ == '__main__':
    js = (UI / 'frontend107.js').read_text('utf8')
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='msedge', headless=True, chromium_sandbox=True)
        try:
            classic = exercise(browser, None)
            modern = exercise(browser, js)
            assert modern == classic, 'Exported data must agree between renderers'
        finally:
            browser.close()
