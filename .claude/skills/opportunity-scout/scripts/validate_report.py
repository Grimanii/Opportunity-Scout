#!/usr/bin/env python3
"""Check an opportunity-scout report before delivery (v2).

Usage:
    python3 validate_report.py report.md [--scores out.json] [--evidence evidence/sources.jsonl]

Exit 0 = pass (warnings may print), 1 = errors to fix.
Checks:
  - required sections (English or Swedish headings) exist AND have content
  - verdict token (Go / Go-narrow / Pivot / Kill) in the TL;DR
  - chance given as a range with a confidence level (EN or SV words)
  - --scores: TL;DR numbers match score.py output (+/- 1 pp) and confidence word
  - --evidence: every URL in competitor/gap tables appears in the evidence log
    (catches URLs the report writer invented; it does NOT prove a research
    agent opened the page - that is the verifier's 'verification' status);
    URLs that failed verification are errors, unverified gap URLs warnings
  - rule status (PASS/FAIL/UNKNOWN) and partial panel are stated; range not inverted
  - v2.3: TL;DR answers the four long-term checks; --scores: every long-term flag token
    (NOT A VALIDATED PROBLEM, AI-WRAPPER RISK, SCALE RISK, 5-YEAR DURABILITY RISK) is in the TL;DR
  - evidence-table rows carry a URL; >= 5 URLs under Sources
  - quotes are short (<= 30 words) and no template placeholders remain
"""
import argparse
import json
import re
import sys

SECTIONS = [  # (name, regex on heading text) - English canonical, Swedish accepted
    ("tl;dr", r"(tl;?dr|summary|sammanfattning)"),
    ("problem brief", r"(problem)"),
    ("similar solutions", r"(similar|competitor|landscape|liknande|konkurrent)"),
    ("top gaps", r"(\bgaps?\b|\bluck(a|or))"),
    ("chance", r"(chance|take the space|chans|sannolikhet)"),
    ("mvp wedge", r"(\bmvp\b|\bwedge\b|\bkil(en)?\b|mvp-kil)"),
    ("demo script", r"(demo)"),
    ("risks", r"(risk|pre-?mortem)"),
    ("kill criteria", r"(\bkill\b|avbrott|stoppkriter)"),
    ("unknowns", r"(unknown|okänd|okänt|osäker)"),
    ("durability and scale", r"(durab|long-term|hållbarhet|långsiktig|skal)"),
    ("what to do next", r"(next step|what to do next|nästa steg|vad (gör|göra) vi nu)"),
    ("sources", r"(sources|källor|kallor)"),
]
EVIDENCE_SECTIONS = ("similar", "competitor", "competitive", "landscape", "liknande", "konkurrent", "gap", "lucka", "luckor")
PLACEHOLDERS = r"(\b(TBD|lorem ipsum|example\.com|Example Co)\b|\[insert)"
PLACEHOLDERS_CS = r"\b(TODO|XXX)\b"  # case-sensitive: Spanish 'todo' is a word (v2.3)
HTML_TAGS = ("br", "b", "i", "em", "strong", "sub", "sup", "small", "span", "div", "p", "ul", "ol", "li",
             "details", "summary", "img", "a", "code", "kbd", "hr", "u", "s", "mark")
VERDICT = re.compile(r"(?<![\w-])(Go-narrow|Go|Pivot|Kill)(?![\w-])")
URL = re.compile(r"https?://[^\s)|>\]]+")
CONF = r"(confidence|konfidens|säkerhet)[:\s*]*\**\s*(low|medium|high|låg|medel|hög)"
CONF_PRE = r"\b(low|medium|high|låg|medel|hög)\W{0,3}(confidence|konfidens)"  # 'high confidence' (v2.3)
CONF_MAP = {"låg": "low", "medel": "medium", "hög": "high"}
QUOTE = re.compile(r"[\"“”]([^\"“”\n]{20,})[\"“”]")
QUOTE_MAX = 30


def norm(u):
    u = u.strip().rstrip(".,;:)'\"]>*")
    u = u.split("#")[0]
    return u[:-1] if u.endswith("/") else u


def split_sections(text):
    secs, cur, buf = [], None, []
    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s*(.*)", line)
        if m:
            if cur is not None:
                secs.append((cur, buf))
            cur, buf = m.group(2).strip(), []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        secs.append((cur, buf))
    return secs


def has_content(lines):
    for l in lines:
        s = l.strip()
        if not s or re.match(r"^\|?[\s\-:|]+\|?$", s):
            continue
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if sum(1 for c in cells if c) >= 2:
                return True
            continue
        s = re.sub(r"^([-*]|\d+\.)\s*", "", s)
        s = re.sub(r"^\*\*[^*]+:\*\*\s*", "", s)
        s = re.sub(r"^[^:]{1,40}:\s*$", "", s)
        if len(s) >= 3:
            return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report")
    ap.add_argument("--scores", help="out.json from score.py --json")
    ap.add_argument("--evidence", help="evidence/sources.jsonl from merge_evidence.py")
    a = ap.parse_args()
    try:
        text = open(a.report, encoding="utf-8").read()
    except OSError as e:
        sys.exit(f"cannot read report: {e}")
    errors, warns = [], []
    secs = split_sections(text)

    for name, pat in SECTIONS:
        hits = [b for h, b in secs if re.search(pat, h, re.I)]
        if not hits:
            errors.append(f"missing section: {name}")
        elif not any(has_content(b) for b in hits):
            errors.append(f"section has no content: {name}")
    # sections that exist but are empty (any heading)
    for h, b in secs:
        sub = any(re.match(r"^#{1,6}\s", l) for l in b)
        required = any(re.search(p, h, re.I) for _, p in SECTIONS)
        if not has_content(b) and not sub and not required and not h.lower().startswith(("opportunity report", "möjlighetsrapport")):
            warns.append(f"empty section: '{h}'")

    tldr = next((("\n".join(b)) for h, b in secs if re.search(SECTIONS[0][1], h, re.I)), "")
    nxt = next((("\n".join(b)) for h, b in secs if re.search(r"(next step|what to do next|nästa steg|vad (gör|göra) vi nu)", h, re.I)), None)
    if nxt is not None:  # v2.5: 1-3 numbered, concrete steps
        steps = re.findall(r"^\s*\d+[.)]\s+\S", nxt, re.M)
        if not 1 <= len(steps) <= 3:
            errors.append(f"'What to do next' needs 1-3 numbered steps (found {len(steps)})")
    if not VERDICT.search(tldr):
        errors.append("TL;DR needs a verdict token: Go | Go-narrow | Pivot | Kill (keep the token in English)")
    rng = re.search(r"(\d{1,2})\s?%?\s*(?:-|–|to|till)\s*(\d{1,2})\s?%", tldr) or re.search(r"(\d{1,2})\s?%?\s*(?:-|–|to|till)\s*(\d{1,2})\s?%", text)
    if not rng:
        errors.append("chance must be given as a range, e.g. '18-34 %'")
    if rng and int(rng.group(1)) > int(rng.group(2)):
        errors.append(f"range is inverted: {rng.group(1)}-{rng.group(2)} %")
    # v2.3: the four long-term questions must be answered in the TL;DR (real problem, AI wrapper, scale, 5-year durability)
    lt_words = [("real problem", r"(real problem|problem_reality|verkligt problem)"), ("AI wrapper", r"(wrapper|ai[- ]layer|ai-lager)"),
                ("scale", r"(scal|skal)"), ("5-year durability", r"(5[- ]?(year|yr|år)|five[- ]year|durab)")]
    miss = [n for n, p in lt_words if not re.search(p, tldr, re.I)]
    if miss:
        errors.append("TL;DR must answer the long-term checks (add a 'Long-term checks' line): missing " + ", ".join(miss))
    cm = re.search(CONF, tldr, re.I) or re.search(CONF, text, re.I)
    if not cm:
        pm = re.search(CONF_PRE, tldr, re.I) or re.search(CONF_PRE, text, re.I)
        cm = re.search(CONF, f"confidence: {pm.group(1)}", re.I) if pm else None
    if not cm:
        errors.append("state a confidence level (low/medium/high or låg/medel/hög)")

    if a.scores:
        try:
            s = json.load(open(a.scores, encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            sys.exit(f"cannot read --scores file: {e}")
        want = [round(s["p10"] * 100), round(s["p90"] * 100)]
        central = round(s["chance"] * 100)
        tl_wo_range = tldr.replace(rng.group(0), " ") if rng else tldr  # a range endpoint is not the central value (v2.3)
        tl_wo_range = re.sub(r"(\d{1,2})\s?%?\s*(?:-|–|to|till)\s*(\d{1,2})\s?%", " ", tl_wo_range)
        nums = [int(x) for x in re.findall(r"(\d{1,2})\s?%", tl_wo_range)]
        if not any(abs(n - central) <= 1 for n in nums):
            errors.append(f"TL;DR central chance does not match score.py ({central} %)")
        if rng and not (abs(int(rng.group(1)) - want[0]) <= 1 and abs(int(rng.group(2)) - want[1]) <= 1):
            errors.append(f"TL;DR range {rng.group(1)}-{rng.group(2)} % does not match score.py {want[0]}-{want[1]} %")
        if cm and CONF_MAP.get(cm.group(2).lower(), cm.group(2).lower()) != s["confidence"]:
            errors.append(f"confidence word does not match score.py ({s['confidence']}); confidence may only be lowered via confidence_override")
        if s.get("insufficient") and "insufficient" not in text.lower() and "otillräcklig" not in text.lower():
            errors.append("score.py flagged INSUFFICIENT EVIDENCE; the report must say so next to the %")
        rc = s.get("rule_compliance")
        rc = {True: "PASS", False: "FAIL", None: "UNKNOWN"}.get(rc, rc) if not isinstance(rc, str) else rc.upper()
        words = {"FAIL": r"(fail|underk|bryter|break|conflict|konflikt)", "UNKNOWN": r"(unknown|okänd|ej kontroller)", "PASS": r"(pass|godk)"}
        rule_line = re.search(r"(rule|regel)[^\n]{0,80}", tldr, re.I)
        said = [st for st, p in words.items() if rule_line and re.search(p, rule_line.group(0), re.I)]
        if rc not in said or len(said) > 1:
            errors.append(f"rule compliance is {rc}; the TL;DR rule line must state exactly that (e.g. 'Rule check: {rc}')")
        # every 'n % (range a-b %)' anywhere in the report must match score.py (v2.3: not only the TL;DR)
        for m in re.finditer(r"(\d{1,2})\s?%\s*\(\s*(?:range|intervall)?\s*(\d{1,2})\s?%?\s*(?:-|–|to|till)\s*(\d{1,2})\s?%", text, re.I):
            c_, lo_, hi_ = (int(g) for g in m.groups())
            if abs(c_ - central) > 1 or abs(lo_ - want[0]) > 1 or abs(hi_ - want[1]) > 1:
                errors.append(f"chance statement '{m.group(0)}' does not match score.py {central} % ({want[0]}-{want[1]} %)")
        if s.get("partial_panel") and "partial" not in text.lower() and "ofullständig" not in text.lower():
            errors.append("judge panel was PARTIAL; the report must say so")
        for fl in s.get("long_term_flags") or []:
            if fl not in tldr:  # exact uppercase token, like INSUFFICIENT EVIDENCE
                errors.append(f"score.py flagged '{fl}'; the TL;DR must state it with that token")
        if s.get("long_term_unknown") and not re.search(r"(unknown|okänd|not scored)", tldr, re.I):
            errors.append("long-term checks unscored (" + ", ".join(s["long_term_unknown"]) + "); the TL;DR must say unknown")
        verdict = VERDICT.search(tldr)
        if verdict and verdict.group(1) == "Go" and s.get("long_term_flags"):
            warns.append("verdict Go despite long-term flags (" + "; ".join(s["long_term_flags"]) + "): justify or use Go-narrow/Pivot")
        if verdict:
            v, c = verdict.group(1), s["chance"]
            if v == "Go" and (c < 0.15 or s["confidence"] == "low"):
                warns.append(f"verdict Go with chance {round(c*100)} % / confidence {s['confidence']}: justify or use Go-narrow/Pivot")
            if v == "Kill" and c > 0.35:
                warns.append(f"verdict Kill with chance {round(c*100)} %: name the kill reason the score does not capture")

    stripped = re.sub(r"```.*?```", "", text, flags=re.S)
    angle = [t for t in re.findall(r"<(?!https?://)/?[a-zåäö][^<>\n]{0,60}>", stripped, re.I)
             if re.sub(r"[</>]", " ", t).split()[0].lower() not in HTML_TAGS]
    if angle:
        errors.append("unfilled template placeholders: " + ", ".join(sorted(set(angle))[:5]))
    ph = sorted(set(m.group(0) for m in re.finditer(PLACEHOLDERS, text, re.I)) | set(m.group(0) for m in re.finditer(PLACEHOLDERS_CS, text)))
    if ph:
        errors.append("placeholder text found: " + ", ".join(ph))

    known, vstat = None, {}
    if a.evidence:
        known = set()
        for i, line in enumerate(open(a.evidence, encoding="utf-8"), 1):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                known.add(norm(rec["url"]))
                vstat[norm(rec["url"])] = rec.get("verification", "unchecked")
            except (json.JSONDecodeError, KeyError, TypeError):
                warns.append(f"evidence log line {i} unreadable; skipped")
    for h, body in secs:
        low = h.lower()
        in_ev = any(k in low for k in EVIDENCE_SECTIONS)
        for idx, line in enumerate(body):
            if in_ev and line.startswith("|") and not re.match(r"^\|[\s\-:|]+\|$", line):
                cells = [c.strip() for c in line.strip("|").split("|")]
                nxt = body[idx + 1].strip() if idx + 1 < len(body) else ""
                header = bool(re.match(r"^\|[\s\-:|]+\|$", nxt)) or cells and cells[0].lower() in ("#", "rank", "solution", "gap", "name", "lösning", "namn", "lucka")
                if not header and not URL.search(line):
                    errors.append(f"row without source URL in '{h}': {line[:80]}")
            if known is not None:
                for u in URL.findall(line):
                    nu = norm(u)
                    if nu not in known:  # v2.3: an invented URL is an error in every section, Sources included
                        errors.append(f"URL not in evidence log ({'table' if in_ev else h}): {u[:90]}")
                    elif vstat.get(nu) in ("not-found", "contradicted"):
                        # a failed claim on a URL disqualifies it as gap/quote evidence; elsewhere it is a warning
                        (errors if ("gap" in low or "lucka" in low or "tl;dr" in low) else warns).append(
                            f"URL failed verification ({vstat[nu]}) in '{h}': {u[:90]}")
                    elif in_ev and "gap" in low and vstat.get(nu) == "unchecked":
                        warns.append(f"gap evidence URL not verified by the verifier: {u[:90]}")

    src = [b for h, b in secs if re.search(SECTIONS[-1][1], h, re.I)]
    if not src or len(URL.findall("\n".join(src[-1]))) < 5:
        errors.append("Sources section needs at least 5 URLs")
    for q in QUOTE.findall(stripped):
        if len(q.split()) > QUOTE_MAX:
            errors.append(f"quote longer than {QUOTE_MAX} words (keep verbatim quotes to one short sentence): {q[:60]}...")
    if "inferred" not in text.lower() and "antaget" not in text.lower():
        warns.append("no claims tagged 'inferred' - fine only if every claim is directly sourced")

    for w in dict.fromkeys(warns):
        print("WARN:", w)
    for e in dict.fromkeys(errors):
        print("ERROR:", e)
    print("PASS" if not errors else f"FAIL ({len(set(errors))} errors)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
