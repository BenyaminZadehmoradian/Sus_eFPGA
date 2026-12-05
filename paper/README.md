# Paper

The paper of this project is written here. Every number, table and chart in it comes from `../simulation/` (the
results of the two systems and the carbon-footprint analysis), never typed by hand from somewhere else.

```
paper/
  README.md        this file
  references/      references.bib: every reference of the paper (BibTeX)
  figures/         drawings of the paper: system diagram, flow, method (made by hand or by a script, source kept next to them)
  charts/          plots of results, each made by a script in charts/ from the CSV files of ../simulation/
```

The text itself (LaTeX or Markdown, and the venue's template) goes in this folder once the format is chosen.

## Rules

- A chart is a script plus its output: `charts/<name>.py` reads `../simulation/.../data/*.csv` and writes
  `charts/<name>.pdf` (or `.png`). Re-running every script must give the same files.
- A figure that is not a plot keeps its source (`.svg`, `.drawio`, `.tex`) next to the exported file.
- Every reference cited in the text is an entry of `references/references.bib`.
