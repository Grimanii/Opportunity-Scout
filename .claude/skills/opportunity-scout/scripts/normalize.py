"""Type normalisation for agent and judge JSON (v2.2). Imported by merge_evidence.py and panel.py.

Agents are language models: they write null, "unknown", "12+", a string where a list
belongs, or one object where a list belongs. Every field the scripts read goes through
here, so a malformed value is dropped (and reported) instead of crashing the pipeline.
"""
import re

NOTES = []


def note(msg):
    if len(NOTES) < 200:
        NOTES.append(msg)


def to_num(x):
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    if isinstance(x, str):
        m = re.search(r"-?\d+(?:[.,]\d+)?", x)
        return float(m.group(0).replace(",", ".")) if m else None
    return None


def as_bool(x):
    if isinstance(x, bool):
        return x
    s = str(x).strip().lower() if isinstance(x, (str, int, float)) else ""
    return True if s in ("true", "pass", "passed", "yes", "ok", "1") else False if s in ("false", "fail", "failed", "no", "0") else None


def as_str(x):
    if isinstance(x, str):
        return x.strip()
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return str(x)
    return ""


def as_url(x):
    s = as_str(x)
    return s if s.startswith(("http://", "https://")) else ""


def as_urls(x):
    items = x if isinstance(x, list) else [x]
    return [u for u in (as_url(i) for i in items) if u]


def as_list(x, where=""):
    if isinstance(x, list):
        out = [i for i in x if isinstance(i, dict)]
        if len(out) < len(x):
            note(f"{where}: {len(x) - len(out)} non-object entries dropped")
        return out
    if isinstance(x, dict):
        note(f"{where}: single object wrapped in a list")
        return [x]
    if x not in (None, "", []):
        note(f"{where}: expected a list, got {type(x).__name__}; ignored")
    return []


def clip(v, lo=0.0, hi=10.0, where=""):
    if v is None:
        return None
    if not lo <= v <= hi:
        note(f"{where}: {v} outside [{lo}, {hi}]; dropped")
        return None
    return v


def count_val(x):
    """Keep review counts as int or plain string for score.py's parser; drop junk types."""
    if isinstance(x, bool) or x is None or isinstance(x, (list, dict)):
        return None
    if isinstance(x, (int, float)):
        return int(x) if x >= 0 else None
    s = x.strip()
    return s or None


def quote(q, where):
    return {"theme": as_str(q.get("theme")), "quote": as_str(q.get("quote")), "url": as_url(q.get("url")),
            "date": as_str(q.get("date")), "relates_to_our_job": as_bool(q.get("relates_to_our_job")) is not False}


def evidence_doc(d, name):
    """Normalise one agent evidence file in place-compatible form."""
    out = {"agent": as_str(d.get("agent")) or name, "role": as_str(d.get("role"))}
    out["blocked"] = [b if isinstance(b, dict) else {"url": as_str(b)} for b in (d.get("blocked") if isinstance(d.get("blocked"), list) else [])]
    comps = []
    for c in as_list(d.get("competitors"), f"{name}.competitors"):
        nm = as_str(c.get("name"))
        if not nm:
            note(f"{name}: competitor without a name dropped")
            continue
        comps.append({"name": nm, "url": as_url(c.get("url")), "type": as_str(c.get("type")),
                      "one_liner": as_str(c.get("one_liner")), "target_user": as_str(c.get("target_user")),
                      "closeness_hint": clip(to_num(c.get("closeness_hint")), where=f"{name}.{nm}.closeness_hint"),
                      "price": as_str(c.get("price")) or "unknown", "price_url": as_url(c.get("price_url")),
                      "sources": as_urls(c.get("sources"))})
    out["competitors"] = comps
    revs = []
    for r in as_list(d.get("reviews"), f"{name}.reviews"):
        nm = as_str(r.get("name"))
        if not nm:
            continue
        scale = to_num(r.get("rating_scale"))
        scale = scale if scale and 2 <= scale <= 100 else 5.0
        rmin = to_num(r.get("rating_min"))
        rmin = rmin if rmin is not None and 0 <= rmin < scale else 1.0
        rating = clip(to_num(r.get("rating")) if not isinstance(r.get("rating"), str) or re.fullmatch(r"\s*\d+(?:[.,]\d+)?\s*(/\s*\d+)?\s*", r.get("rating") or "") else None,
                      rmin, scale, f"{name}.{nm}.rating")
        revs.append({"name": nm, "review_source_url": as_url(r.get("review_source_url")), "rating": rating,
                     "rating_scale": scale, "rating_min": rmin, "review_count": count_val(r.get("review_count")),
                     "reviews_read": to_num(r.get("reviews_read")) or 0,
                     "praise": [quote(q, name) for q in as_list(r.get("praise"), f"{name}.{nm}.praise")],
                     "complaints": [quote(q, name) for q in as_list(r.get("complaints"), f"{name}.{nm}.complaints")],
                     "top_complaint": as_str(r.get("top_complaint"))})
    out["reviews"] = revs
    out["pains"] = [{"pain": as_str(p.get("pain")), "quotes": [quote(q, name) for q in as_list(p.get("quotes"), f"{name}.pains.quotes")]}
                    for p in as_list(d.get("pains"), f"{name}.pains")]
    out["momentum"] = [{"name": as_str(m.get("name")), "momentum_hint": clip(to_num(m.get("momentum_hint")), where=f"{name}.momentum"),
                        "url": as_url(m.get("url")), "date": as_str(m.get("date")), "signal": as_str(m.get("signal"))}
                       for m in as_list(d.get("momentum"), f"{name}.momentum")]
    out["checks"] = [{"url": as_url(c.get("url")), "status": as_str(c.get("status")).lower(),
                      "claim_or_quote": as_str(c.get("claim_or_quote"))} for c in as_list(d.get("checks"), f"{name}.checks")]
    # keep other role payloads (skeptic, market lists) for URL harvesting, minus 'blocked'
    for k, v in d.items():
        if k not in out and k != "blocked":
            out[k] = v
    return out


def judge_doc(j, name):
    if not isinstance(j, dict):
        return None
    f = j.get("factors")
    if not isinstance(f, dict):
        note(f"{name}: no 'factors' object")
        return None
    factors = {}
    for k, v in f.items():
        if isinstance(v, dict):
            factors[k] = v
        elif to_num(v) is not None or as_str(v).lower() == "auto":
            factors[k] = {"score": v}
            note(f"{name}.factors.{k}: bare value wrapped as score")
        else:
            note(f"{name}.factors.{k}: unusable value dropped")
    hf = j.get("hackathon_fit")
    hf = {k: (v if isinstance(v, dict) else {"score": v}) for k, v in hf.items()} if isinstance(hf, dict) else {}
    rc = j.get("rule_compliance") if isinstance(j.get("rule_compliance"), dict) else None
    lt = j.get("long_term")
    long_term = {}
    for k, v in (lt.items() if isinstance(lt, dict) else []):
        if isinstance(v, dict):
            long_term[k] = v
        elif to_num(v) is not None:
            long_term[k] = {"score": v}
            note(f"{name}.long_term.{k}: bare value wrapped as score")
    if not isinstance(lt, dict):
        note(f"{name}: no 'long_term' object (v2.3 checks: problem_reality, ai_wrapper_risk, scalability, durability_5y)")
    return {"judge": as_str(j.get("judge")) or name, "factors": factors, "long_term": long_term, "hackathon_fit": hf, "rule_compliance": rc,
            "competitors": [c for c in as_list(j.get("competitors"), f"{name}.competitors") if as_str(c.get("name"))]}
