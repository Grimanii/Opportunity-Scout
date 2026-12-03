#!/usr/bin/env python3
"""Create a run folder for one idea and print its path.

Usage:
    python3 new_run.py "<idea in one line>" [--mode full|quick|compare] [--root scout/runs]

Creates <root>/<YYYYMMDD-HHMM>-<slug>/ with brief.json (to fill), state.json,
evidence/ and judges/. Copies scout/team.md and scout/event.md references into
brief.json if they exist. Standard library only.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import unicodedata


def slug(s, n=40):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return (s[:n].rstrip("-")) or "idea"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("idea")
    ap.add_argument("--mode", default="full", choices=["full", "quick", "compare"])
    ap.add_argument("--root", default="scout/runs")
    a = ap.parse_args()
    if not a.idea.strip():
        sys.exit("idea is empty")
    now = dt.datetime.now()
    path = os.path.join(a.root, f"{now:%Y%m%d-%H%M}-{slug(a.idea)}")
    i = 2
    while os.path.exists(path):
        path = os.path.join(a.root, f"{now:%Y%m%d-%H%M}-{slug(a.idea)}-{i}")
        i += 1
    for sub in ("evidence", "judges"):
        os.makedirs(os.path.join(path, sub), exist_ok=True)
    team = os.path.join("scout", "team.md")
    event = os.path.join("scout", "event.md")
    brief = {
        "idea": a.idea.strip(),
        "mode": a.mode,
        "created": now.isoformat(timespec="minutes"),
        "language": "auto",
        "problem": "", "who_has_it": "", "jtbd": "", "current_workaround": "", "our_angle": "",
        "timebox_hours": 24, "challenge": "", "market_geo": "",
        "keywords": [], "seed_competitors": [], "assumptions": [],
        "buyer_and_budget": "unknown", "sector_lenses": [],
        "space_definition": "A defensible foothold in the wedge: >=10 paying customers or 3 committed pilots within 12 months, if pursued full-time.",
        "base_rate": 0.10,
        "hackathon_criteria": {},
        "team_profile": team if os.path.exists(team) else None,
        "event_profile": event if os.path.exists(event) else None,
    }
    with open(os.path.join(path, "brief.json"), "w", encoding="utf-8") as fh:
        json.dump(brief, fh, indent=2, ensure_ascii=False)
    with open(os.path.join(path, "state.json"), "w", encoding="utf-8") as fh:
        json.dump({"phase": "brief", "waves_done": [], "agents_done": [], "notes": []}, fh, indent=2)
    print(path)


if __name__ == "__main__":
    main()
