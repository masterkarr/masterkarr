"""Generate Shields.io badge JSON and Markdown language breakdown from cloc output."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any, Mapping, Sequence

START_MARKER = "<!-- CODE STATS START -->"
END_MARKER = "<!-- CODE STATS END -->"

LANGUAGE_ALIASES: Mapping[str, str] = {
    "HCL": "Terraform (HCL)",
    "Bourne Shell": "Shell",
    "Bourne Again Shell": "Shell",
    "Korn Shell": "Shell",
    "zsh": "Shell",
}

BADGE_COLOR_SKY_BLUE = "38bdf8"


@dataclass(frozen=True)
class LanguageRow:
    language: str
    lines: int


@dataclass(frozen=True)
class CodeStatsSummary:
    total_lines: int
    repo_count: int
    rows: tuple[LanguageRow, ...]


def normalize_language(raw_name: str) -> str:
    cleaned = raw_name.strip()
    return LANGUAGE_ALIASES.get(cleaned, cleaned)


def parse_cloc_report(
    report: Mapping[str, Any],
    repo_count: int = 0,
    max_languages: int = 8,
) -> CodeStatsSummary:
    if repo_count < 0:
        raise ValueError("repo_count must be non-negative")
    if max_languages < 1:
        raise ValueError("max_languages must be at least 1")

    sum_entry = report.get("SUM")
    if not isinstance(sum_entry, Mapping):
        raise ValueError("cloc report is missing SUM object")

    total_lines = sum_entry.get("code")
    if isinstance(total_lines, bool) or not isinstance(total_lines, int) or total_lines < 0:
        raise ValueError("cloc report has invalid SUM.code total")

    merged: dict[str, int] = {}
    for raw_name, counts in report.items():
        if raw_name in {"header", "SUM"}:
            continue
        if not isinstance(counts, Mapping):
            raise ValueError(f"Invalid cloc counts object for {raw_name}")
        code = counts.get("code")
        if isinstance(code, bool) or not isinstance(code, int) or code < 0:
            raise ValueError(f"Invalid cloc code count for {raw_name}")
        if code == 0:
            continue
        canonical = normalize_language(raw_name)
        merged[canonical] = merged.get(canonical, 0) + code

    if sum(merged.values()) != total_lines:
        raise ValueError("Language counts do not match cloc SUM.code total")

    ordered = sorted(merged.items(), key=lambda item: (-item[1], item[0]))
    top_rows = [LanguageRow(language=name, lines=lines) for name, lines in ordered[:max_languages]]
    overflow_lines = sum(lines for _, lines in ordered[max_languages:])
    if overflow_lines > 0:
        top_rows.append(LanguageRow(language="Others", lines=overflow_lines))

    return CodeStatsSummary(
        total_lines=total_lines,
        repo_count=repo_count,
        rows=tuple(top_rows),
    )


def build_shields_badge(total_lines: int) -> dict[str, Any]:
    if total_lines < 0:
        raise ValueError("total_lines must be non-negative")
    return {
        "schemaVersion": 1,
        "label": "Lines of Code",
        "message": f"{total_lines:,}",
        "color": BADGE_COLOR_SKY_BLUE,
        "namedLogo": "github",
        "logoColor": "ffffff",
    }


def render_progress_bar(share: float, width: int = 12) -> str:
    clamped = min(max(share, 0.0), 1.0)
    if clamped == 0.0:
        filled = 0
    else:
        filled = max(1, round(clamped * width))
    return ("█" * filled) + ("░" * (width - filled))


def render_markdown_section(
    summary: CodeStatsSummary,
    badge_url: str,
    updated_date: str,
) -> str:
    repo_noun = "repository" if summary.repo_count == 1 else "repositories"
    lines: list[str] = [
        f"![Lines of Code]({badge_url})",
        "",
        (
            f"Automated weekly `cloc` scan across **{summary.repo_count}** "
            f"public & private {repo_noun} · Last updated `{updated_date}`"
        ),
        "",
        "| Language | Share | Lines of Code |",
        "| :--- | :--- | ---: |",
    ]

    for row in summary.rows:
        share = (row.lines / summary.total_lines) if summary.total_lines > 0 else 0.0
        bar = render_progress_bar(share)
        lines.append(f"| {row.language} | `{bar}` {share * 100:.1f}% | {row.lines:,} |")

    total_share = "100%" if summary.total_lines > 0 else "0%"
    lines.append(f"| **Total** | **{total_share}** | **{summary.total_lines:,}** |")
    return "\n".join(lines)


def inject_readme_section(readme_text: str, rendered_block: str) -> str:
    start_pattern = re.compile(rf"^{re.escape(START_MARKER)}\r?$", re.MULTILINE)
    end_pattern = re.compile(rf"^{re.escape(END_MARKER)}\r?$", re.MULTILINE)

    starts = list(start_pattern.finditer(readme_text))
    ends = list(end_pattern.finditer(readme_text))

    if len(starts) != 1 or len(ends) != 1 or starts[0].end() >= ends[0].start():
        raise ValueError(
            f"README must contain exactly one ordered {START_MARKER} / {END_MARKER} pair"
        )

    return (
        readme_text[: starts[0].end()]
        + "\n"
        + rendered_block
        + "\n"
        + readme_text[ends[0].start() :]
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Update profile README language table and Shields.io LOC badge JSON."
    )
    parser.add_argument("--cloc-json", required=True, type=Path)
    parser.add_argument("--readme", required=True, type=Path)
    parser.add_argument("--badge-json", required=True, type=Path)
    parser.add_argument("--repo-count", required=True, type=int)
    parser.add_argument("--badge-url", required=True)
    parser.add_argument("--max-languages", type=int, default=8)
    parser.add_argument(
        "--updated-date",
        default=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    )
    args = parser.parse_args(argv)

    raw_report = json.loads(args.cloc_json.read_text(encoding="utf-8"))
    if not isinstance(raw_report, Mapping):
        raise ValueError("cloc JSON root must be an object")

    summary = parse_cloc_report(
        raw_report,
        repo_count=args.repo_count,
        max_languages=args.max_languages,
    )

    badge_payload = build_shields_badge(summary.total_lines)
    args.badge_json.parent.mkdir(parents=True, exist_ok=True)
    args.badge_json.write_text(
        json.dumps(badge_payload, indent=2) + "\n",
        encoding="utf-8",
    )

    readme_text = args.readme.read_text(encoding="utf-8")
    rendered = render_markdown_section(
        summary=summary,
        badge_url=args.badge_url,
        updated_date=args.updated_date,
    )
    updated_readme = inject_readme_section(readme_text, rendered)
    if updated_readme != readme_text:
        args.readme.write_text(updated_readme, encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
