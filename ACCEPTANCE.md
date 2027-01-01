# ForgeLab Next 目标验收表

嘉立创EDA AI驱动硬件开发工具生态热身赛 · 工具生态赛道

**评审路径**　先复现固件拿错和同名文件被替换的差异，再从多板同名 FPC1 追到板图、采购行与资料出处。最后撤销核销，检查原始风险与分数是否恢复。以可复现性、工程闭环、痛点解决和开发完整性组织证据。

## 一分钟一键复现

在仓库根目录使用[已准备的环境](README.md#运行条件)。计时不含依赖准备和前端构建。

```powershell
python -B -X utf8 verify_all.py --json
```

退出码 0、顶层 `ok: true`，并且 firmware_judge、mcp_stdio、unit_tests、frontend_bundle、ecosystem_deliverables 五项均通过。2027-01-01 基线为 85 项单测。脚本检查本地资源引用，不启动 Edge、专业版、云模型或串口。失败时先看 checks 中的失败项，再运行下表对应命令。以下 `python` 指同一解释器。

## 八项能力与证据

| 能力与痛点 | 验证命令 | 通过标准 | 证据与待验 |
|---|---|---|---|
| 多板 EDA 直读与反向定位，避免同名位号串板 | `python -B -X utf8 -m unittest tests.api.test_bridge -k multi_board -k highlight -k eda_import` | 多板重开正确，板名不合、非法位号和未找到时拒绝，匹配返回器件数 | 模拟 CLI。真实专业版需验证同名板、选择居中和中途切页，不允许自动切页定位 |
| 2D/3D 交互板图与焊接辅助 | `python -B -X utf8 -m unittest tests.api.test_bridge -k tutorial_board -k saved_geometry` | 焊盘、图层、网络和离线测点可追到位号 | 仅几何与数据。Edge 待手测旋转、正反面、定位及焊接标记隔离 |
| 新版 BOM、立创实物图与手册、套数导出 | `python -B -X utf8 -m unittest tests.api.test_bridge -k catalog -k export` | 图像限域、旧图回退、手册链接正确，2 件 × 3 套为 6，单套格式不变 | 模拟商城响应和临时 CSV，未验证实时库存、手册可用性 |
| 板件体检与 AI 资料驱动核销 | `python -B -X utf8 -m unittest tests.api.test_bridge -k audit -k copilot_suggest -k sidecar` | 拒绝伪造键，建议不落盘，确认后保留原条目、来源与时间，撤销恢复 | 模拟模型与本地侧车。待验界面点击及真实模型，不替代工程判定 |
| 虚拟万用表自动与自由排错 | `python -B -X utf8 -m unittest tests.api.test_bridge -k meter -k manual_voltage -k topology` | 测点、电压单位、异常输入及读数分支符合样例 | 模拟或手填电压，不是仪表采集 |
| 多芯片固件体检、ESP32 烧录与串口监视 | `python -B -X utf8 -m unittest tests.api.test_flash_tools -v` | 损坏 HEX 定位行号，芯片冲突拦截，票据错误或确认取消不得写入，关闭停止监视 | 合成样本和仓库 BIN，只读解析。设备模拟，未实板烧录或恢复 |
| 六工具标准 MCP Server | `python -B -X utf8 -m src.mcp_server --self-test` | 返回 6 个工具，三个代表调用得到预期结果，包括 T2 冲突和 FPC1 | 本机 stdio，未调用公网或真实 EDA |
| 嘉立创 EDA 伴生扩展 | `python -B -X utf8 verify_all.py --json` 和 `npm --prefix eda-extension run check` | 清单可读、三个菜单对应源码导出、模块可加载 | 静态与 Node 检查，未在宿主安装。按[扩展指南](eda-extension/README.md)补验 |

## 四组独立离线样例

| 样例 | 直接运行 | 核对点 |
|---|---|---|
| T1–T4 固件防错 | `python -B -X utf8 judge.py` | T1 限定一致，T2 信号冲突，T2-recheck 换包恢复，T3 文件替换，T4 证据不足。前四个输出为模拟，T4 标为 mixed |
| ForgeLab 内置 ESP32-WROOM 教程板 | `python -B -X utf8 -m unittest tests.api.test_bridge.BridgeTests.test_tutorial_board -v` | [Hirusha Fernando 的 MIT 工程快照](THIRD_PARTY_NOTICES.md)，47 个带焊盘位号、216 个焊盘、两层图形及测点。非芯片厂商认证 |
| MCP stdio 自检 | `python -B -X utf8 -m src.mcp_server --self-test` | tool_count 为 6，调用文本整理、固件核对和 BOM 体检 |
| 五格式固件验证 | `python -B -X utf8 -m unittest tests.api.test_flash_tools -v` | UF2、ELF、HEX、BIN、flasher_args.json，虚拟卷和模拟设备，再核对仓库样本哈希。若样本缺失须单列跳过 |

## 交付前人工复验

记录版本、操作、预期、实际结果和脱敏证据。Edge 浏览器、桌面 WebView2、真实 EDA 与实板分别签收。包内 SHA 一致仅证明被核对的字节一致，不能证明来源、整板兼容或烧录安全。实板操作另需授权、备份和系统确认。
