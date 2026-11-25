"""Rescore the S1 minimal-request compile eval (noir_baselines/llm_s1) from CACHED outputs only (no API calls).
Canonicalises each predicate to an integer-domain acceptance set, so ops that accept the same values are equal."""
import json, sys
import os; ROOT = os.environ.get("MINREQ_ROOT") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.join(ROOT, "noir_baselines", "llm_s1"))
from parse_eval_s1 import score, content
TB = os.path.join(ROOT, "noir_baselines")
DOM = {"qualification_level": (1, 5), "iso9001": (0, 1)}            # finite domains stated in schema
NONNEG = 0                                                          # counts/amounts are non-negative ints
def canon(p):
    a, op = p["attr"], p["op"]
    if op == "in" and a != "region" and all(isinstance(x, int) for x in p["set"]):
        lo, hi = DOM.get(a, (NONNEG, None)); return (a, "int", tuple(sorted(x for x in p["set"] if x >= lo and (hi is None or x <= hi))))
    if op == "in": return (a, "set", tuple(sorted(map(str, p["set"]))))
    lo, hi = DOM.get(a, (NONNEG, None))
    if op == "ge": lo = max(lo, p["a"])
    elif op == "le": hi = p["a"] if hi is None else min(hi, p["a"])
    elif op == "lt": hi = p["a"] - 1 if hi is None else min(hi, p["a"] - 1)
    elif op == "range": lo, hi = max(lo, p["a"]), (p["b"] if hi is None else min(hi, p["b"]))
    if a in DOM: return (a, "int", tuple(range(lo, hi + 1)))     # finite: enumerate
    return (a, "interval", lo, hi)
RAWF = sys.argv[1] if len(sys.argv) > 1 else f"{TB}/results/llm_s1_raw.jsonl"; OUTF = sys.argv[2] if len(sys.argv) > 2 else "results/compile_rescore.json"
cache = {json.loads(l)["request"]: json.loads(l) for l in open(RAWF)}
rows = [json.loads(l) for l in open(f"{TB}/llm_s1/dataset_s1.jsonl")]
out = []
for r in rows:
    try: pred = json.loads(content(cache[r["request"]]["response"]))
    except Exception: pred = {"predicates": []}
    s = score(pred, r["gold"])
    G = {canon(g) for g in r["gold"]["predicates"]}; P = {canon(p) for p in pred["predicates"]}
    Ga = {g[0] for g in G}; Pa = {p[0] for p in P}; Pm = {p[0]: p for p in P}
    out.append({"id": r["id"] if "id" in r else len(out), "syntactic_exact": s["exact"], "semantic_exact": G == P,
                "pred_ok": sum(Pm.get(g[0]) == g for g in G), "pred_tot": len(G),
                "field_ok": s["field_ok"], "field_tot": s["field_tot"],
                "over": sorted(Pa - Ga), "under": sorted(Ga - Pa), "n_pred": len(Pa)})
n = len(out)
S = {"n": n, "syntactic_exact": sum(o["syntactic_exact"] for o in out) / n, "semantic_exact": sum(o["semantic_exact"] for o in out) / n,
     "syntactic_field_acc": sum(o["field_ok"] for o in out) / sum(o["field_tot"] for o in out),
     "semantic_predicate_acc": sum(o["pred_ok"] for o in out) / sum(o["pred_tot"] for o in out),
     "over_request_items": sum(bool(o["over"]) for o in out) / n, "under_request_items": sum(bool(o["under"]) for o in out) / n,
     "mismatch_ids": [o["id"] for o in out if not o["syntactic_exact"]], "semantic_mismatch_ids": [o["id"] for o in out if not o["semantic_exact"]]}
json.dump({"summary": S, "items": out}, open(OUTF, "w"), indent=1); print(S)
