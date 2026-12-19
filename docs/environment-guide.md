# F06：按目标查看 Windows 开发工具

双击 Start-ForgeLab.cmd → 「开发环境」。默认「查看现成包」：不检测编译器，不要求 Python 项目运行时以外的开发工具。核对文件指纹、看资料清单和重新编译是三件不同的事。

只在准备自行编译时选「我要重编」，然后选择对应方案。ESP-IDF 用于 ForgeLab 的 ESP32-S3 示例；STM32 桌宠含 Keil 工程，可据作者说明决定是否进入该方案，不能把 ESP-IDF 当作 STM32 的依赖。当作者提供已确认的成品文件且不打算修改源码时，不必为复刻自行编译。

点「检测 / 复查」查看结果；工具已装但不在 PATH 时，手动指定正确的本地项目 SDK 或工具位置。PATH 查不到是「未发现」，不等于未安装。路径可读但没有运行证明会标「待验证」。超时、无效路径和未发现分开。不执行选中的脚本或工具安装包、不改全局配置、不替用户重编。SDK 结构和版本可确认也不代表工具链已激活或固件能成功构建。

官方入口：[乐鑫 ESP-IDF Windows 安装指引](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/get-started/windows-setup.html) · [Arm Keil MDK](https://www.keil.arm.com/keil-mdk/) · [Python for Windows](https://www.python.org/downloads/windows/) · [CMake](https://cmake.org/download/) · [Ninja](https://ninja-build.org/)。

F06 检查重点：现成包流程零检测；可找出已有但未配置 PATH 的工具；错误目录能恢复；检查超时有明确结果和复查入口。接受验证前，不以找到文件代替执行验证。
