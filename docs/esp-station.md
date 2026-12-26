# ESP 烧录台与 S3 实测

通过 ForgeLab-Live.cmd 启动，打开顶部的「ESP 烧录台」。当前 Windows 版调用用户 Python Scripts 目录中的 esptool 5.x，实测版本 5.2.0。本机无需重新安装。仅本地运行，不调用 Go，不向模型提供硬件信息或固件。

## 只更新应用与恢复

1. 打开 ForgeLab-Live.cmd，进入「ESP 烧录台」，核对目标端口，点击读取芯片与容量。设备可能短暂复位。
2. 点击「备份当前应用」，选择新的 .flapp 文件。工具读取标准 ESP-IDF 单 factory 布局，核对镜像后通过 esptool verify-flash 比对实板，使用 Windows DPAPI 加密，再重开备份校验。将备份保存在安全位置，勿随构建目录清理。仅同一 Windows 账户、原设备及相同引导区和分区布局可恢复。
3. 选「仅更新应用」并指定 flasher_args.json。会比对引导程序和分区表，地址固定 0x10000，布局不一致则停止。或选「预检恢复文件」打开已验证的备份，复核摘要、大小与操作范围。预检不会写入。
4. 本人核实后勾选、点击最终确认。在系统窗口选择否会取消本次操作。更新或恢复仅覆盖应用，不能还原 NVS、联网设置、文件系统或更早已丢失的程序。显示按阶段推进，不是实时字节百分比。写入期间不要断电或关闭窗口。
5. 写入成功后展开 USB 串口监视器，选择 115200 并开始监视。查看原程序是否启动。停止并释放后再做设备操作。最多保留 300 行内存日志，关闭窗口清空。点击本地排查，根据需要另行确认将错误分类、阶段及芯片系列发送给 Go，不上传原日志。

### COM11 应用往返验证

当前基线是 ForgeLab USB 示例 A。加密备份位于 dist/S3-local/console-original.flapp，覆盖 0x10000 起 1048576 字节。A 镜像指纹 4431268edc5b813e67f70d8eba580a9a77a7d932a7f92eeb727faefdfd050dfd。B 是 examples/s3_monitor_trial 构建的 144448 字节测试应用，1d0d9c458d0bd93f0e742b91681894c3ea7f62d7b468c02aab9c4408c49c181a。测试组合复用 A 的引导程序和分区表，实际只更新应用。分别获得用户授权后写入 B、恢复 A，均通过实板校验。B 的 SIMULATED 文本仅用于测试分类。A 恢复后收到两条正常输出。

备份、更新与恢复预检均通过桌面 Bridge，文件选择由测试脚本指定。两次真实写入使用同一 commit 后端及对话确认，未直接点击系统写入确认框。监视器及 Go 分类使用 WebView2 桌面实测。未做断电恢复测试。
 
## 只看已写入的示例

1. 保持开发板的 USB Serial/JTAG 接口连接，关闭串口监视器。刷新端口，核对当前端口。COM11 仅为本次记录。
2. 点「读取芯片与容量」。这会短暂复位开发板。通过 ROM 的 flash-id 获取芯片和实际 Flash 容量，PSRAM 来自芯片特性报告，未做内存读写测试。
3. 点「只读验证 S3 示例输出」。收到两次 ForgeLab ESP32-S3 USB console OK 会显示时间间隔。无需再次烧录。

## 选择文件与授权

- 单个 BIN 仅检查类型、修订版、声明容量、校验值。芯片相同也不保证引脚或电路适配。
- 仅对受支持的 ESP-IDF flasher_args.json 允许进入写入确认。保留生成目录的文件层级。要求 S3 或 C3、容量一致、单个 factory 应用、无加密、三文件固定布局，其他布局停止。禁止把 C3 时钟固件写到 S3。核对仍不能证明文件来源可信。
- 查看地址、字节数和 SHA-256 前缀。确认硬件、供电、固件来源及原程序备份。最后的系统确认默认否，取消或设备变化后需重新检查。写入会覆盖相应扇区，请勿中断。没有自动备份或回滚功能。
- 示例源代码在 examples/s3_readout，使用 ESP-IDF 6.0.1，目标 esp32s3，USB Serial/JTAG 控制台。构建清单位于 .forgelab-build/s3-readout/flasher_args.json。使用对应 IDF 环境构建时先设置 IDF_TARGET=esp32s3，在示例目录执行 idf.py build，输出到 build 子目录。

## 本次实测

实物 COM11，ESP32-S3 v0.2，16 MB Flash，内置 PSRAM 8 MB，晶振 40 MHz。桌面端自动化只读探测和核对三个本地样本，文件选择由测试驱动指定。C3 时钟应用被拒绝，2 MB S3 应用仅核对，16 MB S3 示例整包通过。

用户在对话中明确同意覆盖后，使用与桌面端相同的检测、核对和 program 后端，在独立脚本中再次核对端口、设备身份与三份文件的完整指纹，然后实际写入一次。没有点击 GUI 写入按钮。取消、换板和写入分支使用模拟测试。原程序未备份。烧录后的两条 USB 消息间隔 3.00 秒；新增只读检查再测 2.99 秒。

|地址|文件|字节|SHA-256 前缀|
|---|---|---:|---|
|0x0000|bootloader/bootloader.bin|21088|25c6b414da9a|
|0x8000|partition_table/partition-table.bin|3072|7f00b6c042a8|
|0x10000|forgelab_readout.bin|144384|4431268edc5b|

参考 [乐鑫 esptool 命令](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/esptool/basic-commands.html) 与 [USB Serial/JTAG 控制台](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/usb-serial-jtag-console.html)。