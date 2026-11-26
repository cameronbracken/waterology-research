# Co-Author Collaboration Patterns

Optional patterns to layer onto the base Git + Overleaf + tag-diff workflow depending on how each co-author prefers to review. Never require collaborators to adopt tools they do not want to use.

## 1. Toggleable per-author inline comment macros

Overleaf's review-pane comments are stored outside `.tex` and do not export through GitHub sync. For co-authors comfortable typing a short macro in Overleaf, add a toggleable block to the preamble:

```latex
\newif\ifdraft
\drafttrue   % flip to \draftfalse for submission builds

\newcommand{\authornote}[3]{%
  \ifdraft\textcolor{#2}{\textbf{[#1:} #3\textbf{]}}\fi
}

% Define one short command per co-author
\newcommand{\cb}[1]{\authornote{CB}{blue}{#1}}
\newcommand{\coA}[1]{\authornote{AA}{teal}{#1}}
\newcommand{\coB}[1]{\authornote{BB}{orange}{#1}}
```

Benefits:

- Comments render visibly in the compiled PDF and survive Overleaf -> GitHub sync with author attribution intact.
- Local agents can grep, address, and remove each macro without manual transcription into `% COMMENT` lines.
- Flipping `\draftfalse` hides all notes immediately before submission (still remove resolved notes before final journal upload).

## 2. In-Overleaf Track Changes with `changes` (selective use)

When co-authors specifically want tracked edits visible inside Overleaf's own PDF preview after a small local or agent pass:

```latex
\usepackage[authormarkup=superscript]{changes}
% Switch to \usepackage[final]{changes} for clean builds
\definechangesauthor[name={First Author}, color=blue]{FA}
```

Use `\added[id=FA]{new text}`, `\deleted[id=FA]{old text}`, and `\replaced[id=FA]{new}{old}` for focused copy-edit rounds. Strip accepted markup with the `pymerge` utility bundled with the `changes` package before the next major revision. Prefer `latexdiff` instead of `changes` for large structural revisions so raw `.tex` stays readable.

## 3. Annotated PDFs for high-level or non-LaTeX reviewers

For collaborators who prefer reading the compiled PDF in Preview, Acrobat, or SharePoint/OneDrive without touching LaTeX, ask them to add sticky notes and highlights directly on the PDF. Extract every author-attributed annotation into a checklist with PyMuPDF (`pymupdf` / `fitz`):

```python
import fitz

doc = fitz.open("manuscript_annotated.pdf")
for page_num, page in enumerate(doc, start=1):
    for annot in page.annots() or ():
        info = annot.info
        content = (info.get("content") or "").strip()
        if not content:
            continue
        author = info.get("title") or "Reviewer"
        quote = page.get_textbox(annot.rect).strip().replace("\n", " ")
        print(f"p.{page_num} [{author}] ({quote}): {content}")
```

## 4. Paper submodule quick commands

```bash
# Attach a standalone paper repo as paper/ inside an analysis repo
git submodule add git@github.com:<owner>/<paper-repo>.git paper

# After committing and pushing inside paper/, update the parent repo pointer
git add paper
git commit -m "Update paper submodule"
git push
```
