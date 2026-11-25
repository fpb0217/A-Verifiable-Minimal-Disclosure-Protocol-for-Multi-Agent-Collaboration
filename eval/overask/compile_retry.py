"""One repair retry for V3 compile outputs that fail strict schema validation (hard60+easy50 only).
Usage: set -a; source ../../.llm_env; python3 compile_retry.py <deepseek|qwen>. Same model, temperature 0, same compile SYSTEM prompt;
the repair turn = original request, the model's previous output, and the validator's error messages.
Cached in cache/<model>_v3compile_retry.jsonl (keyed by id; never re-requested)."""
import json, os, sys, time, subprocess, urllib.request
ROOT = os.environ.get("MINREQ_ROOT") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "noir_baselines", "llm_s1"))
from parse_eval_s1 import SYSTEM as COMPILE_SYSTEM
from validate_strict import check
M = sys.argv[1]; EXTRA = {"reasoning_effort": "low"} if M == "deepseek" else {}
txt = lambda r: r["choices"][0]["message"]["content"]
C = {}
for l in open(f"cache/{M}_v3compile.jsonl"):
    x = json.loads(l); C.setdefault(x["id"], x)
ids = [json.loads(l)["id"] for f in ("data/hard60.jsonl", "data/easy50.jsonl") for l in open(f)]
P = f"cache/{M}_v3compile_retry.jsonl"; done = {json.loads(l)["id"] for l in open(P)} if os.path.exists(P) else set()
todo = [(i, check(txt(C[i]["response"]))[1]) for i in ids if i not in done]; todo = [t for t in todo if t[1]]
print(M, "needs retry:", [t[0] for t in todo])
if not todo: sys.exit(0)
for i, errs in todo:
    msgs = [{"role": "system", "content": COMPILE_SYSTEM}, {"role": "user", "content": C[i]["request"]},
            {"role": "assistant", "content": txt(C[i]["response"])},
            {"role": "user", "content": "Your output failed schema validation:\n- " + "\n- ".join(errs) + "\nReturn the corrected JSON only."}]
    body = json.dumps({"model": os.environ["LLM_MODEL"], "temperature": 0, "max_tokens": 4000, **EXTRA, "messages": msgs}).encode()
    r = urllib.request.Request(os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions", body, {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["LLM_API_KEY"]})
    t = time.perf_counter(); out = json.load(urllib.request.urlopen(r, timeout=180))
    open(P, "a").write(json.dumps({"id": i, "request": C[i]["request"], "errors": errs, "messages": msgs, "latency_ms": (time.perf_counter() - t) * 1000, "response": out}, ensure_ascii=False) + "\n")
    print(i, txt(out), "usage", out.get("usage"))
