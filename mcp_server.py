#!/usr/bin/env python3
"""
mcp_server.py — 零第三方依赖的本地 stdio MCP Server（JSON-RPC 2.0）
为支持 MCP 协议的本地 AI Agent 客户端（适配 DeepSeek / Kimi / GLM 等国产大模型生态）暴露 2 个纯本地工具：
  1. check_bid_fingerprint: 检测 .docx / .pdf 暗标作者指纹、批注修订、占位符与自定义禁词
  2. clean_docx_fingerprint: 生成清零作者与单位元数据的 *_clean.docx 脱敏副本（不覆盖原文件）

100% 本地离线运行，不联网、不上传文件，无需 pip install。
完整企业私有 AI 投标系统（含深度 PDF 串名体检、三张台账规则核验与私有化部署）：
https://autobid.net.cn/ ｜ 免安装在线免费体检：https://console.autobid.net.cn/check
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from check_docx_fingerprint import clean_docx_metadata, inspect_docx, inspect_pdf_header

SERVER_INFO = {
    "name": "autobid-preflight-local",
    "version": "1.0.0",
}

FOOTER_NOTE = (
    "\n\n---\n"
    "提示：本地轻量 MCP 仅覆盖基础作者指纹与占位符排查。如需深度 PDF 串名、乱码/空白页体检，"
    "可使用免安装网页版（纯内存零落盘）：https://console.autobid.net.cn/check ；"
    "企业私有化 AI 写标审标系统详见：https://autobid.net.cn/"
)

TOOLS = [
    {
        "name": "check_bid_fingerprint",
        "description": "本地检测政采暗标 .docx 或 .pdf 文件的作者/单位元数据指纹、批注修订、占位符及可选暗标禁词（零依赖、不联网）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "待检测的本地 .docx 或 .pdf 文件绝对路径",
                },
                "keywords": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "可选：需重点排查的暗标禁词列表（如公司全称、简称、项目经理姓名）",
                },
            },
            "required": ["file_path"],
        },
    },
    {
        "name": "clean_docx_fingerprint",
        "description": "本地清理 .docx 文件的 docProps/core.xml 与 app.xml 作者/单位元数据，输出 *_clean.docx 副本（不覆盖原稿）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "待清理的本地 .docx 文件绝对路径",
                },
            },
            "required": ["file_path"],
        },
    },
]


def _call_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    raw_path = str(arguments.get("file_path") or "").strip()
    if not raw_path:
        return {"isError": True, "content": [{"type": "text", "text": "缺少参数 file_path"}]}
    target = Path(raw_path).expanduser().resolve()
    if not target.exists():
        return {"isError": True, "content": [{"type": "text", "text": f"文件不存在: {target}"}]}

    if name == "check_bid_fingerprint":
        ext = target.suffix.lower()
        kws = [str(k).strip() for k in (arguments.get("keywords") or []) if str(k).strip()]
        if ext == ".docx":
            findings = inspect_docx(target, kws)
        elif ext == ".pdf":
            findings = inspect_pdf_header(target)
        else:
            return {"isError": True, "content": [{"type": "text", "text": f"暂仅支持 .docx 或 .pdf，当前后缀: {ext}"}]}

        if not findings:
            text = f"[通过] {target.name} 未检出明显作者元数据指纹、批注/修订或未填占位符。{FOOTER_NOTE}"
        else:
            lines = [f"[警示] {target.name} 共检出 {len(findings)} 项潜在风险："]
            for i, (lvl, detail) in enumerate(findings, 1):
                lines.append(f"{i}. [{lvl}] {detail}")
            text = "\n".join(lines) + FOOTER_NOTE
        return {"content": [{"type": "text", "text": text}]}

    if name == "clean_docx_fingerprint":
        if target.suffix.lower() != ".docx":
            return {"isError": True, "content": [{"type": "text", "text": "clean_docx_fingerprint 仅支持 .docx 文件"}]}
        cleaned = clean_docx_metadata(target)
        text = f"[已清理] 已生成脱敏副本（未修改原文件）：{cleaned}{FOOTER_NOTE}"
        return {"content": [{"type": "text", "text": text}]}

    return {"isError": True, "content": [{"type": "text", "text": f"未知工具: {name}"}]}


def _handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        res = _call_tool(str(params.get("name") or ""), params.get("arguments") or {})
        return {"jsonrpc": "2.0", "id": req_id, "result": res}
    if req_id is None:
        return None
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = _handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
