# ADR 0001：候选版保留 Tk，先打通真实复刻流程

状态：接受用于 v0.1.0 本地候选。未来迁移不改变业务模块或数据契约。

| 方案 | 价值 | 本轮取舍 |
|---|---|---|
| Tkinter/ttk | 已可在目标 Windows 机上启动；核心全为 Python，现有组件和测试可复用 | 保留，统一字号、间距、状态文案和动作；用真实窗口回归可读性与尺寸 |
| CustomTkinter | 提供现代主题，可仍用 Python | 会更换部分控件、增加依赖和分发内容；暂不为换皮迁移 |
| PySide6 | 更丰富的控件和布局，具备官方部署工具 | 本期要同时重做 UI 及重新验证引导、国际化和部署许可；延后 |
| Tauri | Web 技术与桌面组件结合 | 引入 Rust、Web 前端和 WebView2 边界；目前收益低于集成成本 |

用 PyInstaller onedir 做本地独立分发验证；打包通过不是公开分发许可，也不代表在所有 Windows 机器通过。真实固件与私有导入目录不进入通用分发；干净解压优先体验标明不可烧录/模拟的案例。

参考：[Python Tkinter](https://docs.python.org/3/library/tkinter.html)、[CustomTkinter](https://github.com/TomSchimansky/CustomTkinter)、[Qt 部署工具](https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-deploy.html)、[Tauri 前置要求](https://v2.tauri.app/start/prerequisites/)、[PyInstaller 打包模式](https://pyinstaller.org/en/stable/operating-mode.html)。
