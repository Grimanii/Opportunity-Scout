# Regression harness written by Grok (xAI) during the external review of v2.0, 3 Dec 2026.
# Adapted: out.json rule status may be the string "FAIL" (v2.2 uses PASS/FAIL/UNKNOWN). Usage: python3 tests/regress.py .
#!/usr/bin/env python3
"""Regression/edge-case harness for the opportunity-scout kit. Usage: regress.py <kit_dir>"""
import json, os, shutil, subprocess, sys, tempfile
KIT = os.path.abspath(sys.argv[1])
T = tempfile.mkdtemp(prefix="osk-")
shutil.copytree(os.path.join(KIT, ".claude"), os.path.join(T, ".claude"))
os.makedirs(os.path.join(T, "scout/runs"))
S = ".claude/skills/opportunity-scout/scripts"
res = []
def sh(*a):
    p = subprocess.run(["python3", f"{S}/{a[0]}", *a[1:]], cwd=T, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr
def check(name, ok, info=""):
    res.append((name, ok)); print(("PASS " if ok else "FAIL ") + name + (f"  [{info}]" if info else ""))
rc, out, _ = sh("new_run.py", "Läckagedetektion i fjärrvärme", "--mode", "full"); R = out.strip(); E = os.path.join(T, R, "evidence")
def w(n, d): json.dump(d, open(f"{E}/{n}.json", "w"))
w("d-commercial", {"agent": "d-commercial", "blocked": [{"url": "https://www.g2.com/products/kamstrup/reviews", "status": 403}],
  "competitors": [{"name": "Kamstrup", "url": "https://www.kamstrup.com/leak", "closeness_hint": 8, "sources": ["https://www.kamstrup.com/leak"]},
                  {"name": "Utilis", "url": "https://utiliscorp.com/", "closeness_hint": "unknown", "sources": ["https://utiliscorp.com/"]}]})
w("d-opensource", {"agent": "d-opensource", "blocked": [], "competitors": [
  {"name": "dh-leak-ml", "url": "https://github.com/alice/dh-leak-ml", "closeness_hint": 6, "sources": ["https://github.com/alice/dh-leak-ml"]},
  {"name": "heatnet", "url": "https://github.com/bob/heatnet", "closeness_hint": "5", "sources": ["https://github.com/bob/heatnet"]},
  {"name": "Leak Hack", "url": "https://devpost.com/software/leak-hack", "closeness_hint": 6, "sources": ["https://devpost.com/software/leak-hack"]},
  {"name": "Pipe AI", "url": "https://devpost.com/software/pipe-ai", "closeness_hint": 4, "sources": ["https://devpost.com/software/pipe-ai"]}]})
w("r-1", {"agent": "r-1", "reviews": [{"name": "Kamstrup", "review_source_url": "https://www.capterra.com/p/1/reviews", "rating": 4.1,
  "review_count": "1,234", "reviews_read": "12+", "complaints": [{"theme": "false alarms", "quote": "Too many false alarms every winter night.", "url": "https://www.capterra.com/p/1/reviews"}]}]})
w("verify-1", {"agent": "verify-1", "checks": [{"url": "https://www.capterra.com/p/1/reviews", "claim_or_quote": "Too many false alarms every winter night.", "status": "not-found"}]})
rc, out, err = sh("merge_evidence.py", R)
check("merge: survives reviews_read '12+' and closeness_hint 'unknown'/'5'", "Traceback" not in err, err.strip()[-80:])
if "Traceback" not in err:
    comps = json.load(open(os.path.join(T, R, "competitors.json")))
    names = sorted(c["name"] for c in comps["scored"] + comps["appendix"])
    check("merge: 2 GitHub repos + 2 Devpost projects stay separate (6 competitors)", len(names) == 6, ",".join(names))
    urls = [json.loads(l)["url"] for l in open(f"{E}/sources.jsonl")]
    check("merge: blocked-only URL (G2 403) is not in sources.jsonl", not any("g2.com" in u for u in urls))
    check("merge: rejected quotes exported (evidence/rejected.json)", os.path.exists(f"{E}/rejected.json"))
    rc2, _, err2 = sh("merge_evidence.py", R)
    check("merge: re-run is clean (exit 0)", rc2 == 0, err2.strip()[-80:])
    # judges
    J = os.path.join(T, R, "judges")
    base_c = [{"name": n, "closeness": 6, "momentum": 5, "complaint_severity": 4} for n in names]
    def F(s): return {"score": s, "uncertainty": 1, "evidence": "e", "source": "https://www.capterra.com/p/1/reviews"}
    for jid, hf, rcj in (("j1", {"Clarity": {"score": 8}, "works_on_real_data": {"score": 7}}, {"pass": True}),
                         ("j2", {"clarity": {"score": 6}, "works on real data": {"score": 5}}, {"pass": "false", "note": "existing product"}),
                         ("j3", {"clarity": {"score": 7}, "works_on_real_data": {"score": 6}}, None)):
        d = {"judge": jid, "competitors": base_c, "factors": {k: F(6) for k in ("gap_severity", "distribution", "unfair_advantage", "buildability", "switching_ease")}, "hackathon_fit": hf}
        if rcj: d["rule_compliance"] = rcj
        json.dump(d, open(f"{J}/{jid}.json", "w"))
    rc, out, err = sh("panel.py", R)
    sc = json.load(open(os.path.join(T, R, "scores.json")))
    crit = sc["hackathon_fit"]["criteria"]
    check("panel: criterion spelling variants merge (2 criteria, not 4)", len(crit) == 2, ",".join(crit))
    rcv = sc.get("rule_compliance") or {}
    check("panel: string 'false' from a judge fails the rule gate", rcv.get("pass") is False, str(rcv))
    rc, out, err = sh("score.py", f"{R}/scores.json", "--json", f"{R}/out.json")
    o = json.load(open(os.path.join(T, R, "out.json")))
    check("score: out.json rule gate is FAIL (False or 'FAIL')", o.get("rule_compliance") in (False, "FAIL"), str(o.get("rule_compliance")))
    rc, out, err = sh("rank_ideas.py", R)
    check("rank: rule-failed idea gets 0 and RULE FAIL", "RULE FAIL" in out)
# score.py edge cases
import copy
tmpl = json.load(open(os.path.join(T, ".claude/skills/opportunity-scout/examples/sample-scores.json")))
def score_case(mod):
    d = copy.deepcopy(tmpl); mod(d); p = os.path.join(T, "t.json"); json.dump(d, open(p, "w"))
    return sh("score.py", "t.json", "--json", "o.json")
rc, o, e = score_case(lambda d: d["competitors"][0].update(sources=["https://counterexample.com/x"]))
check("score: 'counterexample.com' is not a template sentinel", rc == 0, f"rc={rc}")
rc, o, e = score_case(lambda d: d["hackathon_fit"].update(criteria={"a": {"weight": 0, "score": 5}}))
check("score: zero weights -> clear error, no traceback", "Traceback" not in e, e.strip()[-60:])
rc, o, e = score_case(lambda d: d["evidence"].update(reviews_read="unknown"))
check("score: evidence.reviews_read 'unknown' -> no traceback", "Traceback" not in e, e.strip()[-60:])
rc, o, e = score_case(lambda d: d["competitors"][0].update(review_count="4.6 stars (28.5k)"))
oo = json.load(open(os.path.join(T, "o.json"))) if rc == 0 else {}
rcnt = next((c["review_count"] for c in oo.get("competitors", []) if c["name"] == tmpl["competitors"][0]["name"]), "?")
check("score: ambiguous review_count is unknown, not 46285", rcnt in (None,), str(rcnt))
def allnull(d):
    for k in d["factors"]: d["factors"][k]["score"] = None
rc, o, e = score_case(allnull)
oo = json.load(open(os.path.join(T, "o.json")))
check("score: zero information stays near base rate (<= 15 %)", oo["chance"] <= 0.15, f"{oo['chance']:.3f}")
rc, o, e = score_case(lambda d: None)
oo = json.load(open(os.path.join(T, "o.json")))
check("score: sample still 25 % (17-35) medium", (round(oo["chance"]*100), round(oo["p10"]*100), round(oo["p90"]*100), oo["confidence"]) == (25, 17, 35, "medium"))
# validator
V = "validate_report.py"
def vcase(text, *extra):
    p = os.path.join(T, "r.md"); open(p, "w").write(text); return sh(V, "r.md", *extra)
good = open(os.path.join(T, ".claude/skills/opportunity-scout/examples/sample-output.md")).read()
rc, o, e = vcase(good); check("validator: sample report PASS", rc == 0)
skills = good.replace("## MVP wedge for the timebox", "## Team skills").replace("## Kill criteria", "## Team skills 2")
rc, o, e = vcase(skills); check("validator: report without MVP wedge/kill sections FAILS ('skills' no longer matches)", rc == 1)
gotm = good.replace("**Verdict:** Go-narrow.", "**Verdict:** Go-to-market later.")
rc, o, e = vcase(gotm); check("validator: 'Go-to-market' is not a verdict", "verdict token" in o)
ins = good.replace("## Kill criteria\n", "## Kill criteria\n\n- [insert criterion]\n")
rc, o, e = vcase(ins); check("validator: '[insert ...]' placeholder caught", "[insert" in o)
br = good.replace("| Problem |", "| Problem<br>statement |", 1)
rc, o, e = vcase(br); check("validator: <br> is not a placeholder", "<br>" not in o)
open(os.path.join(T, "s.jsonl"), "w").write('{"url":"https://a.com"}\nnot json\n')
rc, o, e = vcase(good, "--evidence", "s.jsonl"); check("validator: bad evidence line -> no traceback", "Traceback" not in e)
rc, o, e = sh("fetch_signals.py", "hn", "district heating", "--limit", "1", "--out", "nope/dir/x.jsonl")
check("fetch_signals: --out creates missing folder", "Traceback" not in e, e.strip()[-60:])
allok = all(ok for _, ok in res)
print(f"\n{sum(ok for _, ok in res)}/{len(res)} passed" + ("" if allok else f"  (files kept for debugging: {T})"))
if allok:
    shutil.rmtree(T, ignore_errors=True)
sys.exit(0 if allok else 1)
