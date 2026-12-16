"""Generate Shields.io badge JSON, local SVG badges, and Markdown tables from cloc output."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any, Mapping, Sequence
from xml.sax.saxutils import escape as xml_escape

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
BADGE_LABEL_BG = "#1e293b"
BADGE_LABEL_TEXT = "#f8fafc"
DARK_INK = "#090d16"
LIGHT_INK = "#ffffff"
HEX_COLOR_PATTERN = re.compile(r"^#?([0-9a-fA-F]{6})$")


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


def validate_hex_color(color: str) -> str:
    match = HEX_COLOR_PATTERN.match(color.strip())
    if not match:
        raise ValueError(f"Invalid hex color: {color!r} (expected #RRGGBB)")
    return f"#{match.group(1).lower()}"


def _relative_luminance(hex_color: str) -> float:
    normalized = validate_hex_color(hex_color)[1:]
    channels = [int(normalized[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]

    def linearize(channel: float) -> float:
        return channel / 12.92 if channel <= 0.03928 else ((channel + 0.055) / 1.055) ** 2.4

    r, g, b = (linearize(c) for c in channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast_ratio(lum_a: float, lum_b: float) -> float:
    lighter = max(lum_a, lum_b)
    darker = min(lum_a, lum_b)
    return (lighter + 0.05) / (darker + 0.05)


def pick_contrast_text_color(hex_color: str) -> str:
    bg_lum = _relative_luminance(hex_color)
    dark_ratio = _contrast_ratio(bg_lum, _relative_luminance(DARK_INK))
    light_ratio = _contrast_ratio(bg_lum, _relative_luminance(LIGHT_INK))
    return DARK_INK if dark_ratio >= light_ratio else LIGHT_INK


def _estimate_text_width(text: str) -> int:
    width = 0.0
    for ch in text:
        if ch in "ilI1.,|:;'! ":
            width += 4.2
        elif ch in "mwMW@":
            width += 8.6
        elif ch.isupper():
            width += 7.2
        else:
            width += 6.4
    return int(round(width)) + 16


def render_svg_badge(
    label: str,
    message: str,
    accent_color: str = f"#{BADGE_COLOR_SKY_BLUE}",
) -> str:
    accent = validate_hex_color(accent_color)
    value_text_color = pick_contrast_text_color(accent)

    left_width = max(56, _estimate_text_width(label))
    right_width = max(48, _estimate_text_width(message))
    total_width = left_width + right_width
    left_center = left_width / 2
    right_center = left_width + (right_width / 2)

    aria = xml_escape(f"{label}: {message}", {'"': "&quot;"})
    title_text = xml_escape(f"{label}: {message}")
    safe_label = xml_escape(label)
    safe_message = xml_escape(message)

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_width}" height="20" '
        f'viewBox="0 0 {total_width} 20" role="img" aria-label="{aria}">\n'
        f"  <title>{title_text}</title>\n"
        f'  <rect width="{left_width}" height="20" fill="{BADGE_LABEL_BG}"/>\n'
        f'  <rect x="{left_width}" width="{right_width}" height="20" fill="{accent}"/>\n'
        f'  <rect width="{total_width}" height="20" fill="none" stroke="#ffffff" stroke-opacity="0.12"/>\n'
        f'  <g text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" '
        f'text-rendering="geometricPrecision" font-size="11">\n'
        f'    <text x="{left_center:.1f}" y="14" fill="{BADGE_LABEL_TEXT}">{safe_label}</text>\n'
        f'    <text x="{right_center:.1f}" y="14" font-weight="700" fill="{value_text_color}">'
        f"{safe_message}</text>\n"
        f"  </g>\n"
        f"</svg>\n"
    )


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


def _render_language_table_lines(summary: CodeStatsSummary) -> list[str]:
    lines: list[str] = [
        "| Language | Share | Lines of Code |",
        "| :--- | :--- | ---: |",
    ]
    for row in summary.rows:
        share = (row.lines / summary.total_lines) if summary.total_lines > 0 else 0.0
        bar = render_progress_bar(share)
        lines.append(f"| {row.language} | `{bar}` {share * 100:.1f}% | {row.lines:,} |")

    total_share = "100%" if summary.total_lines > 0 else "0%"
    lines.append(f"| **Total** | **{total_share}** | **{summary.total_lines:,}** |")
    return lines


def render_markdown_section(
    summary: CodeStatsSummary,
    badge_url: str,
    updated_date: str,
) -> str:
    repo_noun = "repository" if summary.repo_count == 1 else "repositories"
    header = [
        f"![Lines of Code]({badge_url})",
        "",
        (
            f"Automated weekly `cloc` scan across **{summary.repo_count}** "
            f"public & private {repo_noun} · Last updated `{updated_date}`"
        ),
        "",
    ]
    return "\n".join(header + _render_language_table_lines(summary))


def render_repo_markdown_section(
    summary: CodeStatsSummary,
    updated_date: str,
) -> str:
    header = [
        (
            "Automated weekly `cloc` breakdown of this repository's default branch · "
            f"Last updated `{updated_date}`"
        ),
        "",
    ]
    return "\n".join(header + _render_language_table_lines(summary))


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


def _load_cloc_summary(
    cloc_path: Path,
    repo_count: int,
    max_languages: int,
) -> CodeStatsSummary:
    raw_report = json.loads(cloc_path.read_text(encoding="utf-8"))
    if not isinstance(raw_report, Mapping):
        raise ValueError("cloc JSON root must be an object")
    return parse_cloc_report(
        raw_report,
        repo_count=repo_count,
        max_languages=max_languages,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Update profile or repository README language tables and LOC badges."
    )
    parser.add_argument("--mode", choices=("profile", "repo"), default="profile")
    parser.add_argument("--cloc-json", type=Path)
    parser.add_argument("--readme", type=Path)
    parser.add_argument("--badge-json", type=Path)
    parser.add_argument("--svg-badge", type=Path)
    parser.add_argument("--repo-count", type=int)
    parser.add_argument("--badge-url")
    parser.add_argument("--accent-color", default=f"#{BADGE_COLOR_SKY_BLUE}")
    parser.add_argument("--label", default="Lines of Code")
    parser.add_argument("--seed-message")
    parser.add_argument("--max-languages", type=int, default=8)
    parser.add_argument(
        "--updated-date",
        default=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    )
    args = parser.parse_args(argv)

    if args.mode == "profile":
        missing = [
            flag
            for flag, value in (
                ("--cloc-json", args.cloc_json),
                ("--readme", args.readme),
                ("--badge-json", args.badge_json),
                ("--repo-count", args.repo_count),
                ("--badge-url", args.badge_url),
            )
            if value is None
        ]
        if missing:
            parser.error(f"profile mode requires: {', '.join(missing)}")

        assert args.cloc_json is not None
        assert args.readme is not None
        assert args.badge_json is not None
        assert args.repo_count is not None
        assert args.badge_url is not None

        summary = _load_cloc_summary(
            args.cloc_json,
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

    # Single-repository private-safe SVG badge + optional README table mode
    if args.svg_badge is None:
        parser.error("repo mode requires --svg-badge")

    if args.seed_message is not None:
        svg_text = render_svg_badge(
            label=args.label,
            message=args.seed_message,
            accent_color=args.accent_color,
        )
        args.svg_badge.parent.mkdir(parents=True, exist_ok=True)
        args.svg_badge.write_text(svg_text, encoding="utf-8")
        return 0

    if args.cloc_json is None:
        parser.error("repo mode requires --cloc-json (or --seed-message)")

    summary = _load_cloc_summary(
        args.cloc_json,
        repo_count=1,
        max_languages=args.max_languages,
    )

    svg_text = render_svg_badge(
        label=args.label,
        message=f"{summary.total_lines:,}",
        accent_color=args.accent_color,
    )
    args.svg_badge.parent.mkdir(parents=True, exist_ok=True)
    args.svg_badge.write_text(svg_text, encoding="utf-8")

    if args.readme is not None:
        readme_text = args.readme.read_text(encoding="utf-8")
        rendered = render_repo_markdown_section(
            summary=summary,
            updated_date=args.updated_date,
        )
        updated_readme = inject_readme_section(readme_text, rendered)
        if updated_readme != readme_text:
            args.readme.write_text(updated_readme, encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
