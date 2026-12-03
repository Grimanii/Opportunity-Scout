#!/usr/bin/env python3
"""Build the release zip and .skill file from this repository, reproducibly.

Usage: python3 tools/build_release.py <version> [out-folder]      (default out-folder: dist/)

- The kit zip holds everything a user needs; GitHub-only files (.github/, tools/, dist/,
  dot-files at the top level) are left out.
- The .skill file holds only the core skill (.claude/skills/opportunity-scout), for Claude.ai.
- Same input gives byte-identical output: sorted entries, fixed timestamps (SOURCE_DATE_EPOCH,
  else the last commit time, else 2026-12-03 12:00 UTC), 0644 files and 0755 for scripts.
- Writes SHA256SUMS.txt next to both files.
"""
import hashlib
import os
import subprocess
import sys
import time
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
    sys.exit(__doc__.strip())
VER = sys.argv[1].lstrip("v")
OUT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "dist"))

JUNK_DIRS = {"__pycache__", ".git", ".pytest_cache", ".mypy_cache", ".venv", "node_modules"}
JUNK_FILES = {".DS_Store", "Thumbs.db"}
REPO_ONLY = {".github", "tools", "dist"}          # top-level folders that stay on GitHub
KEEP_DOT = {".claude", ".claude-plugin"}          # top-level dot-folders that ship


def stamp():
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if not epoch:
        try:
            epoch = subprocess.run(["git", "-C", ROOT, "log", "-1", "--format=%ct"],
                                   capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            epoch = ""
    t = time.gmtime(int(epoch)) if epoch.isdigit() else (2026, 12, 3, 12, 0, 0)
    return tuple(t[:6])


def files_under(root, top_filter=False):
    out = []
    for d, dirs, fs in os.walk(root):
        top = os.path.samefile(d, root)
        dirs[:] = sorted(x for x in dirs if x not in JUNK_DIRS and not (
            top_filter and top and (x in REPO_ONLY or (x.startswith(".") and x not in KEEP_DOT))))
        for f in sorted(fs):
            if f in JUNK_FILES or f.endswith((".pyc", ".bak", ".new", "~")):
                continue
            if top_filter and top and f.startswith("."):
                continue
            out.append(os.path.relpath(os.path.join(d, f), root))
    return out


def add(z, src, arc, when):
    info = zipfile.ZipInfo(arc, when)
    info.compress_type = zipfile.ZIP_DEFLATED
    with open(src, "rb") as f:
        data = f.read()
    exe = arc.endswith((".sh", ".py")) and data[:2] == b"#!"
    info.external_attr = ((0o100755 if exe else 0o100644) & 0xFFFF) << 16
    info.create_system = 3  # unix, so permissions survive unzip
    z.writestr(info, data)


def build(path, root, prefix, first=(), top_filter=False):
    fs = files_under(root, top_filter)
    order = [f for f in first if f in fs] + [f for f in fs if f not in first]
    when = stamp()
    with zipfile.ZipFile(path, "w") as z:
        for f in order:
            add(z, os.path.join(root, f), prefix + f.replace(os.sep, "/"), when)
    return len(order)


os.makedirs(OUT, exist_ok=True)
zp = os.path.join(OUT, f"opportunity-scout-kit-v{VER}.zip")
sp = os.path.join(OUT, f"opportunity-scout-v{VER}.skill")
n1 = build(zp, ROOT, "opportunity-scout-kit/", top_filter=True,
           first=("README.md", "START-HERE.html", "LICENSE", "CHANGELOG.md", "install.sh"))
n2 = build(sp, os.path.join(ROOT, ".claude/skills/opportunity-scout"), "opportunity-scout/", first=("SKILL.md",))
with open(os.path.join(OUT, "SHA256SUMS.txt"), "w") as f:
    for p in (zp, sp):
        with open(p, "rb") as g:
            f.write(f"{hashlib.sha256(g.read()).hexdigest()}  {os.path.basename(p)}\n")
print(f"{os.path.basename(zp)}: {n1} files, {os.path.getsize(zp)} bytes")
print(f"{os.path.basename(sp)}: {n2} files, {os.path.getsize(sp)} bytes")
with open(os.path.join(OUT, "SHA256SUMS.txt")) as f:
    print(f.read().strip())
