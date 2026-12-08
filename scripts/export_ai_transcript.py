#!/usr/bin/env python3
"""Compile BUS216F AI attribution artifacts, prompts, logs, and session transcripts.

Reads:
- docs/briefs/*.md (exact orchestrator task prompts)
- docs/ai-log/*.md (per-agent attribution logs & timestamps)
- docs/REVIEW-*.md (independent adversarial code reviews)
- docs/ideation/*.md & docs/ideation-v2/*.md (indexed in summary table)
- Any project Claude Code / Antigravity JSONL session logs found locally or passed via --jsonl

Outputs:
- docs/AI-TRANSCRIPT-APPENDIX.md (redacted, student-auditable submission appendix)
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Iterable

SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"AIza[0-9A-Za-z_\-]{20,}"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_\-]{16,}"), "[REDACTED_API_KEY]"),
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]{12,}"), r"\1[REDACTED_TOKEN]"),
    (re.compile(r"\bhf_[A-Za-z0-9]{16,}"), "[REDACTED_HF_TOKEN]"),
    (re.compile(r"\bgh[po]_[A-Za-z0-9]{16,}"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
)


def redact_secrets(text: str) -> str:
    """Mask API keys or bearer tokens if present in logs or prompts."""
    cleaned = text
    for pattern, repl in SECRET_PATTERNS:
        cleaned = pattern.sub(repl, cleaned)
    return cleaned


def _discover_jsonl_candidates(repo_root: Path, extra_paths: Iterable[str]) -> list[Path]:
    """Locate project JSONL transcripts safely, skipping absent paths."""
    candidates: list[Path] = []
    slug = "-" + str(repo_root.resolve()).lstrip("/").replace("/", "-")
    search_dirs = [
        Path.home() / ".claude" / "projects" / slug,
    ]
    for d in search_dirs:
        if d.is_dir():
            candidates.extend(sorted(d.glob("*.jsonl")))
    for raw in extra_paths:
        p = Path(raw).expanduser()
        if p.is_file():
            candidates.append(p)

    seen: set[Path] = set()
    unique: list[Path] = []
    for p in candidates:
        resolved = p.resolve()
        if resolved not in seen and resolved.is_file():
            seen.add(resolved)
            unique.append(resolved)
    return unique


def _extract_claude_turns(jsonl_path: Path, max_text_chars: int = 1800) -> tuple[dict[str, object], list[str]]:
    """Extract compact readable user/assistant turns from a Claude Code JSONL log."""
    models: dict[str, int] = {}
    user_count = 0
    assistant_count = 0
    rendered_turns: list[str] = []

    with jsonl_path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue

            entry_type = obj.get("type")
            if entry_type not in {"user", "assistant"}:
                continue

            msg = obj.get("message")
            if not isinstance(msg, dict):
                continue

            ts = str(obj.get("timestamp") or "")[:19]
            if entry_type == "user":
                user_count += 1
            else:
                assistant_count += 1
                model_name = msg.get("model")
                if isinstance(model_name, str) and model_name:
                    models[model_name] = models.get(model_name, 0) + 1

            content = msg.get("content")
            parts_out: list[str] = []
            if isinstance(content, str):
                snippet = redact_secrets(content.strip())
                if snippet:
                    if len(snippet) > max_text_chars:
                        snippet = snippet[:max_text_chars] + f"\n... [truncated {len(snippet) - max_text_chars} chars]"
                    parts_out.append(snippet)
            elif isinstance(content, list):
                for block in content:
                    if not isinstance(block, dict):
                        continue
                    btype = block.get("type")
                    if btype == "text":
                        txt = redact_secrets(str(block.get("text") or "").strip())
                        if txt:
                            if len(txt) > max_text_chars:
                                txt = txt[:max_text_chars] + f"\n... [truncated {len(txt) - max_text_chars} chars]"
                            parts_out.append(txt)
                    elif btype == "tool_use":
                        tname = block.get("name", "tool")
                        inp = block.get("input") or {}
                        target = ""
                        if isinstance(inp, dict):
                            for key in ("file_path", "path", "command", "pattern"):
                                if key in inp:
                                    val = redact_secrets(str(inp[key]))
                                    target = f" ({val[:110]})"
                                    break
                        parts_out.append(f"`[tool_use: {tname}{target}]`")
                    elif btype == "tool_result":
                        raw_res = block.get("content")
                        res_len = len(str(raw_res or ""))
                        parts_out.append(f"`[tool_result: {res_len} chars]`")

            if parts_out:
                role_label = "USER" if entry_type == "user" else "ASSISTANT"
                header = f"#### Turn · `{role_label}`" + (f" ({ts})" if ts else "")
                rendered_turns.append(header + "\n\n" + "\n\n".join(parts_out))

    meta = {
        "file": jsonl_path.name,
        "size_bytes": jsonl_path.stat().st_size,
        "user_turns": user_count,
        "assistant_turns": assistant_count,
        "models": models,
    }
    return meta, rendered_turns


def _read_markdown_dir(directory: Path) -> list[tuple[str, str]]:
    """Read sorted *.md files from a directory cleanly."""
    if not directory.is_dir():
        return []
    out: list[tuple[str, str]] = []
    for path in sorted(directory.glob("*.md")):
        out.append((path.name, redact_secrets(path.read_text(encoding="utf-8", errors="replace").strip())))
    return out


def _extract_existing_section5(out_path: Path) -> str | None:
    """Preserve previously exported Section 5 session transcripts if JSONL files live on another host."""
    if not out_path.is_file():
        return None
    text = out_path.read_text(encoding="utf-8", errors="replace")
    marker = "## Section 5 · Raw Session JSONL Transcripts (Filtered & Redacted)"
    idx = text.find(marker)
    if idx == -1:
        return None
    body = text[idx + len(marker) :].strip()
    if "### Session Log:" not in body:
        return None
    return redact_secrets(body)


def build_appendix(repo_root: Path, extra_jsonl: Iterable[str], existing_section5: str | None = None) -> str:
    """Assemble the complete Markdown AI transcript appendix."""
    briefs = _read_markdown_dir(repo_root / "docs" / "briefs")
    logs = _read_markdown_dir(repo_root / "docs" / "ai-log")
    reviews = [
        (p.name, redact_secrets(p.read_text(encoding="utf-8", errors="replace").strip()))
        for p in sorted((repo_root / "docs").glob("REVIEW-*.md"))
    ]
    ideation_v1 = sorted((repo_root / "docs" / "ideation").glob("*.md")) if (repo_root / "docs" / "ideation").is_dir() else []
    ideation_v2 = sorted((repo_root / "docs" / "ideation-v2").glob("*.md")) if (repo_root / "docs" / "ideation-v2").is_dir() else []
    jsonl_files = _discover_jsonl_candidates(repo_root, extra_jsonl)

    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    preserved_count = len(re.findall(r"^### Session Log:", existing_section5 or "", flags=re.MULTILINE)) if not jsonl_files else 0
    total_jsonl_count = len(jsonl_files) + preserved_count
    lines: list[str] = [
        "# TokenWatt — BUS216F AI Prompt, Agent Log & Transcript Appendix",
        "",
        f"- **Generated:** `{generated_at}` by `scripts/export_ai_transcript.py`",
        f"- **Repository:** `{repo_root.name}`",
        "- **Compliance Purpose:** Complete AI tool/model/prompt/transcript record per BUS216F `Lec01` academic integrity policy.",
        "",
        "## Inventory Summary",
        "",
        f"- **Task Briefs (`docs/briefs/*.md`):** {len(briefs)} files",
        f"- **Agent Work Logs (`docs/ai-log/*.md`):** {len(logs)} files",
        f"- **Independent Code Reviews (`docs/REVIEW-*.md`):** {len(reviews)} files",
        f"- **Ideation Artifacts (`docs/ideation/` + `docs/ideation-v2/`):** {len(ideation_v1) + len(ideation_v2)} files (indexed below)",
        f"- **Parsed JSONL Session Transcripts:** {total_jsonl_count} file(s)",
        "",
        "---",
        "",
        "## Section 1 · Ideation & Design Deliberation Index",
        "",
        "| Phase | File |",
        "|---|---|",
    ]
    for p in ideation_v1:
        lines.append(f"| Ideation v1 | `docs/ideation/{p.name}` |")
    for p in ideation_v2:
        lines.append(f"| Ideation v2 | `docs/ideation-v2/{p.name}` |")

    lines.extend(["", "---", "", "## Section 2 · Orchestrator Prompts (`docs/briefs/*.md`)", ""])
    for name, content in briefs:
        lines.extend([f"### `{name}`", "", content, "", "---", ""])

    lines.extend(["## Section 3 · Agent Attribution Logs (`docs/ai-log/*.md`)", ""])
    for name, content in logs:
        lines.extend([f"### `{name}`", "", content, "", "---", ""])

    lines.extend(["## Section 4 · Independent Adversarial Reviews (`docs/REVIEW-*.md`)", ""])
    for name, content in reviews:
        lines.extend([f"### `{name}`", "", content, "", "---", ""])

    lines.extend(["## Section 5 · Raw Session JSONL Transcripts (Filtered & Redacted)", ""])
    if not jsonl_files and existing_section5:
        lines.append(existing_section5)
    elif not jsonl_files:
        lines.append(
            "_No local `.jsonl` session files discovered on this machine (pass `--jsonl <path>` if stored outside standard `~/.claude/projects/` paths). All prompts and agent logs above remain complete._"
        )
    else:
        for jp in jsonl_files:
            meta, turns = _extract_claude_turns(jp)
            lines.extend(
                [
                    f"### Session Log: `{meta['file']}`",
                    "",
                    f"- **Source Size:** `{meta['size_bytes']:,}` bytes",
                    f"- **Conversation Turns:** `{meta['user_turns']}` user, `{meta['assistant_turns']}` assistant",
                    f"- **Reported Models:** `{meta['models']}`",
                    "",
                ]
            )
            lines.extend([t + "\n" for t in turns])

    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export BUS216F AI prompts, agent logs, and session transcripts.")
    parser.add_argument(
        "--repo-root",
        default=str(Path(__file__).resolve().parent.parent),
        help="Path to the project repository root.",
    )
    parser.add_argument(
        "--output",
        default="docs/AI-TRANSCRIPT-APPENDIX.md",
        help="Output Markdown file path (relative to repo-root unless absolute).",
    )
    parser.add_argument(
        "--jsonl",
        action="append",
        default=[],
        help="Additional JSONL session log path to parse and append (can be repeated).",
    )
    args = parser.parse_args(argv)

    repo_root = Path(args.repo_root).resolve()
    out_path = Path(args.output)
    if not out_path.is_absolute():
        out_path = repo_root / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)

    existing_section5 = _extract_existing_section5(out_path)
    markdown = build_appendix(repo_root, args.jsonl, existing_section5=existing_section5)
    out_path.write_text(markdown, encoding="utf-8")
    print(f"Wrote {out_path} ({out_path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
