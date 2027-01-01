# ForgeLab 伴生扩展 0.3.0

在嘉立创 EDA 专业版的 PCB 标签页打开 **ForgeLab**。扩展仅在点击菜单时读取当前工程、PCB 和选区。它不打开其他标签页，不修改工程，不写文件，不联网，也不启动进程。

| 菜单 | 可观察结果 |
| --- | --- |
| 检查当前板状态 | 显示工程名、板名、器件总数与选中的唯一有效位号数。 |
| 复制选中器件给 ForgeLab | 先选中器件本体。核对弹窗中的板名与位号，在文本框按 Ctrl+A、Ctrl+C，再粘贴到工作台补充资料。由用户操作剪贴板。 |
| 查看 MCP 与工作台说明 | 展示本机启动方式，不连接服务器。 |

示例输出为 `{"board":"主板","refs":["FPC1","U3"]}`。排除走线和无效位号。切换文档、接口不支持或读取失败时，请回到目标 PCB 重试。复制文本仅是选区线索，不包含引脚连接、焊接状态或电气结论。

## 协同复核

1. 从仓库根目录运行 `ForgeLab-Next.cmd`，在目标板导入或同步 EDA 数据。核对板名后再检查同名器件。
2. 若使用 MCP，按[工作台说明](../README.md)配置 stdio。可用 `eda_list_open_boards` 核对工程，用 `eda_audit_board_bom` 检查板件 BOM。仅有选区文本时仍需提供 BOM 证据。
3. 反向定位由桌面 RPC 发起，只改变选中状态和视图。扩展本身没有写入或反控入口。

## 检查、打包和安装

- 在本目录使用 Node.js 24，运行 `npm run check` 加载 TypeScript 模块。可选 `npm run build` 在本目录生成去类型的 ES 模块 `dist/index.js`。两者均无需安装依赖。这一步不包含宿主类型检查或 .eext 打包。
- 按[官方开发指南](https://prodocs.lceda.cn/cn/api/guide/how-to-start.html)在仓库外准备独立的专业版扩展 SDK 工程，保留 SDK 的 package.json、类型声明、构建脚本和锁文件。将本目录的 extension.json、src/index.ts 和 README.md 放入 SDK 工程对应位置。按[清单规范](https://prodocs.lceda.cn/cn/api/guide/extension-json.html)复核 UUID、发布者、图标、授权和目标宿主版本。
- 在 SDK 工程按对应版本说明准备依赖，执行 SDK 的 `npm run build`，取其生成的 `.eext`。不要把源码或 JS 直接改后缀。专业版中进入扩展管理，选择导入本地扩展包，选中该文件并启用。
- 用测试 PCB 核对三个菜单、空选区、选中两件器件及切页后重试。清单声明 `>=2.2.0`，具体版本的选区对象和[输入框接口](https://prodocs.lceda.cn/en/api/reference/pro-api.sys_dialog.showinputdialog.html)仍需宿主实测。当前交付为源码，尚未打包、上架或实机验收。
