"""Unit tests for scripts/update_code_stats.py."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import update_code_stats as stats  # noqa: E402


class ParseClocReportTests(unittest.TestCase):
    def test_normalizes_and_merges_language_aliases_and_sorts_descending(self) -> None:
        raw_report = {
            "header": {"cloc_url": "github.com/AlDanial/cloc"},
            "TypeScript": {"nFiles": 120, "blank": 1000, "comment": 500, "code": 45000},
            "HCL": {"nFiles": 18, "blank": 120, "comment": 90, "code": 3200},
            "Bourne Shell": {"nFiles": 2, "blank": 10, "comment": 5, "code": 120},
            "Bourne Again Shell": {"nFiles": 3, "blank": 15, "comment": 8, "code": 180},
            "JavaScript": {"nFiles": 10, "blank": 50, "comment": 20, "code": 1500},
            "SUM": {"nFiles": 153, "blank": 1195, "comment": 623, "code": 50000},
        }

        summary = stats.parse_cloc_report(raw_report, repo_count=9, max_languages=8)

        self.assertEqual(summary.total_lines, 50000)
        self.assertEqual(summary.repo_count, 9)
        self.assertEqual(
            [(row.language, row.lines) for row in summary.rows],
            [
                ("TypeScript", 45000),
                ("Terraform (HCL)", 3200),
                ("JavaScript", 1500),
                ("Shell", 300),
            ],
        )

    def test_rolls_tail_languages_into_others_when_exceeding_max_languages(self) -> None:
        raw_report = {
            "TypeScript": {"code": 1000},
            "HCL": {"code": 400},
            "Python": {"code": 200},
            "CSS": {"code": 50},
            "HTML": {"code": 30},
            "SUM": {"code": 1680},
        }

        summary = stats.parse_cloc_report(raw_report, repo_count=4, max_languages=3)

        self.assertEqual(
            [(row.language, row.lines) for row in summary.rows],
            [
                ("TypeScript", 1000),
                ("Terraform (HCL)", 400),
                ("Python", 200),
                ("Others", 80),
            ],
        )

    def test_handles_zero_lines_gracefully(self) -> None:
        summary = stats.parse_cloc_report({"SUM": {"code": 0}}, repo_count=0)

        self.assertEqual(summary.total_lines, 0)
        self.assertEqual(summary.rows, ())

        rendered = stats.render_markdown_section(
            summary=summary,
            badge_url="https://img.shields.io/endpoint?url=https://example.com/loc-badge.json",
            updated_date="2026-12-16",
        )
        self.assertIn("**0**", rendered)
        self.assertIn("0%", rendered)

    def test_rejects_mismatched_or_invalid_cloc_totals(self) -> None:
        with self.assertRaises(ValueError):
            stats.parse_cloc_report({"TypeScript": {"code": 100}, "SUM": {"code": 999}})

        with self.assertRaises(ValueError):
            stats.parse_cloc_report({"SUM": {"code": -5}})

        with self.assertRaises(ValueError):
            stats.parse_cloc_report({"TypeScript": {"code": "bad"}, "SUM": {"code": 100}})


class RenderAndInjectTests(unittest.TestCase):
    def test_builds_valid_shields_endpoint_badge_schema(self) -> None:
        badge = stats.build_shields_badge(142318)

        self.assertEqual(badge["schemaVersion"], 1)
        self.assertEqual(badge["label"], "Lines of Code")
        self.assertEqual(badge["message"], "142,318")
        self.assertEqual(badge["color"], "38bdf8")
        self.assertEqual(badge["namedLogo"], "github")

    def test_render_progress_bar_shows_minimum_one_block_for_small_nonzero_share(self) -> None:
        self.assertEqual(stats.render_progress_bar(0.0), "░░░░░░░░░░░░")
        self.assertEqual(stats.render_progress_bar(0.01), "█░░░░░░░░░░░")
        self.assertEqual(stats.render_progress_bar(1.0), "████████████")

    def test_renders_markdown_table_with_badge_bars_and_zero_repo_names(self) -> None:
        summary = stats.parse_cloc_report(
            {
                "TypeScript": {"code": 90000},
                "HCL": {"code": 6000},
                "JavaScript": {"code": 4000},
                "SUM": {"code": 100000},
            },
            repo_count=9,
        )
        badge_url = (
            "https://img.shields.io/endpoint"
            "?url=https://raw.githubusercontent.com/masterkarr/masterkarr/main/output/loc-badge.json"
            "&style=flat-square"
        )

        section = stats.render_markdown_section(
            summary=summary,
            badge_url=badge_url,
            updated_date="2026-12-16",
        )

        self.assertIn(f"![Lines of Code]({badge_url})", section)
        self.assertIn("**9** public & private repositories", section)
        self.assertIn("| TypeScript | `███████████░` 90.0% | 90,000 |", section)
        self.assertIn("| Terraform (HCL) | `█░░░░░░░░░░░` 6.0% | 6,000 |", section)
        self.assertIn("| **Total** | **100%** | **100,000** |", section)
        self.assertIn("2026-12-16", section)

    def test_inject_readme_section_replaces_only_marked_block_idempotently(self) -> None:
        readme = (
            "# Title\n\n"
            "Intro paragraph.\n\n"
            "<!-- CODE STATS START -->\nold stats\n<!-- CODE STATS END -->\n\n"
            "Footer.\n"
        )
        block = "new stats"

        once = stats.inject_readme_section(readme, block)
        twice = stats.inject_readme_section(once, block)

        self.assertEqual(once, twice)
        self.assertIn("Intro paragraph.", once)
        self.assertIn("Footer.", once)
        self.assertNotIn("old stats", once)
        self.assertIn("<!-- CODE STATS START -->\nnew stats\n<!-- CODE STATS END -->", once)

    def test_inject_readme_section_handles_crlf_line_endings(self) -> None:
        readme = "# Title\r\n<!-- CODE STATS START -->\r\nold\r\n<!-- CODE STATS END -->\r\n"
        updated = stats.inject_readme_section(readme, "fresh")
        self.assertIn("fresh", updated)
        self.assertNotIn("old", updated)

    def test_inject_readme_section_rejects_missing_duplicate_or_inverted_markers(self) -> None:
        with self.assertRaises(ValueError):
            stats.inject_readme_section("# No markers", "body")

        with self.assertRaises(ValueError):
            stats.inject_readme_section(
                "<!-- CODE STATS END -->\n<!-- CODE STATS START -->", "body"
            )

        with self.assertRaises(ValueError):
            stats.inject_readme_section(
                "<!-- CODE STATS START -->\n<!-- CODE STATS END -->\n"
                "<!-- CODE STATS START -->\n<!-- CODE STATS END -->",
                "body",
            )

    def test_cli_end_to_end_updates_readme_and_writes_badge_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cloc_file = root / "cloc.json"
            readme_file = root / "README.md"
            badge_file = root / "output" / "loc-badge.json"

            cloc_file.write_text(
                json.dumps(
                    {
                        "TypeScript": {"code": 12000},
                        "HCL": {"code": 3000},
                        "SUM": {"code": 15000},
                    }
                ),
                encoding="utf-8",
            )
            readme_file.write_text(
                "# Joshua\n\n<!-- CODE STATS START -->\nplaceholder\n<!-- CODE STATS END -->\n",
                encoding="utf-8",
            )

            exit_code = stats.main(
                [
                    "--cloc-json",
                    str(cloc_file),
                    "--readme",
                    str(readme_file),
                    "--badge-json",
                    str(badge_file),
                    "--repo-count",
                    "9",
                    "--badge-url",
                    "https://img.shields.io/endpoint?url=https://example.com/loc-badge.json",
                    "--updated-date",
                    "2026-12-16",
                ]
            )

            self.assertEqual(exit_code, 0)
            badge_payload = json.loads(badge_file.read_text(encoding="utf-8"))
            self.assertEqual(badge_payload["message"], "15,000")
            updated_readme = readme_file.read_text(encoding="utf-8")
            self.assertIn("| TypeScript | `██████████░░` 80.0% | 12,000 |", updated_readme)
            self.assertIn("| Terraform (HCL) | `██░░░░░░░░░░` 20.0% | 3,000 |", updated_readme)


class RepoSvgBadgeAndModeTests(unittest.TestCase):
    def test_validate_hex_color_normalizes_and_rejects_invalid_values(self) -> None:
        self.assertEqual(stats.validate_hex_color("#38BDF8"), "#38bdf8")
        self.assertEqual(stats.validate_hex_color("e5a96d"), "#e5a96d")

        for bad in ("#fff", "red", "#12345g", "javascript:alert(1)"):
            with self.assertRaises(ValueError):
                stats.validate_hex_color(bad)

    def test_pick_contrast_text_color_selects_wcag_aaa_ink_for_brand_accents(self) -> None:
        # Bright Studio accents (Sky Blue, Gallery Gold, Emerald) require dark obsidian ink
        self.assertEqual(stats.pick_contrast_text_color("#38bdf8"), "#090d16")
        self.assertEqual(stats.pick_contrast_text_color("#e5a96d"), "#090d16")
        self.assertEqual(stats.pick_contrast_text_color("#10b981"), "#090d16")
        # Deep dark accents require white ink
        self.assertEqual(stats.pick_contrast_text_color("#1e3a8a"), "#ffffff")

    def test_render_svg_badge_produces_valid_xml_with_escaped_text_and_brand_color(self) -> None:
        import xml.etree.ElementTree as ET

        svg = stats.render_svg_badge(
            label="Lines & Code",
            message="62,410",
            accent_color="#e5a96d",
        )

        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertEqual(root.attrib["role"], "img")
        self.assertEqual(root.attrib["aria-label"], "Lines & Code: 62,410")
        self.assertIn("#e5a96d", svg)
        self.assertIn("#090d16", svg)
        self.assertIn("62,410", svg)
        self.assertIn("Lines &amp; Code", svg)

    def test_render_repo_markdown_section_renders_compact_single_repo_table(self) -> None:
        summary = stats.parse_cloc_report(
            {
                "TypeScript": {"code": 48000},
                "HCL": {"code": 2000},
                "SUM": {"code": 50000},
            },
            repo_count=1,
        )

        rendered = stats.render_repo_markdown_section(
            summary=summary,
            updated_date="2026-12-16",
        )

        self.assertNotIn("img.shields.io", rendered)
        self.assertIn("default branch", rendered)
        self.assertIn("| TypeScript | `████████████` 96.0% | 48,000 |", rendered)
        self.assertIn("| Terraform (HCL) | `█░░░░░░░░░░░` 4.0% | 2,000 |", rendered)
        self.assertIn("| **Total** | **100%** | **50,000** |", rendered)

    def test_cli_repo_mode_writes_local_svg_badge_and_updates_readme_table(self) -> None:
        import xml.etree.ElementTree as ET

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cloc_file = root / "cloc.json"
            readme_file = root / "README.md"
            svg_file = root / ".github" / "badges" / "loc-badge.svg"

            cloc_file.write_text(
                json.dumps(
                    {
                        "TypeScript": {"code": 40000},
                        "HCL": {"code": 10000},
                        "SUM": {"code": 50000},
                    }
                ),
                encoding="utf-8",
            )
            readme_file.write_text(
                "# Fine Art\n\n![Lines of Code](.github/badges/loc-badge.svg)\n\n"
                "<!-- CODE STATS START -->\nold\n<!-- CODE STATS END -->\n",
                encoding="utf-8",
            )

            exit_code = stats.main(
                [
                    "--mode",
                    "repo",
                    "--cloc-json",
                    str(cloc_file),
                    "--readme",
                    str(readme_file),
                    "--svg-badge",
                    str(svg_file),
                    "--accent-color",
                    "#e5a96d",
                    "--updated-date",
                    "2026-12-16",
                ]
            )

            self.assertEqual(exit_code, 0)
            svg_text = svg_file.read_text(encoding="utf-8")
            ET.fromstring(svg_text)
            self.assertIn("50,000", svg_text)
            self.assertIn("#e5a96d", svg_text)
            updated_readme = readme_file.read_text(encoding="utf-8")
            self.assertIn("| TypeScript | `██████████░░` 80.0% | 40,000 |", updated_readme)
            self.assertIn("| Terraform (HCL) | `██░░░░░░░░░░` 20.0% | 10,000 |", updated_readme)

    def test_cli_repo_mode_supports_seed_message_without_cloc_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            svg_file = Path(tmp) / "loc-badge.svg"
            exit_code = stats.main(
                [
                    "--mode",
                    "repo",
                    "--svg-badge",
                    str(svg_file),
                    "--accent-color",
                    "#10b981",
                    "--seed-message",
                    "pending first scan",
                ]
            )
            self.assertEqual(exit_code, 0)
            svg_text = svg_file.read_text(encoding="utf-8")
            self.assertIn("pending first scan", svg_text)
            self.assertIn("#10b981", svg_text)


if __name__ == "__main__":
    unittest.main()
