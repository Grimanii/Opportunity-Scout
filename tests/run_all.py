#!/usr/bin/env python3
"""Run every test suite of the kit and print one summary line per suite.

Usage: python3 tests/run_all.py [kit-folder]      (default: the folder above tests/)
No network needed. Temporary files are removed when a suite passes.
Exit 0 = everything passed.
"""
import os
import subprocess
import sys
import time

KIT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SUITES = [
    ("selftest", [".claude/skills/opportunity-scout/scripts/selftest.py"]),
    ("regress", ["tests/regress.py", KIT]),
    ("regress_v23", ["tests/regress_v23.py", KIT]),
    ("regress_v24", ["tests/regress_v24.py", KIT]),
    ("regress_v25", ["tests/regress_v25.py", KIT]),
    ("regress_v252", ["tests/regress_v252.py", KIT]),
    ("fuzz", ["tests/fuzz.py", KIT]),
    ("fuzz_build", ["tests/fuzz_build.py", KIT]),
]

if sys.version_info < (3, 8):
    sys.exit(f"Python 3.8 or newer is needed (this is {sys.version.split()[0]})")
print(f"Opportunity Scout tests · Python {sys.version.split()[0]} · {KIT}\n")
failed = []
t0 = time.time()
for name, args in SUITES:
    t = time.time()
    p = subprocess.run([sys.executable, "-I", "-B", os.path.join(KIT, args[0]), *args[1:]], cwd=KIT, capture_output=True, text=True)
    lines = [ln for ln in p.stdout.strip().splitlines() if ln.strip()]
    summary = lines[-1] if lines else (p.stderr.strip().splitlines() or ["no output"])[-1]
    ok = p.returncode == 0
    print(f"{'PASS' if ok else 'FAIL'}  {name:<12} {summary}  ({time.time() - t:.0f} s)")
    if not ok:
        failed.append(name)
        for ln in [x for x in p.stdout.splitlines() if x.startswith("FAIL")][:10] + p.stderr.strip().splitlines()[-5:]:
            print("      " + ln)
print(f"\n{'ALL SUITES PASSED' if not failed else 'FAILED: ' + ', '.join(failed)}  ({time.time() - t0:.0f} s)")
sys.exit(1 if failed else 0)
