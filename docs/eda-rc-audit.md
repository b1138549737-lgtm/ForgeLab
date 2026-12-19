# ForgeLab v0.1.0 RC：原理图证据及公开分发核对

本轮只读复核了真实 A/B 留存件，未重新启动 EDA、未操作硬件、未发布。公开演示生成器另用纯文本模拟数据，不混入真实证据。

## 真实留存与可复核结论

| 留存 | 原始字节 | 信号 |
|---|---|---|
| `examples/eda/evidence/ForgeLab-A-20261219T100324017224Z/export.net` | 895 B；SHA-256 `a30cbd0e7b3f954510c671dba882fafe73fb942abb2f74d86ba83e1380ca8d6a` | SDA J1.3 → U1.12 → GPIO8；SCL J1.4 → U1.17 → GPIO9 |
| `examples/eda/evidence/ForgeLab-B-20261219T100708549500Z/export.net` | 896 B；SHA-256 `a6202e50a8a3d08b8a617f94f3b15a5a563d3c898d60dbbbf0dadc2933f01c0e` | SDA J1.3 → U1.18 → GPIO10；SCL J1.4 → U1.17 → GPIO9 |

逐份重新计算原始字节、映射文件及关联工程快照的 SHA-256，与 `provenance.json` 一致。活动页和两份导出均可按已保存记录核对。解析不读固件；网络端点与[乐鑫 WROOM-1/1U 数据手册 v1.8 表 3-1](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=11)独立映射。两份本地应用 BIN 均为 161408 B，文件和便携记录摘要与各自清单相符，SDK 6.0.1；见 [F03 记录](firmware-manifest.md)。首次解析失败的 A 留存并未列为通过。不会从网名、路径名或文件名推 GPIO。

**硬件范围：** 原图仅为两条信号的自有示意图；J1 是项目自定义四针接口，非某款通用 OLED 模组针脚定义。没有覆盖供电、复位、上拉、PCB、显示初始化、实物接线或烧录。真实网表证明项目中的连通关系，不证明硬件已点亮。

## 分发边界

- 自建原理图和符号、受控示例源码、生成器及自有模拟材料，与第三方工作区分开。未发现原生 A/B 图页的 DOCHEAD `user` 有非空字段；这一检查不等于其他文件和发布物已完成隐私审核。公开前由负责人确认项目许可证、所引用资料、真实项目/会话标识出现在波形或网表证据的必要性，并复查图纸和报告。不要发布 `_local_imports`、个人构建日志、账号路径、密钥或不属于项目的工作区内容。
- EDA 格式按[官方文件格式](https://github.com/easyeda/easyeda-eprj3-format)及[MIT 许可的格式工具参考](https://github.com/easyeda/easyeda-eprj3-skill/blob/main/LICENSE)实现；不附加厂商软件、库符号资产或厂商 PDF。引用不是转载许可证。
- **既有正式应用 BIN 暂不公开分发。** 本地文件与清单核对成功不等于可分发；[ESP-IDF 许可说明](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/contribute/copyright-guide.html)声明包含其他许可的第三方代码。公开真实应用前以该应用的 ELF/map、链接输入、实际 SDK 和编译器运行库为基础，逐项核对 NOTICE、SPDX、复制品义务及例外，不把整个 BIN 一律标为 Apache-2.0。默认分发原始源码和自有模拟文本；可在本机按 [F03](firmware-manifest.md)自行重新构建已审材料。真实构建摘要和公开演示分开保存，不能用演示替代真正的二进制证据。
- 不随公开模拟演示打包 ESP-IDF、嘉立创 EDA 或真实 `.bin`。如果安装器或便携包包含 Python/Tcl/Tk 等运行时，请在发布包审查中分别核对对应通知，不用此硬件审查替代其审核。

## 干净副本可复现（Python 标准库）

```powershell
python -B -m examples.public.make_demo .\demo-local --verify
```

已验证五个回放：T1 一致、T2 整包指纹通过但 SDA 冲突、换包复查一致、T3 同名替换导致文件不符、T4 缺出处而保留文件 MATCH。前四项为 simulated，T4 为 mixed/UNKNOWN；演示 payload 是明确标注的 ASCII 文本，既不是 .bin，也不能烧录。本地真实 A/B 验收需要此前保存的证据和本地应用产物；来源与命令见 [EDA 实测说明](eda-integration.md) 与 [固件清单](firmware-manifest.md)。
