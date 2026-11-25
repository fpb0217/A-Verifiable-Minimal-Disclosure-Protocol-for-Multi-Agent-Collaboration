"""Offline scoring of public30 (no LLM calls). Same conditions/metrics as eval/overask/score_main.py:
V0_B3_fixed (quote<=gold budget, else default 1,000,000), V2b_selfaudit (score_lib.v2b_attrs; attr list, A applies gold rule; missing -> reject),
V3 main = compile -> strict validate (+1 repair retry, else explicit reject) -> guard(REL_W=0.10, BUDGET=2). Pool = data/supplier_pool.json (100 synthetic suppliers)."""
import json, os, sys, csv, statistics as st
ROOT = os.environ.get("MINREQ_ROOT") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
L = os.path.join(ROOT, "eval", "overask"); HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, L, os.path.join(ROOT, "eval")]  # public30/score_lib.py (adds Chinese keywords) shadows eval/overask/score_lib.py
PFX = sys.argv[1]  # cache file prefix; run_public30.py writes cache/r2_deepseek_*.jsonl, so pass r2_
OUT = sys.argv[2]
from validate_strict import check
_src = open(os.path.join(ROOT, 'eval', 'rescore_compile.py')).read().splitlines()
exec('\n'.join(_src[6:20]))  # DOM/NONNEG/canon only; importing the module would rewrite its results file
from guard import guard as _g
from guard_config import MAIN_REL_W, MAIN_BUDGET
from score_lib import v2_attrs, v2b_attrs
os.chdir(HERE)
guard = lambda p: _g(p, rel_w=MAIN_REL_W, budget=MAIN_BUDGET)
POOL = json.load(open(L + "/data/supplier_pool.json"))
def holds(p, s):
    v = s[p["attr"]]; op = p["op"]
    return {"ge": lambda: v >= p["a"], "le": lambda: v <= p["a"], "lt": lambda: v < p["a"], "range": lambda: p["a"] <= v <= p["b"], "in": lambda: v in p["set"], "disclose": lambda: True}[op]()
txt = lambda r: r["response"]["choices"][0]["message"]["content"]
ld = lambda s: {json.loads(l)["id"]: json.loads(l) for l in open(f"cache/{PFX}deepseek_{s}.jsonl")} if os.path.exists(f"cache/{PFX}deepseek_{s}.jsonl") else {}
C, R, V2, V2b = ld("v3compile"), ld("v3compile_retry"), ld("v2naive"), ld("v2bselfaudit")
items = [json.loads(l) for l in open(L + "/data/public30.jsonl")]
rows = []
for it in items:
    gold = it["gold"]["predicates"]; Ga = {g["attr"] for g in gold}; Gc = {canon(g) for g in gold}
    qb = next((g["a"] for g in gold if g["attr"] == "quote" and g["op"] == "le"), 1_000_000)
    preds, errs = check(txt(C[it["id"]])); status = "ok"
    if errs:
        if it["id"] in R and not check(txt(R[it["id"]]))[1]: preds, status = check(txt(R[it["id"]]))[0], "repaired"
        else: preds, status = [], "rejected"
    g, rej = guard(preds)
    conds = {"V0_B3_fixed": ("preds", [{"attr": "quote", "op": "le", "a": qb}], ""), "V2_naive": ("attrs", v2_attrs(txt(V2[it["id"]])), ""), "V2b_selfaudit": ("attrs", v2b_attrs(txt(V2b[it["id"]])), ""),
             "V3_main": ("preds", g, f"{status}; guard_rejected={[(p['attr'],r) for p,r in rej]}")}
    for c, (kind, val, note) in conds.items():
        A = set(val) if kind == "attrs" else {p["attr"] for p in val}; extra, miss = sorted(A - Ga), sorted(Ga - A)
        if kind == "preds":
            exact = {canon(p) for p in val} == Gc
            dec = lambda s: all(holds(p, s) for p in val)
        else:
            exact = not extra and not miss
            dec = lambda s: all(holds(gg, s) for gg in gold) and not miss
        G = lambda s: all(holds(gg, s) for gg in gold)
        rows.append({"condition": c, "id": it["id"], "n_gold_attrs": len(Ga), "n_req_attrs": len(A), "extra_attrs": "|".join(extra), "missing_attrs": "|".join(miss),
            "SIR": len(A) / len(Ga), "TCR": len(A & Ga) / len(Ga), "over": bool(extra), "under": bool(miss), "exact_semantic": exact,
            "correct_decision": st.mean(dec(s) == G(s) for s in POOL), "wrong_accept": sum(dec(s) and not G(s) for s in POOL), "wrong_reject": sum(G(s) and not dec(s) for s in POOL),
            "eligible_gold": sum(G(s) for s in POOL), "requested": json.dumps(sorted(val) if kind == "attrs" else val, ensure_ascii=False), "note": note})
with open(OUT + "_items.csv", "w", newline="") as f: w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
S = []
for c in ("V3_main", "V0_B3_fixed", "V2_naive", "V2b_selfaudit"):
    X = [r for r in rows if r["condition"] == c]; n = len(X)
    S.append({"condition": c, "n": n, "SIR_mean": round(st.mean(r["SIR"] for r in X), 4), "TCR_mean": round(st.mean(r["TCR"] for r in X), 4),
        "correct_decision_mean": round(st.mean(r["correct_decision"] for r in X), 4), "over_request_rate": round(sum(r["over"] for r in X) / n, 4),
        "under_request_rate": round(sum(r["under"] for r in X) / n, 4), "exact_semantic": round(sum(r["exact_semantic"] for r in X) / n, 4),
        "wrong_accept_per_item": round(st.mean(r["wrong_accept"] for r in X), 3), "wrong_reject_per_item": round(st.mean(r["wrong_reject"] for r in X), 3)})
with open(OUT + "_summary.csv", "w", newline="") as f: w = csv.DictWriter(f, fieldnames=S[0].keys()); w.writeheader(); w.writerows(S)
json.dump(S, open(OUT + "_summary.json", "w"), indent=1)
for s in S: print(s)
for r in rows:
    if r["condition"] != "V0_B3_fixed" and (r["extra_attrs"] or r["missing_attrs"] or not r["exact_semantic"]): print(r["condition"], r["id"], r["extra_attrs"], r["missing_attrs"], r["requested"][:160], r["note"][:80])
