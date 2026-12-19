# ForgeLab｜开源硬件一站式复刻助手

**v0.1.4 Windows x64 本地候选版 · 尚未公开发布**

下载一个开源硬件工程后，ForgeLab 帮你先搞清「手里有什么」，再判断「发布包与图纸已查的部分是否一致」。它能指出文件不完整、同名文件被替换，或者文件没坏但**整包针对另一版图纸**。资料不足时说明缺什么，不猜板型、文件名或接线。

## 看看实际软件

![ForgeLab 便携程序的开始复刻工作台](docs/screenshots/rc-home.png)
![ForgeLab 便携程序中的模拟错包及 SDA 差异](docs/screenshots/rc-demo.png)

两张为 v0.1.0 基线的实际 EXE 截图；v0.1.1 及之后在同一工作台新增网址和多来源说明入口。便携包内置的是不可烧录的模拟演示，和源码工作区的真实 EDA/固件证据分开。

## 快速开始 / 下载

- **已经拿到完整 Windows x64 便携包：** 解压整个 ZIP 后双击 ForgeLab.exe，保留同级 _internal；不需要额外安装 Python、EDA 或 ESP-IDF。本地产物位于 dist/，具体见 [Windows 构建与使用](docs/windows-build.md)。没有公开下载链接。
- **从源码运行：** Windows 已有 Python 3.14 和 Tk 时（本轮验证版本 3.14.2），双击 Start-ForgeLab.cmd，或运行 python -B -m src.ui.preview。真实 BIN 不在 Git 中；没有本地产物时可用下面的公开模拟生成器，也可按 [实际固件构建](docs/firmware-manifest.md)重新生成真实包。

## 从网址开始

在「开始复刻」点「粘贴项目链接」，粘贴公开 HTTPS 项目说明。能够读取文章或 README 正文时，可以整理没有直链的材料线索；B 站只读公开视频详情页可取得的元数据。它会列材料、入口、按需项和来源；页面取不到时明确标注，只对已核对项目显示带日期的记录，其他项目可粘贴公开资料说明。不会打开网盘、自动下载、执行或购买。[网址入口](docs/project-url-intake.md) · [项目正文、B 站和网盘线索](docs/multi-source-guide.md)

## 让 AI 客户端使用 ForgeLab

便携包内的 ForgeLab-MCP.exe 是本机 stdio 入口。它有读取公开说明和离线整理文字两个只读工具，不开端口、不改客户端设置、不下载、不启动脚本、不运行模型。详见 [MCP 快速接入](docs/mcp-quickstart.md)。

## 现在能做什么

1. **开始复刻：** 首页给出一个下一步。先导入资料或演练错包；只有主动选择重编才检查开发环境。
2. **材料清单：** 支持中文和空格路径，多个工程必须手选；只有 BIN 时指出缺件，不猜目标。STM32 桌宠只试过资料清点，不做 STM32 配套判断。
3. **配套核对：** 一次比较实际应用文件和 SDA/SCL。真实 B 图 + A 完整包，文件通过、SDA 需要 GPIO10 而固件为 GPIO8、SCL 一致。换已独立核对的 B 包后，才报告已查项一致，不自动切换或烧录。
4. **开发环境：** 不启动编译器，仅检查已有元数据、手动位置、官方入口和超时。找不到不等于没安装。
5. **求助：** 可离线生成、编辑、脱敏并复制给作者或网页助手。可选 BYOK 支持 DeepSeek、阿里云百炼或兼容 HTTPS 地址；每次发送前确认正文和目标，取消/超时不覆盖工程结果。真实厂商未实测；应用不默认联网，也不内置模型或密钥。

## 三分钟复现

在源码根目录运行（demo-local 必须不存在）：

```powershell
python -B -m examples.public.make_demo .demo-local --verify
python -B -m src.ui.preview --public-demo --demo-root .demo-local
```

生成器会验证五个模拟结果，便携包无需生成即可在首页点「模拟错包演示」。手动从 A 切 B，不会将模拟候选推荐为真实发布包。

| 场景 | 可观察结果 |
|---|---|
| 正确组合（A/A） | 所核文件和 SDA/SCL 一致 |
| 整包错版（B/A），再换 B | 文件一致但 SDA 冲突；切 B 后恢复 |
| 同名文件替换 | 文件不符，引脚未评估 |
| 缺构建证据 | 结果未知；可保留独立的文件一致结论 |

[逐例输入、命令和预期](examples/public/README.md) · [隔离的真实回放与核对原理](docs/compatibility.md) · [EDA 真实采集](docs/eda-integration.md)

## 架构、开发及局限

- [架构和数据流](docs/architecture.md) · [接口契约](docs/contract.md) · [本地安装与打包](docs/windows-build.md) · [开发状态](docs/status.md)
- [目录导入](docs/directory-import.md) · [环境检查](docs/environment-guide.md) · [隐私、离线复制和 API](docs/ai-help.md)
- [测试与验收报告](docs/qa-rc.md) · [赛前检查清单](docs/contest-checklist.md) · [录像分镜](docs/demo/storyboard.md) · [产品评审](docs/product-review.md)

开发时按模块运行 python -B -m unittest discover -s tests/<模块> -v；Tk 冒烟 python -B -m src.ui.preview --smoke。外部开发助手可使用只读 JSON CLI（python -m src.check.compatibility --help）；不会启动代理或敞开服务端口。当前不检查供电、整机、任意芯片、烧录安全或发布者身份。真人新手观察、跨厂商真实验证、更多 DPI/Windows 设备和通用硬件扩展仍待完成。

**常见问题：** EXE 单拷不能运行，须保留整个解压目录；没有 EDA 仍能使用资料、模拟和离线求助；只有 BIN 时工具不能从文件名推断板号；在线求助可能计费，确认前不会发送，取消等待不一定撤回服务商已收到的请求。

**隐私与许可：** 本地资料/密钥不进入公开包；不要把无标记的敏感信息粘进求助正文。Python/Tk、PyInstaller 等依赖的声明随候选包保存，[公开分发闸门](docs/windows-build.md)和[硬件素材审查](docs/eda-rc-audit.md)仍须核对。项目选择开源许可、录制和公开发布由负责人确认。

#嘉立创EDA AI生态热身赛
