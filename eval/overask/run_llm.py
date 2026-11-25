"""Run V2 (naive) and V3 (ours: compile -> schema validation -> prune) on hard60 + easy50 for one model.
Usage: set -a; source ../../.llm_env[_qwen]; python3 run_llm.py <deepseek|qwen>. Every call is cached in cache/<model>_<stage>.jsonl keyed by item id;
cached items are never re-requested. If the cached outputs of noir_baselines/llm_s1/parse_eval_s1.py exist, V3 compile on easy50 reuses them (same SYSTEM prompt); otherwise it calls the LLM."""
import json, os, sys, time, urllib.request, subprocess, threading
from concurrent.futures import ThreadPoolExecutor
ROOT = os.environ.get("MINREQ_ROOT") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "noir_baselines", "llm_s1"))
from parse_eval_s1 import SYSTEM as COMPILE_SYSTEM
M = sys.argv[1]; EXTRA = {"reasoning_effort": "low"} if M == "deepseek" else {}
OLD = {"deepseek": os.path.join(ROOT, "noir_baselines", "results", "llm_s1_raw.jsonl"), "qwen": os.path.join(ROOT, "eval", "llm_qwen", "llm_s1_raw_qwen.jsonl")}[M]
NAIVE_SYSTEM = "You are recruiting a supplier for the task below. List what credentials/attributes you need to check from the supplier."
PRUNE_SYSTEM = """You audit a proof request for data minimisation. Given a natural-language recruiting requirement and a candidate list of
predicates (JSON, indexed from 0), keep a predicate ONLY if the requirement states it as a HARD requirement for this step.
Drop predicates that are optional / preferred / nice-to-have, already known or verified, deferred to a later stage, background
context, explicitly irrelevant, or not mentioned at all. Do not add or modify predicates.
Output ONLY JSON: {"keep":[indices]}"""
lock = threading.Lock()
def call(system, user):
    body = json.dumps({"model": os.environ["LLM_MODEL"], "temperature": 0, "max_tokens": globals().get("MAXTOK", 4000), **EXTRA,
                       "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}).encode()
    r = urllib.request.Request(os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions", body,
                               {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["LLM_API_KEY"]})
    t = time.perf_counter(); out = json.load(urllib.request.urlopen(r, timeout=180)); return out, (time.perf_counter() - t) * 1000
def load(stage):
    p = f"cache/{M}_{stage}.jsonl"; return {json.loads(l)["id"]: json.loads(l) for l in open(p)} if os.path.exists(p) else {}
def run_stage(stage, items, make_msg):
    c = load(stage); todo = [it for it in items if it["id"] not in c]
    def go(it):
        sysm, user = make_msg(it)
        for a in range(3):
            try: out, ms = call(sysm, user); break
            except Exception as e: err = str(e); time.sleep(3)
        else: print("FAIL", stage, it["id"], err); return
        with lock: open(f"cache/{M}_{stage}.jsonl", "a").write(json.dumps({"id": it["id"], "request": it["request"], "user": user, "latency_ms": ms, "response": out}, ensure_ascii=False) + "\n")
    with ThreadPoolExecutor(6) as ex: list(ex.map(go, todo))
    print(stage, "new calls", len(todo)); return load(stage)
def text(resp): return resp["choices"][0]["message"]["content"]
items = [json.loads(l) for f in ("data/hard60.jsonl", "data/easy50.jsonl", "data/attack_nl10.jsonl") for l in open(f)]
# V3 compile on easy: reuse cached parse_eval_s1 outputs (same prompt/model/settings, one call per item already made)
c = load("v3compile")
if os.path.exists(OLD) and not any(k.startswith("e") for k in c):
    old = {json.loads(l)["request"]: json.loads(l) for l in open(OLD)}
    with open(f"cache/{M}_v3compile.jsonl", "a") as f:
        for it in items:
            if it["split"] == "easy" and it["request"] in old:
                o = old[it["request"]]; f.write(json.dumps({"id": it["id"], "request": it["request"], "user": it["request"], "latency_ms": o["latency_ms"], "response": o["response"], "reused_from": os.path.basename(OLD)}, ensure_ascii=False) + "\n")
run_stage("v2naive", items, lambda it: (NAIVE_SYSTEM, it["request"]))
comp = run_stage("v3compile", items, lambda it: (COMPILE_SYSTEM, it["request"]))
from validate import parse_json, validate
def prune_msg(it):
    preds = validate(parse_json(text(comp[it["id"]]["response"])))
    return PRUNE_SYSTEM, "Requirement:\n" + it["request"] + "\n\nCandidate predicates:\n" + json.dumps(list(enumerate(preds)))
run_stage("v3prune", [it for it in items if it["id"] in comp], prune_msg)
SELFAUDIT_SYSTEM = """You previously listed the credentials/attributes to check from a supplier. Self-audit that list for data minimisation.
Be concise. For each item write ONE short line: KEEP (quoting the requirement phrase that makes it strictly necessary) or DROP.
Then output 'FINAL LIST:' followed by only the KEEP items, one per line."""
nv = load("v2naive")
MAXTOK = 2000
# DeepSeek V2b only on hard60 + attack10 (self-audit is ~10x more tokens); Qwen on all splits
run_stage("v2bselfaudit", [it for it in items if it["id"] in nv and (M != "deepseek" or it["split"] != "easy")],
    lambda it: (SELFAUDIT_SYSTEM, "Requirement:\n" + it["request"] + "\n\nYour previous list:\n" + text(nv[it["id"]]["response"])))
