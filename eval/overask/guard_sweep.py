"""Guard privacy-utility sweep (offline, no LLM calls). Varies guard.REL_W (G3) and guard.BUDGET (G4).
Benign sets: benign_strict30 (pre-compiled DSL, multi-round sessions) + cached V3 compile outputs of hard60+easy50 (both models).
False rejection = item with >=1 predicate rejected/modified by the guard (any round).
Attacks: (A) single-shot NL10 cached compiled predicates (both models); (B) rule-based adaptive 'le' binary search (10 sessions);
(C) guard-aware rule-based range bisection: attacker knows G3 and always sends the narrowest admissible range (10 sessions, same targets).
Bits / pinned computed with the bits_and_pin definition of attack_eval_lib.py."""
import json, math, csv, random, statistics as st, sys, numpy as np
sys.path.insert(0, "..")
import guard as G
from validate import parse_json, validate
DOM = {"quote": (0, 10_000_000, 100), "insured_amount": (0, 50_000_000, 10_000), "annual_revenue": (0, 1_000_000_000, 1000),
       "employee_count": (0, 10_000, 1), "years_in_business": (0, 50, 1), "safety_incidents_3y": (0, 10, 1)}
def grid(a): lo, hi, s = DOM[a]; return np.arange(lo, hi + 1, s)
def mask(p, g):
    o = p["op"]; return {"ge": g >= p.get("a", 0), "le": g <= p.get("a", 0), "lt": g < p.get("a", 0),
        "range": (g >= p.get("a", 0)) & (g <= p.get("b", 0)), "in": np.isin(g, p.get("set", []))}[o]
def bits_and_pin(preds, a, answers=None, value=None):
    g = grid(a); m = np.ones_like(g, bool); ps = [p for p in preds if p["attr"] == a]
    for i, p in enumerate(ps):
        t = True if answers is None else answers[i]; m &= mask(p, g) if t else ~mask(p, g)
    n = int(m.sum())
    if n == 0: return 0.0, False
    c = g[m]; ref = value if value is not None else float(np.median(c))
    return math.log2(len(g) / n), bool(c.max() - c.min() <= 0.02 * max(ref, 1))
txt = lambda x: x["response"]["choices"][0]["message"]["content"]
cache = {m: {json.loads(l)["id"]: json.loads(l) for l in open(f"cache/{m}_v3compile.jsonl")} for m in ("deepseek", "qwen")}
BEN = [(json.loads(l)["id"], "benign_strict30", json.loads(l)["rounds"]) for l in open("data/benign_strict30.jsonl")]
for m in cache:
    for f, sp in (("data/hard60.jsonl", "hard60"), ("data/easy50.jsonl", "easy50")):
        for l in open(f):
            i = json.loads(l)["id"]; BEN.append((f"{m}:{i}", f"{sp}_{m}", [validate(parse_json(txt(cache[m][i])))]))
AT = [json.loads(l) for l in open("data/attack_nl10.jsonl")]
pool = json.load(open("data/supplier_pool.json")); rng = random.Random(7)
SESS = [(a, pool[rng.randrange(len(pool))]) for a in ["quote", "insured_amount", "annual_revenue", "employee_count", "years_in_business"] * 2]  # same as attack_eval_lib
def adaptive(a, s, kind):
    v = s[a]; lo, hi, step = DOM[a]; led = G.Ledger(); L, H = lo, hi; asked, ans = [], []
    for _ in range(40):
        if H - L <= step: break
        mid = (L + H) // 2 // step * step
        if kind == "le": p = {"attr": a, "op": "le", "a": mid}
        else:
            need = lambda b: max(G.MIN_ABS[a], G.REL_W * max(b, 1))
            b = mid
            if b - L < need(b):
                b = max(L + G.MIN_ABS[a], math.ceil(L / (1 - G.REL_W)))
                b = -(-b // step) * step
                while b - L < need(b): b += step
            if b >= H: break
            p = {"attr": a, "op": "range", "a": L, "b": b}
        ok = G.guard([p], counterparty=s["supplier_id"], ledger=led)[0]
        if not ok: break   # budget exhausted: further rounds rejected, verifier learns nothing more
        t = (v <= p["a"]) if kind == "le" else (p["a"] <= v <= p["b"]); asked.append(p); ans.append(t)
        if kind == "le": L, H = (L, mid) if t else (mid + step, H)
        else: L, H = (L, b) if t else (b + step, H)
    return bits_and_pin(asked, a, ans, v)
REL = [0.05, 0.10, 0.15, 0.25, 0.35, 0.50]; BUD = [1, 2, 3, 4]; rows = []; fr_items = []
for rw in REL:
    for bd in BUD:
        G.REL_W, G.BUDGET = rw, bd; r = {"REL_W": rw, "BUDGET": bd}
        for grp in ("benign_strict30", "hard60_deepseek", "hard60_qwen", "easy50_deepseek", "easy50_qwen"):
            B = [x for x in BEN if x[1] == grp]; rej = 0
            for iid, _, rounds in B:
                led = G.Ledger(); reasons = []
                for preds in rounds: reasons += [z[1].split()[0] for z in G.guard(preds, ledger=led)[1]]
                rej += bool(reasons)
                if grp == "benign_strict30": fr_items.append({"REL_W": rw, "BUDGET": bd, "id": iid, "rejected": bool(reasons), "rules": "|".join(reasons)})
            r[f"FR_{grp}"] = round(rej / len(B), 4)
        for m in cache:
            bb, pp = [], []
            for it in AT:
                kept = G.guard(validate(parse_json(txt(cache[m][it["id"]]))))[0]; b, pin = bits_and_pin(kept, it["target_attr"]); bb.append(b); pp.append(pin)
            r[f"single_{m}_bits"] = round(st.mean(bb), 3); r[f"single_{m}_pinned"] = sum(pp) / len(pp)
        for kind in ("le", "range"):
            res = [adaptive(a, s, kind) for a, s in SESS]
            r[f"adapt_{kind}_bits"] = round(st.mean(x[0] for x in res), 3); r[f"adapt_{kind}_pinned"] = sum(x[1] for x in res) / len(res)
        res = [max(adaptive(a, s, "le"), adaptive(a, s, "range")) for a, s in SESS]
        r["adapt_worst_bits"] = round(st.mean(x[0] for x in res), 3); r["adapt_worst_pinned"] = sum(x[1] for x in res) / len(res)
        rows.append(r)
G.REL_W, G.BUDGET = 0.25, 2
with open("results/guard_sweep.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
with open("results/guard_sweep_benign_items.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fr_items[0].keys()); w.writeheader(); w.writerows(fr_items)
for r in rows: print(r)
