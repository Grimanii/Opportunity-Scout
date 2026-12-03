#!/usr/bin/env python3
"""Merge agent evidence files into a source log, a competitor table and scores.base.json.

Usage:
    python3 merge_evidence.py <run_dir> [--max 12]

Reads <run_dir>/brief.json and <run_dir>/evidence/*.json (schemas in
references/agent-contracts.md). Writes:
  evidence/sources.jsonl   every URL any agent cited (the only URLs the report may use)
  competitors.json         competitors deduped by domain/name, review data attached
  scores.base.json         objective fields + computed evidence stats, for judges and panel.py
  evidence/rejected.json   quotes a verifier marked not-found/contradicted
Prints a short summary. reviews_read = unique (URL, quote) pairs + unique thread
URLs; the agents' own counts are kept as reviews_read_claimed and not used for
confidence. source_types comes from cited URLs; pages listed only under
"blocked" are not evidence. Every input field is type-normalised (normalize.py)
so malformed agent JSON is cleaned and reported, never a traceback.
Standard library only.
"""
import argparse
import glob
import json
import os
import re
import sys
from urllib.parse import urlparse

sys.dont_write_bytecode = True  # keep the installed skill folder free of __pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import normalize as N  # noqa: E402

QUOTE_MAX_WORDS = 30
TYPE_RULES = [
    ("review-site", r"(g2\.com|capterra\.|trustradius\.com|trustpilot\.com|getapp\.|softwareadvice\.com|gartner\.com/reviews|producthunt\.com/products/.+/reviews)"),
    ("app-store", r"(apps\.apple\.com|itunes\.apple\.com|play\.google\.com|chromewebstore\.google\.com|chrome\.google\.com/webstore)"),
    ("community", r"(reddit\.com|news\.ycombinator\.com|stackexchange\.com|stackoverflow\.com|discord|forum|community\.|discourse|x\.com|twitter\.com|linkedin\.com/posts|flashback\.org)"),
    ("code", r"(github\.com|gitlab\.com|huggingface\.co|pypi\.org|npmjs\.com)"),
    ("news-funding", r"(techcrunch\.com|crunchbase\.com|breakit\.se|di\.se|sifted\.eu|venturebeat\.com|theverge\.com|reuters\.com|bloomberg\.com|ycombinator\.com/companies|dealroom\.co)"),
    ("hackathon", r"(devpost\.com|norrsken\.org|lablab\.ai|mlh\.io|ethglobal\.com|hackathon)"),
    ("research", r"(arxiv\.org|doi\.org|scholar\.google|semanticscholar\.org|ncbi\.nlm\.nih\.gov)"),
]


def norm_url(u):
    u = str(u).strip().rstrip(").,;]>\"'")
    u = u.split("#")[0]
    return u[:-1] if u.endswith("/") else u


def domain(u):
    try:
        d = urlparse(u).netloc.lower()
    except ValueError:
        return ""
    return d[4:] if d.startswith("www.") else d


def classify(u):
    for t, pat in TYPE_RULES:
        if re.search(pat, u, re.I):
            return t
    return "vendor-or-other"


def walk_urls(obj, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "blocked":  # pages that could not be opened are not evidence (external review)
                continue
            walk_urls(v, out)
    elif isinstance(obj, list):
        for v in obj:
            walk_urls(v, out)
    elif isinstance(obj, str) and obj.startswith(("http://", "https://")):
        out.add(norm_url(obj))


# Hosts that carry many different products: identity = host + product path/id, never host alone.
PLATFORM_ID = [
    (r"apps\.apple\.com|itunes\.apple\.com", r"/id(\d+)"),
    (r"play\.google\.com", r"[?&]id=([\w.]+)"),
    (r"chromewebstore\.google\.com|chrome\.google\.com", r"/detail/(?:[^/]+/)?([a-p]{32})"),
    (r"github\.com|gitlab\.com|huggingface\.co|bitbucket\.org", r"^/([^/?#]+/[^/?#]+)"),
    (r"producthunt\.com", r"/products/([^/?#]+)"),
    (r"devpost\.com", r"/software/([^/?#]+)"),
    (r"g2\.com", r"/products/([^/?#]+)"),
    (r"capterra\.[a-z.]+|getapp\.[a-z.]+|softwareadvice\.com", r"/p/(\d+)"),
    (r"npmjs\.com|pypi\.org", r"/(?:package|project)/([^/?#]+)"),
    (r"ycombinator\.com", r"/companies/([^/?#]+)"),
]


def product_id(url):
    """Stable product identity from a URL; None if the URL only names a vendor."""
    d = domain(url)
    if not d:
        return None
    path = urlparse(url).path + ("?" + urlparse(url).query if urlparse(url).query else "")
    for host, pat in PLATFORM_ID:
        if re.fullmatch(host, d) or re.search(host, d):
            m = re.search(pat, path if not pat.startswith("[?&]") else "?" + urlparse(url).query)
            return f"{d}:{m.group(1).lower()}" if m else None
    return d


def to_num(x):
    """Numeric value or None for 'unknown', '7', '7,5', '12+'; never raises (external review)."""
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    m = re.search(r"\d+(?:[.,]\d+)?", str(x))
    return float(m.group(0).replace(",", ".")) if m else None


def qkey(t, n=60):
    """Normalised quote prefix for verifier matching: case, quotes, ellipses and whitespace ignored (v2.3)."""
    t = re.sub(r"(\.\.\.|…)", " ", str(t)).lower()
    t = re.sub(r"[\"'“”‘’«»]", "", t)
    return re.sub(r"\s+", " ", t).strip()[:n]


def is_rejected(rejected, url, txt):
    u, k = norm_url(url), qkey(txt)
    return any(ru == u and rq and (k.startswith(rq) or rq.startswith(k)) for ru, rq in rejected) if k else False


def name_key(name):
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def key_of(name, url=""):
    """Competitor identity: product id from the URL (platform-aware), else normalised name.
    A bare platform URL without a product id never merges two products."""
    pid = product_id(url) if url else None
    if pid and ":" not in pid:  # vendor domain: one vendor can sell several products (v2.3)
        path = re.sub(r"/+$", "", urlparse(url).path.lower())
        return f"{pid}:{path}" if path else f"{pid}:{name_key(name)}"  # same page = same product; bare domain falls back to name
    return pid or ("name:" + name_key(name))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir")
    ap.add_argument("--max", type=int, default=12, help="competitors kept for scoring (rest go to appendix)")
    a = ap.parse_args()
    ev_dir = os.path.join(a.run_dir, "evidence")
    files = sorted(f for f in glob.glob(os.path.join(ev_dir, "*.json")) if os.path.basename(f) != "rejected.json")
    if not files:
        sys.exit(f"no evidence files in {ev_dir}")
    brief = {}
    bp = os.path.join(a.run_dir, "brief.json")
    if os.path.exists(bp):
        brief = json.load(open(bp, encoding="utf-8"))

    docs, bad = [], []
    for f in files:
        try:
            d = json.load(open(f, encoding="utf-8"))
        except json.JSONDecodeError as e:
            bad.append(f"{f}: {e}")
            continue
        if not isinstance(d, dict):
            bad.append(f"{f}: top level must be a JSON object, got {type(d).__name__}")
            continue
        docs.append((os.path.basename(f)[:-5], N.evidence_doc(d, os.path.basename(f)[:-5])))
    # verifier verdicts
    rejected, vstatus = set(), {}
    rank = {"contradicted": 4, "not-found": 3, "supported": 2, "blocked": 1}
    for name, d in docs:
        for c in [c for c in d.get("checks", []) if isinstance(c, dict)]:
            u = norm_url(c.get("url", ""))
            st = c.get("status", "")
            if st in ("not-found", "contradicted"):
                rejected.add((u, qkey(c.get("claim_or_quote", ""))))
            if st in rank and rank[st] > rank.get(vstatus.get(u), 0):
                vstatus[u] = st

    sources, blocked = {}, []
    for name, d in docs:
        urls = set()
        walk_urls(d, urls)
        for u in urls:
            sources.setdefault(u, {"url": u, "type": classify(u), "agents": [], "verification": vstatus.get(u, "unchecked")})["agents"].append(name)
        blocked += [dict(b, agent=name) if isinstance(b, dict) else {"url": str(b), "agent": name} for b in d.get("blocked", [])]

    comps = {}
    for name, d in docs:
        for c in (x for x in d.get("competitors", []) if isinstance(x, dict)):
            k = key_of(c.get("name", ""), c.get("url", ""))
            same_name = next((kk for kk, cc in comps.items() if name_key(cc["name"]) == name_key(c.get("name", ""))), None)
            vendor = lambda kk: kk.startswith("name:") or not any(re.search(h, kk.split(":")[0]) for h, _ in PLATFORM_ID)
            if same_name and (vendor(k) or vendor(same_name) or same_name.split(":")[0] == k.split(":")[0]):
                k = same_name
            cur = comps.setdefault(k, {"name": c.get("name"), "url": c.get("url", ""), "type": c.get("type", ""),
                                        "one_liner": c.get("one_liner", ""), "closeness_hints": [], "price": "unknown",
                                        "price_url": "", "sources": [], "found_by": []})
            cur["found_by"].append(name)
            h = to_num(c.get("closeness_hint"))
            if h is not None:
                cur["closeness_hints"].append(min(10.0, max(0.0, h)))
            if c.get("price") and str(c["price"]).lower() != "unknown":
                cur["price"], cur["price_url"] = c["price"], c.get("price_url", "")
            cur["sources"] += [norm_url(s) for s in c.get("sources", []) if s]
    by_name = {re.sub(r"[^a-z0-9]", "", str(c["name"]).lower()): k for k, c in comps.items()}

    quotes_total, too_long, reviews_claimed = 0, [], 0
    uniq_quotes, uniq_threads = set(), set()
    for name, d in docs:
        for r in (x for x in d.get("reviews", []) if isinstance(x, dict)):
            k = by_name.get(re.sub(r"[^a-z0-9]", "", str(r.get("name", "")).lower()))
            if k is None:
                k = key_of(r.get("name", ""), r.get("review_source_url", ""))
                comps[k] = {"name": r.get("name"), "url": "", "type": "", "one_liner": "", "closeness_hints": [],
                            "price": "unknown", "price_url": "", "sources": [], "found_by": [name]}
            c = comps[k]
            n_new = to_num(r.get("review_count")) if r.get("review_count") not in (None, "", "unknown") else None
            n_old = c.get("_best_n")
            has_rating = r.get("rating") not in (None, "", "unknown")
            if (has_rating or n_new is not None) and (n_old is None or (n_new or -1) > n_old or (c.get("rating") is None and has_rating and n_new is None and n_old <= 0)):
                for fld in ("rating", "rating_scale", "rating_min", "review_count", "review_source_url"):
                    c[fld] = r.get(fld) if r.get(fld) not in ("", "unknown") else None
                c["_best_n"] = n_new if n_new is not None else 0
            reviews_claimed += int(to_num(r.get("reviews_read")) or 0)
            kept = []
            for q in r.get("complaints", []) + r.get("praise", []):
                txt = str(q.get("quote", "")).strip()
                if is_rejected(rejected, q.get("url", ""), txt):
                    continue
                quotes_total += 1
                uniq_quotes.add((norm_url(q.get("url", "")), re.sub(r"\W+", " ", txt.lower()).strip()))
                if len(txt.split()) > QUOTE_MAX_WORDS:
                    too_long.append(f"{r.get('name')}: {txt[:60]}...")
                kept.append(q)
            comp_q = [q for q in kept if q in r.get("complaints", []) and q.get("relates_to_our_job", True)]
            c["complaint_themes"] = sorted({q.get("theme", "") for q in comp_q if q.get("theme")})
            c["top_complaint"] = r.get("top_complaint") or (c["complaint_themes"][0] if c["complaint_themes"] else "")
            if r.get("review_source_url"):
                c["sources"].insert(0, norm_url(r["review_source_url"]))
        for p in (x for x in d.get("pains", []) if isinstance(x, dict)):
            for q in p.get("quotes", []):
                if is_rejected(rejected, q.get("url", ""), q.get("quote", "")):
                    continue
                quotes_total += 1
                uniq_threads.add(norm_url(q.get("url", "")))
                uniq_quotes.add((norm_url(q.get("url", "")), re.sub(r"\W+", " ", str(q.get("quote", "")).lower()).strip()))
                if len(str(q.get("quote", "")).split()) > QUOTE_MAX_WORDS:
                    too_long.append(f"pain: {str(q.get('quote'))[:60]}...")
        for m in (x for x in d.get("momentum", []) if isinstance(x, dict)):
            k = by_name.get(re.sub(r"[^a-z0-9]", "", str(m.get("name", "")).lower()))
            if k and to_num(m.get("momentum_hint")) is not None:
                comps[k].setdefault("momentum_hints", []).append(to_num(m["momentum_hint"]))

    for c in comps.values():
        c["sources"] = list(dict.fromkeys(c["sources"]))
        c.pop("_best_n", None)
        h = c.pop("closeness_hints")
        c["closeness_hint"] = round(sorted(h)[len(h) // 2], 1) if h else None
    ranked = sorted(comps.values(), key=lambda c: (-(c["closeness_hint"] or 0), -len(c["found_by"])))
    keep, appendix = ranked[:a.max], ranked[a.max:]
    used_types = {s["type"] for s in sources.values()} - {"vendor-or-other"}
    if any(s["type"] == "vendor-or-other" for s in sources.values()):
        used_types.add("vendor-docs-pricing")

    with open(os.path.join(ev_dir, "rejected.json"), "w", encoding="utf-8") as fh:
        json.dump([{"url": u, "quote_start": q} for u, q in sorted(rejected)], fh, indent=2, ensure_ascii=False)
    with open(os.path.join(ev_dir, "sources.jsonl"), "w", encoding="utf-8") as fh:
        for s in sources.values():
            fh.write(json.dumps(s, ensure_ascii=False) + "\n")
    with open(os.path.join(a.run_dir, "competitors.json"), "w", encoding="utf-8") as fh:
        json.dump({"scored": keep, "appendix": appendix}, fh, indent=2, ensure_ascii=False)
    base = {
        "idea": brief.get("idea", ""),
        "space_definition": brief.get("space_definition", ""),
        "base_rate": brief.get("base_rate", 0.10),
        "evidence": {"reviews_read": len(uniq_quotes) + len(uniq_threads - {u for u, _ in uniq_quotes}),
                     "reviews_read_claimed": reviews_claimed, "unique_quotes": len(uniq_quotes),
                     "unique_threads": len(uniq_threads),
                     "verified_supported": sum(1 for s in sources.values() if s["verification"] == "supported"),
                     "verified_failed": sum(1 for s in sources.values() if s["verification"] in ("not-found", "contradicted")),
                     "unchecked": sum(1 for s in sources.values() if s["verification"] == "unchecked"), "source_types": len(used_types), "source_type_list": sorted(used_types),
                     "urls": len(sources), "quotes": quotes_total, "quotes_too_long": len(too_long),
                     "blocked": len(blocked), "verifier_rejections": len(rejected)},
        "competitors": [{"name": c["name"], "type": c.get("type", ""), "closeness": None, "closeness_hint": c["closeness_hint"],
                         "rating": c.get("rating"), "rating_scale": c.get("rating_scale", 5), "rating_min": c.get("rating_min", 1),
                         "review_count": c.get("review_count"), "momentum": None, "complaint_severity": None,
                         "price": c.get("price", "unknown"), "top_complaint": c.get("top_complaint", ""),
                         "sources": c["sources"]} for c in keep],
        "factors": {k: {"score": None, "uncertainty": 1.5, "evidence": "", "source": ""}
                    for k in ("gap_severity", "distribution", "open_space", "unfair_advantage", "buildability", "switching_ease")},
        "long_term": {k: {"score": None, "uncertainty": 1.5, "evidence": "", "source": ""}
                      for k in ("problem_reality", "ai_wrapper_risk", "scalability", "durability_5y")},
        "hackathon_fit": {"criteria": {n: {"weight": w, "score": None, "note": ""} for n, w in (brief.get("hackathon_criteria") or {}).items()}},
        "rule_compliance": None,
    }
    base["factors"]["open_space"]["score"] = "auto"
    with open(os.path.join(a.run_dir, "scores.base.json"), "w", encoding="utf-8") as fh:
        json.dump(base, fh, indent=2, ensure_ascii=False)

    print(f"evidence files: {len(docs)} | urls: {len(sources)} | source types: {len(used_types)} {sorted(used_types)}")
    ev = base["evidence"]
    print(f"competitors: {len(comps)} (scored {len(keep)}, appendix {len(appendix)}) | unique evidence items: {ev['reviews_read']} "
          f"(quotes {ev['unique_quotes']}, threads {ev['unique_threads']}; reviews claimed read by agents: {reviews_claimed})")
    print(f"verification: supported {ev['verified_supported']} | failed {ev['verified_failed']} | unchecked {ev['unchecked']} of {len(sources)} urls")
    print(f"blocked: {len(blocked)} | verifier rejections: {len(rejected)}")
    for b in bad:
        print("ERROR invalid JSON:", b)
    for n_ in N.NOTES[:20]:
        print("CLEANED:", n_)
    for t in too_long[:10]:
        print(f"WARN quote > {QUOTE_MAX_WORDS} words (shorten to one sentence):", t)
    missing = [c["name"] for c in keep if not c.get("review_count") and not c.get("rating")]
    if missing:
        print("TODO review data missing for:", ", ".join(missing))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
