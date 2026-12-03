#!/usr/bin/env python3
"""Check that recommended GitHub repositories exist and read their licence from the repo itself.

Usage:
    python3 check_repos.py <RUN>              # repos in <RUN>/build/build-plan.json
    python3 check_repos.py --catalog          # every repo in assets/repo-catalog.json
    python3 check_repos.py owner/name ...     # any repos

For each repository: `git ls-remote` (exists?) and a shallow, blob-less clone that reads only
the top-level LICENSE/COPYING file. No API token, no full download. Writes
<RUN>/build/repos-checked.json when given a run. Copyleft licences (AGPL, GPL) are flagged:
fine to call as a service or use as a reference, not to copy into a closed product.
Exit 0 = all found, 1 = some missing, 2 = nothing to check. Needs git; standard library only.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG = os.path.join(HERE, "..", "assets", "repo-catalog.json")
NAME = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


LICENCES = [("GNU AFFERO", "AGPL-3.0"), ("GNU LESSER", "LGPL"), ("GNU GENERAL PUBLIC", "GPL"),
            ("Mozilla Public License", "MPL-2.0"), ("Apache License", "Apache-2.0"),
            ("Business Source License", "BUSL (not open source)"), ("Elastic License", "Elastic (not open source)"),
            ("Permission is hereby granted, free of charge", "MIT"),
            ("Permission to use, copy, modify, and/or distribute", "ISC"),
            ("Redistribution and use in source and binary forms", "BSD")]


def licence_of(text):
    """Main licence = the one that appears first; others (bundled notices) are listed after it."""
    t = " ".join(text.split()).lower()
    hits = sorted((t.find(p.lower()), n) for p, n in LICENCES if p.lower() in t)
    names = []
    for _, n in hits:
        if n == "BSD":
            n = "BSD-3-Clause" if "neither the name" in t else "BSD-2-Clause"
        if n not in names:
            names.append(n)
    if names and names[0] in ("AGPL-3.0", "LGPL"):
        names = [n for n in names if n != "GPL"]  # their text refers to the GPL
    if not names:
        return "other (read it)"
    return names[0] + (f" (file also has {', '.join(names[1:])} text)" if names[1:] else "")


def git(args, cwd=None, timeout=90):
    return subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def check(repo):
    out = {"repo": repo, "exists": False, "licence": None, "copyleft": False, "checked": date.today().isoformat()}
    if not NAME.match(repo):
        out["error"] = "not owner/name"
        return out
    url = f"https://github.com/{repo}"
    try:
        r = git(["ls-remote", url, "HEAD"], timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        out["error"] = f"git failed: {e}"
        return out
    if r.returncode != 0 or not r.stdout.strip():
        out["error"] = "not found or not reachable"
        return out
    out["exists"], out["head"] = True, r.stdout.split()[0][:7]
    tmp = tempfile.mkdtemp(prefix="repo-")
    try:
        if git(["clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", url, tmp]).returncode == 0:
            names = git(["ls-tree", "--name-only", "HEAD"], cwd=tmp).stdout.split("\n")
            lic = [n for n in names if re.match(r"(?i)^(licen[cs]e|copying)(\.(md|txt|rst))?$", n)]
            if lic:
                out["licence_file"] = lic[0]
                out["licence"] = licence_of(git(["show", f"HEAD:{lic[0]}"], cwd=tmp).stdout)
            else:
                out["licence"] = "no top-level licence file (check per-folder licences)"
    except (OSError, subprocess.TimeoutExpired) as e:
        out["error"] = f"licence read failed: {e}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out["copyleft"] = bool(out["licence"] and re.match(r"(AGPL|GPL|LGPL)", out["licence"]))
    return out


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(2 if not args else 0)
    run, repos = None, []
    if args[0] == "--catalog":
        with open(CATALOG, encoding="utf-8") as f:
            repos = [r["repo"] for r in json.load(f)["repos"]]
    elif os.path.isdir(args[0]):
        run = args[0]
        try:
            with open(os.path.join(run, "build", "build-plan.json"), encoding="utf-8") as f:
                plan = json.load(f)
        except (OSError, ValueError) as e:
            print(f"ERROR: cannot read build-plan.json: {e}")
            sys.exit(2)
        repos = [r.get("repo") for r in plan.get("repos") or [] if isinstance(r, dict) and isinstance(r.get("repo"), str)]
    else:
        repos = args
    if not repos:
        print("nothing to check")
        sys.exit(2)
    if not shutil.which("git"):
        print("ERROR: git is not installed")
        sys.exit(2)
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(check, repos))
    for r in res:
        flag = " COPYLEFT: use as a service or reference, do not copy into a closed product" if r["copyleft"] else ""
        print(f"{'OK  ' if r['exists'] else 'MISS'} {r['repo']}: {r.get('licence') or r.get('error')}{flag}")
    if run:
        with open(os.path.join(run, "build", "repos-checked.json"), "w", encoding="utf-8") as f:
            json.dump(res, f, indent=1)
    sys.exit(0 if all(r["exists"] for r in res) else 1)


if __name__ == "__main__":
    main()
