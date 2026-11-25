"""Strict schema check. Returns (valid_preds, errors). A predicate that validate() would
silently drop (unknown attr, unknown op, missing/misplaced numeric field, bad set) is reported as an error with a message
that can be fed back to the compiler for one repair attempt."""
from validate import parse_json, validate, ATTRS, REGIONS
OPS = {"ge", "le", "lt", "range", "in", "disclose"}
def check(text):
    obj = parse_json(text); errs = []
    if not isinstance(obj, dict) or not isinstance(obj.get("predicates"), list):
        return [], ["output is not a JSON object with a 'predicates' list"]
    for i, p in enumerate(obj["predicates"]):
        if not isinstance(p, dict): errs.append(f"predicate {i} is not an object"); continue
        if len(validate({"predicates": [p]})) == 1: continue
        a, op = p.get("attr"), p.get("op")
        if a not in ATTRS: errs.append(f"predicate {i}: unknown attribute '{a}'; allowed: {sorted(ATTRS)}")
        elif op not in OPS: errs.append(f"predicate {i}: unknown op '{op}'")
        elif op in ("ge", "le", "lt"): errs.append(f"predicate {i}: op '{op}' needs a numeric field 'a' (got keys {sorted(p)})")
        elif op == "range": errs.append(f"predicate {i}: op 'range' needs numeric fields 'a' and 'b'")
        elif op == "in": errs.append(f"predicate {i}: op 'in' needs a non-empty 'set' of valid values")
        else: errs.append(f"predicate {i}: invalid predicate {p}")
    return validate(obj), errs
