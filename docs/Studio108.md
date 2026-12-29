# ForgeLab 0.3.0 Preview 108 前端验收

2026-12-30，本轮只改桌面前端。基线 local/preview-107，应用改动 1d31d34，回归脚本 d8aec1d。前端阶段已通过下列自动化验收，后续阶段尚未开始。未公开发布。

## 实现范围

- 工作台、搜索、新建、指南、备份与诊断、错包练习、外观设置改用 React 组件。保留首页配色、原有动作和链接校验。
- 七步标题、状态、确认按钮和 PCB 工具栏使用 React。图层开关、位号搜索、装配、编译、资料及检查弹窗保留原操作路径。修正多板下切换事件可能重复触发的问题。
- 右侧复刻助手分开显示当前步骤、提问、回答、建议和来源。输入区保留隐私计费说明与发送预览。未更改模型、计费、证据或硬件规则。
- 动效包括首页指针高光、卡片悬浮、实际进度条、步骤切换、板图展开及助手面板滑入。尊重现有系统和应用偏好，未替用户启用减少动态效果。
- 新版在 Python 桥接就绪后加载本地资源，先生成表单，再绑定原控制器。按钮、输入框、多行文本、卡片、选择器基于 shadcn/ui 注册表源码。选择器保留原生箭头和父子结构，保留现有样式以维持视觉一致性。来源见 [官方组件](https://ui.shadcn.com/)，许可见 tools/frontend107/LICENSE.shadcn 和随包声明。
- 历史步骤内容和部分工具仍由已有业务模板提供，fragment108.tsx 将应用模板转为 React 节点，命令式控件复用已渲染的组件副本。仅接受应用自己的模板，不能直接输入外部 HTML。108 首轮仍有动态创建的工具控件未接入，109 已进一步补齐。原生 Windows 标题栏、文件选择器、PCB 的 SVG 和三维画布继续使用原有引擎。未移除经典渲染器，未把所有历史 JS 改写为声明式 TSX。

## 验收边界

| 项目 | 结果 |
|---|---|
| 严格回归 | 107 基线、108 最终版均为 34 组无失败。Python 764 通过，1 项因 Windows 账户符号链接权限 1314 跳过。Node 20 个脚本通过。 |
| 构建 | TypeScript 严格检查、Tailwind 和 esbuild 成功，桌面 HTML 为 1,935,980 字节（UTF-16LE），低于 1,960,000 字节上限。 |
| Edge 离线对照 | 新旧界面 33 个状态共 509 次控件观察，比较文字、控件状态及关键区域矩形（容差 12 CSS 像素）。对新版所检查状态另断言可见常用表单控件带组件标记。模拟桥接覆盖非法链接、搜索、练习、设置、七步、确认门禁、板图、资料、引用与返回。 |
| 问答 | 两种模式合成回答和模拟桥接均为零 HTTP 请求。验证窄窗深色、长文、引用、预览完整性、取消保留草稿、确认一次、取消清空、确认清空及进度不变。 |
| 动效和恢复 | 默认悬浮及对话动画、系统和应用减少动效、链接忙碌状态、无组件包时的经典界面通过。 |
| WebView2 | 隐藏窗口、真实 Python 桥、临时空库，两种界面均通过启动、离线 A/B 错包复查、诊断。 |
| 试用包 | 安装器 --verify 通过，暂存与 ZIP 核对 1289 个文件。本次改动的 22 个 JS、HTML 和 CSS 资源与打包副本逐个哈希一致。 |

首轮发现旧版封面实体截断、卡片高度变化、窄窗助手入口丢失、确认与输入控件尺寸差异，均已修正再跑。模拟样例无法证明所有真实工程或设备组合均无回归。未连接真实 EDA、串口或硬件，未向在线模型发请求，未在新电脑安装升级，未签名。安装器验证不会执行安装。

## 复验与回退

在项目根目录，沿用 [107 环境准备](Studio107.md)。测试用项目 Python 环境和本机 Edge。版本化脚本名称沿用首次引入编号，执行时按当前 PREVIEW 加载。

```powershell
$py = '.forgelab-build/agent020/Scripts/python.exe'
npm.cmd --prefix tools/frontend107 run build
& $py -B -X utf8 tools/studio64/regress.py --strict
& $py -B -X utf8 tools/studio64/parity108.py
& $py -B -X utf8 tools/studio64/chat108.py
& $py -B -X utf8 tools/studio64/motion108.py
& $py -B -X utf8 tools/studio64/smoke107.py
& $py -B -X utf8 tools/studio64/smoke107.py --classic
& $py -B -X utf8 tools/studio64/native107.py
& $py -B -X utf8 tools/studio64/native107.py --classic
```

在全新输出目录依次运行 tools/studio64/build.ps1、tools/studio64/installer.ps1 和 tools/studio64/release107.py，核对 dist/Studio108/SHA256SUMS.json。本次 108 试用包已存在，请勿覆盖。

关闭应用后，在新 PowerShell 窗口执行下列命令可切回经典版。两种模式共用同一份本机存档。关闭该终端后变量失效。

```powershell
$env:FORGELAB_CLASSIC_UI='1'
& .\dist\Studio108\ForgeLab\ForgeLab.exe
```
