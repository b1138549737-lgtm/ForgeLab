import { createRoot } from 'react-dom/client'
import { flushSync } from 'react-dom'
import type { MouseEvent } from 'react'
import { Button } from './button'
import { Input, NativeSelect, Textarea, Card } from './controls108'

// Desktop controllers bind the form IDs once, after these roots commit.
// Keep native dialogs, file inputs and SVG surfaces for WebView2 and EDA.
function closeDialog(e: MouseEvent<HTMLButtonElement>) {
  e.currentTarget.closest('dialog')?.close()
}

function openLocalGuide() {
  ;(window as Window & { showLocal85?: () => void }).showLocal85?.()
}

function DesktopHeader() {
  return <>
    <svg width="32" height="32" viewBox="0 0 32 32">
      <rect width="32" height="32" rx="9" fill="#09685f" />
      <path d="M8 24V8H24M9 16H20" stroke="white" strokeWidth="4" fill="none" />
      <circle cx="23" cy="23" r="3" fill="#86f6cf" />
    </svg>
    <strong>ForgeLab</strong>
    <small>复刻向导 · 0.3.0 预览</small>
    <div className="grow" />
    <Button variant="ghost" id="libraryHome110" className="home56">项目首页</Button>
    <Button variant="ghost" id="switchMode" hidden>详细清单</Button>
    <Button variant="ghost" id="videoEntry48">视频学习</Button>
    <Button variant="ghost" id="espEntry">ESP 烧录台</Button>
    <Button variant="ghost" id="edaEntry">EDA 工程</Button>
    <Button variant="ghost" id="config">⚙　AI 设置</Button>
  </>
}

function ProjectWorkspace() {
  return <>
    <section className="hero">
      <svg viewBox="0 0 250 220" fill="none" stroke="#9daaff" strokeWidth="1.5">
        <defs>
          <pattern id="grid" patternUnits="userSpaceOnUse" width="16" height="16">
            <circle cx="3" cy="3" r="1" fill="#fff" stroke="none" />
          </pattern>
        </defs>
        <rect width="250" height="220" fill="url(#grid)" opacity=".2" />
        <g transform="translate(120 63) scale(1 .53) rotate(45)">
          <rect x="25" y="25" width="142" height="142" rx="12" fill="#4038aa" />
          <rect x="-10" y="-10" width="142" height="142" rx="12" fill="#6259da" />
          <rect x="-45" y="-45" width="142" height="142" rx="12" fill="#263562" stroke="#96f2dd" strokeWidth="3" />
          <path d="M-43 8H90M-43 22H90M-43 38H90M-43 52H90M0 -39V87M14 -39V87M32 -39V87M46 -39V87" stroke="#81e9d1" strokeWidth="4" />
          <rect x="-14" y="-12" width="79" height="76" rx="6" fill="#191f46" />
          <rect x="0" y="1" width="51" height="50" rx="7" fill="#7366ec" />
          <circle cx="-30" cy="-30" r="6" fill="#8afcdd" />
          <circle cx="80" cy="80" r="6" fill="#8afcdd" />
        </g>
      </svg>
      <div className="eyebrow">FORGELAB　 /　 开源硬件工作区</div>
      <h1 id="title">今天想复刻什么？</h1>
      <p id="sub">贴入立创开源硬件项目链接，按步骤准备你的第一台设备。</p>
      <div className="search">
        <Input id="url" aria-label="公开项目链接" placeholder="https://oshwhub.com/作者/项目" spellCheck={false} />
        <Button className="primary" id="go" disabled>开始分析　→</Button>
      </div>
      <small style={{display: "block", margin: "8px 0", fontSize: "13px", color: "inherit"}}>先读图文与附件。工程由你打开，点击确认后才读取 PCB。</small>
    </section>
    <section id="recent46" />
    <section id="introSteps">
      <article>
        <strong>01　导入作品</strong>
        粘贴立创项目网址。先看摘录，再决定是否交给 AI。
      </article>
      <article>
        <strong>02　备齐资料</strong>
        先区分标准版与专业版。检查板号、制板包和物料表。
      </article>
      <article>
        <strong>03　分步复刻</strong>
        按板核对焊点、程序和运行结果。退出后从本机进度继续。
      </article>
    </section>
    <div className="row section">
      <span id="mode" className="chip">基础模式</span>
      <span id="msg" className="muted">在 AI 设置中启用 Go，调查结果会自动加入清单。</span>
      <Button variant="ghost" id="portal">打开立创原页 ↗</Button>
      <Button variant="ghost" id="readpage">读取原页和公开附件</Button>
      <Button variant="ghost" id="quick">仅分析文字</Button>
      <Button variant="ghost" id="plus">补充资料</Button>
      <Button variant="ghost" id="save">导出进度</Button>
      <Button variant="ghost" id="restore">继续上次</Button>
    </div>
    <details id="sourceReport" hidden style={{padding: "12px", background: "#eef6f4", borderRadius: "12px", overflowWrap: "anywhere", maxHeight: "38vh", overflow: "auto"}} />
    <div className="row section">
      <Button id="spaceNew" className="primary">＋ 新项目</Button>
      <Button variant="ghost" id="spaceListBtn">我的复刻项目</Button>
      <Button variant="ghost" id="spaceSave">保存进度</Button>
      <small id="spaceStatus" role="status">分析后自动保存到本机</small>
    </div>
    <details id="spaceHistory" hidden />
    <dialog id="spaceDialog" style={{width: "min(620px,90vw)"}}>
      <div className="row">
        <h2 className="grow">我的复刻项目</h2>
        <Button variant="ghost" id="spaceDismiss">关闭</Button>
      </div>
      <small>每次分析独立存档。按当前 Windows 账户加密，离线打开不请求 AI。不会恢复设备连接或写入许可。</small>
      <div id="spaceList" />
    </dialog>
    <div id="wizard" hidden />
    <div className="cols">
      <aside className="panel nav">
        <div className="row">
          <b className="grow">复刻步骤</b>
          <small id="counter" />
        </div>
        <progress id="progress" max={1} value={0} />
        <div id="nav" />
        <Button variant="ghost" id="evidence">资料读取记录</Button>
      </aside>
      <section className="panel">
        <div className="row">
          <h2 className="grow" id="step" />
          <Button variant="ghost" id="guide">继续核对</Button>
          <Button variant="ghost" id="ask">追问本步</Button>
          <Button variant="ghost" id="next" className="link">下一步　→</Button>
        </div>
        <p className="muted" id="hint" />
        <section id="journey" hidden style={{borderRadius: "16px", background: "#eaf4f2", padding: "16px", margin: "12px 0", color: "#184b49"}} />
        <div id="list" />
        <div id="logs" />
      </section>
    </div>
  </>
}

function EdaWorkbench() {
  return <>
    <div className="row">
      <h2 className="grow">嘉立创专业版 · 工程直读</h2>
      <Button variant="ghost" onClick={closeDialog}>返回工作台</Button>
    </div>
    <p>
      <Button variant="ghost" onClick={openLocalGuide}>我不知道如何在本地打开</Button>
      {" 请打开本地工程，选中目标 PCB。看到铜线和焊盘后再识别当前板。核对工程名与板名，再点读取。读取期间请保持标签页不变。"}
    </p>
    <div className="row">
      <NativeSelect id="edaSession" style={{maxWidth: "360px"}} />
      <Button variant="ghost" id="edaProbe">识别当前板</Button>
      <Button id="edaRun" className="primary" disabled>读取 BOM、坐标与制板包</Button>
    </div>
    <p id="edaInfo" />
    <div id="edaResults" hidden>
      <div className="row">
        <Button className="primary" id="edaReal">读取焊盘并打开教练</Button>
        <Button variant="ghost" id="getbom">保存 BOM</Button>
        <Button variant="ghost" id="getpositions">保存贴片坐标</Button>
        <Button variant="ghost" id="getgerber">保存 Gerber</Button>
      </div>
      <p id="edaLayers" />
      <section id="edaTrue" hidden>
        <style>{`
#forgepcb{font:14px/1.55 "Microsoft YaHei UI",sans-serif;color:#17314a;background:#eff3f6;padding:18px;border-radius:18px;max-width:1560px;margin:auto}
#forgepcb *{box-sizing:border-box}#forgepcb button,#forgepcb input,#forgepcb select{font:inherit;color:inherit;background:white;border:1px solid #dbe3eb;border-radius:9px;padding:7px 12px;cursor:pointer;width:auto}
#forgepcb button:hover,#forgepcb .sel{background:#125856!important;color:white!important}#forgepcb h2,#forgepcb h3{margin:0}#forgepcb h2{font-size:21px}#forgepcb .line{display:flex;align-items:center;gap:7px;flex-wrap:wrap;margin:8px 0}
#forgepcb .tag{font-size:12px;letter-spacing:1px;color:#60768c}#forgepcb .work{display:grid;grid-template-columns:minmax(0,1fr) 295px;gap:12px}
#forgepcb .paper{padding:15px;background:#fff;border-radius:14px;min-width:0;overflow-wrap:anywhere}
#forgepcb .art{position:relative;border-radius:14px;overflow:hidden;background-color:#0b1d2a;background-image:radial-gradient(#203646 1px,transparent 1px);background-size:18px 18px}
#forgepcb svg{width:100%;height:clamp(395px,52vh,600px);display:block;touch-action:none;cursor:grab}
#forgepcb #flabel{position:absolute;left:13px;top:11px;color:#ffdd7a;background:#071822dd;padding:4px 10px;border-radius:7px;pointer-events:none;font:600 14px Consolas}
#forgepcb .legend{position:absolute;bottom:6px;left:15px;color:#ccdde8;font-size:12px;pointer-events:none}
#forgepcb .pad{cursor:pointer}#forgepcb .pad:hover{fill:white!important}
#forgepcb .list{max-height:210px;overflow:auto;display:flex;flex-wrap:wrap;gap:6px}
#forgepcb .list button{padding:6px 10px;font-size:13px}
#forgepcb .note{background:#ebf7f4;border-radius:10px;padding:11px;color:#185b52;margin:10px 0}
#forgepcb .warn{color:#845313;background:#fff5de;border-radius:8px;padding:9px;font-size:13px}
#forgepcb table{width:100%;border-collapse:collapse;text-align:left;font-size:13px}
#forgepcb th,#forgepcb td{padding:7px;border-bottom:1px solid #edf0f3}#forgepcb th{position:sticky;top:0;background:#f4f7fa}
#forgepcb .tab{max-height:380px;overflow:auto}#forgepcb tr.active{background:#fff3d3}
#forgepcb .strong{font-size:25px;font-weight:bold}#forgepcb .spread{margin-left:auto}
@media(max-width:850px){#forgepcb .work{grid-template-columns:1fr}#forgepcb{padding:9px}}
#forgepcb #freviewbox{width:min(830px,92vw);max-height:90vh;overflow:auto;background:white;color:#193249;border:0;padding:22px;border-radius:17px}
#freviewbox::backdrop{background:#081d32b8}#freviewbox img{width:100%;min-width:0;height:225px;background:#edf2f7;object-fit:contain;border-radius:10px}
#freviewbox #foutcome{white-space:pre-line}#forgepcb #freview{background:#115b65;color:white}#forgepcb #fsendpic:disabled{opacity:.45;cursor:not-allowed}
#forgepcb #flesson{padding-left:22px}#flesson li{padding:3px 0}#flesson li::marker{color:#128679;font-weight:bold}
#forgepcb .work{grid-template-columns:minmax(0,1fr) minmax(305px,32%)}#forgepcb .work>.paper{max-height:760px;overflow:auto}
@media(max-width:850px){#forgepcb .work{grid-template-columns:1fr}}
`}</style>
        <section id="forgepcb">
          <div className="line">
            <h2>焊盘导航</h2>
            <span className="tag">工程直读 · 断电核对</span>
            <NativeSelect id="fboard" className="spread" aria-label="板件" />
            <span id="fcount" />
          </div>
          <div className="line">
            <Button variant="ghost" id="ftop">正面 T</Button>
            <Button variant="ghost" id="fbot">背面 B</Button>
            <Button variant="ghost" id="fmirror">水平镜像</Button>
            <Button variant="ghost" id="fzoom">放大所选</Button>
            <Button variant="ghost" id="ffit">整板</Button>
            <Button variant="ghost" id="fsilk">丝印</Button>
            <Button variant="ghost" id="ftrace">铜层</Button>
            <Button variant="ghost" id="fparts" className="spread">整机用量 ↓</Button>
          </div>
          <div className="warn">开始前断电并断开电池，固定板件，使用排烟和护目措施。先在废板练习；方向、选装范围或工艺不确定时暂停。</div>
          <dialog id="freviewbox">
            <h3>焊点外观复核</h3>
            <p id="fcaption" />
            <div style={{display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px"}}>
              <div>
                目标焊盘示意
                <img id="fdesign" alt="局部设计图" />
              </div>
              <div>
                待检照片
                <img id="factual" alt="请选择照片" />
              </div>
            </div>
            <p>冷却后拍摄。让位号和周边元件同框，光线均匀，焦点落在焊脚上。侧面可补拍。遮挡、底部焊点和电气连接无法仅靠照片判定。</p>
            <Input id="ffilepic" type="file" accept="image/jpeg,image/png" />
            <p>确认后发送上面两张预览、板名、位号、板面和焊盘数给 OpenCode Go · DeepSeek V4.1 Flash。不会自动标为已复核。</p>
            <div className="line">
              <Button variant="ghost" id="fcancelpic">关闭并清除预览</Button>
              <Button variant="ghost" id="fsendpic" className="sel" disabled>确认发送两图</Button>
            </div>
            <div id="foutcome" className="note" />
          </dialog>
          <div className="work">
            <div>
              <div id="fgroup21" />
              <div id="fpathStatus" />
              <div className="art">
                <svg id="fsvg" xmlns="http://www.w3.org/2000/svg" aria-label="PCB 焊盘分布" />
                <span id="flabel" />
                <div className="legend">黄色高亮所选焊盘　·　滚轮缩放　·　拖动平移</div>
              </div>
              <Card className="paper" style={{marginTop: "12px"}}>
                <div className="line">
                  <b>位号索引</b>
                  <Input id="ffind" placeholder="搜索位号、封装或型号" style={{maxWidth: "225px"}} />
                  <span id="fmatch" className="tag" />
                </div>
                <div id="flist" className="list" />
              </Card>
            </div>
            <Card className="paper">
              <div className="tag" id="fstage" />
              <div className="strong" id="fref" />
              <div id="fside" />
              <p id="fmaterial" />
              <div id="fextra" className="warn" />
              <h3 style={{marginTop: "10px"}}>这一步怎么做</h3>
              <ol id="flesson" />
              <Button variant="ghost" id="freview">选择照片 · 检查焊点</Button>
              <div className="note" id="fadvice" />
              <small id="fai" />
              <div className="line">
                <Button variant="ghost" id="fcheck" className="sel">本项已复核</Button>
                <Button variant="ghost" id="fnext">下一项 →</Button>
                <Button variant="ghost" id="fask">问 AI</Button>
              </div>
              <div id="fguide" className="tag">按建议顺序核对，先确认选装项。未核对实物与原理图前不要上电。</div>
            </Card>
          </div>
          <Card className="paper" style={{marginTop: "12px"}} id="fbom">
            <div className="line">
              <h3>整机物料试算</h3>
              <span className="tag">每台板数 × 单板数量 · 点位号回到板图</span>
            </div>
            <div id="fqty" className="line" />
            <p id="fdesc" className="warn" />
            <div className="tab">
              <table>
                <thead>
                  <tr>
                    <th>板件 / 位号</th>
                    <th>规格 / 型号</th>
                    <th>封装</th>
                    <th>单板</th>
                    <th>本批</th>
                    <th>待定 / 选装</th>
                  </tr>
                </thead>
                <tbody id="frows" />
              </table>
            </div>
            <p id="ftotal" />
          </Card>
        </section>
      </section>
      <section id="edaHost">
        <style>{`
#bench{color:#172b43;font:14px/1.65 "Microsoft YaHei UI",sans-serif;background:#f3f6f9;padding:22px;border-radius:18px;box-sizing:border-box}
#bench *{box-sizing:border-box}#bench .bar{display:flex;flex-wrap:wrap;gap:9px;align-items:center;margin:10px 0}
#bench h2{font-size:23px;letter-spacing:-.5px;margin:0 auto 0 0}
#bench button,#bench input,#bench select{font:inherit;padding:7px 12px;border-radius:9px;border:1px solid #d7dfeb;background:white;color:#21405c;cursor:pointer;width:auto}
#bench button:hover,#bench button.on{background:#125e61;color:white}
#bench .layout{display:grid;grid-template-columns:minmax(0,1fr) 295px;gap:14px}
#bench .part{padding:16px;background:white;border-radius:14px;overflow-wrap:anywhere}
#bench .map{background-color:#092d37;background-image:radial-gradient(#1c4853 1px,transparent 1px);background-size:19px 19px;border-radius:14px;min-height:340px;display:grid;align-items:center}
#bench svg{width:100%;display:block}#bench svg g{cursor:pointer}
#bench .label{color:#577289;font-size:12px;letter-spacing:1px}
#bench .refs{max-height:145px;overflow:auto}
#bench .refs button{font-size:13px;padding:5px 9px}
#bench .note{padding:10px 12px;border-radius:10px;background:#fff3da;color:#764517}
#bench #pinref{font-size:26px;font-weight:bold}
#bench #hinteda{color:#08645e;background:#e4f6f1;padding:11px;border-radius:9px}
#bench #markeda{background:#125e61;color:white}
@media(max-width:760px){#bench .layout{grid-template-columns:1fr}}
`}</style>
        <div id="bench">
          <div className="bar">
            <h2>焊前复核台</h2>
            <span id="doneeda" />
            <NativeSelect id="boardsel" aria-label="选择板件" />
          </div>
          <div className="bar">
            <NativeSelect id="sidesel" aria-label="选择板面" />
            <Input id="findeda" placeholder="位号 / 型号 / 封装" style={{maxWidth: "210px"}} />
            <Button variant="ghost" id="mirror">水平镜像 · 关</Button>
            <Button variant="ghost" id="nexteda">下一待核项</Button>
          </div>
          <div className="layout">
            <div className="map">
              <svg viewBox="0 0 810 490" id="pcbmap" />
            </div>
            <div className="part">
              <div className="label">当前位号 · 单板</div>
              <div id="pinref" />
              <div id="coordeda" />
              <hr />
              <div className="label">对应 BOM · 请核对实物料袋</div>
              <p id="bomeda" />
              <p id="hinteda" />
              <div className="bar">
                <Button variant="ghost" id="markeda">标为已核对</Button>
                <Button variant="ghost" id="goeda">询问 AI</Button>
              </div>
            </div>
          </div>
          <div className="bar refs" id="edaRefs" />
          <div className="note">圆点仅代表贴片中心，图中没有板框、布线、焊盘和极性。默认沿用导出坐标，背面可手动镜像。先核对接口位置和实物朝向。测试点、选配件及不贴装件请对照原理图，勾选只记录本次复核。</div>
        </div>
      </section>
    </div>
  </>
}

function ComparePhotos() {
  return <>
    <h2>实物外观对照</h2>
    <p>只对照可见布局，不能判定接线和上电安全。检查隐私，确认后将两张图发给 Go，另用一次请求。</p>
    <div id="pair" className="photos" />
    <p id="difference" />
    <Button variant="ghost" id="cancelpair">取消</Button>
    <Button id="sendpair" className="primary">发送这两张图</Button>
  </>
}

function PhotoViewer() {
  return <>
    <Button variant="ghost" onClick={closeDialog}>关闭大图</Button>
    <img id="bigpic" />
  </>
}

function EspWorkbench() {
  return <>
    <div className="fc">
      <div className="fcBar">
        <h3>ESP 烧录台</h3>
        <span className="grow" />
        <Button variant="ghost" id="espClose">关闭</Button>
      </div>
      <small>本地运行 · ESP32-S3 / C3 · 不上传设备信息或固件</small>
      <b>01　识别连接的板子</b>
      <div className="fcBar">
        <NativeSelect id="espPort" aria-label="目标端口" />
        <Button variant="ghost" id="espRefresh">刷新端口</Button>
        <Button id="espProbe" className="primary">读取芯片与容量</Button>
      </div>
      <small>读取会短暂复位开发板。请确认允许重启并关闭其他串口工具。</small>
      <Card id="espBoard" className="fcResult" />
      <div id="espMismatch" className="fcAlert" hidden />
      <Button variant="ghost" id="espObserve" disabled>只读验证 S3 示例输出 · 约 6 至 12 秒</Button>
      <small>仅适用于 ForgeLab USB 示例。占用所选端口片刻，不发送串口数据，不展示其他日志。写入后请先重新识别。</small>
      <progress id="deviceProgress" value={0} max={4} style={{width: "100%", accentColor: "#125d61"}} />
      <small id="deviceStage">按实际操作阶段显示进度</small>
      <b>应用备份与恢复</b>
      <div className="fcBar">
        <Button variant="ghost" disabled id="espBackup">备份当前应用</Button>
        <Button variant="ghost" disabled id="espUpdate">仅更新应用</Button>
        <Button variant="ghost" disabled id="espRestore">预检恢复文件</Button>
      </div>
      <small>只处理单 factory 分区。备份不含 NVS、用户设置或引导程序。仅原 Windows 账户和同一块板、原分区布局可恢复。恢复需另行确认。</small>
      <details id="monPanel">
        <summary>USB 串口监视器 · 只读</summary>
        <div className="fcBar">
          <NativeSelect id="monSpeed" aria-label="波特率">
            <option>115200</option>
            <option>9600</option>
            <option>57600</option>
            <option>230400</option>
            <option>460800</option>
            <option>921600</option>
          </NativeSelect>
          <Button variant="ghost" id="monStart">开始监视</Button>
          <Button variant="ghost" id="monStop" disabled>停止并释放</Button>
          <Button variant="ghost" id="monClear">清空</Button>
        </div>
        <small id="monState">保留最近 300 行，不写入磁盘。打开串口可能复位。烧录前先释放端口。</small>
        <pre id="monLog" style={{background: "#102530", color: "#b4f7da", borderRadius: "10px", whiteSpace: "pre-wrap", maxHeight: "200px", overflow: "auto", padding: "12px", minHeight: "72px"}} />
        <div className="fcBar">
          <Button variant="ghost" id="monLocal">本地排查</Button>
          <Button variant="ghost" id="monGo">请 Go 复核分类</Button>
        </div>
        <div id="monAdvice" role="status" />
      </details>
      <b>02　核对本地固件</b>
      <div className="fcBar">
        <Button variant="ghost" id="espFile" disabled>选择 BIN 或 flasher_args.json</Button>
      </div>
      <small>单个 BIN 只检查。写入仅支持可信的 ESP-IDF 三文件清单，单 factory 分区，地址 0、0x8000、0x10000。网页截图不会直接用作写入参数。</small>
      <div id="espPlan" style={{whiteSpace: "pre-wrap"}} />
      <b>03　人工确认</b>
      <label className="fcLine">
        <Input id="espConsent" type="checkbox" disabled />
        已确认程序来源、板版和引脚，重要数据已备份，允许覆盖原程序
      </label>
      <Button variant="ghost" id="espWrite" disabled>查看最终写入确认</Button>
      <p id="espStatus" role="status" className="fcResult" />
    </div>
  </>
}

function LocalGuide() {
  return <>
    <header>
      <b>在本地打开工程</b>
      <Button variant="ghost" type="button" onClick={closeDialog} aria-label="关闭本地打开指南">关闭</Button>
    </header>
    <nav>
      <Button variant="ghost">1 · 打开设计图</Button>
      <Button variant="ghost">2 · 另存工程</Button>
      <Button variant="ghost">3 · 选中 PCB</Button>
    </nav>
    <article>
      {"在立创开源硬件平台的项目页，找到项目简介下方、标签栏右侧的 "}
      <b>打开设计图</b>
      {"。如需登录，请在原页完成。\n"}
      <figure>
        <div className="hint85">
          <span>项目简介</span>
          {" → "}
          <strong>打开设计图</strong>
        </div>
      </figure>
      <small>以下步骤适用于嘉立创 EDA 专业版。标准版可以先用网页进入向导，再补充 PCB JSON 或 BOM。</small>
    </article>
    <article hidden>
      {"在编辑器左上角点 "}
      <b>文件 → 另存为 → 工程另存为(本地)</b>
      {"，保留作者原工程名。保存后，直接打开刚保存的工程。\n"}
      <figure>
        <div className="hint85">
          <span>文件</span>
          {" → "}
          <span>另存为</span>
          {" → "}
          <strong>工程另存为(本地)</strong>
        </div>
      </figure>
      <small>选子菜单第二项。「文档另存为(本地)」只保存单份文档，会缺少其他板件。</small>
    </article>
    <article hidden>
      {"在桌面专业版左侧展开目标板，双击绿色的 "}
      <b>PCB</b>
      {"，保持上方 PCB 标签选中。看到铜线和焊盘后，回 ForgeLab 点读取。\n"}
      <figure>
        <div className="hint85">
          <span>工程树</span>
          {" → "}
          <strong>双击绿色的 PCB</strong>
          {" → "}
          <span>看到铜线和焊盘</span>
        </div>
      </figure>
      <small>示例为 3Plus 主板 pcb_main。其他项目以实际板名为准。如果有多个同名副本，请核对版本，也可以在向导第 2 步手动选择窗口。</small>
    </article>
    <footer>
      <Button variant="ghost">上一步</Button>
      <small aria-live="polite" />
      <Button variant="ghost">下一步</Button>
    </footer>
  </>
}

function ReviewSources() {
  return <>
    <h2>核对本次资料</h2>
    <section id="edaHelp" hidden style={{padding: "14px", background: "#eef6f4", borderRadius: "12px"}}>
      <div style={{display: "flex", alignItems: "center", justifyContent: "space-between", gap: "8px", flexWrap: "wrap"}}>
        <strong>关联嘉立创 EDA</strong>
        <Button variant="ghost" type="button" className="help85" onClick={openLocalGuide} style={{background: "#e0ebff", color: "#154dc4", fontWeight: "700"}}>我不知道如何在本地打开 PCB ？</Button>
      </div>
      <p>打开桌面专业版，双击目标 PCB。看到铜线后点下方按钮。读取时请勿切换板件。</p>
      <Button type="button" className="primary" id="readOpened">读取 PCB 与 BOM</Button>
      <div id="localResult86" aria-live="polite" />
    </section>
    <div id="captureState" role="status" />
    <Button variant="ghost" type="button" id="retrySource" className="retry">重读网页</Button>
    <br />
    只提交有权分享的内容。优先读取公开 BOM，附件最多取 8 个，通常每个不超过 8 MiB，一份依赖库 RAR 可到 24 MiB。本地可选 4 份，ZIP 最大 32 MiB、展开 64 MiB，单文件最大 8 MiB。未解析的附件只显示名称。
    <div id="picinfo" />
    <div className="photos" id="photos" />
    <Textarea id="excerpt" readOnly style={{height: "27vh"}} />
    <Button variant="ghost" id="backpage">取消</Button>
    <Button variant="ghost" id="nofiles">仅用网页</Button>
    <Button variant="ghost" id="pickfiles">重选本地附件</Button>
    <Button className="primary" id="usepage" />
  </>
}

export function desktop110() {
  const views = [
    ['body > header', <DesktopHeader />],
    ['body > main', <ProjectWorkspace />],
    ['#edaDlg', <EdaWorkbench />],
    ['#compare', <ComparePhotos />],
    ['#photozoom', <PhotoViewer />],
    ['#espDesk', <EspWorkbench />],
    ['#local85', <LocalGuide />],
    ['#peek', <ReviewSources />],
  ] as const
  flushSync(() => {
    for (const [selector, view] of views) {
      const target = document.querySelector(selector)
      if (!target) throw new Error('Missing desktop host: ' + selector)
      createRoot(target).render(view)
    }
  })
}
