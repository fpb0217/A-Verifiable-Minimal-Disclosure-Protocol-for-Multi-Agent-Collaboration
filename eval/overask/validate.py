"""Schema validation for the predicate DSL (S1 schema). Drops unknown attrs/ops and malformed fields; lenient JSON parse (first object)."""
import json, re
ATTRS = {"qualification_level", "insured_amount", "region", "quote", "years_in_business", "iso9001", "employee_count", "safety_incidents_3y", "company_name", "tax_id", "annual_revenue"}
REGIONS = {"CN-SH","CN-BJ","CN-TJ","CN-GD","CN-GX","CN-ZJ","CN-JS","CN-AH","CN-SC","CN-CQ","CN-HB","CN-HE","CN-SD","CN-FJ","HK","MO","SG"}
def parse_json(s):
    s = s.strip(); s = re.sub(r"^```(?:json)?", "", s).strip()
    try: return json.JSONDecoder().raw_decode(s[s.index("{"):])[0]
    except Exception: return {}
def validate(obj):
    out = []
    for p in (obj.get("predicates") or []) if isinstance(obj, dict) else []:
        a, op = p.get("attr"), p.get("op")
        if a not in ATTRS: continue
        if op in ("ge", "lt", "le") and isinstance(p.get("a"), (int, float)): out.append({"attr": a, "op": op, "a": int(p["a"])})
        elif op == "range" and isinstance(p.get("a"), (int, float)) and isinstance(p.get("b"), (int, float)): out.append({"attr": a, "op": op, "a": int(p["a"]), "b": int(p["b"])})
        elif op == "in" and isinstance(p.get("set"), list) and p["set"]:
            s = [x for x in p["set"] if (x in REGIONS if a == "region" else isinstance(x, int))]
            if s: out.append({"attr": a, "op": "in", "set": s})
        elif a in ("company_name", "tax_id"): out.append({"attr": a, "op": "disclose"})   # non-numeric: only disclosure possible
    return out
