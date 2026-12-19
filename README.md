# ForgeLab｜开源硬件一站式复刻助手

ForgeLab 是 Windows 上的开源硬件复刻辅助工具。它从一个工程目录开始，帮你发现该用哪些资料、缺什么，并用真实网表和构建记录区分「文件没损坏但拿错整包」和「同名文件被替换」。不烧录、不接管硬件，不会替你猜未知引脚。

## 快速开始

在 Windows 项目目录双击 **Start-ForgeLab.cmd**。源码启动需要本机 Python 3 + Tk。只核查成品包不需要安装 ESP-IDF，也不要求 EDA 正在运行。无 Python 的便携候选、真实产品截图、统一工作台和可选 AI 仍在制作，本页只将已验收的功能列为已实现。

## 已实现

- **材料清单**：中文目录、多候选显式选择、缺件提示和本地复制。STM32 桌宠只提供清单，不做配套裁决。
- **配套核对**：真实 ESP32-S3-WROOM-1 A/B 图纸、同名应用包和独立构建记录；逐项报告文件、SDA、SCL。只推荐对同一图纸独立通过的唯一候选，不自动替换。
- **开发环境**：选择重编才检测元数据；支持手动定位和官方说明，不安装、不改系统，不能替代实际编译。
- **真实图纸**：使用嘉立创 EDA 4.1.128 的已打开工程会话只读导出 Protel2，验证图页、原始字节与数据手册。
- **AI 求助（计划中）**：离线脱敏预览与复制；可选 BYOK 在线解释独立于工程结论，不强制注册或收费。

## 试这组真实案例

B 图纸＋A 包：指纹通过，但 SDA 图纸 GPIO10、A 固件 GPIO8；SCL 同为 GPIO9。换到已验证的 B 包后，报告仅说明已核查的文件与两条信号一致。另可回放同名错文件与证据不足。真实应用 BIN 属本地生成物，不入 Git；新检出可按固件说明构建。未经审核的二进制不会作为公开演示包。

- [开发状态](docs/status.md) · [数据契约](docs/contract.md) · [新手流程](docs/replication-flow.md)
- [桌面启动](docs/desktop-preview.md) · [目录导入](docs/directory-import.md) · [环境指引](docs/environment-guide.md)
- [EDA 复现](docs/eda-integration.md) · [构建实测](docs/firmware-manifest.md) · [核对用例与命令](docs/compatibility.md)
- [STM32 桌宠资料清单实测](docs/desktop-pet-intake.md)

## 开发与边界

模块将目录识别、图纸证据、发行包、核对逻辑、开发环境和 Tk 桌面分开。复现测试使用 python -B -m unittest discover -s tests/<模块> -v，GUI 用 python -B -m src.ui.preview --smoke。桌面目前不等于任意板卡兼容工具；未检测到开发工具也不等于未安装。项目数据默认本地，_local_imports、构建缓存和凭据不进入公开仓库。

Python/Tk 和 ESP-IDF 等各自适用其许可；实际链接的 ESP-IDF 应用仍需分发审计，详细边界见固件文档。本地实现不暗示已经取得第三方文件的公开分发授权。完整发布清单、截图和使用说明在候选版验证完毕后补齐。

#嘉立创EDA AI生态热身赛
