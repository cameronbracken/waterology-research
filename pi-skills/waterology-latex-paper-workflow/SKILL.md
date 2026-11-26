---
name: waterology-latex-paper-workflow
description: >
  Set up and run a collaborative LaTeX manuscript workflow combining a standalone
  paper Git repository (optionally mounted as a submodule in an analysis repo),
  Overleaf GitHub sync, semantic line breaks, Git milestone tags, and a GitHub
  Action that builds clean and latexdiff PDFs to a permanent review link. Use
  when initializing a LaTeX paper repo, configuring automated diff PDFs for
  co-authors, or structuring revision rounds across Overleaf and local/agent edits.
---

<!-- Generated from skills/latex-paper-workflow/SKILL.md. Do not edit. -->

# LaTeX Paper Workflow (Git, Overleaf, and Tag-Based Diffs)

Use this workflow when authoring a LaTeX manuscript with collaborators who edit in Overleaf while you run local builds, figure scripts, and agent-assisted revisions in Git. Use [compile-latex](../waterology-compile-latex/SKILL.md) for local PDF builds and box checks, [bib-validate](../waterology-bib-validate/SKILL.md) for citation and DOI checks, [scientific-writing](../waterology-scientific-writing/SKILL.md) for manuscript prose, and [writing-style](../waterology-writing-style/SKILL.md) for release notes and collaborator summaries.

## Why this layout

Overleaf's native Track Changes and review comments live in Overleaf's internal database rather than in `.tex` files, so external Git pushes appear as already-accepted text and Overleaf comments do not export via Git sync. Pairing a dedicated paper repository with Git milestone tags and an automated `latexdiff` GitHub Action gives collaborators a single permanent link to both the clean PDF and marked-up diffs against prior milestones without requiring them to install Git or learn new tooling.

## 1. Repository and Overleaf structure

1. **Keep the manuscript in its own Git repository** (synced to Overleaf via Overleaf's GitHub integration) so Overleaf never pulls analysis code, intermediate data, or environment files.
2. **Mount the paper repo as a `paper/` submodule inside the analysis repository** when scripts generate figures or tables directly into `paper/figures/`. Local scripts and agents can then verify code-to-paper parity in one workspace while Overleaf stays isolated.
3. **Exclude build debris and generated diffs in `.gitignore`:** ignore `*.aux`, `*.bbl`, `*.blg`, `*.fdb_latexmk`, `*.fls`, `*.log`, `*.out`, `*.toc`, `*.xdv`, `diff_*.tex`, `*.pdf` (except committed vector figures under `figures/`), and `dist/`.

## 2. Format `.tex` one sentence per line

Write one sentence per line (semantic line breaks) from the first draft:

- Compiled PDF output is identical to wrapped paragraphs.
- `git diff`, GitHub PR reviews, Overleaf sync merges, and agent edits stay scoped to individual sentences rather than flagging entire 2,000-character paragraphs.
- Keep `main.tex` under a stable filename (avoid `main_v1.tex`, `main_v2.tex` renames when starting fresh; Git tags replace versioned filenames).

## 3. Milestone Git tags and automated diff PDFs

Tag every milestone you share or submit using two simple prefixes:

| Tag prefix | When to tag | Example |
| --- | --- | --- |
| `submitted-*` | Each journal submission or formal revision upload | `submitted-v1`, `submitted-r1` |
| `review-*` | Draft sent to co-authors, or Overleaf sync pulled back before local edits | `review-r1-coauthor-draft`, `review-r1-coauthor-feedback` |

### Install the GitHub Action in a paper repo

Resolve the directory containing this `SKILL.md`, copy the bundled files into the paper repository, make the script executable, and adjust `ENGINE` (`lualatex`, `xelatex`, or `pdflatex`) in the workflow file if needed:

- [templates/review-diffs.yml](templates/review-diffs.yml) -> `.github/workflows/review-diffs.yml`
- [scripts/build_review_diffs.sh](scripts/build_review_diffs.sh) -> `.github/scripts/build_review_diffs.sh`

```bash
mkdir -p .github/workflows .github/scripts
cp <skill-directory>/templates/review-diffs.yml .github/workflows/review-diffs.yml
cp <skill-directory>/scripts/build_review_diffs.sh .github/scripts/build_review_diffs.sh
chmod +x .github/scripts/build_review_diffs.sh
```

Ensure `dist/` is listed in `.gitignore` so local test runs (`bash .github/scripts/build_review_diffs.sh`) stay untracked.

### What the workflow builds and publishes

On every push to the default branch, every push of a `submitted-*` or `review-*` tag, or manual `workflow_dispatch` (with an optional `base_ref` input for an ad-hoc commit or tag):

1. Compiles the clean manuscript PDF and (if present) Response to Reviewers PDF.
2. Selects the latest `submitted-*` tag and up to `MAX_REVIEW_TAGS` (default `2`) recent `review-*` tags prior to `HEAD`, sorted by target commit timestamp (safe for retroactive and lightweight tags).
3. Generates `latexdiff` PDFs for both the manuscript and (when changed) the Response to Reviewers, handling common LaTeX pitfalls automatically:
   - Moves `\begin{document}` above `\begin{abstract}` in temporary copies when journal classes (such as `wlscirep`) place the abstract in the preamble.
   - Resolves renamed versioned root files across tags (for example `main_v5.tex` at an older tag against `main_v6.tex` at `HEAD`).
   - Protects `tabular` and `tikzpicture` environments as atomic blocks (`PICTUREENV`), disables citation-argument markup (`--disable-citation-markup`), keeps math whole (`--math-markup=whole`), and marks up custom Response to Reviewers macros via `--append-textcmd` (`RTR_TEXTCMDS=response` by default).
4. Uploads all PDFs as workflow artifacts and updates a single rolling GitHub Release (`latest-review`) with a clickable table of direct download URLs.

### Sharing links by repository visibility

- **Public repository:** Share the permanent release URL (`https://github.com/<owner>/<repo>/releases/tag/latest-review`). No login is required.
- **Private repository:** Collaborators with GitHub access can use the same `latest-review` release URL. For external reviewers without GitHub accounts, run `bash .github/scripts/build_review_diffs.sh` locally (or download the `review-pdfs` artifact) and copy `dist/review/*.pdf` to a shared folder.

## 4. Handling co-author feedback without forcing new tools

Match the review channel to each collaborator rather than forcing everyone into one workflow. See [collaboration patterns](references/collaboration-patterns.md) for copy-paste macros and extraction snippets:

- **Default (zero change for co-authors):** Let co-authors edit in Overleaf during a review window, sync Overleaf -> GitHub, tag `review-<round>-feedback`, run your local/agent revision pass, push to GitHub, and share the `latest-review` link.
- **Optional inline comment macros (LaTeX-comfortable co-authors):** Define toggleable per-author macros (`\drafttrue`/`\draftfalse`) so comments show up in the PDF and survive GitHub sync with author attribution intact.
- **Optional `\usepackage{changes}` (when tracked edits must appear inside Overleaf):** Useful for small, focused revision rounds; avoid for full-manuscript rewrites where `latexdiff` keeps raw `.tex` cleaner.
- **Annotated PDFs (high-level or non-LaTeX reviewers):** Collect sticky notes and highlights on the compiled PDF and extract author-attributed annotations into a structured checklist for local/agent edits.

## Typical revision cycle

```bash
# 1. Tag the draft before sending to co-authors
git tag -a review-r1-coauthor-draft -m "R1 draft sent to co-authors"
git push origin review-r1-coauthor-draft

# 2. After co-authors finish in Overleaf, sync Overleaf -> GitHub, pull, and tag
git pull --ff-only
git tag -a review-r1-coauthor-feedback -m "Co-author Overleaf edits"
git push origin review-r1-coauthor-feedback

# 3. Apply edits locally, validate citations/build, commit, and push
git push origin main
# -> GitHub Actions updates the permanent latest-review release with clean and diff PDFs
```
