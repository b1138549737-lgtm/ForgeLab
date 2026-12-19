# F02｜EDA 接入：哪些证据已经有，哪些还没有

**状态（2026-12-19）：** 嘉立创 4.1.128 已从用户打开的 ForgeLab-A Display / Bus 真实导出并成功解析。A：J1.3 → U1.12 → GPIO8；J1.4 → U1.17 → GPIO9。首份原始导出保留了此前解析器不支持表头的失败记录，修正会话状态 alive 和原生 Protel2 2.0 语法后重新采集通过。B 也已实际导出：J1.3 → U1.18 → GPIO10；J1.4 → U1.17 → GPIO9。两份真实网表验证只改 SDA。

## 项目与取证边界

- A：examples/eda/native/ForgeLab-A/ForgeLab-A.eprj3；B 同构。只打开完整工程文件夹内的索引，点击 Display 下的 Bus 图页。初始化脚本为 examples/eda/make_demo.py，只能在新位置生成，不覆盖已有工程。
- J1 为本项目自定义 I²C 显示屏接口，1=GND，2=3V3，3=SDA，4=SCL。本样例只画两条信号；未实现供电/去耦/上拉/完整引出或上板验收，不能用作制板、接线或烧录指导。无商用显示模块针序假设。
- 模组为 ESP32-S3-WROOM-1，依据[乐鑫数据手册 v1.8 第 3 章表 3-1](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=11)：模块第 12 脚为 GPIO8，第 17 脚为 GPIO9，第 18 脚为 GPIO10。不用封装脚号直接推算 GPIO、不读固件清单。设计意图为 A 的 J1.3→U1.12，B 的 J1.3→U1.18，J1.4→U1.17 不动；这不是客户端已导出结论。
- 数据层分离：interface.json 指定器件/屏端角色与数据手册；Protel2 解析器检查组件块中的模组名称、网络的端点、对应物理脚是否唯一，然后映射到 GPIO。SDA/SCL 同网、同端点挂多个网、资料缺失、重复记录、未支持的语法均不报通过。导出器对实际客户端响应、工程快照和文件内容负责。核心不读固件目录。新版本输出超出受支持语法时先保留原件，补测试和适配，不以手写网表冒充。
- 适配器支持 UTF-8/UTF-8 BOM、单页、真实 Protel2 2.0 表头与元件字段及其端点元数据，也保留精简模拟格式，要求模组标识可在器件块中确切匹配。其他文件类型和多页工程均未验证。

## 无需 EDA 的复现（项目根目录）

```powershell
python -B -m unittest discover -s tests/eda -p "test_*.py" -v
python -B -m src.eda.diagram examples/eda/simulated/A.capture.json examples/eda/interface.json
python -B -m src.eda.diagram examples/eda/simulated/B.capture.json examples/eda/interface.json
```

两份输出均须标注 simulated。仅对夹具，SDA 应由 8 变为 10、SCL 保持 9。同路径内容或映射变化会改变 record_id。模拟、未验证来源及实际采集分开；离线入口不接受标志位将 JSON 提升为真实采集。

## 真实采集复现（A、B 已实测）

仅在应用由本人成功打开、日志权限正常且对应样例已打开并聚焦 Bus 页后使用；有权限报错时停止，不重启、不改日志/ACL、不动 555 工程。导出器没有打开/关闭或激活窗口、切模式等操作。先确认匹配的现有会话 ID，A、B 分别用其各自的 ID，不粘贴任意其他项目的 ID：

```powershell
python -B -m src.eda.capture A <A的现有会话ID>
python -B -m src.eda.capture B <B的现有会话ID>
```

尖括号为占位说明，替换后运行。程序要求 doctor 已连接且版本匹配。通常用 session 路径匹配本地独立工程；若专业版对本人手动打开的项目不报告路径，仅在已另行核实该项目运行时 UUID、名称及 Bus 页 UUID 时使用 --verified-gui-project-uuid。仍不接受错误路径或仅凭标题采集。核验活动文档 UUID 与本地 Bus 页一致、等待内部画布一致性结果 ok、取得 File 的完整字节、再次验证页和页签未切换、检查工程快照没有变化。在 examples/eda/evidence/ 中新建唯一目录，保存 export.net 原始字节、capture.json、provenance.json（版本、会话、原始字节指纹和输入文件快照）及 diagram.json。意外模式/页/格式/数据均不是有效验证。采集失败不得手工添加 real 标签；若真实网表语法尚不兼容，保留原始导出证据并标识未解析，不回填 GPIO。未对其他工程或纸面接口作保证。

**F02 真实验收**：核对两次实际工程路径、页及有权公开的源文件。两份独立原始网表能反查上述 J1→U1 端点变化；接口源与模组手册必须可追溯，记录中两线均已知。否则只记录已走到哪一步和实际错误。

参考：[官方 CLI](https://prodocs.lceda.cn/cn/api/guide/cli.html)、[网表 API](https://prodocs.lceda.cn/cn/api/reference/pro-api.sch_manufacturedata.getnetlistfile.html)、[当前文档 API](https://prodocs.lceda.cn/cn/api/reference/pro-api.dmt_selectcontrol.getcurrentdocumentinfo.html)、[工程格式](https://github.com/easyeda/easyeda-eprj3-format)。导出 API 为 Beta。

A 首次采集：examples/eda/evidence/ForgeLab-A-20261219T100210915272Z；修正后采集：examples/eda/evidence/ForgeLab-A-20261219T100324017224Z。原始网表分别保留，首次失败不作为通过。重新计算 export.net SHA-256 可与 provenance.json 核对。

B 实测：examples/eda/evidence/ForgeLab-B-20261219T100708549500Z。B 会话列表的路径栏为空；依据用户打开确认、CLI 的项目名称和运行时 UUID、项目树中原理图与 Bus 图页 UUID 核对。采集记录保留路径栏为空，而不冒充 CLI 返回磁盘路径。
