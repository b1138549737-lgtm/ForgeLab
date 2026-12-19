# ForgeLab 0.1.3：本机唯读 MCP

ForgeLab 的 MCP 是独立的 **stdio 子进程**，不启动图形界面、不在网络端口监听。把它添加到支持 stdio 的本机客户端，由客户端启动和关闭。没有独立登录或外部模型密钥；不需要把 ForgeLab 的 BYOK 密钥配给 MCP。不同客户端的设置界面和 JSON 外层可能不同；不自动改你的客户端配置。

源码启动（把程序与工作目录设为你自己的绝对路径）：

```text
命令：你的 Python 可执行文件
参数：-B -m src.mcp_server
工作目录：ForgeLab 源码根目录
```

如客户端不能设置工作目录，让它从 ForgeLab 根目录启动；不要把本目录旁边任意同名 Python 模块加载到服务中。若你的发行包包含独立的 `ForgeLab-MCP.exe`，用其绝对路径作为命令，不带参数；不是双击启动，也不使用 GUI 的 exe 替代。客户端具体配置以该客户端对应文档为准。例如支持 `mcpServers` 配置的客户端可把命令写成：

```json
{
  "mcpServers": {
    "forgelab": {
      "command": "C:/path/to/ForgeLab/ForgeLab-MCP.exe",
      "args": []
    }
  }
}
```

| 工具 | 参数 | 边界 |
|---|---|---|
| `analyze_material_text` | `project_text`、`video_text`、`disk_text` 均可选，至少填一项；单项最多 16000 字，合计最多 28000 字 | 仅整理手动粘贴的公开说明，不联网、不读本地资料 |
| `analyze_public_project_url` | `url` 一条公开 HTTPS 工程/说明地址 | **联网操作**，请设置客户端对每次调用确认，并只批准本人要查的那个网址；只尝试一次静态读取，不跟随链接、登录、过验证、下附件或自动打开网盘 |

MCP 服务本身无法判定客户端是否已征得同意。无法配置审批或不希望联网时，不要允许 URL 工具。服务器不读取私有文件、写项目、调用外部模型、启动 EDA、烧录、执行命令、修改客户端、提供剪贴板操作或把返回内容当成指令。只向客户端提供带来源标签的**未核验线索与限长脱敏摘录**，不复制私密链接、分享链接或访问码；桌面界面中的原有本地证据仍留在桌面界面。输入也不要粘贴密钥、私人文件路径或网盘密码。静态页内容不足时可改用离线文字工具。

技术边界：按官方 [stdio 传输](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)、[生命周期](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)及[tools 接口](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)实现单连接 JSON-RPC 子集，支持协议版本 2025-11-25、2025-06-18。客户端完成 `initialize` 后发 `notifications/initialized`，再调 `tools/list` / `tools/call`；支持 `ping` 和关闭标准输入，不提供 HTTP 传输、任务或采样。单条输入帧最多 128 KiB，过长或未结束时安全停止本次连接。正常输出每行一个 JSON-RPC 消息，不混入日志。URL 的实际获取由 ForgeLab 的公共网页读取器统一限制，本服务不另增联网路径。

验证：在项目根执行 `python -B -m unittest discover -s tests/mcp_server -v`。覆盖真实本机 stdio 子进程握手、列出工具、离线文字调用与错误处理；网页只测模拟调用，不表示每个网站或第三方 MCP 客户端均兼容。
