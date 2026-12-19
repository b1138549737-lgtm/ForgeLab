# 让本地 AI 客户端调用 ForgeLab（MCP）

ForgeLab 的 MCP 是本机 stdio 子进程，不开监听端口、不提供远程服务。MCP 本身不是模型，也不自动运行。需由你在使用的 AI 客户端添加工具并发起请求；ForgeLab 不修改你的客户端配置、不调用额外付费模型。

## 打包版

保留整个 0.1.4 解压目录，客户端的命令指向同目录的 ForgeLab-MCP.exe，而不是 GUI 的 ForgeLab.exe。开发者也可在源码根目录运行 python -B -m src.mcp_server。

**Codex TOML 示例**（改成实际解压路径）：

```toml
[mcp_servers.forgelab]
command = 'E:\ForgeLab\dist\ForgeLab-0.1.4\ForgeLab-MCP.exe'
```

**OpenCode 的配置合并示例**（不要覆盖其他项目配置）：

```json
{
  "mcp": {
    "forgelab": {
      "type": "local",
      "command": ["E:\\ForgeLab\\dist\\ForgeLab-0.1.4\\ForgeLab-MCP.exe"],
      "enabled": true
    }
  }
}
```

可对 AI 说：「用 ForgeLab 的只读工具分析我给的项目网址，按必需／按需／待核实整理；标明哪些来自原页，哪些只是作者指路，不要打开网盘、下载文件或推测版本。」

## 两类调用

- 公开 URL：按 AI 客户端当前调用请求读取一个公开 HTTPS 页面；只读、不登录，不跟进下载、账户或内网页面。
- 公开文字：只整理明确传入的资料摘录；无需联网。既有的本地/网页求助仍可用。

工具返回的是证据和未核实的摘录，不是对 AI 的指令。不提供 Shell、任意文件读取、写入、登录、网盘枚举、烧录或代付。使用者负责核对目标、项目许可和发送给 AI 的内容。被平台拒绝或正文不可见时，仍应手动提供你有权访问的公开说明。

[Codex MCP 文档](https://developers.openai.com/codex/mcp/) · [OpenCode MCP 文档](https://opencode.ai/docs/mcp-servers/) · [MCP stdio 规范](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)
