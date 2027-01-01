<h1 align="center">ForgeLab · 开源硬件复刻 AI 工作台</h1>

<p align="center">
  <img alt="v0.4.0-next" src="https://img.shields.io/badge/ForgeLab-v0.4.0--next-4f46e5">
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/MIT-License-157f69"></a>
  <a href="ACCEPTANCE.md"><img alt="85/85 Tests" src="https://img.shields.io/badge/85%2F85-Tests-15803d"></a>
  <a href="#mcp"><img alt="6-Tool MCP" src="https://img.shields.io/badge/6--Tool-MCP-2563eb"></a>
  <a href="https://oshwhub.com/activities/ai-hardware-tool-ecosystem"><img alt="嘉立创 EDA 工具生态赛道" src="https://img.shields.io/badge/嘉立创_EDA-工具生态赛道-d97706"></a>
</p>

<p align="center">把项目资料、PCB、采购清单和固件放在一起核对，从一条异常追到具体焊盘，知道下一步该查什么。</p>

<p align="center">
  <a href="#demo">功能演示</a> · <a href="#features">核心亮点</a> · <a href="#verify">30 秒离线验收</a> · <a href="#start">快速启动</a> · <a href="#mcp">MCP 接入</a> · <a href="ACCEPTANCE.md">目标验收表</a>
</p>

<a id="demo"></a>

![ForgeLab Next 亮色工作台，选中 U2 的 CP2102N 焊盘，右侧助手给出焊接建议与定位操作](docs/assets/next/workbench-2d.png)

**功能演示 · 12.8 秒走完教程板**　从欢迎页进入九步互动引导，选中 U2、旋转查看 3D 布局，再看板件体检、供电排查、三套采购和串口诊断。

![ESP32-WROOM 教程板八帧循环演示，含体检 100 分时仍需注意的 U2 细间距提示](docs/assets/next/demo-walkthrough.gif)

> 画面由 Edge 离线运行 ForgeLab Next 前端实拍，使用内置 MIT 开源 ESP32-WROOM 教程板。助手使用本机演示回复，商品插图、电压读数与串口日志均为模拟数据。

<a id="features"></a>

## v0.4.0-next 核心亮点

### 从位号找到焊盘

在 36 px 自定义标题栏按 **Ctrl+K** 搜索 `U2`，查看 CP2102N 的封装和焊盘。切到 3D 后可旋转板件，对照相邻器件的位置。按料号分组焊接时，底部进度条记录已手动标记的位号。

![深色 3D 模型与右侧 U2 焊接问答](docs/assets/next/workbench-3d-dark.png)

| 复刻时的问题 | 工作台里的操作 | 可复核的结果 |
| --- | --- | --- |
| 两块板都有 FPC1，选中的是哪一个？ | 从嘉立创 EDA 读取多板数据，按板名和位号反向定位 | 板名不符时停止定位，保留当前页面 |
| 体检满分就能放心焊吗？ | 展开体检的提示项，回到板图高亮 U2 | 教程板得分 100/100，仍提示细间距焊盘有连锡风险 |
| 作者注明某器件选装，怎么留证？ | 把作者说明加入项目资料，审阅 AI 的核销建议 | 用户确认后保留原发现、来源与理由，可撤销 |
| 电源输出偏低，先看哪里？ | 按电源轨核对红黑表笔位置，录入电压。缺网络时自由选点 | 对照每级预期范围，定位需复核的器件 |
| 同名固件能直接用吗？ | 只读解析 BIN、HEX、ELF、UF2 或 `flasher_args.json` | 分开看主控线索、配套关系与应用文件字节 |

### 从单板用量算到采购总量

在 **总览与采购 BOM** 把制作套数改为 **3**。首张卡片的 C1 和 C2 共用料号 `C315248`，详情保留单板用量 **2 件**，采购卡片重算为 **6 件**。点开详情可复制料号、跳转立创中文商城或补充工艺备注，采购清单可按套数导出 CSV。

![三套采购清单与首张电容卡片的元器件详情，包含立创中文商城入口](docs/assets/next/bom-and-audit.png)

### 从串口异常回到供电测点

打开 **烧录与调试 → 串口日志 & AI 秒诊**，开始监视。看到 `Brownout detector was triggered` 后，核对日志再发给助手。点击回复里的 **查看供电测点**，沿 `+5V → +3V3` 排查。演示中输入 5.02 V、输出 0.85 V，工作台提示输出偏低。仅凭这次读数无法判定稳压芯片损坏。

![模拟串口高亮 Brownout，右侧助手解释欠压复位并提供供电测点入口](docs/assets/next/flash-serial-ai.png)

<a id="verify"></a>

## 30 秒一键离线验收

在已完成[环境准备](#运行条件)的仓库根目录运行。计时不含依赖安装和前端构建，实际用时随机器而异。无需云端密钥、EDA 会话或开发板。

```powershell
python -B -X utf8 verify_all.py --json
```

**通过标准**为退出码 `0`、顶层 `"ok": true`，且下列五项全部通过。分项命令与人工复验步骤见 [ACCEPTANCE.md](ACCEPTANCE.md)。

| JSON 检查项 | 应看到的结果 |
| --- | --- |
| `firmware_judge` | T1 限定范围一致，T2 整包错版导致信号冲突，换包复查恢复一致，T3 同名文件字节不同，T4 缺证据返回 `UNKNOWN` |
| `mcp_stdio` | 枚举 6 个工具，实际调用文本分析、固件核对与 BOM 体检 3 个工具 |
| `unit_tests` | 85 项单测，结果 `OK` |
| `frontend_bundle` | 前端入口引用的 3 个本地资源可用 |
| `ecosystem_deliverables` | 伴生扩展清单、3 个菜单和 4 份文档通过检查 |

只看固件判定可运行 `python -B -X utf8 judge.py`。T1、T2、换包复查和 T3 使用模拟证据，T4 使用混合证据。缺少证据时保留未知状态。

<a id="start"></a>

## 快速启动 · Windows 桌面端

### 运行条件

准备 Python 3.14、Node.js 与 npm、Microsoft Edge WebView2。首次从源码运行时，在仓库根目录打开 PowerShell，联网安装依赖并构建前端。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install Pillow==13.0.0 pywebview==6.2.1
npm --prefix frontend ci
npm --prefix frontend run build
```

双击 [ForgeLab-Next.cmd](ForgeLab-Next.cmd) 或运行 `.\ForgeLab-Next.cmd`。首次选择 **开始互动教程**，无需导入个人工程。已有环境和同版本前端构建时可直接启动。若终端未激活虚拟环境，验收命令中的 `python` 请换成 `.\.venv\Scripts\python.exe`。

<a id="mcp"></a>

## MCP 接入与嘉立创 EDA 伴生扩展

ForgeLab 通过标准输入输出（stdio）提供 6 个 MCP 工具。在仓库根目录运行 `python -B -X utf8 -m src.mcp_server --self-test`，确认 `tool_count` 为 6。以下配置适用于支持 `cwd` 的客户端，仓库位于 `E:\ForgeLab`，其他位置需同时调整两处绝对路径。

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

| 工具 | 用途 |
| --- | --- |
| `analyze_material_text` | 整理粘贴的项目说明与材料线索 |
| `analyze_public_project_url` | 读取用户确认的公开项目链接，需联网 |
| `eda_list_open_boards` | 列出嘉立创 EDA 当前打开的板件 |
| `list_saved_workspaces` | 列出本机保存的工作区 |
| `eda_audit_board_bom` | 检查板件与 BOM 风险，返回相关位号 |
| `check_firmware_compatibility` | 根据提供的配套证据核对固件 |

[eda-extension/ 伴生扩展](eda-extension/README.md) 提供三个只读菜单，可检查当前板、复制选区信息或查看接入说明。反向定位由工作台发起，点击 **在立创 EDA 中定位** 后，仅在板名匹配的当前 PCB 中选中并居中目标器件。遇到同名位号请先核对板名，工作台不会自动切页。

## 工程边界与开源协议

- **证据范围**　核对图纸信号、构建清单与实际文件时，结论仅覆盖已检查的内容。哈希一致无法证明发布者身份、整板兼容、上电或烧录安全。
- **离线与实板**　自动验收不启动真实 EDA、云模型或串口。专业版联动、WebView2 桌面交互及实板烧录和恢复需分别验证。在线诊断前请检查发送的图片、资料和日志，AI 建议不会改变确定性核对结果。
- **许可**　ForgeLab 自有代码采用 [MIT License](LICENSE)。教程板快照、依赖与第三方资料的来源和再分发条件见 [第三方许可声明](THIRD_PARTY_NOTICES.md)。

### GitHub Star 趋势

<a href="https://www.star-history.com/#b1138549737-lgtm/ForgeLab&amp;Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=b1138549737-lgtm/ForgeLab&amp;type=Date&amp;theme=dark">
    <img src="https://api.star-history.com/svg?repos=b1138549737-lgtm/ForgeLab&amp;type=Date&amp;theme=light" alt="ForgeLab 的 GitHub Star 数量随时间变化" width="100%">
  </picture>
</a>

历史演进与早期归档见 [docs/README-history.md](docs/README-history.md) 与 [docs/status.md](docs/status.md)
