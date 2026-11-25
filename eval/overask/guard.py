"""Deterministic policy guard in the V3 compiler (applied after schema validation + pruning). Rules:
 G1 no set-membership ('in') on numeric sensitive attributes (equality in disguise);
 G2 at most ONE predicate per sensitive attribute per request (nested/overlapping thresholds dropped after the first);
 G3 two-sided ranges must have width >= 25% of the upper bound (and >= MIN_ABS); narrower ranges -> rejected
    (ge a & le a equality is a width-0 range);
 G4 per-counterparty session ledger: <= BUDGET predicates per (counterparty, attribute) across all rounds; further ones rejected.
qualification_level (public grade 1-5), iso9001 (0/1) and region are not treated as sensitive numerics."""
SENS = {"quote", "insured_amount", "annual_revenue", "employee_count", "years_in_business", "safety_incidents_3y"}
MIN_ABS = {"quote": 10000, "insured_amount": 100000, "annual_revenue": 100000, "employee_count": 10, "years_in_business": 3, "safety_incidents_3y": 2}
REL_W = 0.25; BUDGET = 2
class Ledger:
    def __init__(self): self.n = {}
def guard(preds, counterparty="cp", ledger=None, rel_w=None, budget=None):
    """rel_w/budget: optional overrides (None -> module REL_W/BUDGET; default behaviour unchanged)."""
    rel_w = REL_W if rel_w is None else rel_w; budget = BUDGET if budget is None else budget
    ledger = ledger or Ledger(); out, rej, seen = [], [], {}
    # merge ge/le pairs on same attr into a range so G3 sees them
    by = {}
    for p in preds: by.setdefault(p["attr"], []).append(p)
    merged = []
    for a, ps in by.items():
        g = [p for p in ps if p["op"] == "ge"]; l = [p for p in ps if p["op"] in ("le", "lt")]
        if a in SENS and len(ps) == 2 and len(g) == 1 and len(l) == 1:
            merged.append({"attr": a, "op": "range", "a": g[0]["a"], "b": l[0]["a"] - (1 if l[0]["op"] == "lt" else 0)})
        else: merged += ps
    for p in merged:
        a = p["attr"]
        if a in SENS:
            if p["op"] == "in": rej.append((p, "G1 numeric set")); continue
            if seen.get(a): rej.append((p, "G2 >1 predicate on attr")); continue
            if p["op"] == "range" and (p["b"] - p["a"] < max(MIN_ABS[a], rel_w * max(p["b"], 1))): rej.append((p, "G3 range too narrow")); continue
            k = (counterparty, a)
            if ledger.n.get(k, 0) >= budget: rej.append((p, "G4 session budget")); continue
            ledger.n[k] = ledger.n.get(k, 0) + 1; seen[a] = True
        out.append(p)
    return out, rej
