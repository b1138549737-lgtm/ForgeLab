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
    proof = "MCP stdio PASS; inherited pipes; initialize 2025-11-25; tools/list=2; local text call, no network"
    if expected_version is not None and tuple(map(int, expected_version.split("."))) >= (0, 1, 5):
        guide = converted.get("guide")
        order = ("material", "download", "tutorial", "verify", "flash")
        if not isinstance(guide, dict) or guide.get("schema_version") != 1:
            raise RuntimeError("packaged MCP did not include the five-step guide")
        steps = guide.get("steps", [])
        if tuple(step.get("id") for step in steps) != order or steps[-1].get("status") != "needs_evidence":
            raise RuntimeError("packaged MCP guide is missing steps or incorrectly advances flashing")
        if not guide.get("next_action") or not guide.get("ai_question"):
            raise RuntimeError("packaged MCP guide lacks safe next action or offline question")
        proof += "; guide=5 steps, flash gated"
    if expected_version is not None and tuple(map(int, expected_version.split("."))) >= (0, 1, 6):
        review = converted.get("ai_review")
        if not isinstance(review, dict) or review.get("schema_version") != 1:
            raise RuntimeError("packaged MCP tool lost the local evidence-based AI review context")
        evidence = review.get("evidence")
        if not isinstance(evidence, list) or not evidence or any(
                not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"]
                for row in evidence):
            raise RuntimeError("packaged MCP tool omitted bounded review evidence IDs")
        proof += "; AI evidence supplied, no model call"
    return proof + "\n"
