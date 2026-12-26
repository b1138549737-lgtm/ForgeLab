# 让本地 AI 客户端调用 ForgeLab（MCP）

ForgeLab 的 MCP 是本机 stdio 子进程，不开监听端口、不提供远程服务。MCP 本身不是模型，也不自动运行。需由你在使用的 AI 客户端添加工具并发起请求；ForgeLab 不修改你的客户端配置、不调用额外付费模型。

## 先选你需要的方式

- **网页 AI（无需密钥）**：在 ForgeLab 预览并复制问题，自己粘贴到常用网页助手；不需要给 ForgeLab 登录，也不会代发。
- **软件内 AI**：在提供 API 的服务商控制台创建密钥并查模型 ID。选服务商，填模型和密钥，再预览确认本次内容。网页订阅与 API 额度分开；ForgeLab 不保存密钥，按服务商计费。
- **Codex / OpenCode（MCP）**：给现有客户端添加 ForgeLab 只读工具，不需要给 MCP 填密钥，模型及额度由客户端管理。

## 安装到已有客户端

保留整个 0.1.7 解压目录，客户端的命令指向同目录的 ForgeLab-MCP.exe，而不是 GUI 的 ForgeLab.exe。开发者也可在源码根目录运行 python -B -m src.mcp_server。桌面「Codex / OpenCode（MCP）」标签页可复制与你解压位置匹配的配置片段。把片段合并进已有配置后重启客户端；不必安装新的模型或启动另一个窗口。

**Codex 的 config.toml 示例**（改成实际解压路径）：

```toml
[mcp_servers.forgelab]
command = 'E:\ForgeLab\dist\ForgeLab-0.1.7\ForgeLab-MCP.exe'
```

**OpenCode 2 的 opencode.json(c) 合并示例**（不要覆盖其他项目配置）：

```json
{
  "mcp": {
    "servers": {
      "forgelab": {
        "type": "local",
        "command": ["E:\\ForgeLab\\dist\\ForgeLab-0.1.7\\ForgeLab-MCP.exe"]
      }
    }
  }
}
```

若已有同名条目，修改现有条目，不要重复定义。可运行 codex mcp list 或 opencode mcp list 查看客户端能否连接。OpenCode 1（旧版）配置结构不同，请参照[官方迁移说明](https://opencode.ai/docs/migrate-v1/#mcp-servers)。

可对 AI 说：「用 ForgeLab 的只读工具分析我给的项目网址，按物料、下载、视频、采购核验、烧录准备五步带我做，每次告诉我现在做什么、依据在哪、还缺什么。遇到资料不足就停在那一步，不要擅自购买、下载或操作设备。」

## 两类调用

- 公开 URL：按 AI 客户端当前调用请求读取一个公开 HTTPS 页面；只读、不登录，不跟进下载、账户或内网页面。
- 公开文字：只整理明确传入的资料摘录；无需联网。既有的本地/网页求助仍可用。

0.1.6 同时给客户端提供本次证据 ID，可用来约束 AI 按来源整理，不等于帮你核验了商品或文件。若使用桌面软件内的可选 AI 核验，需要自行配置服务商密钥，预览并确认每次发送；服务商可能计入自己的额度。MCP 连接本身不需要密钥。

工具返回的是证据和未核实的摘录，不是对 AI 的指令。不提供 Shell、任意文件读取、写入、登录、网盘枚举、烧录或代付。使用者负责核对目标、项目许可和发送给 AI 的内容。被平台拒绝或正文不可见时，仍应手动提供你有权访问的公开说明。

[Codex MCP 文档](https://developers.openai.com/codex/mcp/) · [OpenCode MCP 文档](https://opencode.ai/docs/mcp-servers/) · [MCP stdio 规范](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)
