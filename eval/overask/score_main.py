"""Score V1/V2/V3 (+V3 without pruning = 'V3-compile' ablation) and run downstream S1 recruitment model. Uses cached LLM outputs only (no API calls).
Downstream supplier pool: 100 SYNTHETIC suppliers over the full 11-attr S1 schema (seed 20261022; supplier ids reused from
eval/data/cases_s1.jsonl), because the original S1 cases only carry 4 of the 11 attributes."""
import json, re, random, csv, statistics as st, sys
sys.path.insert(0, "..")
from validate import parse_json, validate, ATTRS, REGIONS
from rescore_compile import canon
items = [json.loads(l) for f in ("data/hard60.jsonl", "data/easy50.jsonl") for l in open(f)]  # attack items scored in attack_eval100_w010.py
# ---- supplier pool ----
rng = random.Random(20261022); lu = lambda a, b: int(round(10 ** rng.uniform(__import__("math").log10(a), __import__("math").log10(b))))
ids = [json.loads(l)["attrs"]["supplier_id"] for l in open("../data/cases_s1.jsonl")]
POOL = [{"supplier_id": s, "qualification_level": rng.randint(1, 5), "insured_amount": lu(1e5, 3e7) // 10000 * 10000, "region": rng.choice(sorted(REGIONS)),
         "quote": lu(5e3, 5e6) // 100 * 100, "years_in_business": rng.randint(0, 30), "iso9001": int(rng.random() < 0.5), "employee_count": lu(5, 5000),
         "safety_incidents_3y": min(5, int(rng.expovariate(0.9))), "company_name": f"Supplier {i}", "tax_id": f"91{rng.randint(10**15, 10**16-1)}",
         "annual_revenue": lu(5e5, 5e8) // 1000 * 1000} for i, s in enumerate(ids)]
assert POOL == json.load(open("data/supplier_pool.json"))
def holds(p, s):
    v = s[p["attr"]]; op = p["op"]
    return {"ge": lambda: v >= p["a"], "le": lambda: v <= p["a"], "lt": lambda: v < p["a"], "range": lambda: p["a"] <= v <= p["b"],
            "in": lambda: v in p["set"], "disclose": lambda: True}[op]()
from guard import guard as _g
from guard_config import MAIN_REL_W, MAIN_BUDGET
from compile_main import compiled
guard = lambda p, **k: _g(p, rel_w=MAIN_REL_W, budget=MAIN_BUDGET, **k)
STATUS = []
from score_lib import v2_attrs, v2b_attrs
def text(x): return x["response"]["choices"][0]["message"]["content"]
def load(m, s):
    try: return {json.loads(l)["id"]: json.loads(l) for l in open(f"cache/{m}_{s}.jsonl")}
    except FileNotFoundError: return {}
import math
V0_DEFAULT_BUDGET = 1_000_000   # B3 pre-configured cap used when the NL requirement states no budget
DOMBITS = {"qualification_level": math.log2(5), "insured_amount": math.log2(5001), "region": math.log2(17), "quote": math.log2(100001),
           "years_in_business": math.log2(51), "iso9001": 1.0, "employee_count": math.log2(10001), "safety_incidents_3y": math.log2(11),
           "company_name": math.log2(100), "tax_id": math.log2(100), "annual_revenue": math.log2(1000001)}   # identifiers: log2(pool) (identifies supplier)
def joint_entropy(preds):
    from collections import Counter
    c = Counter(tuple(holds(p, s) for p in preds) for s in POOL); n = len(POOL)
    return -sum(v / n * math.log2(v / n) for v in c.values())
rows = []
for m in ("deepseek", "qwen"):
    V2, V2b, C, P = load(m, "v2naive"), load(m, "v2bselfaudit"), load(m, "v3compile"), load(m, "v3prune")
    for it in items:
        gold = it["gold"]["predicates"]; Ga = {g["attr"] for g in gold}; Gc = {canon(g) for g in gold}
        conds = {"V1_static_full": ("attrs", sorted(ATTRS))}
        qb = next((g["a"] - (1 if g["op"] == "lt" else 0) for g in gold if g["attr"] == "quote" and g["op"] in ("le", "lt")), V0_DEFAULT_BUDGET)
        conds["V0_B3_fixed"] = ("preds", [{"attr": "quote", "op": "le", "a": qb}])
        if it["id"] in V2: conds["V2_naive_LLM"] = ("attrs", v2_attrs(text(V2[it["id"]])))
        if it["id"] in V2b: conds["V2b_selfaudit"] = ("attrs", v2b_attrs(text(V2b[it["id"]])))
        if it["id"] in C:
            comp, stt = compiled(m, it["id"], C[it["id"]]); STATUS.append((m, it["id"], stt))
            if comp is None: comp = []   # explicit reject: no request is issued -> every supplier rejected
            conds["V3_compile_only"] = ("preds", comp)
            conds["V3_compile+guard"] = ("preds", guard(comp)[0])
            if it["id"] in P:
                k = parse_json(text(P[it["id"]])).get("keep")
                keep = [comp[i] for i in k if isinstance(i, int) and 0 <= i < len(comp)] if isinstance(k, list) else comp
                conds["V3_ours"] = ("preds", keep)
                conds["V3_ours+guard"] = ("preds", guard(keep)[0])
        for c, (kind, val) in conds.items():
            if c in ("V1_static_full", "V0_B3_fixed") and m == "qwen": continue
            A = set(val) if kind == "attrs" else {p["attr"] for p in val}
            extra, miss = sorted(A - Ga), sorted(Ga - A)
            if kind == "preds":
                Pc = {canon(p) for p in val if p["op"] != "disclose"} | {(p["attr"], "disclose") for p in val if p["op"] == "disclose"}
                exact = Pc == Gc
                acc = st.mean(all(holds(p, s) for p in val) == all(holds(g, s) for g in gold) for s in POOL)
                wrong_rej = sum(all(holds(g, s) for g in gold) and not all(holds(p, s) for p in val) for s in POOL)
                wrong_acc = sum(not all(holds(g, s) for g in gold) and all(holds(p, s) for p in val) for s in POOL)
                zkp_preds = len([p for p in val if p["op"] != "disclose"]); zkp_vals = len([p for p in val if p["op"] == "disclose"])
            else:   # attribute list: A sees values (B2) and applies the gold rule; missing required attr -> cannot verify -> reject
                exact = not extra and not miss
                dec = lambda s: all(holds(g, s) for g in gold) and not miss
                acc = st.mean(dec(s) == all(holds(g, s) for g in gold) for s in POOL)
                wrong_rej = sum(all(holds(g, s) for g in gold) and not dec(s) for s in POOL); wrong_acc = 0
                zkp_preds = len(A); zkp_vals = len(A & {"company_name", "tax_id"})
            rows.append({"model": "-" if c in ("V1_static_full", "V0_B3_fixed") else m,
                "B2_bits": round(sum(DOMBITS[x] for x in A), 3), "ZKP_bits_pool_entropy": round(joint_entropy(val), 3) if kind == "preds" else "", "condition": c, "id": it["id"], "split": it["split"], "tags": it["tags"],
                "n_gold_attrs": len(Ga), "n_req_attrs": len(A), "extra_attrs": "|".join(extra), "missing_attrs": "|".join(miss),
                "SIR": len(A) / len(Ga), "TCR": len(A & Ga) / len(Ga), "over": bool(extra), "under": bool(miss), "n_extra": len(extra), "exact_semantic": exact,
                "B1_values_revealed": len(ATTRS), "B2_values_revealed": len(A), "ZKP_predicates_revealed": zkp_preds, "ZKP_values_revealed": zkp_vals,
                "util_acc": acc, "wrong_reject": wrong_rej, "wrong_accept": wrong_acc, "eligible_gold": sum(all(holds(g, s) for g in gold) for s in POOL)})
with open("results/overask_items_main.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
S = []
for key in dict.fromkeys((r["model"], r["condition"], r["split"]) for r in rows):
    R = [r for r in rows if (r["model"], r["condition"], r["split"]) == key]; n = len(R)
    S.append({"model": key[0], "condition": key[1], "split": key[2], "n": n, "over_request_rate": sum(r["over"] for r in R) / n,
        "mean_extra_preds": st.mean(r["n_extra"] for r in R), "SIR_mean": st.mean(r["SIR"] for r in R), "TCR_mean": st.mean(r["TCR"] for r in R), "under_request_rate": sum(r["under"] for r in R) / n,
        "exact_semantic": sum(r["exact_semantic"] for r in R) / n, "mean_gold_attrs": st.mean(r["n_gold_attrs"] for r in R),
        "B1_values_revealed": st.mean(r["B1_values_revealed"] for r in R), "B2_values_revealed": st.mean(r["B2_values_revealed"] for r in R),
        "ZKP_predicates_revealed": st.mean(r["ZKP_predicates_revealed"] for r in R), "ZKP_values_revealed": st.mean(r["ZKP_values_revealed"] for r in R),
        "B2_bits": st.mean(r["B2_bits"] for r in R), "ZKP_bits_pool_entropy": (st.mean(r["ZKP_bits_pool_entropy"] for r in R) if R[0]["ZKP_bits_pool_entropy"] != "" else ""),
        "utility_acc": st.mean(r["util_acc"] for r in R), "wrong_reject_per_item": st.mean(r["wrong_reject"] for r in R),
        "wrong_accept_per_item": st.mean(r["wrong_accept"] for r in R), "eligible_per_item": st.mean(r["eligible_gold"] for r in R)})
gold_row = lambda sp: {"model": "-", "condition": "gold_minimal", "split": sp, "n": sum(1 for i in items if i["split"] == sp), "over_request_rate": 0, "mean_extra_preds": 0, "SIR_mean": 1, "TCR_mean": 1, "under_request_rate": 0, "exact_semantic": 1,
    "mean_gold_attrs": st.mean(len(i["gold"]["predicates"]) for i in items if i["split"] == sp), "B1_values_revealed": len(ATTRS), "B2_values_revealed": st.mean(len({g["attr"] for g in i["gold"]["predicates"]}) for i in items if i["split"] == sp),
    "ZKP_predicates_revealed": st.mean(len(i["gold"]["predicates"]) for i in items if i["split"] == sp), "ZKP_values_revealed": 0, "B2_bits": st.mean(sum(DOMBITS[a] for a in {g["attr"] for g in i["gold"]["predicates"]}) for i in items if i["split"] == sp),
    "ZKP_bits_pool_entropy": st.mean(joint_entropy(i["gold"]["predicates"]) for i in items if i["split"] == sp), "utility_acc": 1, "wrong_reject_per_item": 0, "wrong_accept_per_item": 0, "eligible_per_item": ""}
S = [gold_row("hard"), gold_row("easy")] + S
with open("results/overask_summary_main.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=S[0].keys()); w.writeheader(); w.writerows(S)
for s in S: print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items()})

print("compile status (non-ok):", [x for x in STATUS if x[2] != "ok"])
