# ForgeLab｜开源硬件一站式复刻助手

嘉立创 EDA 工具生态赛道。当前先验证 Windows 上的一组 ESP32-S3 I²C 屏幕复刻流程。

双击 Start-ForgeLab.cmd 打开[桌面预览](docs/desktop-preview.md)：默认打开配套核对，使用真实 A/B 图纸及固件验证指定两条线；STM32 资料清单仍不作配套裁决。

- [F01 数据接口约定](docs/contract.md)及[新手复刻流程](docs/replication-flow.md)
- [F02 EDA 接入和复现](docs/eda-integration.md)及[日志问题排查](docs/eda-diagnostic-20261219.md)
- [F03 固件与便携清单](docs/firmware-manifest.md)
- [桌宠资料清单实测](docs/desktop-pet-intake.md)
- [F04 配套判定与复现](docs/compatibility.md)
- [F05 工程目录导入和缺件提示](docs/directory-import.md)
- [F06 按目标检查开发工具](docs/environment-guide.md)
- [开发状态](docs/status.md)

本地真实固件输出保留在 examples/firmware/releases/，二进制不纳入 Git；新检出的仓库需按 F03 文档构建本地包。仓库不负责刷写或操作实物。模拟原理图网表不作为赛事实测证据。

#嘉立创EDA AI生态热身赛