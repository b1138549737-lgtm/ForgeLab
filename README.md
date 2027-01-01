<div align="center">

<h1>ForgeLab</h1>

<p><strong>开源硬件复刻 AI 工作台 · Open-Source Hardware Replication AI Workbench</strong></p>

<p>
  <a href="https://github.com/b1138549737-lgtm/ForgeLab/releases/tag/v0.4.0-next"><img alt="Release v0.4.0-next" src="https://img.shields.io/badge/Release-v0.4.0--next-4f46e5?style=flat-square"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-157f69?style=flat-square"></a>
  <a href="ACCEPTANCE.md"><img alt="Tests 85/85" src="https://img.shields.io/badge/Tests-85%2F85%20passing-15803d?style=flat-square"></a>
  <a href="#mcp"><img alt="MCP 6 Tools" src="https://img.shields.io/badge/MCP-6%20Tools-2563eb?style=flat-square"></a>
  <a href="https://oshwhub.com/activities/ai-hardware-tool-ecosystem"><img alt="嘉立创 EDA 工具生态赛道" src="https://img.shields.io/badge/嘉立创_EDA-工具生态赛道-d97706?style=flat-square"></a>
</p>

<p>
  复刻一块开源硬件，不该在立创 EDA、BOM 表、万用表、烧录工具和串口助手之间来回切屏猜谜。<br>
  <strong>ForgeLab</strong> 把项目资料、2D/3D 板图、按套采购、供电排查、固件体检与 AI 副驾驶收进同一个桌面工作台——<br>
  让你从一句报错、一颗焊盘，直接追到真正的原因与下一步。
</p>

<p>
  <a href="#demo">功能演示</a> ·
  <a href="#features">核心特性</a> ·
  <a href="#start">快速开始</a> ·
  <a href="#mcp">MCP 与 EDA 扩展</a> ·
  <a href="#verify">一键验收</a> ·
  <a href="ACCEPTANCE.md">验收表</a>
</p>

</div>

---

<a id="demo"></a>

![ForgeLab Next 工作台：左侧项目导航，中间 2D PCB 高亮 U2 焊盘，右侧 AI 副驾驶给出焊接要点与立创 EDA 反向定位](docs/assets/next/workbench-2d.png)

### 12 秒上手演示

内置基于 MIT 开源工程（ESP32-WROOM 开发板）的真实教程板，无需导入个人工程、无需配置 API Key，打开就能完整体验 **2D/3D 定位 → 板件体检 → 供电排查 → 多套采购 → 串口 AI 诊断** 全流程：

![ForgeLab Next 内置 ESP32-WROOM 教程板 8 帧实机交互演示](docs/assets/next/demo-walkthrough.gif)

<sub>注：以上画面取自 ForgeLab Next 桌面前端离线实拍；演示中的 AI 回复、立创插图、电压读数与串口日志为本地演示数据。</sub>

---

<a id="features"></a>

## 核心特性

### 1. 2D / 3D 交互板图 × 嘉立创 EDA 双向联动
- **直读多板真实工程**：一键读取嘉立创 EDA 专业版多块 PCB 的焊盘、走线、网络与 BOM，跨板独立存档，再也不怕多板同名位号（比如两块板都有 `FPC1`）混在一起。
- **`Ctrl+K` 全盘瞬搜 & 反向定位**：任意界面按 `Ctrl+K` 搜位号、型号、封装或立创编号，直达 2D 高亮与 3D 视角；点击 **在立创 EDA 中定位**，核对板名一致后直接在专业版中选中并居中对应器件（绝不私自切页）。
- **按料号分组的焊接辅助**：同料号元件成组高亮、记录已焊进度，切到 3D 随时旋转核对封装朝向与周围空间。

![ForgeLab Next 深色模式 3D 板图与 U2 焊接辅助问答](docs/assets/next/workbench-3d-dark.png)

### 2. 更顺手的 BOM 采购与可追溯板件体检
- **看得清的采购卡片**：接入立创商城实物图（点击弹出 50%–400% 可缩放灯箱看清丝印与脚位）、厂商型号、官方数据手册 PDF 与立创中文站直达链接；输入制作套数（`1–1000` 套）自动重算总量，一键导出采购 CSV。
- **自动排雷的板件体检**：自动筛查跨板同名位号冲突、细间距芯片（如 `QFN` / `CP2102N`）连锡风险与缺料项，点击警告直接跳回焊盘。
- **带出处的 AI 资料核销**：把作者文档、博客链接或本地 `.md/.txt` 笔记放进「项目资料」后，AI 可引用原文提出核销警告或补充位号备注的建议——**必须由你点确认才会生效**，保留原始发现与来源，随时可撤销。

![三套制作量的 BOM 采购清单与元器件详情弹窗](docs/assets/next/bom-and-audit.png)

### 3. 虚拟万用表 × 多芯片固件体检 × 串口 AI 秒诊
- **供电排查不再盲测**：自动从板图网络提取电源轨（如 `+5V → +3V3`），在板图上直接标出红黑表笔测点并对照预期电压；没有网表也能切到自由选点模式。
- **五格式离线固件体检**：纯离线只读解析 `.bin`、`.hex`、`.elf`、`.uf2` 和 `flasher_args.json`，交叉核对当前板主控型号，防错烧、防同名替换文件混入。
- **ESP32 安全烧录站 & 实时串口诊断**：支持芯片只读识别、`.flapp` 备份恢复与系统二次确认写入；实时串口监视器自动高亮 `Brownout`、`Guru Meditation`、`HardFault` 等典型报错，一键发给 AI 联动电源轨与焊盘继续追查。

![实时串口监视器高亮 Brownout 报错，右侧 AI 副驾驶解释欠压原因并提供供电测点直达入口](docs/assets/next/flash-serial-ai.png)

---

<a id="start"></a>
<a id="运行条件"></a>

## 快速开始

### 方式一：直接下载 Windows 成品包（推荐，免装 Python / Node）

前往 [**v0.4.0-next Releases 页面**](https://github.com/b1138549737-lgtm/ForgeLab/releases/tag/v0.4.0-next) 下载任一版本（均需 Windows 10/11 x64 + Edge WebView2）：

- **免安装便携版**（`ForgeLab-Next-v0.4.0-next-Windows-x64.zip`）：解压到任意目录，双击 `ForgeLab-Next.exe` 即用；同目录附带 `ForgeLab-MCP.exe`，免 Python 接入 MCP 客户端。
- **一键安装版**（`ForgeLab-Next-v0.4.0-next-Setup.exe`）：自动安装到当前用户目录并创建开始菜单快捷方式，支持后续修复与干净卸载，不触碰旧版或用户工作区。

> 完整文件哈希见发行版附带的 `SHA256SUMS.txt`；当前未做代码签名，若 Windows Defender 弹出未知发布者提示，核对 SHA-256 一致后点击「仍要运行」即可。

### 方式二：从源码运行

#### 运行环境
- **Windows 10 / 11**（需 Microsoft Edge WebView2，系统通常已自带）
- **Python 3.14** + **Node.js & npm**

#### 安装与启动

```powershell
# 1. 创建虚拟环境并安装桌面依赖
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install Pillow==13.0.0 pywebview==6.2.1

# 2. 构建现代前端工作台
npm --prefix frontend ci
npm --prefix frontend run build

# 3. 启动 ForgeLab Next
.\ForgeLab-Next.cmd
```

首次打开后点击 **开始互动教程**，即可在内置的 ESP32-WROOM 教程板上完成 9 步上手引导；后续可在首页粘贴开源项目链接、导入本地资料，或直接连接正在运行的嘉立创 EDA 专业版。

> 如需使用在线 AI 诊断或拍照识图，可在右上角设置中配置 DeepSeek、OpenCode Go、通义千问、智谱 GLM 或任意 OpenAI 兼容接口（API Key 通过 Windows DPAPI 仅加密保存在本机，上传图片会自动剥离 EXIF 信息）。

---

<a id="mcp"></a>

## MCP 接入与嘉立创 EDA 伴生扩展

### 作为 MCP Server 接入外部 AI 客户端

ForgeLab 内置标准 **stdio MCP Server**，暴露 6 个只读硬件工程工具。把下方配置加入支持 MCP 的客户端（如 Claude Desktop、Cursor、Antigravity 等，按实际目录修改路径即可）：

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

| MCP 工具 | 做什么 |
| --- | --- |
| `analyze_material_text` | 整理粘贴的项目说明、BOM 文本与材料线索 |
| `analyze_public_project_url` | 读取公开项目页并提取复刻材料线索（需联网） |
| `eda_list_open_boards` | 列出嘉立创 EDA 当前打开的工程与板件 |
| `list_saved_workspaces` | 列出本机已保存的复刻项目工作区 |
| `eda_audit_board_bom` | 体检板件与 BOM 风险，返回具体问题位号 |
| `check_firmware_compatibility` | 核对固件包、图纸信号与应用文件是否匹配 |

快速自检：`.\.venv\Scripts\python.exe -B -X utf8 -m src.mcp_server --self-test`

### 嘉立创 EDA 专业版伴生扩展

仓库附带符合嘉立创 EDA 专业版 v2 规范的只读伴生扩展源码（[eda-extension/README.md](eda-extension/README.md)），在 PCB 顶栏提供 **检查当前板状态**、**复制选中器件给 ForgeLab** 和 **工作台与 MCP 指引** 三个菜单；搭配桌面端的 **在立创 EDA 中定位**，形成轻量、安全、不改原工程的双向协同。

---

<a id="verify"></a>

## 30 秒一键离线验收

无需 API Key、无需打开 EDA 或连接开发板，在仓库根目录运行一条命令即可复验全部核心离线能力：

```powershell
.\.venv\Scripts\python.exe -B -X utf8 verify_all.py --json
```

退出码为 `0` 且顶层 `"ok": true` 即通过，涵盖 5 大检查项（完整分项命令与实机签收清单见 [ACCEPTANCE.md](ACCEPTANCE.md)）：

| 检查项 | 验证内容 |
| --- | --- |
| `firmware_judge` | 5 组固件匹配与防错回放（正配、整包错版、换包复查、同名文件替换、证据不足） |
| `mcp_stdio` | MCP stdio 握手、枚举全部 6 个工具并实调 3 个代表工具 |
| `unit_tests` | 85 项自动化单元测试全量通过 |
| `frontend_bundle` | 现代前端构建产物与本地静态资源完整性检查 |
| `ecosystem_deliverables` | 伴生扩展清单、3 个 PCB 菜单导出及核心文档齐全性检查 |

---

## 设计原则与开源协议

- **确定性优先，AI 不越权**：板件体检、固件核对与电源轨判断均以可核实的工程数据为底座；AI 只负责解释、检索与提出带出处的建议，任何核销、备注写入与设备烧录都必须经用户确认。
- **如实标注验证边界**：离线验收与 README 演示基于内置开源教程板与本地模拟环境，不替代真实 EDA 会话与实板上电/烧录测试；实机验证状态见 [ACCEPTANCE.md](ACCEPTANCE.md) 与 [docs/status.md](docs/status.md)。
- **开源协议**：ForgeLab 自有代码采用 [MIT License](LICENSE)。内置 ESP32-WROOM 教程板快照与第三方依赖署名见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

### Star History

<a href="https://www.star-history.com/#b1138549737-lgtm/ForgeLab&amp;Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=b1138549737-lgtm/ForgeLab&amp;type=Date&amp;theme=dark">
    <img src="https://api.star-history.com/svg?repos=b1138549737-lgtm/ForgeLab&amp;type=Date&amp;theme=light" alt="ForgeLab Star History" width="100%">
  </picture>
</a>

---

<sub>更新日志：[CHANGELOG.md](CHANGELOG.md) · 开发演进记录：[docs/status.md](docs/status.md) · 早期版本归档：[docs/README-history.md](docs/README-history.md)</sub>
