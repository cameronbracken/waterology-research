from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

from waterology.runtime.assets import AssetCatalog
from waterology.runtime.skills import load_skills

ROOT = Path(__file__).resolve().parents[2]
DIAGRAMS_SKILL = ROOT / "skills/diagrams/SKILL.md"
DIAGRAMS_STY = ROOT / "skills/diagrams/resources/flowchart-tikz.sty"
DIAGRAMS_CHECKER = ROOT / "skills/diagrams/scripts/check_tikz_svg.py"
REPORTS_SKILL = ROOT / "skills/reports/SKILL.md"
REPORTS_TEMPLATE = ROOT / "skills/reports/resources/report_template.md"
REPORTS_PLOT_TEMPLATE = ROOT / "skills/reports/resources/earth_tone_plot_template.R"
REPORTS_VERIFIER = ROOT / "skills/reports/scripts/verify_report_bundle.py"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_diagrams_skill_defaults_to_tikz_flowcharts_with_bundled_resources() -> None:
    text = DIAGRAMS_SKILL.read_text(encoding="utf-8")
    assert "TikZ" in text
    assert "resources/flowchart-tikz.sty" in text
    assert "scripts/check_tikz_svg.py" in text
    assert "references/integration-patterns.md" in text
    assert DIAGRAMS_STY.is_file()
    assert DIAGRAMS_CHECKER.is_file()


def test_reports_skill_defaults_to_markdown_bundle_with_bundled_resources() -> None:
    text = REPORTS_SKILL.read_text(encoding="utf-8")
    assert "reports/<topic>-<YYYY-MM-DD>/" in text
    assert "resources/report_template.md" in text
    assert "resources/earth_tone_plot_template.R" in text
    assert "scripts/verify_report_bundle.py" in text
    assert "README.md" in text
    assert "results.yaml" in text
    assert "data/*.csv" in text
    assert "data/*.parquet" in text
    assert "10,000" in text
    assert "safe_load" in text
    assert "Synchronized copy" not in text
    assert "--sync-readme" not in text
    assert REPORTS_TEMPLATE.is_file()
    assert REPORTS_PLOT_TEMPLATE.is_file()
    assert REPORTS_VERIFIER.is_file()
    plot_template_text = REPORTS_PLOT_TEMPLATE.read_text(encoding="utf-8")
    assert "library(yaml)" in plot_template_text
    assert "results.yaml" in plot_template_text


def test_verify_report_bundle_accepts_valid_bundle_and_writes_readme_index(tmp_path: Path) -> None:
    bundle_dir = tmp_path / "reports" / "demo-2026-11-08"
    fig_dir = bundle_dir / "figures"
    data_dir = bundle_dir / "data"
    fig_dir.mkdir(parents=True)
    data_dir.mkdir(parents=True)
    (fig_dir / "fig1_demo.png").write_bytes(b"\x89PNG\r\n\x1a\nvalid")
    (bundle_dir / "results.yaml").write_text("score: 0.95\n", encoding="utf-8")
    (data_dir / "summary.csv").write_text("method,score\nA,0.95\n", encoding="utf-8")
    (data_dir / "series.parquet").write_bytes(b"PAR1stubPAR1")

    report_md = bundle_dir / "DEMO_REPORT.md"
    report_md.write_text(
        "# Demo Report (`demo-2026-11-08`)\n\n"
        "**Date:** November 8, 2026  \n"
        "**Primary Engine:** DemoSim\n\n"
        "## 1. Executive Summary\n\n"
        "This benchmark evaluates Model A against baseline metrics across five basins.\n\n"
        "![Figure 1: Demo Figure](figures/fig1_demo.png)\n"
        "**Figure 1:** *(a) Panel A; (b) Panel B.*\n\n"
        "<details>\n"
        "<summary><strong>Table 1: Demo Table (Click to expand)</strong></summary>\n\n"
        "**Table 1:** *Demo caption.*\n\n"
        "| Method | Score |\n"
        "| :--- | :---: |\n"
        "| `A` | 0.95 |\n\n"
        "</details>\n",
        encoding="utf-8",
    )

    proc = subprocess.run(
        [sys.executable, str(REPORTS_VERIFIER), str(report_md), "--write-readme"],
        capture_output=True,
        check=False,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert "[PASS]" in proc.stdout
    readme = bundle_dir / "README.md"
    assert readme.is_file()
    readme_text = readme.read_text(encoding="utf-8")
    assert readme_text != report_md.read_text(encoding="utf-8")
    assert "[DEMO_REPORT.md](DEMO_REPORT.md)" in readme_text
    assert "[results.yaml](results.yaml)" in readme_text
    assert "[data/summary.csv](data/summary.csv)" in readme_text
    assert "[data/series.parquet](data/series.parquet)" in readme_text
    assert "figures/fig1_demo.png" in readme_text
    assert "This benchmark evaluates Model A" in readme_text

    # Re-running without --write-readme validates the existing overview README cleanly
    recheck = subprocess.run(
        [sys.executable, str(REPORTS_VERIFIER), str(report_md)],
        capture_output=True,
        check=False,
        text=True,
    )
    assert recheck.returncode == 0, recheck.stderr


def test_verify_report_bundle_rejects_missing_or_duplicate_readme(tmp_path: Path) -> None:
    bundle_dir = tmp_path / "reports" / "dup-2026-11-08"
    fig_dir = bundle_dir / "figures"
    fig_dir.mkdir(parents=True)
    (fig_dir / "fig1_demo.png").write_bytes(b"\x89PNG\r\n\x1a\nvalid")

    report_md = bundle_dir / "DUP_REPORT.md"
    report_text = (
        "# Dup Report\n\n"
        "![Figure 1: Demo Figure](figures/fig1_demo.png)\n"
        "**Figure 1:** *Panel A.*\n\n"
        "<details>\n"
        "<summary><strong>Table 1: Demo Table</strong></summary>\n\n"
        "**Table 1:** *Caption.*\n\n"
        "| Method | Score |\n"
        "| :--- | :---: |\n"
        "| `A` | 0.95 |\n\n"
        "</details>\n"
    )
    report_md.write_text(report_text, encoding="utf-8")

    # Missing README.md fails
    missing_proc = subprocess.run(
        [sys.executable, str(REPORTS_VERIFIER), str(report_md)],
        capture_output=True,
        check=False,
        text=True,
    )
    assert missing_proc.returncode == 1
    assert "Missing bundle README.md" in missing_proc.stderr

    # Verbatim duplicate README.md fails
    readme = bundle_dir / "README.md"
    readme.write_text(report_text, encoding="utf-8")
    dup_proc = subprocess.run(
        [sys.executable, str(REPORTS_VERIFIER), str(report_md)],
        capture_output=True,
        check=False,
        text=True,
    )
    assert dup_proc.returncode == 1
    assert "duplicate" in dup_proc.stderr.lower()

    # README.md with broken relative link or missing report link fails
    readme.write_text("# Overview\n\nSee [missing.json](missing.json).\n", encoding="utf-8")
    broken_proc = subprocess.run(
        [sys.executable, str(REPORTS_VERIFIER), str(report_md)],
        capture_output=True,
        check=False,
        text=True,
    )
    assert broken_proc.returncode == 1
    assert "DUP_REPORT.md" in broken_proc.stderr
    assert "missing.json" in broken_proc.stderr


def test_verify_report_bundle_rejects_unpaired_or_open_details(tmp_path: Path) -> None:
    bundle_dir = tmp_path / "reports" / "bad-2026-11-08"
    bundle_dir.mkdir(parents=True)
    report_md = bundle_dir / "BAD_REPORT.md"
    report_md.write_text(
        "# Bad Report\n\n"
        "**Figure 1:** *Caption without table.*\n\n"
        "<details open>\n"
        "<summary><strong>Table 2: Raw $x$ math</strong></summary>\n\n"
        "**Table 2:** *Mismatched table.*\n"
        "</details>\n",
        encoding="utf-8",
    )

    proc = subprocess.run(
        [sys.executable, str(REPORTS_VERIFIER), str(report_md)],
        capture_output=True,
        check=False,
        text=True,
    )
    assert proc.returncode == 1
    assert "`<details open>`" in proc.stderr
    assert "contains raw LaTeX `$`" in proc.stderr


def test_check_tikz_svg_detects_overlapping_nodes_and_accepts_separated_nodes() -> None:
    checker = _load_module("check_tikz_svg", DIAGRAMS_CHECKER)

    good_svg = (
        '<svg xmlns="http://www.w3.org/2000/svg">'
        '<path fill="var(--m-res-fill)" stroke="var(--m-res-stroke)" d="M 0 0 L 40 0 L 40 20 L 0 20 Z"/>'
        '<path fill="var(--m-reach-fill)" stroke="var(--m-reach-stroke)" d="M 80 0 L 120 0 L 120 20 L 80 20 Z"/>'
        '<path fill="none" stroke="var(--m-line)" d="M 40 10 L 80 10"/>'
        "</svg>"
    )
    checker.check_tikz_svg_overlaps(good_svg, context_label="good")

    bad_svg = (
        '<svg xmlns="http://www.w3.org/2000/svg">'
        '<path fill="var(--m-res-fill)" stroke="var(--m-res-stroke)" d="M 0 0 L 40 0 L 40 20 L 0 20 Z"/>'
        '<path fill="var(--m-reach-fill)" stroke="var(--m-reach-stroke)" d="M 20 0 L 60 0 L 60 20 L 20 20 Z"/>'
        "</svg>"
    )
    try:
        checker.check_tikz_svg_overlaps(bad_svg, context_label="bad")
    except RuntimeError as exc:
        assert "overlaps" in str(exc)
    else:
        raise AssertionError("Expected overlap check to fail")


def test_skill_catalog_keeps_canonical_diagrams_and_reports_names() -> None:
    skills = {skill.name: skill for skill in load_skills(AssetCatalog.discover())}
    assert "diagrams" in skills
    assert "reports" in skills
