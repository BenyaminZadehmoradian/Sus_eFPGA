#!/usr/bin/env python3
"""Manifest of every file of this git repository (owner 2026-12-08 10:49: "one csv of every file of the project: exact date
of the last update, which AI model and which effort made it, so that after every change we can be sure the rest is updated").

  python3 tools/file_manifest.py            -> FILES.csv + COMMITS.csv at the repository root
  python3 tools/file_manifest.py --check    -> the same, then exit 1 if a file is stale or not committed

FILES.csv, one row per tracked file (git ls-files):
  file_type, file_kind               extension of the file (lower case, 'none' if it has none) and its group: code, hdl,
                                    data, figure, document, report, config, font, other (KIND in this script)
  path, size_bytes, git_blob        the file as committed (first 12 characters of the git blob id = content hash)
  last_commit, last_commit_date     the newest commit that changed the file; committer date with time zone, to the second
  ai_model                          model named in that commit's Co-Authored-By trailer, + its model id from the
                                    Claude-Model trailer when the commit has one (since 2026-12-08); "none: commit by
                                    <author>" = no AI trailer: a commit made by a person
  effort                            that commit's Claude-Effort trailer ("not recorded" = the commit has none; every
                                    commit before 2026-12-08 11:00 has none, the effort was never written down)
  worktree                          clean | modified | deleted (state when the manifest was made, uncommitted changes)
  made_by                           the rule of tools/file_deps.csv that makes this file (empty = written by hand / input)
  stale                             yes = an input of that rule has a commit NEWER than the file's last commit:
                                    re-run made_by; no = every input is older; empty = no rule
  checked                           tools/file_checked.csv: the file was re-made later and came out byte-identical
  stale_because                     the newest input that is newer (path and date)
COMMITS.csv, one row per commit: commit, date, author, ai_model, effort, session, subject.
The manifest describes HEAD at the time it is made (column 'head' of COMMITS.csv row 1). It is committed in its own commit
after the work commit, so FILES.csv itself and COMMITS.csv are not in FILES.csv.
tools/file_deps.csv: output (regex, full path; named groups may be used in inputs as {name}), inputs (space separated
globs, ** allowed), made_by (the command). Only relations inside this repository; a file made from another repository says
so in made_by and has no inputs here.
"""
import csv, os, re, subprocess, sys

ROOT = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()
os.chdir(ROOT)
OUT = {"FILES.csv", "COMMITS.csv"}


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout


files = [f for f in git("ls-files", "-z").split("\0") if f and f not in OUT]
# commits newest first, files changed by each (merges: diff against the first parent; branch commits are walked too)
SEP = "\x1f"
log = git("log", "--no-renames", "--name-only", "-z",
          "--format=@@%H" + SEP + "%cI" + SEP + "%an" + SEP + "%(trailers:key=Co-Authored-By,valueonly,separator=;)" + SEP
          + "%(trailers:key=Claude-Effort,valueonly,separator=;)" + SEP + "%(trailers:key=Claude-Model,valueonly,separator=;)"
          + SEP + "%(trailers:key=Claude-Session,valueonly,separator=;)"
          + SEP + "%s")
commits, last, order = [], {}, {}
for chunk in log.split("@@")[1:]:
    head, _, rest = chunk.partition("\n")
    h, d, an, co, eff, mid, ses, subj = (head.split(SEP) + [""] * 8)[:8]
    m = re.search(r"(Claude [A-Za-z]+ [0-9.]+)", co)
    model = m.group(1) if m else (co.strip() or "none: commit by %s" % an)
    if mid.strip():
        model += " (%s)" % mid.strip()
    c = dict(commit=h, date=d, author=an, ai_model=model, effort=eff.strip() or "not recorded",
             session=ses.strip(), subject=subj.strip())
    commits.append(c); order[h] = len(commits)          # smaller = newer
    for f in rest.replace("\n", "\0").split("\0"):
        f = f.strip()
        if f and f not in last:
            last[f] = c
cinfo = {c["commit"]: c for c in commits}
blob = {}
for ln in git("ls-files", "-s", "-z").split("\0"):
    if ln:
        meta, path = ln.split("\t", 1); blob[path] = meta.split()[1]
wt = {}
for ln in git("status", "--porcelain", "-z", "--untracked-files=no").split("\0"):
    if len(ln) > 3:
        wt[ln[3:]] = "deleted" if "D" in ln[:2] else "modified"

# tools/file_checked.csv: path (regex), commit, note = "re-made at this commit and byte-identical" (a generator that writes
# the same bytes leaves no commit, so without this record its outputs would look stale after every edit of the script)
checked = []
cp = os.path.join("tools", "file_checked.csv")
if os.path.exists(cp):
    for r in csv.DictReader(open(cp)):
        if r["commit"] in order or any(k.startswith(r["commit"]) for k in order):
            h = r["commit"] if r["commit"] in order else next(k for k in order if k.startswith(r["commit"]))
            checked.append((re.compile(r["path"] + r"\Z"), h, r["note"]))
KIND = {"code": "py sh tcl c cpp h hpp cc js mjs bash pl", "hdl": "v sv vh svh vhd vhdl xdc veo",
        "data": "csv tsv json hex dat data txt saif xml yaml yml gz zip tgz xlsx",
        "figure": "png svg jpg jpeg gif pdf_fig webp", "document": "md pdf html htm tex bib docx pptx",
        "report": "rpt log out", "config": "cfg conf ini toml mk gitignore nojekyll", "font": "ttf otf woff woff2"}
EXT2KIND = {e: k for k, v in KIND.items() for e in v.split()}


def ftype(path):
    """file_type = extension (no dot, lower case; 'none'), file_kind = a group of extensions (KIND above)"""
    b = os.path.basename(path)
    e = b.rsplit(".", 1)[1].lower() if "." in b.lstrip(".") else (b.lstrip(".").lower() if b.startswith(".") else "none")
    if b in ("Makefile", "makefile"):
        return e, "code"
    return e, EXT2KIND.get(e, "other")


rules = []
dp = os.path.join("tools", "file_deps.csv")
if os.path.exists(dp):
    for r in csv.DictReader(open(dp)):
        rules.append((re.compile(r["output"] + r"\Z"), r["inputs"].split(), r["made_by"]))


def glob_match(pat, paths):
    """glob with / respected: * and ? stay inside one folder, ** spans folders"""
    rx, i = "", 0
    while i < len(pat):
        if pat.startswith("**", i):
            rx += ".*"; i += 2
        elif pat[i] == "*":
            rx += "[^/]*"; i += 1
        elif pat[i] == "?":
            rx += "[^/]"; i += 1
        else:
            rx += re.escape(pat[i]); i += 1
    rx = re.compile(rx + r"\Z")
    return [p for p in paths if rx.match(p)]


fileset = files
cache = {}
rows, n_stale = [], 0
for f in files:
    c = last.get(f, {})
    ty, kd = ftype(f)
    r = dict(path=f, file_type=ty, file_kind=kd, size_bytes=os.path.getsize(f) if os.path.exists(f) else "", git_blob=blob.get(f, "")[:12],
             last_commit=c.get("commit", "")[:12], last_commit_date=c.get("date", ""), ai_model=c.get("ai_model", ""),
             effort=c.get("effort", ""), worktree=wt.get(f, "clean"),
             made_by="", checked="", stale="", stale_because="")
    ref = c.get("commit")                                  # the file counts as up to date from this commit on
    for crx, h, note in checked:
        if crx.match(f) and ref and order[h] < order[ref]:
            ref = h; r["checked"] = "re-made identical at %s (%s)" % (h[:12], cinfo[h]["date"])
    for rx, ins, cmd in rules:
        m = rx.match(f)
        if not m:
            continue
        r["made_by"] = cmd.format(**m.groupdict())
        newest = None
        for pat in ins:
            pat = pat.format(**m.groupdict())
            if pat not in cache:
                cache[pat] = glob_match(pat, fileset)
            for p in cache[pat]:
                if p == f or p not in last:
                    continue
                if newest is None or order[last[p]["commit"]] < order[last[newest]["commit"]]:
                    newest = p
        if newest and ref and order[last[newest]["commit"]] < order[ref]:
            r["stale"] = "yes"; r["stale_because"] = "%s changed %s" % (newest, last[newest]["date"]); n_stale += 1
        elif ins:
            r["stale"] = "no"
        break
    rows.append(r)
with open("FILES.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
with open("COMMITS.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, ["commit", "date", "author", "ai_model", "effort", "session", "subject"], lineterminator="\n")
    w.writeheader(); w.writerows(commits)
dirty = sum(1 for r in rows if r["worktree"] != "clean")
print("FILES.csv: %d files, %d with a rule, %d stale, %d not committed; COMMITS.csv: %d commits (HEAD %s)"
      % (len(rows), sum(1 for r in rows if r["made_by"]), n_stale, dirty, len(commits), commits[0]["commit"][:12]))
for r in rows:
    if r["stale"] == "yes":
        print("  stale: %s  <- %s  (re-run: %s)" % (r["path"], r["stale_because"], r["made_by"]))
if "--check" in sys.argv and (n_stale or dirty):
    sys.exit(1)
