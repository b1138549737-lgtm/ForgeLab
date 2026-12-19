# F04：发布包与图纸的配套核对

本工具只比较 ForgeLab 参考工程中一组 ESP32-S3 I²C 的 SDA、SCL 与实际应用 BIN 的发布证据。它不是烧录器，不检查屏幕能否点亮、供电或整板是否兼容。STM32 桌面宠物仍只走资料清单，不进入这套针脚判定。

## 判定顺序

1. 文件核对与便携构建证据分开显示。文件不符合清单时，不沿用清单去判断该 BIN 的引脚；即便便携说明本身一致，也不能补救。
2. 文件、构建证据和图纸证据足够才逐线比较。局部确定的冲突不能被另一条未知抹掉；缺证据、歧义或来源变化不判通过。模拟和混合数据不可作真实推荐。
3. 文件符合清单但已核对引脚存在冲突，显示“文件与清单一致，但发布包不适配本版图纸”，并给出具体信号和数值。替代包须是明确提供且对同一图纸独立核对的唯一真实候选；没有可靠候选就向作者索取，不猜文件名或自动换包。
4. 两线一致只表达“所查文件和两条信号一致”。它不认证发布者，不证明实物能用。

## 复现

在 E:ForgeLab 双击 Start-ForgeLab.cmd，在「配套核对」中选择 B 版图纸和 A 版固件；再手动切换 B 版包看结果更新。有历史窗口的话先重开。

以下命令不需要 EDA 客户端在线，不编译、不烧录。真实 BIN 只存在本机，未纳入 Git；如需从新检出复现，先按 [F03 文档](firmware-manifest.md)重新生成并用新发布目录。

```powershell
$AChart = 'examples/eda/evidence/ForgeLab-A-20261219T100324017224Z'
$BChart = 'examples/eda/evidence/ForgeLab-B-20261219T100708549500Z'
$APack = 'examples/firmware/releases/A-5993efde7d08'
$BPack = 'examples/firmware/releases/B-140f63d61fca'
python -B -m src.check.compatibility --diagram $AChart --package $APack
python -B -m src.check.compatibility --diagram $BChart --package $APack --candidate $BPack
python -B -m src.check.compatibility --diagram $BChart --package $BPack
python -B -m unittest discover -s tests/check -v
```

- **T1**：A 真实图纸 + A 真包；已检查项一致，不外推。
- **T2**：B 真实图纸 + A 完整真包；文件通过，SDA 图纸 GPIO10 / 固件 GPIO8 冲突，SCL GPIO9 一致。B 包通过同一图纸核对后才可推荐，换 B 后所查项一致。
- **T3**：仅在临时副本给 B 清单配 A 的同名 BIN；文件拒绝，两线未评估。
- **T4**：缺清单、仅有 BIN、证据过期、映射未确定；给出未知/具体缺项，不推荐猜测项。

F04 结果依据的是记录、独立网表与真实构建产物；没有运行真实硬件。对第三方资料仅显示已识别用途，不验证发布者或真实性。
