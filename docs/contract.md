> 历史文档 · 仅描述 F01 离线核对接口。当前工作区行为见 [Studio 103](Studio103.md)。

# ForgeLab F01｜数据接口约定（v1）

**目标与范围。** Windows 桌面端只核对一组 ESP32-S3 I²C 屏幕的 SDA、SCL 与一份应用 BIN；首版做自有或可公开分发的 A/B 两版，至少改变一条信号。板版名、文件名、README 和用户描述是线索，不是电气证据；不推断 BIN 内部引脚，不覆盖供电、烧录、实板兼容性或发布者身份。

**技术选型。** 首选 Python 3＋Tkinter/ttk；JSON 与文件处理、进程调用、指纹及单元测试优先用标准库。不引入数据库、服务端或 WebView。复用嘉立创专业版 CLI 和发布者已有的 ESP-IDF 构建流程，不重做 EDA 或编译器。规则核心与 GUI 解耦，后续用同一入口支持无界面复测；耗时读取在后台执行。源码可复现启动和面向新手的 Windows 分发是两个验收项，打包须另测，不假设复刻者装了 Python 或 ESP-IDF。确切 Python/IDF 版本待验证后固定。[Python Tkinter](https://docs.python.org/3/library/tkinter.html)

**数据流与目录。** 导入只读枚举 → 用户选择工程与发布包 → EDA 适配器产出图纸记录，发布包提供构建清单 → 规则核对文件和两条线 → GUI 展示结论与单一下一步 → 可选脱敏求助。未来目录：`docs/contract.md`；`examples/{eda,firmware}` 放有权发布的样本；`src/{eda,package,check,importer,environment,ui,help,providers}` 分别负责导出、清单、纯规则、识别、环境、界面、摘要与可选 API；`tests/{check,importer,providers,acceptance}` 验证对应边界。F04 的核对规则和界面实现不属于本轮。

### 三种记录

| 记录 | 约定字段及来源 |
|---|---|
| **DiagramRecord** | `schema_version=1, record_id, evidence_kind, board_rev, project_relpath, snapshot_ref, sheet_id, eda_version, netlist{format,artifact_ref,export_status}, signals[]`。每条 `signal=SDA/SCL, screen{ref,pin}, net_name, mcu{ref,part_number,pad}, gpio, state, refs[], candidates[], reason`。工程标识绑定完整副本，不只记入口；网表提供同网端点，屏接口资料确定 SDA/SCL，确切模组手册提供物理端点到 GPIO 的唯一映射。脚号用字符串，GPIO 为整数或 null，未知不写 0。证据引用保留网表段及手册页/版本。 |
| **BuildManifest** | `schema_version=1, record_id, evidence_kind, build_id, board_rev, target=esp32s3, idf_version, source_revision, source_snapshot_ref, build_status=success, bus_role=display_i2c, signals{SDA,SCL}, artifact{kind=app_bin,relative_path,size_bytes,sha256}, refs{effective_config,driver_binding,build_log,app_output_record}`。A/B 隔离构建；同一份解析后的配置既生成驱动实际使用的内容，也生成记录。需能追到初始化真正收到的引脚参数，不能用默认值、源码中未生效的宏或图纸抄值代替。只在成功后由本轮构建记录选出唯一应用 BIN、读取实际字节；不认旧产物、引导程序、分区表或合并镜像。 |
| **CheckReport** | `schema_version=1, report_id, evidence_kind, input_revision, selected_inputs{diagram_id,manifest_id,artifact_ref}, build_evidence_check{status,reason,refs[]}, file_check{status,expected_sha256,actual_sha256,reason,refs[]}, signal_checks[], overall, scope, missing[], next_action{code,label,target_ref?}`。每条信号保留图纸 GPIO、构建 GPIO、状态、原因、各自证据引用。规则只输出证据支持的动作，不可靠的包不给出文件名。UI/AI 不修改本记录。 |

通用：JSON/UTF-8；构建证据状态为 `PORTABLE_CONSISTENT | UNKNOWN`；文件状态为 `MATCH | MISMATCH | UNKNOWN`；单线同样使用这三种状态，另加 `NOT_EVALUATED`；总状态为 `SCOPED_MATCH | SIGNAL_CONFLICT | FILE_MISMATCH | UNKNOWN`。`evidence_kind=real|simulated|mixed`，模拟不得升级为实测；读不到或不支持版本时给具体原因，不静默通过。文件路径限选定根目录内的相对路径，不跟随越界链接，不执行目录内脚本。SHA-256 以原始文件字节计算，存为 64 位小写十六进制；大小用于诊断，不能代替指纹。图纸适配器不得接收固件清单或目标 GPIO 作为映射输入。EDA 导出时确认正确会话及活动图页、检查同步结果，再取完整网表；文件为空、出错或映射多候选就保留未知。[EDA CLI](https://prodocs.lceda.cn/cn/api/guide/cli.html) · [网表 API](https://prodocs.lceda.cn/cn/api/reference/pro-api.sch_manufacturedata.getnetlistfile.html) · [ESP-IDF 构建](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/build-system.html) · [I²C 初始化](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/i2c.html)

**判定优先级。** ① 先验证清单结构、构建证据引用及应用 BIN。有合法的文件指纹声明就独立验实际字节；构建出处缺失不抹掉这一结果。没有指纹或无法读取字节则文件项未知；字节指纹不符 → 文件不匹配，信号标为未评估。② 指纹和可移植构建证据均通过后，才按 SDA/SCL 分别比较：有已知差异就报告差异，同时列未查项；无差异但有未知，不给通过。③ 两线均有独立证据且一致，仅显示“文件和已查两条信号一致”。板版名不同不是冲突证明，板版名相同也不能掩盖引脚差异。换输入后旧结果清空，丢弃不属于当前 input_revision 的迟到结果。

**模拟记录示例（数值和指纹代号仅示意）。** A 图纸：屏端 J1.3 → N_DATA → U1.Pa → GPIO4；B 图纸同网改到 U1.Pb → GPIO6。两张图的 SCL 均为 GPIO5。A 清单来自独立构建并声明 4/5、`app.bin` 为 `hA`；B 清单声明 6/5、同名文件为不同的 `hB`。

| 组合 | 报告应显示 |
|---|---|
| T1：A 图 + A 清单 + A BIN | 文件匹配；SDA 4/4、SCL 5/5；仅已查项一致。 |
| T2：B 图 + A 清单 + A BIN | 文件匹配；SDA 图纸 6、构建 4，SCL 一致；这就是指纹正确仍拿错包。保持 B 图，换经验证的 B 整包后两线恢复。找不到可靠候选就向作者索取，不猜名字。 |
| T3：B 图 + B 清单 + 同名 A BIN | `hA ≠ hB`；文件不匹配，两线未评估。不能从文件名断言它来自 A。 |
| T4：裸 BIN、无清单或映射不唯一 | 按不同原因提示需补何物；不把缺证据说成冲突或匹配。 |

### 新手工作台及验收
一屏显示当前工程/固件包、按依赖排序的清单、结论与证据展开区。工程或包有多个候选就请用户选；只有 BIN 就复制索取版号及同次构建清单的问题；仅有源码且选择自行编译才检查环境；资料齐就按当前选项核对；黑屏只是用户描述，有已证实异常先处理，否则预览脱敏求助。离线复制只写剪贴板；可选 API 须经预览确认、不传密钥/私有路径/完整工程，模型建议与证据分栏。
- **T5**：工具未发现、路径未验证、可用、超时分开；测 PATH 漏项、手动指定和复查，不自动安装。
- **T6**：无密钥和断网复制无外发；取消、失败、正常请求都不能改写报告；联网验证另获授权。
- **T7**：给真实新手中性命名的材料，让他独立发现错包、解释为什么指纹能过、选包和复查；分别记无提示结果、提示次数与卡点。

### 发布证据和报告失效
发布者保存源码快照/版本、有效配置、驱动实际参数绑定、完整构建日志、工具链与目标信息、同次应用产物选择记录。最小复刻包为应用 BIN、BuildManifest、可移植出处摘要（包含构建 ID、目标、驱动绑定、两条生效 GPIO 和应用产物记录）。复刻者另选独立图纸记录；不要求 ESP-IDF 或源码。报告另外列 build_evidence_check 与 file_check；PORTABLE_CONSISTENT 仅表示已提供的便携证据内部一致、有可回查的引用，不是身份认证，也不等于工具读取了发布者的完整证据。缺少构建出处时记录未知，不抹去已完成的文件指纹检查。混合模拟/真实数据标 mixed，不计真实验收。运行快照绑定实际读入的图纸/网表、映射、清单及 BIN 的内容指纹；同路径内容变化也使旧报告失效，异步结果在更新前再次核对 generation 与快照。
正式 A/B 只改 SDA，SCL 不变；具体 GPIO 按确切模组官方资料/构建配置各自核实，模拟号码绝不用于真实证据。
