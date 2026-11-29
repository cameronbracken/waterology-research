#!/usr/bin/env python3
"""Verify a Markdown report bundle against the `reports` skill structural rules.

Checks:
1. Sequential Figure numbering (`**Figure 1:**` .. `**Figure N:**`) and existence of all linked image files.
2. Sequential Table numbering (`**Table 1:**` .. `**Table N:**`) and 1-to-1 pairing (`N_figures == N_tables`).
3. Every Table is wrapped in a collapsed-by-default `<details>` block (no `open` attribute) with a
   `<summary><strong>Table k: ...</strong></summary>` header and no raw `$` LaTeX inside `<summary>`.
4. Bundle `README.md` exists (when primary report is not `README.md`), provides a concise overview and
   file index rather than a verbatim duplicate of `<TOPIC>_REPORT.md`, links to the primary report, and
   has valid relative links. Pass `--write-readme` to scaffold a starter overview/index `README.md`.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys

FIGURE_SUFFIXES = {".png", ".svg", ".pdf", ".jpg", ".jpeg", ".webp"}
DATA_SUFFIXES = {".json", ".yaml", ".yml", ".csv", ".tsv", ".parquet"}


def _extract_report_summary(md_path: pathlib.Path, report_text: str) -> tuple[str, list[str], str]:
    """Extract title, compact header metadata lines, and first narrative paragraph."""
    lines = report_text.splitlines()
    title = md_path.stem.replace("_", " ")
    metadata: list[str] = []
    overview = ""

    title_idx = -1
    for idx, raw in enumerate(lines):
        stripped = raw.strip()
        if stripped.startswith("# "):
            title = stripped[2:].strip()
            title_idx = idx
            break

    # Collect compact **Key:** metadata lines immediately after the title
    for raw in lines[title_idx + 1 :]:
        stripped = raw.strip()
        if not stripped:
            if metadata:
                break
            continue
        if stripped.startswith("**") and ":**" in stripped:
            metadata.append(stripped.rstrip())
        else:
            break

    # Collect first narrative paragraph (skip headings, metadata, rules, images, HTML, tables)
    para_lines: list[str] = []
    in_code = False
    for raw in lines[title_idx + 1 :]:
        stripped = raw.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if not stripped:
            if para_lines:
                break
            continue
        if (
            stripped.startswith(("#", "---", "![", "<", "|", ">"))
            or (stripped.startswith("**") and ":**" in stripped)
            or re.match(r"^\*\*Figure\s+\d+:\*\*", stripped)
            or re.match(r"^\*\*Table\s+\d+:\*\*", stripped)
        ):
            if para_lines:
                break
            continue
        para_lines.append(stripped)

    if para_lines:
        overview = " ".join(para_lines)
    return title, metadata, overview


def _describe_file(path: pathlib.Path, primary_name: str) -> str:
    if path.name == primary_name:
        return "Primary Markdown report"
    suffix = path.suffix.lower()
    if suffix == ".md":
        return "Companion Markdown reference"
    if suffix in {".yaml", ".yml"}:
        return "Scalar summary metrics and run metadata (YAML)"
    if suffix == ".json":
        return "Machine-readable metrics and structured results (JSON)"
    if suffix == ".csv":
        return "Tabular dataset (CSV)"
    if suffix == ".tsv":
        return "Tabular dataset (TSV)"
    if suffix == ".parquet":
        return "Typed columnar dataset (Parquet)"
    if suffix in {".py", ".r"}:
        return "Reproducible analysis or plotting script"
    return "Supporting bundle artifact"


def build_readme_index(md_path: pathlib.Path, report_text: str) -> str:
    """Build a concise overview and file-index README.md for a report bundle."""
    report_dir = md_path.parent
    title, metadata, overview = _extract_report_summary(md_path, report_text)

    img_alts: dict[str, str] = {}
    for alt_text, rel_path in re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", report_text):
        img_alts[rel_path] = alt_text.strip()

    out: list[str] = [f"# {title}", ""]
    if metadata:
        out.extend(metadata)
        out.append("")

    out.append("## Overview")
    out.append("")
    if overview:
        out.append(overview)
    else:
        out.append(
            f"Standalone report bundle for [{md_path.name}]({md_path.name}) "
            "containing the primary Markdown report, underlying data files, and figures."
        )
    out.append("")
    out.append(f"Read the full report in [{md_path.name}]({md_path.name}).")
    out.append("")

    out.append("## Bundle Contents")
    out.append("")
    out.append("| File | Description |")
    out.append("| :--- | :--- |")
    out.append(f"| [{md_path.name}]({md_path.name}) | Primary Markdown report |")

    siblings = sorted(
        p
        for p in report_dir.iterdir()
        if p.is_file() and p.name not in {md_path.name, "README.md"} and not p.name.startswith(".")
    )
    for item in siblings:
        out.append(f"| [{item.name}]({item.name}) | {_describe_file(item, md_path.name)} |")

    data_dir = report_dir / "data"
    if data_dir.is_dir():
        data_files = sorted(
            p
            for p in data_dir.iterdir()
            if p.is_file() and p.suffix.lower() in DATA_SUFFIXES and not p.name.startswith(".")
        )
        for item in data_files:
            rel_data = f"data/{item.name}"
            out.append(f"| [{rel_data}]({rel_data}) | {_describe_file(item, md_path.name)} |")

    # Include any existing relative script links referenced in the report
    script_links: list[str] = []
    for _lbl, target in re.findall(r"(?<!!)\[([^\]]+)\]\(([^)]+)\)", report_text):
        clean_target = target.split("#", 1)[0]
        if (
            clean_target.startswith(("http://", "https://", "mailto:", "#"))
            or not clean_target
            or clean_target in script_links
        ):
            continue
        resolved = (report_dir / clean_target).resolve()
        if resolved.is_file() and resolved.suffix.lower() in {".py", ".r", ".sh"}:
            script_links.append(clean_target)

    for rel_script in script_links:
        name = pathlib.Path(rel_script).name
        out.append(f"| [{name}]({rel_script}) | Reproducible analysis or plotting script |")

    fig_dir = report_dir / "figures"
    if fig_dir.is_dir():
        fig_files = sorted(
            p
            for p in fig_dir.iterdir()
            if p.is_file() and p.suffix.lower() in FIGURE_SUFFIXES and not p.name.startswith(".")
        )
        if fig_files:
            out.append("")
            out.append("## Figures")
            out.append("")
            for fig in fig_files:
                rel_fig = f"figures/{fig.name}"
                desc = img_alts.get(rel_fig, fig.stem.replace("_", " "))
                out.append(f"- [{fig.name}]({rel_fig}): {desc}")

    out.append("")
    return "\n".join(out)


def verify_readme(readme_path: pathlib.Path, md_path: pathlib.Path, report_text: str) -> list[str]:
    """Validate that README.md is a concise overview/index rather than a verbatim copy."""
    errors: list[str] = []
    if not readme_path.exists() or readme_path.stat().st_size == 0:
        return [
            (
                "Missing bundle README.md "
                "(write a concise overview/index README.md or pass --write-readme)."
            )
        ]

    readme_text = readme_path.read_text(encoding="utf-8")
    if readme_text.strip() == report_text.strip():
        errors.append(
            f"README.md is a verbatim duplicate of {md_path.name}; "
            "write a concise overview and file index instead."
        )
        return errors

    if md_path.name not in readme_text:
        errors.append(f"README.md does not link to the primary report ({md_path.name}).")

    report_dir = md_path.parent
    for _label, target in re.findall(r"\[([^\]]*)\]\(([^)]+)\)", readme_text):
        clean_target = target.strip().split("#", 1)[0]
        if not clean_target or clean_target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        resolved = (report_dir / clean_target).resolve()
        if not resolved.exists():
            errors.append(
                f"Broken relative link in README.md: {target} (resolved: {resolved})"
            )

    return errors


def verify_report(md_path: pathlib.Path, write_readme: bool = False) -> int:
    if not md_path.exists():
        print(f"[FAIL] Report file does not exist: {md_path}", file=sys.stderr)
        return 1

    text = md_path.read_text(encoding="utf-8")
    report_dir = md_path.parent
    errors: list[str] = []

    # 1. Check embedded Markdown images ![Figure k: ...](path)
    img_matches = re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", text)
    for _alt_text, rel_path in img_matches:
        if rel_path.startswith(("http://", "https://")):
            continue
        img_file = (report_dir / rel_path).resolve()
        if not img_file.exists() or img_file.stat().st_size == 0:
            errors.append(f"Missing or empty figure image: {rel_path} (resolved: {img_file})")

    # 2. Check **Figure k:** captions
    fig_nums = [int(m) for m in re.findall(r"\*\*Figure\s+(\d+):\*\*", text)]
    expected_figs = list(range(1, len(fig_nums) + 1))
    if fig_nums != expected_figs:
        errors.append(
            f"Figure captions are not sequential 1..N: found {fig_nums}, expected {expected_figs}"
        )

    # 3. Check <details> blocks and **Table k:** captions
    details_open = re.findall(r"<details\s+open\b", text, flags=re.IGNORECASE)
    if details_open:
        errors.append(
            f"Found {len(details_open)} `<details open>` tag(s); tables must be collapsed by default."
        )

    summary_matches = re.findall(
        r"<summary>\s*<strong>Table\s+(\d+):([^<]*)</strong>\s*</summary>", text
    )
    summary_nums = [int(num) for num, _ in summary_matches]
    for num, s_txt in summary_matches:
        if "$" in s_txt:
            errors.append(f"Table {num} `<summary>` contains raw LaTeX `$`: {s_txt.strip()}")

    tbl_nums = [int(m) for m in re.findall(r"\*\*Table\s+(\d+):\*\*", text)]
    expected_tbls = list(range(1, len(tbl_nums) + 1))
    if tbl_nums != expected_tbls:
        errors.append(
            f"Table captions are not sequential 1..N: found {tbl_nums}, expected {expected_tbls}"
        )
    if summary_nums != expected_tbls:
        errors.append(
            f"Collapsible `<summary><strong>Table k:...</strong></summary>` headers ({summary_nums}) "
            f"do not match Table captions ({expected_tbls})"
        )

    # 4. Check 1-to-1 pairing between Figures and Tables
    if len(fig_nums) != len(tbl_nums):
        errors.append(
            f"Figure/Table count mismatch: found {len(fig_nums)} figures and {len(tbl_nums)} tables "
            "(every table must be paired 1-to-1 with a figure)."
        )

    # 5. Scaffold (if requested) and validate bundle README.md overview/index
    if md_path.name != "README.md":
        readme_path = report_dir / "README.md"
        if write_readme and not errors:
            readme_path.write_text(build_readme_index(md_path, text), encoding="utf-8")
            print(f"[OK] Wrote overview index {readme_path.name} for {md_path.name}")
        errors.extend(verify_readme(readme_path, md_path, text))

    if errors:
        print(
            f"[FAIL] {md_path.name} failed verification with {len(errors)} issue(s):",
            file=sys.stderr,
        )
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"[PASS] {md_path.name}: {len(fig_nums)} figures, {len(tbl_nums)} collapsible tables, "
        f"and bundle README.md verified."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify a Markdown report bundle.")
    parser.add_argument("report_md", type=pathlib.Path, help="Path to the Markdown report file.")
    parser.add_argument(
        "--write-readme",
        action="store_true",
        help="Scaffold or refresh a concise overview/index README.md in the same directory.",
    )
    args = parser.parse_args()
    return verify_report(args.report_md, write_readme=args.write_readme)


if __name__ == "__main__":
    raise SystemExit(main())
