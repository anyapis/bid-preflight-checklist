#!/usr/bin/env python3
"""
check_docx_fingerprint.py — 政采暗标 Word(.docx) / PDF 作者指纹与元数据排查小工具
零第三方依赖（纯 Python 3 标准库），100% 本地运行，不联网、不上传文件。

用法示例:
    python3 check_docx_fingerprint.py 技术标暗标终稿.docx
    python3 check_docx_fingerprint.py 技术标暗标终稿.docx --keywords 某某科技,某某公司
    python3 check_docx_fingerprint.py 技术标暗标终稿.docx --clean
    python3 check_docx_fingerprint.py 技术标暗标终稿.pdf

开源维护：AutoBid · 阿标（企业私有 AI 投标系统 https://autobid.net.cn/）
免安装网页版全量体检（支持深度 PDF 串名/乱码/空白页检测，纯内存零落盘）：
https://console.autobid.net.cn/check
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

PLACEHOLDER_PATTERNS = [
    r"\[待补充[^\]]*\]",
    r"【待补充[^】]*】",
    r"\bTBD\b",
    r"\bTODO\b",
    r"202[Xx]年[Xx]月[Xx]日",
    r"X{4,}",
]

CORE_TAGS = {
    "creator": "文档作者 (creator)",
    "lastModifiedBy": "上次修改人 (lastModifiedBy)",
    "title": "文档标题 (title)",
    "subject": "主题 (subject)",
    "keywords": "关键词 (keywords)",
    "description": "备注/说明 (description)",
}

APP_TAGS = {
    "Company": "所属单位 (Company)",
    "Manager": "管理者 (Manager)",
    "Template": "模板名称 (Template)",
}


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _extract_xml_text(xml_bytes: bytes) -> str:
    try:
        root = ET.fromstring(xml_bytes)
        return "".join(root.itertext())
    except ET.ParseError:
        return ""


def inspect_docx(path: Path, keywords: list[str]) -> list[tuple[str, str]]:
    findings: list[tuple[str, str]] = []
    with zipfile.ZipFile(path, "r") as zf:
        names = set(zf.namelist())

        # 1. docProps/core.xml
        if "docProps/core.xml" in names:
            try:
                root = ET.fromstring(zf.read("docProps/core.xml"))
                for elem in root:
                    lname = _local_name(elem.tag)
                    val = (elem.text or "").strip()
                    if lname in CORE_TAGS and val:
                        findings.append(("高危-作者指纹", f"core.xml -> {CORE_TAGS[lname]} = {val!r}"))
            except ET.ParseError:
                findings.append(("提示", "docProps/core.xml 解析异常"))

        # 2. docProps/app.xml
        if "docProps/app.xml" in names:
            try:
                root = ET.fromstring(zf.read("docProps/app.xml"))
                for elem in root:
                    lname = _local_name(elem.tag)
                    val = (elem.text or "").strip()
                    if lname in APP_TAGS and val and val.lower() not in {"normal.dotm", "normal"}:
                        findings.append(("高危-单位属性", f"app.xml -> {APP_TAGS[lname]} = {val!r}"))
            except ET.ParseError:
                pass

        # 3. 批注与修订留痕
        if "word/comments.xml" in names:
            comment_text = _extract_xml_text(zf.read("word/comments.xml")).strip()
            if comment_text:
                findings.append(("高危-批注残留", "检测到未删除的 Word 批注 (word/comments.xml)"))

        if "word/document.xml" in names:
            doc_raw = zf.read("word/document.xml").decode("utf-8", errors="ignore")
            if "<w:ins " in doc_raw or "<w:del " in doc_raw:
                findings.append(("高危-修订留痕", "检测到未接受/未清除的修订记录 (w:ins / w:del)"))

        # 4. 正文与页眉页脚文本排查（占位符 & 自定义暗标禁词）
        text_parts: list[tuple[str, str]] = []
        for name in sorted(names):
            if name == "word/document.xml" or re.match(r"^word/(header|footer)\d*\.xml$", name):
                text_parts.append((name, _extract_xml_text(zf.read(name))))

        for part_name, text in text_parts:
            for pat in PLACEHOLDER_PATTERNS:
                hits = re.findall(pat, text)
                if hits:
                    sample = ", ".join(sorted(set(hits))[:3])
                    findings.append(("中危-占位符", f"{part_name} 发现未填占位符: {sample}"))
            for kw in keywords:
                cnt = text.count(kw)
                if cnt > 0:
                    findings.append(("高危-暗标泄密词", f"{part_name} 命中禁词 {kw!r} 共 {cnt} 次"))

    return findings


def clean_docx_metadata(src: Path) -> Path:
    """生成清理了 core.xml/app.xml 作者与单位属性的新 .docx 副本（不覆盖原文件）。"""
    dst = src.with_name(f"{src.stem}_clean{src.suffix}")
    shutil.copy2(src, dst)

    with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "docProps/core.xml":
                try:
                    root = ET.fromstring(data)
                    for elem in root:
                        if _local_name(elem.tag) in CORE_TAGS:
                            elem.text = ""
                    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                except ET.ParseError:
                    pass
            elif item.filename == "docProps/app.xml":
                try:
                    root = ET.fromstring(data)
                    for elem in root:
                        if _local_name(elem.tag) in {"Company", "Manager"}:
                            elem.text = ""
                    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                except ET.ParseError:
                    pass
            zout.writestr(item, data)
    return dst


def inspect_pdf_header(path: Path) -> list[tuple[str, str]]:
    """纯标准库扫描 PDF 明文 Info 字典（Author/Creator/Producer/Title）。"""
    findings: list[tuple[str, str]] = []
    raw = path.read_bytes()
    # 检查前 256KB 与末尾 256KB（Info 字典通常位于文件尾）
    sample = raw[:262144] + b"\n" + raw[-262144:]
    for key in (b"Author", b"Creator", b"Producer", b"Title", b"Subject"):
        m = re.search(rb"/" + key + rb"\s*\(([^)]{1,200})\)", sample)
        if m:
            val = m.group(1).decode("utf-8", errors="replace").strip()
            if val:
                findings.append(("高危-PDF元数据", f"/{key.decode()} = {val!r}"))
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(
        description="政采暗标 Word(.docx) / PDF 作者指纹与元数据排查工具（纯本地零依赖）"
    )
    parser.add_argument("file", help="待检测的 .docx 或 .pdf 文件路径")
    parser.add_argument(
        "--keywords",
        default="",
        help="可选：暗标禁词列表（英文逗号分隔，如: 某某科技,某某公司,张三）",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="仅针对 .docx：输出清理作者/单位元数据后的 *_clean.docx 副本",
    )
    args = parser.parse_args()

    target = Path(args.file).expanduser().resolve()
    if not target.exists():
        print(f"[错误] 文件不存在: {target}", file=sys.stderr)
        return 2

    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]
    ext = target.suffix.lower()

    print(f"=== 暗标指纹体检报告: {target.name} ===")
    if ext == ".docx":
        findings = inspect_docx(target, keywords)
    elif ext == ".pdf":
        findings = inspect_pdf_header(target)
    else:
        print(f"[错误] 暂仅支持 .docx 或 .pdf 文件，当前后缀: {ext}", file=sys.stderr)
        return 2

    if not findings:
        print("[通过] 未检出明显的作者元数据指纹、批注/修订或未填占位符。")
    else:
        print(f"[警示] 共检出 {len(findings)} 项潜在风险：")
        for idx, (level, detail) in enumerate(findings, 1):
            print(f"  {idx}. [{level}] {detail}")

    if args.clean:
        if ext != ".docx":
            print("[提示] --clean 目前仅支持 .docx 文件。")
        else:
            cleaned = clean_docx_metadata(target)
            print(f"[已清理] 已生成脱敏副本（未修改原文件）: {cleaned}")

    print(
        "\n提示：如需免安装网页版全量体检（含深度 PDF 编码解析、高频旧甲方串名扫描与乱码空白页检查），"
        "\n可使用 AutoBid · 阿标 免费在线入口（纯内存零落盘，每日免费 3 次）："
        "\nhttps://console.autobid.net.cn/check"
    )
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
