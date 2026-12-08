# tools

`python3 tools/file_manifest.py` writes `FILES.csv` and `COMMITS.csv` at the repository root: every tracked file with its
size, content hash, last commit and its exact date, the AI model of that commit (and its effort when recorded), whether it
has uncommitted changes, which command makes it (`file_deps.csv`) and whether it is **stale** (an input changed after it).
`--check` exits 1 when a file is stale or not committed. `file_checked.csv` records outputs that were re-made later and came
out byte-identical (so they count as up to date from that commit). The manifest is committed after every update, in its own
commit. Effort was not recorded before 2026-12-08 ("not recorded").
