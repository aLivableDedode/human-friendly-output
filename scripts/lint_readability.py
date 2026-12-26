#!/usr/bin/env python3
"""Readability linter for human-facing Markdown documents (Python 3.9+ stdlib)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
HEADING_RE = re.compile(r"^ {0,3}#{1,6}\s+\S")
LIST_ITEM_RE = re.compile(r"^ {0,3}(?:[-*+]|\d+[.)])\s+")
TABLE_ROW_RE = re.compile(r"^\s*\|.*\|\s*$")
TABLE_SEP_RE = re.compile(r"^\s*\|[\s:\-|]+\|\s*$")
DETAILS_OPEN_RE = re.compile(r"<details(?:\s[^>]*)?>", re.IGNORECASE)
DETAILS_CLOSE_RE = re.compile(r"</details\s*>", re.IGNORECASE)
INLINE_CODE_RE = re.compile(r"(`+)([^`]*)\1")
MD_LINK_RE = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
BOLD_SPAN_RE = re.compile(r"\*\*[^*\n]+\*\*")
BARE_ID_PAIR_RE = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"([A-Z]{1,4}(?:-[A-Z]{1,4})?-\d+|[RC]\d{1,3})"
    r"(?:\s*[、,，/]\s*|\s+)"
    r"([A-Z]{1,4}(?:-[A-Z]{1,4})?-\d+|[RC]\d{1,3})"
    r"(?!\s*[（(])"
)
CN_SENTENCE_SPLIT_RE = re.compile(r"[。！？；?!;\n]")
CN_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")

AI_FILLER_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"这是一个非常好的问题",
        r"综上所述[，,]?\s*我们可以看到",
        r"希望以上(?:回答|内容|解释)对您有所帮助",
        r"好的[，,]?\s*我来为您详细",
        r"如果您还有任何其他问题[，,]?\s*欢迎随时",
        r"Certainly,\s*I['’]d be happy to",
        r"In conclusion,\s*we can see",
        r"I hope this helps!",
    )
]

DECISION_HEADER_RE = re.compile(
    r"(结论|摘要|核心|决策|30\s*秒|TL;DR|Summary|Decision)", re.IGNORECASE
)


def _strip_frontmatter(lines: List[str]) -> Tuple[int, List[str]]:
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() in ("---", "..."):
                return idx + 1, lines[idx + 1 :]
    return 0, lines


def _split_table_cells(line: str) -> List[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [c.strip() for c in stripped.split("|")]


def _prose_without_markup(line: str) -> str:
    text = INLINE_CODE_RE.sub("", line)
    text = MD_LINK_RE.sub(r"\1", text)
    return text


def _visible_text_len(line: str) -> int:
    text = MD_LINK_RE.sub(r"\1", line)
    return len(text.strip())


def lint_text(
    text: str,
    file_label: str = "<input>",
    *,
    max_table_cols: int = 5,
    max_para_lines: int = 5,
    max_list_items: int = 7,
    max_sentence_len: int = 65,
    require_decision_header: bool = False,
) -> List[Dict[str, Any]]:
    """Run deterministic readability checks on Markdown text."""
    raw_lines = text.splitlines()
    offset, body_lines = _strip_frontmatter(raw_lines)
    findings: List[Dict[str, Any]] = []

    def add(severity: str, rule: str, line: int, message: str, hint: str) -> None:
        findings.append(
            {
                "file": file_label,
                "line": line,
                "severity": severity,
                "rule": rule,
                "message": message,
                "hint": hint,
            }
        )

    fence_token: Optional[str] = None
    details_depth = 0
    para_lines = 0
    para_chars = 0
    para_start = 0
    list_count = 0
    list_start = 0
    in_table = False
    visible_non_code_lines = 0
    first_window_lines: List[str] = []

    def flush_para() -> None:
        nonlocal para_lines, para_chars, para_start
        if para_lines > max_para_lines or para_chars > 260:
            add(
                "warning",
                "LONG_PARAGRAPH",
                para_start,
                f"连续段落过长（{para_lines} 行 / {para_chars} 字）",
                "拆成 ≤ 4 行的短段，或改用带小标题的分组列表。",
            )
        para_lines = 0
        para_chars = 0
        para_start = 0

    def flush_list() -> None:
        nonlocal list_count, list_start
        if list_count > max_list_items:
            add(
                "warning",
                "UNGROUPED_LONG_LIST",
                list_start,
                f"平铺列表过长（连续 {list_count} 条，超过 {max_list_items} 条）",
                "按业务分组拆成小标题或子列表，每组控制在 3～5 条。",
            )
        list_count = 0
        list_start = 0

    for idx, line in enumerate(body_lines):
        lineno = offset + idx + 1
        stripped = line.strip()

        fence_match = FENCE_RE.match(line)
        if fence_match:
            token = fence_match.group(1)
            if fence_token is None:
                flush_para()
                flush_list()
                fence_token = token
            elif token[0] == fence_token[0] and len(token) >= len(fence_token):
                fence_token = None
            continue

        if fence_token is not None:
            continue

        if DETAILS_OPEN_RE.search(line):
            flush_para()
            flush_list()
            details_depth += len(DETAILS_OPEN_RE.findall(line))
        if DETAILS_CLOSE_RE.search(line):
            flush_para()
            flush_list()
            details_depth = max(0, details_depth - len(DETAILS_CLOSE_RE.findall(line)))
            continue

        if not stripped:
            flush_para()
            flush_list()
            in_table = False
            continue

        visible_non_code_lines += 1
        if len(first_window_lines) < 25:
            first_window_lines.append(stripped)

        for pat in AI_FILLER_PATTERNS:
            if pat.search(line):
                add(
                    "warning",
                    "AI_FILLER",
                    lineno,
                    f"检测到 AI 套话/垫话：{pat.pattern}",
                    "删除寒暄或套话，第一句直接给结论或核心事实。",
                )
                break

        cleaned_for_ids = _prose_without_markup(line)
        id_match = BARE_ID_PAIR_RE.search(cleaned_for_ids)
        if id_match:
            add(
                "warning",
                "BARE_ID_CLUSTER",
                lineno,
                f"出现连续裸编号 `{id_match.group(0).strip()}`，缺少中文业务含义",
                "为编号就近补充业务短名，例如 `R3（终身限一次）`。",
            )

        if TABLE_ROW_RE.match(line):
            flush_para()
            flush_list()
            if details_depth == 0 and not TABLE_SEP_RE.match(line) and not in_table:
                cols = len(_split_table_cells(line))
                if cols >= max_table_cols + 2:
                    add(
                        "error",
                        "WIDE_TABLE",
                        lineno,
                        f"表格过宽（{cols} 列，硬上限 {max_table_cols + 1} 列）",
                        "精简至 ≤ 5 列做索引，其余字段拆入卡片或 <details> 折叠区。",
                    )
                elif cols == max_table_cols + 1:
                    add(
                        "warning",
                        "WIDE_TABLE",
                        lineno,
                        f"表格偏宽（{cols} 列，建议 ≤ {max_table_cols} 列）",
                        "尽量控制在 5 列以内，避免窄屏折行。",
                    )
            in_table = True
            continue
        in_table = False

        if details_depth > 0:
            continue

        if HEADING_RE.match(line) or stripped.startswith(">") or stripped in ("---", "***", "___"):
            flush_para()
            flush_list()
            continue

        if LIST_ITEM_RE.match(line):
            flush_para()
            if list_count == 0:
                list_start = lineno
            list_count += 1
        else:
            flush_list()
            if para_lines == 0:
                para_start = lineno
            para_lines += 1
            para_chars += _visible_text_len(line)

        if len(BOLD_SPAN_RE.findall(cleaned_for_ids)) >= 4:
            add(
                "warning",
                "EXCESSIVE_BOLD",
                lineno,
                "单行加粗过多（≥ 4 处），导致视觉锚点失效",
                "每段只加粗 1～2 个最关键的词。",
            )

        for seg in CN_SENTENCE_SPLIT_RE.split(cleaned_for_ids):
            seg_clean = seg.strip()
            if len(CN_CHAR_RE.findall(seg_clean)) >= 15 and len(seg_clean) > max_sentence_len:
                add(
                    "warning",
                    "LONG_CN_SENTENCE",
                    lineno,
                    f"中文长句过长（{len(seg_clean)} 字，建议 ≤ {max_sentence_len} 字）",
                    "按“已知 → 新知”拆成短句，避免句中嵌套长条件或长括号。",
                )
                break

    flush_para()
    flush_list()

    if require_decision_header or visible_non_code_lines > 80:
        header_text = "\n".join(first_window_lines)
        if not DECISION_HEADER_RE.search(header_text):
            add(
                "warning",
                "MISSING_DECISION_HEADER",
                offset + 1,
                "长文档前 25 行缺少“结论/摘要/决策”入口",
                "在顶部增加 30 秒决策头（核心结论 / 风险与异常 / 待拍板 / 明细链接）。",
            )

    severity_rank = {"error": 0, "warning": 1}
    findings.sort(key=lambda item: (severity_rank.get(item["severity"], 9), item["line"]))
    return findings


def _collect_files(paths: List[str]) -> Tuple[List[Path], List[str]]:
    files: List[Path] = []
    missing: List[str] = []
    for raw in paths:
        p = Path(raw)
        if p.is_file():
            files.append(p)
        elif p.is_dir():
            files.extend(sorted(p.rglob("*.md")))
        else:
            missing.append(raw)
    return files, missing


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="检查 Markdown 文档的人类可读性。")
    parser.add_argument("paths", nargs="+", help="要检查的 Markdown 文件或目录")
    parser.add_argument("--strict", action="store_true", help="将 warning 也视为失败（退出码 1）")
    parser.add_argument("--json", action="store_true", help="输出结构化 JSON")
    parser.add_argument("--require-decision-header", action="store_true", help="强制要求顶部决策头")
    parser.add_argument("--max-table-cols", type=int, default=5, help="表格建议最大列数（默认 5）")
    parser.add_argument("--max-para-lines", type=int, default=5, help="连续段落最大行数（默认 5）")
    parser.add_argument("--max-list-items", type=int, default=7, help="未分组列表最大连续条数（默认 7）")
    parser.add_argument("--max-sentence-len", type=int, default=65, help="中文单句最大长度（默认 65）")
    args = parser.parse_args(argv)

    files, missing = _collect_files(args.paths)
    if missing or not files:
        payload = {"status": "ERROR", "missing": missing, "files_checked": 0}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"FAIL: 无效路径或未找到 Markdown 文件: {', '.join(missing or args.paths)}", file=sys.stderr)
        return 2

    all_findings: List[Dict[str, Any]] = []
    for file_path in files:
        content = file_path.read_text(encoding="utf-8-sig")
        all_findings.extend(
            lint_text(
                content,
                str(file_path),
                max_table_cols=args.max_table_cols,
                max_para_lines=args.max_para_lines,
                max_list_items=args.max_list_items,
                max_sentence_len=args.max_sentence_len,
                require_decision_header=args.require_decision_header,
            )
        )

    errors = sum(1 for f in all_findings if f["severity"] == "error")
    warnings = sum(1 for f in all_findings if f["severity"] == "warning")
    status = "FAIL" if (errors > 0 or (args.strict and warnings > 0)) else ("WARN" if warnings > 0 else "PASS")

    if args.json:
        print(
            json.dumps(
                {
                    "status": status,
                    "files_checked": len(files),
                    "error_count": errors,
                    "warning_count": warnings,
                    "findings": all_findings,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"{status}: 检查 {len(files)} 个文件 — {errors} error, {warnings} warning")
        for f in all_findings:
            tag = "ERR " if f["severity"] == "error" else "WARN"
            print(f"  [{tag}] {f['file']}:{f['line']} ({f['rule']}) {f['message']}")
            print(f"         建议：{f['hint']}")

    return 1 if (errors > 0 or (args.strict and warnings > 0)) else 0


if __name__ == "__main__":
    sys.exit(main())
