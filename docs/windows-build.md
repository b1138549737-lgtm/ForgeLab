# ForgeLab 0.1.4｜Windows 本地便携包

**怎么用：** 解压 `ForgeLab-0.1.4-Windows-x64.zip` 整个文件夹，双击 `ForgeLab.exe`，保留同目录的 `_internal`。不要只拷走 EXE。也可直接打开项目中的 `dist\ForgeLab-0.1.4\ForgeLab.exe`。运行便携版无需安装 Python、嘉立创 EDA、ESP-IDF 或 AI SDK。此版本未签名，是项目本机交付，不是对外发布。

0.1.3 增加粘贴公开工程网址的入口，并保留手工粘贴资料说明、网盘文件名和 B 站教程线索的离线方式。不会登录、抓取受限内容、自动跟随附件或下载。0.1.4 可对正常公开响应的标准 gzip 做限量解压，不绕过验证码、登录或站点访问限制；最终仍取决于站点实际响应。历史 0.1.0 至 0.1.3 便携包不覆盖。

## 给 AI 客户端使用的 MCP

同一便携目录还有 `ForgeLab-MCP.exe`。客户端采用 **stdio**，通过继承的标准输入输出与它通信，可带 `--mcp-stdio`（默认同样是 stdio 模式）。这里不要选桌面 `ForgeLab.exe`：桌面窗口引导器的 Windows 子系统不提供 Python 标准流。两个 EXE 都应留在含 `_internal` 的完整目录里。

- `analyze_material_text` 仅本地整理所给文字，不联网。
- `analyze_public_project_url` 会读取明确请求的公开页，只能生成待核验的资料清单，不跟进网盘和视频，不下载。
- MCP 本身不提供模型、不开放监听端口、不自动配置客户端。在客户端中使用哪个模型以及是否外发内容，由用户自己确认。

## 用什么验证

- 资料清单选择目录后本地、只读识别。打包不带私人桌宠目录、用户资料日志、API 密钥或真实固件。AI 复制走离线；是否使用外部 API 由用户自行选择、预览与发送，默认不需要模型。
- 便携内置 A/B 对比使用 `examples/public/demo` 的**不含可运行固件的模拟文本**。它验证工作台和核对规则，不代表在便携版重新导出了真实 EDA 网表、重新编译了固件或连接了硬件。
- 真实 F02/F03 的留存证据与源码版分开。真实应用 BIN 不在 Git 内；源码分支需按 [F03 文档](firmware-manifest.md)用既有 ESP-IDF 重新构建或定位项目内完整包。若重构建过，请用打印出的发布目录（build_id 会不同），不能硬填旧 ID。用 `python -B -m src.check.compatibility --diagram <图纸捕获目录> --package <新发布包目录>` 可指定实际路径。
- 打包程序会从一个新建空工作目录启动生成的 EXE。子进程 PATH 只含 Windows System32，不传入 Python/EDA/IDF 环境或用户 API 密钥；由 EXE 写独立 smoke 日志。网址验证含模拟公开页读取、无网址三来源整理、两个互不相关项目、界面读取与重置及 AI 草稿脱敏。另启动独立控制台 EXE，通过真实继承的 stdin/stdout 管道验证 MCP 初始化、工具清单和本地文字调用。两种冒烟均不访问网络，也不调用模型。日志说明单机启动和界面断言结果，不等于在一台全新 Windows 或其他架构上做了验证。本包面向 Windows x64（不是 ARM64 或 x86）。

## 如何重建

在 Windows x64 和本项目根目录运行：

```powershell
python -B tools/packaging/build_windows.py
```

本轮使用本机已有 **CPython 3.14.2 / Tk 8.6 / PyInstaller 6.19.0**，未安装额外依赖。换机重建者若缺打包工具，可在独立项目虚拟环境安装该固定版本（仅构建端需要，不是程序使用者的依赖）。打包器不会自动下载或安装任何东西。继续更新包时先保留既有产物、修改版本号；脚本不覆盖同版本现有发布文件夹或 ZIP。开发者若只需一次临时试打包和验证，可加 `--staging-only`，产物走独立构建目录，不生成正式本地包。

`dist/` 放本地便携文件夹、ZIP 和 smoke 记录；`.forgelab-build/` 放独立构建日志、命令输出和临时文件。两者不应提交到 Git。公开样例生成器单独执行五个预期结果校验，打包只接收明确列为模拟的文本资料，不复制整个项目目录。

## 许可与发布闸门

PyInstaller onedir 目录携带程序运行所需 DLL/解释器。[官方打包说明](https://pyinstaller.org/en/stable/operating-mode.html)；[PyInstaller 许可及其启动器例外](https://pyinstaller.org/en/stable/license.html)。便携包 `THIRD-PARTY/` 含本机实际使用的 CPython、Tk、PyInstaller 许可文本；Tcl 等 Windows 运行时随附许可可由所用 CPython 安装许可文件核实。公开分发前仍需逐项核查随带 Tcl/Tk、OpenSSL/libffi 等运行时及 Microsoft VC/UCRT 文件的再分发要求，保留必要声明。ForgeLab 源码使用何种许可，由项目方在公开交付前明确；本地交付本身不授予再发布许可。
