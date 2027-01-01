<p align="center">
  <img src="docs/assets/forgelab.svg" width="100%" alt="ForgeLab · 芯片到排线接口的走线示意">
</p>

# ForgeLab Next · 开源硬件复刻助手

[嘉立创EDA AI驱动硬件开发工具生态热身赛 · 工具生态赛道](https://oshwhub.com/activities/ai-hardware-tool-ecosystem) · #嘉立创EDA AI生态热身赛 · [MIT License](LICENSE) · [🎉 最新重大更新 v0.4.0-next](https://github.com/b1138549737-lgtm/ForgeLab/releases/tag/v0.4.0-next)

**两块板都有 FPC1，能一起买吗？同名 BIN 换了内容，怎么发现？** 打开 `ForgeLab-Next.cmd`，在现代三栏工作台左侧管理项目，中间自由切换 2D/3D 板图、智能 BOM、烧录调试与资料库，右侧随时呼出深度集成的 AI 硬件副驾驶。

[重大更新亮点](#重大更新v040-next) · [30 秒离线验收](#30-秒一键离线验收) · [目标验收表](ACCEPTANCE.md) · [第三方许可声明](THIRD_PARTY_NOTICES.md) · [EDA 伴生扩展](eda-extension/README.md) · [开发状态](docs/status.md)

## 重大更新（v0.4.0-next）

本次发布是 ForgeLab 迄今最大规模的架构与体验重构，从旧版固定七步向导全面升级为 **商业级现代三栏 AI 硬件复刻工作台（ForgeLab Next）**，并同步统一自有代码为标准 **MIT 开源协议**：

- **全新现代三栏工作台与交互体验**：基于 React 19 + TypeScript + Tailwind v4 + Three.js 独立重构前端；支持 36px 无边框自定义标题栏（精确避开任务栏最大化）、亮/深色单帧同步切换、内置真实 MIT 开源 `ESP32-WROOM` 教程板与首次启动 **9 步真互动点击引导**，以及 **`Ctrl+K` 全局命令面板**（一秒模糊搜索位号直达板图高亮）。
- **嘉立创 EDA 深度双向联动 + 伴生扩展**：支持一键扫描与导入多板真实 PCB/BOM/网络，新增 **`在立创 EDA 中定位`（Cross-Probing）** 反向选中居中（严格校对板名、绝不私自切页），并配套提供符合官方 v2 规范的只读伴生扩展 [eda-extension/](eda-extension/README.md)。
- **重构商业级 BOM 卡片与国内立创直达**：修复商品实物图加载与并发缓存，卡片点击弹出 **元器件详情弹窗**（厂商、封装、一键复制料号、数据手册 PDF 直达、可编辑工艺备注），图片支持 **50%～400% 滚轮缩放与拖拽灯箱**；商城直达国内 **立创中文站 (`so.szlcsc.com`)**，支持 **制作套数乘数（`×N 套`）** 实时重算与 CSV 导出。
- **板件体检校准 + 用户补充资料库 + AI 资料驱动消警**：校准多板阻容编号与测试点误报；「项目资料」支持自由补充作者博客/B 站视频笔记与 `.md/.txt` 文档并实时同步 AI；AI 引用作者资料给出确认卡片，经用户确认后可核销体检警告（保留原条目与来源、恢复得分、随时可撤销）或写入元件备注。
- **虚拟万用表自动 + 自由双模式**：自动从真实网络聚类单/双级电源轨（如 `+5V → +3V3`、`VCC → +10V`）并标注红黑表笔焊盘；缺网络表时自动无缝切换为 **自由选点模式**，输入读数一键交给 AI 排查。
- **多芯片通用固件体检 + ESP32 安全烧录站 + 实时串口 AI 秒诊**：纯离线只读解析 **`.uf2` / `.elf` / `.hex` / `.bin` / `flasher_args.json`** 并交叉核对板载 BOM 主控防错烧；接入 ESP32 票据绑定与 Windows 原生二次确认烧录/`.flapp` 备份恢复、RP2040 UF2 磁盘与 7 种工具链探测，以及实时串口监视器（高亮 `Brownout`/`Guru Meditation` 一键发给 AI 诊断）。
- **AI 副驾驶全面进化**：支持多厂商本地 DPAPI 加密存 Key、首页公开项目链接一键抓取入库、**📷 传图 / `Ctrl+V` 贴图多模态诊断**（自动剥离 EXIF 隐私信息），以及升级为 **6 工具标准 MCP Server** 与 **85 项全量单测一键离线验收（`verify_all.py --json`）**。

## 30 秒一键离线验收

在已准备好的仓库根目录运行，耗时随电脑而异。无需云端密钥、EDA 会话或开发板。

```powershell
python -B -X utf8 verify_all.py --json
```

检查退出码 0 和顶层 `ok: true`。五项检查覆盖固件防错、MCP stdio、联合单测、前端静态资源和扩展与文档。只想用标准库体验整包错版、同名文件替换和缺证据，可运行 `python -B -X utf8 judge.py`。

### 运行条件

本次在 Windows、Python 3.14、Pillow 13.0.0 和 pywebview 6.2.1 环境验证。桌面端另需 WebView2。新检出源码时先准备虚拟环境与前端资源，首次下载依赖需要联网。已有环境和 `frontend/dist/index.html` 时跳过准备。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install Pillow==13.0.0 pywebview==6.2.1
npm --prefix frontend ci
npm --prefix frontend run build
.\.venv\Scripts\python.exe -B -X utf8 verify_all.py --json
.\ForgeLab-Next.cmd
```

启动脚本优先使用 `.venv`，其次使用本地开发环境 `.forgelab-build\agent020`。启动前请确认当前源码、前端构建与测试数据来自同一版本。新环境安装流程待独立机器复核。

## 当前工作台

- **资料与板件**　读取用户指定的公开静态说明，保留版本线索。随后可追加 EDA 板件。反向定位 RPC 只在当前 PCB 选中位号，板名不同会提示切页。配套[伴生扩展](eda-extension/)提供板况、选区复制和帮助三个菜单。
- **采购与装配**　分板查看料号、立创图片与手册，按套数导出采购量。对照焊盘和网络定位器件，虚拟万用表按模拟或手填读数提示下一项核查。
- **体检与 AI**　按资料核销后保留原发现、理由、来源和时间，可撤销。多模态诊断会重编码图片并移除 EXIF。在线识图需用户配置支持视觉的模型并确认发送，模型建议不自动落盘。
- **固件与串口**　只读分析 UF2、ELF、HEX、BIN 与 ESP-IDF 清单，交叉核对主控。工具存在、芯片系列一致、串口实物识别是不同证据。ESP32-C3/S3 烧录站要求绑定票据和系统确认。未实板验收。

## MCP 客户端配置示例

将路径替换为自己的仓库与解释器绝对路径。支持 `cwd` 的客户端可使用以下 stdio 配置。先从根目录运行 `python -B -X utf8 -m src.mcp_server --self-test`，核对 `tool_count` 为 6。

```json
{
  "mcpServers": {
    "forgelab": {
      "command": "E:\\ForgeLab\\.venv\\Scripts\\python.exe",
      "args": ["-B", "-X", "utf8", "-m", "src.mcp_server"],
      "cwd": "E:\\ForgeLab"
    }
  }
}
```

| 用途 | 工具 |
|---|---|
| 公开资料与粘贴文本 | `analyze_public_project_url`、`analyze_material_text` |
| 板件与固件核对 | `eda_audit_board_bom`、`check_firmware_compatibility` |
| 当前 EDA 板件与本地项目 | `eda_list_open_boards`、`list_saved_workspaces` |

读取公网前先确认具体 URL。自检仅调用三个离线代表工具，不读取私人工作区或访问真实设备。

## 历史版本与截图

[Preview 97 历史发布页](https://github.com/b1138549737-lgtm/ForgeLab/releases/tag/v0.3.0-preview.97) · [Studio 110 记录](docs/Studio110.md) · [开发历史](CHANGELOG.md)。以下截图和七步流程展示经典版本，当前 Next 源码入口见上方。

## 从链接到焊盘

**主板和显示板上都写着 FPC1，买两只一样的排线接口就行吗？**

在 [kakaka 的 3Plus 宏键盘](https://oshwhub.com/kakaka/3Plus) 里，这两个接口的型号和安装面都不同。只按编号合并采购表，很容易把它们当成同一种料。下面沿着这个接口，看看 ForgeLab 怎样把散落在不同地方的线索接起来。

[整理资料](#01-ai-整理项目资料) → [核对工程](#02-关联嘉立创-eda) → [选料与装配](#03-按板采购与装配) → [查看三维电路](#04-在三维板图上看引脚与走线) → [连续排查](#05-根据反馈继续排查)

### 01 AI 整理项目资料

粘贴项目链接，先读作者想做什么、用的是哪一版。**看到附件入口，不代表已经读到文件。** 在「查看分析依据」里核对原文和缺口，缺工程、物料表或固件说明时，可以把找到的资料补回同一个工作区。遇到版本冲突，先回到作者原文和对应工程确认。

![了解项目界面汇总作者原文、附件入口和补充工程，右侧显示七步教程的整理与复核进度](docs/assets/guide.png)

这张截图来自**补充主板工程之后**的工作区。左侧的 1,771 个字符和 4 个附件入口来自项目页，51 个位号和 26 组物料来自主板。确认发送范围后，AI 结合选中的资料更新教程。已有步骤可以沿用，缺少依据的部分保留本机指引。[教程更新实测](docs/Studio67.md)

### 02 关联嘉立创 EDA

从项目页的「设计图」找到相应版本，在桌面专业版双击主板 `pcb_main`，看到铜线后回到「工程核对」，点击 **读取已打开的 PCB**。先确认窗口和板名，再看导入结果。

![工程核对页已读到 pcb_main，显示 PCB 位号、BOM 分组与原理图关联结果](docs/assets/eda.png)

这里的**位号**是零件在一块板上的编号。ForgeLab 按板和位号把原理图中的器件、PCB 上的位置和物料表（BOM）中的型号对到一起。这样，后续问「FPC1 在哪」时，助手就知道你在看主板。位号能对上，仍需单独核对每个引脚的连接。

**打样前**，再把当前板名、版本、板框和开槽与作者的制板说明逐一对照。发现版本不同，先换回配套文件。

### 03 按板采购与装配

在「元件采购」点选主板的 **FPC1**。右侧定位到正面焊盘，并列出它在原理图和 BOM 中的位置。此时可以直接问助手「显示板上那个也能买同款吗？」

![主板采购页，板图高亮 FPC1 的十二个焊盘，助手引用本板 BOM 第八组解释型号和安装面](docs/assets/parts.png)

| 查到的线索 | 对采购和装配的影响 |
| :--- | :--- |
| 主板 BOM 第 8 组写着 `AFC24-S10FIA-00` | 按 10 个触点、0.5 mm 间距核对，另外两个焊盘用于固定 |
| 显示板也有 FPC1，但型号和安装面不同 | 分板列料，分别核对安装面和插入口朝向 |
| 两端按倒序比较，只有 7/10 个网络同名 | 还缺排线线序证据，不能据此决定翻面方式 |

对于支持的选配方案，改动选择也会影响采购和焊接。例如[分体键盘](docs/development.md)切换主控位置后，会更新 0 Ω 电阻用量和装配分组。[查看 3Plus 跨板核对记录](docs/Studio70.md)

### 04 在三维板图上看引脚与走线

> 主板 FPC1 的电源从哪里来？
>
> 那第 6 脚 MOSI 信号到哪里去？

| **追电源** · 四步循环演示 | **看引脚** · 真实 STEP 模型 |
| :---: | :---: |
| ![从输入储能到反馈分压，逐段高亮升压电路](docs/assets/power.gif) | ![透视 FPC1 的外壳，查看焊盘与引脚选择器](docs/assets/pin.png) |
| 从 FPC1 的 1 脚追溯升压电路，观察每一步涉及的器件。 | 透过外壳看焊盘。这里有 10 个触点和 2 个固定脚，别把它当成 12 芯接口。 |

动图由四张操作截图顺序播放。[放大电源路径](docs/assets/power.gif) · [放大接口细节](docs/assets/pin.png) · [查看网络追踪实测](docs/Studio72.md)

切到第 6 脚后，橙色和青色分别表示顶层与底层，粉色标出过孔。沿着 18 段走线和 3 个过孔，可以找到同网的 **U3 第 21 脚**。这里的物理脚号不等于 GPIO 编号，动画顺序也不代表信号方向。

![焊接向导旁显示主板 MOSI 网络和分支，连接 FPC1、U3 与其他接口](docs/assets/mosi.png)

<details>
<summary>展开看整板装配示意，以及三维模型没有匹配时怎么办</summary>

![分层装配示意，芯片和接口悬在主板对应的焊盘上方](docs/assets/assembly.png)

装配示意使用 PCB 焊盘位置，器件高度和顺序仅供参考。切到真实 STEP 后，本次主板的 51 个位号中有 49 个能关联三维模型。其余两个要回到二维板图核对。[三维读取记录](docs/Studio67.md)

</details>

### 05 根据反馈继续排查

烧录前，先确认主控、板版和作者的固件说明相符。假如屏幕仍不亮，在同一项目里问「主板 FPC1 屏幕不亮，能模拟排查供电吗？」。板图根据工程数据标出候选测点，助手根据你记录的结果调整排查顺序。

| 模拟输出 **0.18 V** | 修正为 **9.96 V** |
| :---: | :---: |
| ![模拟低输出，主板 C13 两个焊盘高亮，提示复查升压电路](docs/assets/low.png) | ![改为接近预期的模拟输出后，助手建议检查排线、复位和固件初始化](docs/assets/normal.png) |
| 输入为 3.29 V，输出没有明显升高。先核对使能条件、L1、D3 和负载。 | 同一组测点，输出接近预期。接下来查排线接触、屏幕复位和固件初始化。 |

这两张图是[同一次万用表模拟练习](docs/Studio73.md)的两种输入。没有接触实物，也没有实际修复故障。仅凭电压读数无法判断芯片损坏或验证通信时序。

## 七步复刻清单

复制 [3Plus 项目链接](https://oshwhub.com/kakaka/3Plus) 到工作区，按下面七步对照自己的进度。关掉软件后可以从本地记录继续。

| 复刻阶段 | 你要做的事 | 什么时候继续 |
| :--- | :--- | :--- |
| 01　了解项目 | 找到作者的主板、显示板和排线说明 | 能说清自己要做的版本 |
| 02　工程核对 | 在专业版选中 `pcb_main`，回到向导读取 | 工程名、PCB 页和目标板相符 |
| 03　PCB 打样 | 对照板框、开槽和作者的制板说明 | 制板文件来自同一版，未确认前先不下单 |
| 04　元件采购 | 分板查看 BOM，核对两个 FPC1 的型号、安装面和排线 | 同名位号没有被当成同一种料合并 |
| 05　焊接装配 | 搜索主板 FPC1，放大焊盘，对照 1 脚标记 | 能在板图与实物上辨认同一端 |
| 06　固件烧录 | 对照主控、板版和作者发布说明 | 能确认固件配套，写入前另行备份和确认 |
| 07　通电验收 | 按作者说明逐项检查显示和按键，记录异常 | 实际观察结果与预期逐项对照 |

> [!IMPORTANT]
> 以上是工程文件复核和模拟排查。尚未完成真人从采购到实物通电的全流程验收。AI 建议、三维预览和模拟读数都不能替代实物检查。

## 一分钟离线体验

**想先试试拿错整包会发生什么？** 示例中 B 版图纸的数据线接 GPIO10，A 版固件构建时却用了 GPIO8。文件指纹能对上，整包依然可能不适合这块板。

有 Python 和仓库源码就能运行。无需安装第三方包、登录 EDA、连接硬件或配置模型。首次获取源码可用 Git，也可以下载仓库 ZIP 后在解压目录打开 PowerShell。

```powershell
git clone https://github.com/b1138549737-lgtm/ForgeLab.git
cd ForgeLab
```

在仓库根目录运行以下命令。再次运行时请换一个未占用的报告文件名。

```powershell
python -B -X utf8 judge.py --report result.json
```

| 案例 | 改变了什么 | 预期结果 |
| :--- | :--- | :--- |
| T1 | A 版图纸配 A 版整包 | `SCOPED_MATCH` · 文件、SDA 和 SCL 均一致 |
| T2 | 换成 B 版图纸，保留 A 版整包 | `SIGNAL_CONFLICT` · 文件通过，SDA 为 10 对 8 |
| T2-recheck | 保留 B 版图纸，换成 B 版整包 | `SCOPED_MATCH` · 两条线重新一致 |
| T3 | 仅替换同名 BIN | `FILE_MISMATCH` · 停止推断引脚 |
| T4 | 缺少构建记录 | `UNKNOWN` · 提示补件 |

这些是运行时构造的测试输入，不含可烧录固件。`result.json` 保留判定依据。检查范围仅限示例指定的两条信号，不能证明整机能点亮。 [复现说明](docs/replay55.md) · [判定代码](src/check/compatibility.py)

## 启动桌面端（经典版本）

在 Windows 上准备 Python、WebView2 和可联网安装依赖的环境。开发机使用 Python 3.14.2。在仓库根目录执行，已有专用 `.venv` 时跳过第一行。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r src/agent_lab/requirements.txt
.\ForgeLab.cmd
```

首次启动会看到空白工作区。粘贴立创开源硬件平台的项目链接，先对照作者原文检查版本和缺失附件，再按需要补充资料。重开时从本地工作区继续。

| 手里有什么 | 在「工程核对」里怎么做 | 能得到什么 |
| :--- | :--- | :--- |
| 项目链接 | 先看作者说明，确认主板名称和版本 | 资料目录与待确认项。链接本身无法确定焊点 |
| 嘉立创 EDA 专业版工程 | 在桌面专业版双击目标 PCB，看到铜线后选「读取已打开的 PCB」，核对窗口和板名 | 按位号对照板图、原理图和可用的单板 BOM |
| 标准版 PCB 源文件 | 选「标准版 PCB JSON」，需要时再补同版 BOM | 二维焊盘定位。单个 JSON 不包含独立 BOM 或真实 STEP |

<details>
<summary><strong>可选配置 · 专业版 CLI、真实三维模型与 AI 助手</strong></summary>

- **专业版**　让启动 ForgeLab 的终端能在 PATH 找到 `lceda-pro.exe`。切换工程或修改设计后重新读取。不要仅凭相同的 PCB 页面名称选择会话。
- **三维装配**　源码环境还需要 Node.js 和 npm。按下方命令准备本地 STEP 解码器，再在板图选择位号，进入「3D 装配」读取真实 STEP。模型中缺件或重名时，回到二维焊盘核对。[模型匹配条件](docs/Studio67.md)
- **AI 助手**　按需配置自己的模型凭据。下方实测使用 DeepSeek 官方 API，调用可能产生费用。发送前核对摘要和图片预览。请勿把密钥、工作区数据库、私人照片或烧录备份提交到仓库。

```powershell
npm.cmd install --prefix .forgelab-build/cad67 --ignore-scripts --no-audit --no-fund occt-import-js@0.0.23
```

</details>

## 历史验收记录

| 目标 | 验证方法 | 当前结果与限制 |
| :--- | :--- | :--- |
| 从零散资料整理复刻步骤 | [三位作者的纯链接测试](docs/Workspace56.md) | 早期测试 21 步中 10 步有引用，资料不足时需要补件 |
| 识别拿错固件包并引导复查 | [离线案例](#一分钟离线体验) | 5 项可运行，覆盖一致、冲突、换包恢复、文件替换和缺证据 |
| 串联嘉立创 EDA、采购与焊接 | [分体键盘配置记录](docs/development.md) | 切换主控位置会更新 0 Ω 用量和装配分组，其他工程需另验 |
| 按真实板图解释电路 | [3Plus 路径复核](docs/Studio72.md) | 已核对支持的几何，复杂铺铜和内层等未确认部分不补画 |
| 根据反馈缩小故障范围 | [三种电源结构](docs/Studio74.md) | 已验证模拟读数与测点定位，未验证真实故障维修 |
| 切回原板后接着做 | [七步向导实测](docs/Studio101.md) | 3Plus 两板独立记录。完成双窗口冲突和关窗保存测试，未验证实物装配 |

## 开发与反馈

[复刻流程](docs/replication-flow.md) · [工程结构](docs/development.md) · [桌面工作台](docs/Studio64.md) · [提交历史](https://github.com/b1138549737-lgtm/ForgeLab/commits/main/) · [反馈问题](https://github.com/b1138549737-lgtm/ForgeLab/issues)

遇到问题时，请附上**公开项目链接、板版、所在步骤、预期与实际结果**，并注明使用标准版还是专业版。请先移除截图中的账号和私人路径。

## 开源协议

ForgeLab 自有代码统一采用标准 **[MIT 许可证](LICENSE)**（OSI 标准开源协议，允许学习、修改、二次开发与商业集成，分发时请保留版权声明与许可文本）。第三方开源硬件教程板及依赖按各自原协议使用，详见 [第三方许可声明](THIRD_PARTY_NOTICES.md) 与 [开发、打包与测试边界](docs/Studio103.md)。

仓库提供源代码与离线案例。第三方工程、作者图片、固件和本机实测数据库未随仓库分发，依赖这些资料的测试需另备输入。引用的项目资料请遵守原作者的授权条件。

## Star 增长趋势

<a href="https://www.star-history.com/#b1138549737-lgtm/ForgeLab&amp;Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=b1138549737-lgtm/ForgeLab&amp;type=Date&amp;theme=dark">
    <img src="https://api.star-history.com/svg?repos=b1138549737-lgtm/ForgeLab&amp;type=Date&amp;theme=light" alt="ForgeLab 的 GitHub Star 数量随时间变化" width="100%">
  </picture>
</a>
