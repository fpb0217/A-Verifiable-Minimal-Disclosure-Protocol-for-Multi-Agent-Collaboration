"""S1 minimal-request generation eval (OpenAI-compatible chat API; LLM_API_KEY, LLM_BASE_URL, LLM_MODEL from the environment).
Raw responses cached to ../results/llm_s1_raw.jsonl (override with LLM_S1_RAW); cached items are never re-requested.
python3 parse_eval_s1.py [--smoke]"""
import json, os, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "..", "results"); RAW = os.environ.get("LLM_S1_RAW") or os.path.join(RES, "llm_s1_raw.jsonl")
SYSTEM = """You are the orchestrator agent's policy compiler. Turn a natural-language recruiting request into the MINIMAL
set of predicates the supplier agent must prove in zero knowledge (data minimisation): include only hard requirements stated
in the request; do NOT request attributes that are optional, preferred, "not needed", deferred, or not mentioned.
Output ONLY JSON: {"predicates":[{"attr":...,"op":...,"a":int,"b":int,"set":[...]}]}
Attributes: qualification_level (int 1-5), insured_amount (CNY), region (codes: CN-SH Shanghai, CN-BJ Beijing, CN-TJ Tianjin,
CN-GD Guangdong, CN-GX Guangxi, CN-ZJ Zhejiang, CN-JS Jiangsu, CN-AH Anhui, CN-SC Sichuan, CN-CQ Chongqing, CN-HB Hubei,
CN-HE Hebei, CN-SD Shandong, CN-FJ Fujian, HK, MO, SG), quote (CNY, supplier's bid), years_in_business, iso9001 (1 = certified),
employee_count, safety_incidents_3y, company_name, tax_id, annual_revenue (CNY).
Ops: ge (v>=a), lt (v<a), le (v<=a), range (a<=v<=b inclusive), in (v in set). Include only the fields the op uses."""
EXTRA = {"reasoning_effort": "low"}

def call(req):
    body = json.dumps({"model": os.environ["LLM_MODEL"], "temperature": 0, "max_tokens": 4000, **EXTRA,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": req}]}).encode()
    r = urllib.request.Request(os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions", body,
        {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["LLM_API_KEY"]})
    t = time.perf_counter(); out = json.load(urllib.request.urlopen(r, timeout=120)); ms = (time.perf_counter() - t) * 1000
    return out, ms

def content(out): return out["choices"][0]["message"]["content"].strip().strip("`").removeprefix("json").strip()

def norm(p):
    op = p.get("op"); d = {"attr": p.get("attr"), "op": op}
    if op == "range" and p.get("a") == 0 and p.get("attr") == "quote": op = d["op"] = "le"; p = {**p, "a": p.get("b")}
    if op in ("ge", "lt", "le", "range"): d["a"] = p.get("a")
    if op == "range": d["b"] = p.get("b")
    if op == "in": d["set"] = sorted(map(str, p.get("set", [])))
    return d

def score(pred, gold):
    P = [norm(p) for p in pred.get("predicates", [])]; G = [norm(g) for g in gold["predicates"]]
    Pa = {p["attr"] for p in P}; Ga = {g["attr"] for g in G}; Pm = {p["attr"]: p for p in P}
    exact = sorted(map(json.dumps, P)) == sorted(map(json.dumps, G))
    tot = ok = 0
    for g in G:
        for f in g: tot += 1; ok += Pm.get(g["attr"], {}).get(f) == g[f]
    return dict(exact=exact, field_ok=ok, field_tot=tot, extra_attrs=sorted(Pa - Ga), missing_attrs=sorted(Ga - Pa), n_pred_attrs=len(Pa))

if __name__ == "__main__":
    rows = [json.loads(l) for l in open(os.path.join(HERE, "dataset_s1.jsonl"))]
    if "--smoke" in sys.argv: rows = rows[:1]
    cache = {}
    if os.path.exists(RAW):
        for l in open(RAW): x = json.loads(l); cache[x["request"]] = x
    res = []
    for r in rows:
        if r["request"] not in cache:
            out, ms = call(r["request"]); x = {"request": r["request"], "latency_ms": ms, "response": out}
            open(RAW, "a").write(json.dumps(x, ensure_ascii=False) + "\n"); cache[r["request"]] = x
        x = cache[r["request"]]
        try: pred = json.loads(content(x["response"]))
        except Exception as e: pred = {"predicates": [], "parse_error": str(e)}
        res.append({**r, "pred": pred, "latency_ms": x["latency_ms"], **score(pred, r["gold"])})
    import statistics as st
    n = len(res); L = [r["latency_ms"] for r in res]; u = [cache[r["request"]]["response"]["usage"] for r in res]
    S = {"model": os.environ.get("LLM_MODEL"), "n": n, "exact_match": sum(r["exact"] for r in res) / n,
         "field_acc": sum(r["field_ok"] for r in res) / sum(r["field_tot"] for r in res),
         "over_request_rate_items": sum(bool(r["extra_attrs"]) for r in res) / n,
         "over_request_attr_frac": sum(len(r["extra_attrs"]) for r in res) / max(1, sum(r["n_pred_attrs"] for r in res)),
         "under_request_rate_items": sum(bool(r["missing_attrs"]) for r in res) / n,
         "latency_ms_mean": st.mean(L), "latency_ms_median": st.median(L), "latency_ms_std": st.stdev(L) if n > 1 else 0,
         "prompt_tokens": sum(a["prompt_tokens"] for a in u), "completion_tokens": sum(a["completion_tokens"] for a in u)}
    tag = "_smoke" if n == 1 else ""
    json.dump(res, open(os.path.join(RES, f"llm_s1_results{tag}.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(S, open(os.path.join(RES, f"llm_s1_summary{tag}.json"), "w"), indent=1); print(S)
