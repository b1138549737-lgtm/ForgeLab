# F03｜从同一次成功构建生成应用发布包

**范围**：自建 ESP32-S3-WROOM-1 参考设计，仅初始化显示屏 I²C 主总线，不初始化显示面板，也不执行烧录、接线或硬件测试。板版标签不作匹配证据。此发布脚本只编译本仓库受控示例，不用于运行新手导入的任意工程。

## 复刻者：不用装 ESP-IDF，不需要源码

两份已构建发布包：`examples/firmware/releases/A-5993efde7d08` 和 `B-140f63d61fca`。每包仅需三份文件：应用 `forgelab_display.bin`、`BuildManifest.json`（字节指纹、目标、引脚及出处引用）和 `portable-evidence.json`（可移植构建摘要）。若要核图纸，另选独立生成的 DiagramRecord；F03 不负责硬件匹配裁决。脚本版离线检查仅需 Python 标准库，不要求 ESP-IDF，不运行固件。下列命令工作目录均为 `E:\ForgeLab`：

```powershell
python -B src/package/manifest.py examples/firmware/releases/A-5993efde7d08
python -B examples/firmware/replay.py examples/firmware/releases/A-5993efde7d08 examples/firmware/releases/B-140f63d61fca
python -B -m unittest discover -s tests/package -v
```

正常包结果为 `file_check=MATCH`、`build_evidence_check=PORTABLE_CONSISTENT`。回放将 A 字节替换到 B 包的临时副本；文件变成 MISMATCH，B 的构建记录仍可内部一致，不得拿 B 的引脚判断该文件。删除可移植摘要时，文件 MATCH 可以保留，构建证据变为 UNKNOWN。真实与模拟标签不一致返回 mixed。CLI 正常读完即退出 0；业务结果看 JSON 字段，不以进程成功代替匹配结论。便携信息由发布者给出，不认证身份或保证实板正常。

两份同名应用均为 161408 字节；SHA-256 对应：
- A，SDA=8、SCL=9：`16b219f90104337f93eb0fa33792f68d08c49f51fe7bd77df38a23a608778233`。
- B，SDA=10、SCL=9：`f997a96b8bd867ac2cdf6383504cfe21c8b48f1ef81a98106fe0ef6eb6362eaf`。

## 发布者：重新构建并自动产生清单

在**已激活且与 IDF 版本匹配的 ESP-IDF PowerShell**中运行下列命令；需激活环境中的 Python、CMake、Ninja、Xtensa 工具、IDF_PATH。对于本机，不必调整全局 PATH 或下载 SDK。CPU 并行数上限为 4。只生成应用，不生成可直接烧录的全套镜像。
```powershell
python -B src/package/build_release.py A
python -B src/package/build_release.py B
# 可选：两包成功后，负向测试在新副本中令 SDA=SCL，使真实编译器拒绝；验旧包保持不变。
python -B tests/package/failed_build_probe.py
```

本次使用既有 D:\espidf\.espressif\v6.0.1\esp-idf、C:\Espressif\tools 下的 CMake/Ninja/Xtensa 和 IDF venv（Python 3.14.2）。本机标准 Windows Python 与 IDF Python 独立。已有 EIM 安装档案含旧的 SDK 路径，不以索引存在代替实际构建。实测会话从已有 EIM profile 的 `-e` 模式读取工具链环境，仅设置本进程 PATH、IDF_PATH、IDF_TOOLS_PATH、IDF_PYTHON_ENV_PATH、ESP_IDF_VERSION、ESP_ROM_ELF_DIR，再调用 IDF venv 的 python.exe；不改全局环境、不写 EIM 设置。重新构建有新 build_id，工具链、构建时间、源版本和配置都可能影响产物，不承诺与留存指纹逐字节相同。

发布者保留 `examples/firmware/_work/<build_id>/`：受控源码快照与指纹清单、该版本 defaults、独立 sdkconfig、编译后的 config/sdkconfig.h、compile_commands.json、工程描述、ELF 与 app BIN、完整 build.log 和真实退出码 status.json。它们含本机路径且体积大，不随最小包分发。配置直接供 driver/i2c_master.h 的 i2c_master_bus_config_t.sda_io_num/scl_io_num 使用。同两个宏生成本示例自己的编译标记；打包时检查有效头文件、相应驱动参与编译、标记在应用中、应用由同一运行 project_description.json 的 app_bin 指定。**不解析任意第三方 BIN 的引脚**。只允许两阶段实际退出码均为 0、源快照未改变且应用证据完整的运行发布；独立新目录、最终目录不存在、完整写好后三文件一起改名，不复用失败目录的旧输出。

## 资料和分发闸门

板版 GPIO 由 firmware/variants 独立给出，不读取 EDA 网表。[乐鑫 WROOM-1/1U 数据手册，第 3 章](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf)列出 IO8、IO9、IO10 是该模组引出的信号；[ESP-IDF I²C](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/i2c.html)规定总线初始化字段。这不是任意其他板也允许这样接的证明。[官方构建系统](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/build-system.html)和本机 6.0.1 的 project_description.json 确认所选应用产物。

示例源码与清单工具为本项目编写，未复制第三方工程。应用 BIN 链入 ESP-IDF；已核实 6.0.1 SDK 根 LICENSE 为 Apache-2.0，不能据此给所有二进制组件统一标 Apache-2.0。构建记录含 freertos、mbedtls、esp_libc 等组件；正式公开分发前根据实际 ELF/map、静态库与工具链运行库核对通知、例外和各组件 SPDX/LICENSE，补足随包声明并由项目负责人确认发布。本轮仅本地交付；三文件是核对所需的技术最小集合，不免除公开分发的许可要求。[Espressif 许可说明](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/contribute/copyright-guide.html)。

### v1 受控驱动绑定
打包器和离线核查器均只接受已审查的 display.c 源文件指纹（兼容 LF/CRLF），不接受任意同名或保留标记但改写 SDA/SCL 的驱动。更新驱动必须复核其绑定并更新白名单。两份真实发布记录对应的 LF 版本均为 a75b62ca408cfcc6e9e155edce4c42a60992e61f5be1c003a2e886314ba0f982。此项仍不认证作者、构建机或工具链本身。

### 本轮实际验证
两套正式构建均成功并现场运行了上述同名替换回放；未运行实体板。负向探针 A-fc5e653e3be0 在专用副本将 SDA 与 SCL 都设为 9，CMake 配置返回 0，真实 Xtensa 编译触发静态断言并返回 1；历史成功包不变，新增发布包为零。完整负向原始记录在 tests/package/.scratch/neg-bot58kku/_work/A-fc5e653e3be0/build.log。单测中生成的假 BIN 全部标为 simulated，与上述真实构建区分。若摘要匹配而清单长度声明错误，保留文件指纹 MATCH、长度 MISMATCH，并使构建证据为 UNKNOWN。

第二轮质量复核：可移植应用记录额外携带其自身的产物 SHA-256 与长度，离线检查时须与主清单独立比对；若真实包中所选字节与主清单指纹一致，还要读取这份字节核对唯一预期的编译标记。若字节指纹已不符，只保留两份记录自身是否一致，不把清单的引脚属性转嫁给错文件。两份本地发布包的 JSON 已从各自原始成功构建目录重新生成；未重编，应用 BIN 字节未改变。
