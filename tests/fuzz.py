"""Fuzz harness: 120 runs with malformed agent and judge JSON; must report 0 tracebacks.
Usage: python3 tests/fuzz.py [kit_dir]"""
import json,os,shutil,subprocess,sys,random,tempfile
KIT=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else ".")
S=os.path.join(KIT,".claude/skills/opportunity-scout/scripts"); random.seed(1)
TMP=tempfile.mkdtemp(prefix="osk-fuzz-"); os.chdir(TMP)
JUNK=[None,"unknown","12+",[],{},"4.5/5",-3,1e9,True,"","false",["x"],{"a":1},"https://ok.test/x"]
def sh(*a): return subprocess.run([sys.executable,"-I",f"{S}/{a[0]}",*a[1:]],capture_output=True,text=True)
tb=0
for i in range(120):
    r=sh("new_run.py",f"fz {i}","--root","runs","--mode",random.choice(["full","quick","compare"])).stdout.strip()
    comp={"name":random.choice(["A","B",None,5]),"url":random.choice(JUNK+["https://github.com/a/b","https://apps.apple.com/x/id9"]),
          "closeness_hint":random.choice(JUNK),"sources":random.choice(JUNK+[["https://a.test"]]),"price":random.choice(JUNK)}
    ev={"agent":"x","competitors":random.choice([[comp,comp],comp,"x",None,[None,comp]]),
        "reviews":random.choice([[{"name":"A","rating":random.choice(JUNK),"review_count":random.choice(JUNK),"reviews_read":random.choice(JUNK),
                   "complaints":random.choice([[{"quote":random.choice(JUNK),"url":random.choice(JUNK)}],None,"x"]),"rating_scale":random.choice([5,"5",None,0])}],None,{}]),
        "pains":random.choice([[{"quotes":random.choice([[{"quote":"q","url":"https://r.test/1"}],None,[None]])}],None]),
        "checks":random.choice([[{"url":"https://a.test","status":"not-found","claim_or_quote":None}],None,"x"]),
        "blocked":random.choice([[{"url":"https://g2.com"}],["https://x"],None,"x"])}
    json.dump(ev,open(f"{r}/evidence/e.json","w"))
    p=sh("merge_evidence.py",r)
    if "Traceback" in p.stderr: tb+=1; print("MERGE",p.stderr.strip().splitlines()[-1], json.dumps(ev)[:200]); continue
    for j in range(3):
        jd={"judge":f"j{j}","competitors":random.choice([[{"name":"A","closeness":random.choice(JUNK),"momentum":random.choice(JUNK)}],None,{},"x"]),
            "factors":{k:random.choice([{"score":random.choice(JUNK),"uncertainty":random.choice(JUNK)},5,None,"x"]) for k in ["gap_severity","distribution","unfair_advantage","buildability","switching_ease","open_space"]},
            "hackathon_fit":random.choice([{"clarity":{"score":random.choice(JUNK)}},None,{"x":5},[]]),
            "rule_compliance":random.choice([{"pass":random.choice(JUNK),"checks":random.choice([{"challenge_match":random.choice(JUNK)},None,"x"])},None,"x"])}
        json.dump(jd,open(f"{r}/judges/j{j}.json","w"))
    p=sh("panel.py",r,"--allow-partial")
    if "Traceback" in p.stderr: tb+=1; print("PANEL",p.stderr.strip().splitlines()[-1]); continue
    if not os.path.exists(f"{r}/scores.json"): continue
    p=sh("score.py",f"{r}/scores.json","--json",f"{r}/out.json")
    if "Traceback" in p.stderr: tb+=1; print("SCORE",p.stderr.strip().splitlines()[-1]); continue
    if os.path.exists(f"{r}/out.json"):
        p=sh("rank_ideas.py",r)
        if "Traceback" in p.stderr: tb+=1; print("RANK",p.stderr.strip().splitlines()[-1])
        p=sh("render_report.py",r)
        if "Traceback" in p.stderr: tb+=1; print("RENDER",p.stderr.strip().splitlines()[-1])
print("tracebacks:",tb,"of 120")
os.chdir(KIT)
if not tb: shutil.rmtree(TMP, ignore_errors=True)
sys.exit(1 if tb else 0)
