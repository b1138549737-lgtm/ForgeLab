"""Exercise the actual packaged MCP program over hidden Windows STDIO pipes."""
import json
from pathlib import Path
import subprocess

REQUIRED_TOOLS = {"analyze_public_project_url", "analyze_material_text"}


def smoke(exe, cwd, env, expected_version=None):
    def req(i, method, params=None):
        return dict(jsonrpc="2.0", id=i, method=method, params=params or {})

    outfile = "Lumen-MCP-Smoke.eprj3"
    firmware = "Lumen-MCP-Smoke-v4.2.1.hex"
    fixture = dict(
        project_text=f"V4.2.1 必下原理图 {outfile}",
        video_text="作者置顶：教程单独查看，不是下载件。",
        disk_text=f"固件 {firmware}",
    )
    records = [
        req("init", "initialize", dict(protocolVersion="2025-11-25", capabilities={},
                                      clientInfo=dict(name="forgelab-offline-package-smoke", version="1"))),
        dict(jsonrpc="2.0", method="notifications/initialized"),
        req("list", "tools/list"),
        req("local", "tools/call", dict(name="analyze_material_text", arguments=fixture)),
    ]
    request = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in records).encode("utf-8")
    p = subprocess.run([str(Path(exe)), "--mcp-stdio"], input=request, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, cwd=cwd, env=env, check=True, timeout=25,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    if p.stderr:
        raise RuntimeError("packaged MCP server wrote unexpected diagnostic output")
    responses = [json.loads(line) for line in p.stdout.decode("utf-8").splitlines()]
    if [x.get("id") for x in responses] != ["init", "list", "local"] or any(
            x.get("jsonrpc") != "2.0" or "error" in x for x in responses
    ):
        raise RuntimeError("packaged MCP server produced invalid response sequence")
    init, listing, called = (x["result"] for x in responses)
    if (init.get("protocolVersion") != "2025-11-25" or
            "tools" not in init.get("capabilities", {})):
        raise RuntimeError("packaged MCP server did not negotiate expected stdio protocol/tools")
    if expected_version is not None and init.get("serverInfo", {}).get("version") != expected_version:
        raise RuntimeError("packaged MCP server version differs from the product version")
    if {x["name"] for x in listing["tools"]} != REQUIRED_TOOLS:
        raise RuntimeError("packaged MCP advertised an unexpected tool surface")
    converted = called.get("structuredContent")
    material = json.dumps(converted, ensure_ascii=False)
    if called.get("isError") or not isinstance(converted, dict) or not all(
            token in material for token in (outfile, firmware)):
        raise RuntimeError("packaged MCP local material tool did not analyze input")
    fallback = [part for part in called.get("content", ()) if part.get("type") == "text"]
    if not fallback or json.loads(fallback[0].get("text", "")) != converted:
        raise RuntimeError("packaged MCP lacked an equivalent inspectable text response")
    return "MCP stdio PASS; inherited pipes; initialize 2025-11-25; tools/list=2; local text call, no network\n"
