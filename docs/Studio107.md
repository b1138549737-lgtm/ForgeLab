# Studio 107 · 本地改造验收

2026-12-30，版本 0.3.0，Windows x64。本地预览，未推送。保留 Preview 97 的公开下载链接。

|阶段|本次改动与实测|仍需验证或实施|
|---|---|---|
|1 · Git|原 84 后已有变更整体保存为 248eacf，标签 local/baseline-106。严格回归 742 项 Python 中跳过 1 项，20 个 Node 脚本通过。|85–106 没有逐版提交，不能从快照重建每版动机。|
|2 · 界面|4603793 引入 React 19、TypeScript、Tailwind 4 和 shadcn/ui Button。工作台侧栏、项目卡片、列表与布局切换、七步导航和收藏按钮已迁移。两种界面均通过离线 Edge 操作和隐藏 WebView2 启动。|首页链接区、七步正文、PCB、AI、设置等仍沿用原实现。未逐项证明全部功能等价。|
|3 · 状态|2d4eb14 校验项目摘要，异常记录独立显示，预习位置与确认进度分开。备份摘要和实际进度冲突时拒绝写入。3 项新测试和 2 项原练习、恢复测试通过。|未把全部历史脚本迁到统一状态层。|
|4 · 诊断与恢复|aaf4b8b 增加「备份与恢复 → 本地诊断」，记录当前会话事件次数、失败类别、最近 128 次耗时，允许清空。7 项测试通过。沿用原数据库和同机同用户备份格式。|不记录上次崩溃，未做跨机迁移、长期压力测试。前端加载耗时仅计桥接端读取，不代表首屏绘制。|
|5 · 分发|012fb50 新增[发布验收](release107.md)。9 项测试和真实安装器 --verify 通过，核对 ZIP 与暂存目录 1287 个文件及内嵌归档，生成 SHA256SUMS.json。|未签名，未在干净电脑安装、升级、卸载或回滚，未公开分发。|
|6 · 体验|dbf7251 增加[盲测与 AI 评价表](novice107.md)、匿名记录工具。4 项工具测试通过，真人和模拟分开。|未招募真人、未用新样本在线评测 AI、未操作硬件。|

## 复验

在工程根目录使用 PowerShell。先准备项目 Python 运行和测试环境。前端依赖仅构建时需要。安装使用锁文件，离线运行读取仓库内的编译资源。按钮来自 [shadcn 官方注册表](https://ui.shadcn.com/r/styles/new-york-v4/button.json)，本地适配 cn 与 Radix Slot，许可随包置于 ThirdParty/frontend107.NOTICE。

```powershell
$py = '.forgelab-build/agent020/Scripts/python.exe'
npm.cmd ci --prefix tools/frontend107 --ignore-scripts --no-audit --no-fund
npm.cmd --prefix tools/frontend107 run build
& $py -B -X utf8 tools/studio64/regress.py --strict
& $py -B -X utf8 tools/studio64/smoke107.py
& $py -B -X utf8 tools/studio64/smoke107.py --classic
& $py -B -X utf8 tools/studio64/native107.py
& $py -B -X utf8 tools/studio64/native107.py --classic
```

严格回归 34 组无失败，Python 765 项中 764 通过、1 跳过（Windows 权限 1314 无法创建符号链接），Node 20 个脚本通过。离线 Edge 用模拟桥接覆盖空工作区、指南、诊断、筛选、列表切换、方向键、折叠、七步、小窗口 PCB 与返回。WebView2 用真实桥接与临时空库，仅检查启动。两者均未导入个人工程。首轮旧测试文案不符、测试桥接实例缺失，已修正测试后重跑。

打包按顺序执行 tools/studio64/build.ps1、tools/studio64/installer.ps1 和 tools/studio64/release107.py。仅在新构建目录运行前两项，避免覆盖已有产物。验收清单位于 dist/Studio107/SHA256SUMS.json，未检查 Authenticode。哈希用于核对文件，不证明发布者身份。

## 回到经典界面

关闭应用后在单独的 PowerShell 窗口运行以下两行。退出这个窗口后变量失效。两种模式共用同一存档，重要操作前请从「备份与恢复」导出副本。

```powershell
$env:FORGELAB_CLASSIC_UI='1'
.\ForgeLab.cmd
```

优先继续迁移首页与七步正文，针对每个页面补齐两种模式的对照操作，再安排独立电脑升级及真人盲测。
