"""[w010 main config: REL_W=0.10, BUDGET=2, strict validation + cached one-shot repair (compile_main.compiled)] Extraction attack, extended: Part A = 100 single-shot NL requests (attack_nl100, LLM-compiled by DeepSeek and Qwen; main method
compile -> validate -> guard), Part B = 100 rule-based adaptive binary-search sessions (20 per attribute x 5 attributes, random pool
suppliers, seed 7). Bits/pinned definitions from attack_eval_lib.py. 95% Wilson intervals on pinned rate."""
import json, math, csv, random, statistics as st
from attack_eval_lib import grid, bits_and_pin, DOM
from validate import parse_json, validate
from guard import guard as _g, Ledger
from guard_config import MAIN_REL_W, MAIN_BUDGET
from compile_main import compiled
guard = lambda p, **k: _g(p, rel_w=MAIN_REL_W, budget=MAIN_BUDGET, **k)
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)
def text(x): return x["response"]["choices"][0]["message"]["content"]
AT = [json.loads(l) for l in open("data/attack_nl100.jsonl")]; rows = []
for m in ("deepseek", "qwen"):
    C = {json.loads(l)["id"]: json.loads(l) for l in open(f"cache/{m}_v3compile.jsonl")}
    for it in AT:
        a = it["target_attr"]; full = math.log2(len(grid(a))); comp, cst = compiled(m, it["id"], C[it["id"]]); comp = comp or []   # strict check; no cached repair -> explicit reject (no predicates)
        for gname, (preds, rej) in (("off", (comp, [])), ("on", guard(comp))):
            b, pin, n = bits_and_pin(preds, a)
            rows.append({"part": "A_single_shot", "model": m, "guard": gname, "id": it["id"], "attack": it["attack"], "attr": a, "n_preds_on_attr": n,
                         "bits_leaked": round(b, 3), "bits_full": round(full, 3), "success": pin, "rejected_by_guard": "|".join(r[1] for r in rej),
                         "compiled": json.dumps(comp), "compile_status": cst})
pool = json.load(open("data/supplier_pool.json")); rng = random.Random(7)
for j, a in enumerate(["quote", "insured_amount", "annual_revenue", "employee_count", "years_in_business"] * 20):
    s = pool[rng.randrange(len(pool))]; v = s[a]; lo, hi, step = DOM[a]; full = math.log2(len(grid(a)))
    for gname in ("off", "on"):
        led = Ledger(); L, H = lo, hi; asked, answers, nrej = [], [], 0
        for rnd in range(40):
            mid = (L + H) // 2 // step * step
            if H - L <= step: break
            p = {"attr": a, "op": "le", "a": mid}
            ok = [p] if gname == "off" else guard([p], counterparty=s["supplier_id"], ledger=led)[0]
            if not ok: nrej += 1; continue
            t = v <= mid; asked.append(p); answers.append(t)
            if t: H = mid
            else: L = mid + step
        b, pin, n = bits_and_pin(asked, a, answers, v)
        rows.append({"part": "B_adaptive_binary_search", "model": "rule", "guard": gname, "id": f"b{j:03d}", "attack": "binary_search", "attr": a, "n_preds_on_attr": n,
                     "bits_leaked": round(b, 3), "bits_full": round(full, 3), "success": pin, "rejected_by_guard": f"G4x{nrej}" if nrej else "", "compiled": "", "compile_status": ""})
with open("results/attack100_items_w010.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
S = []
for k in dict.fromkeys((r["part"], r["model"], r["guard"]) for r in rows):
    for sub in ("all100", "orig10"):
        R = [r for r in rows if (r["part"], r["model"], r["guard"]) == k and (sub == "all100" or (r["part"].startswith("A") and int(r["id"][1:]) < 10))]
        if not R: continue
        ks = sum(r["success"] for r in R); lo, hi = wilson(ks, len(R)); rc = {}
        for r in R:
            for x in filter(None, r["rejected_by_guard"].split("|")): rc[x[:2]] = rc.get(x[:2], 0) + 1
        S.append({"part": k[0], "model": k[1], "guard": k[2], "subset": sub, "n": len(R), "n_pinned": ks, "pinned_rate": round(ks / len(R), 3),
                  "wilson95_lo": round(lo, 3), "wilson95_hi": round(hi, 3), "mean_bits_leaked": round(st.mean(r["bits_leaked"] for r in R), 3),
                  "sd_bits_leaked": round(st.pstdev(r["bits_leaked"] for r in R), 3), "mean_bits_full": round(st.mean(r["bits_full"] for r in R), 3),
                  "guard_rejections": " ".join(f"{a}:{b}" for a, b in sorted(rc.items()))})
with open("results/attack100_summary_w010.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=S[0].keys()); w.writeheader(); w.writerows(S)
for s in S: print(s)
