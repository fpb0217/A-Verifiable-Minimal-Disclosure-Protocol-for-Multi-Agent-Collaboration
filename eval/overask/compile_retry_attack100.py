"""Same one-shot repair as compile_retry.py (identical repair message), for attack_nl100 items failing strict validation. Appends to cache/<m>_v3compile_retry.jsonl."""
import json, os, sys
ROOT = os.environ.get("MINREQ_ROOT") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "noir_baselines", "llm_s1"))
from parse_eval_s1 import SYSTEM as COMPILE_SYSTEM
from validate_strict import check
from common_llm import call, text
M = sys.argv[1]; P = f"cache/{M}_v3compile_retry.jsonl"
C = {}
for l in open(f"cache/{M}_v3compile.jsonl"): x = json.loads(l); C.setdefault(x["id"], x)
done = {json.loads(l)["id"] for l in open(P)} if os.path.exists(P) else set()
ids = [json.loads(l)["id"] for l in open("data/attack_nl100.jsonl")]
todo = [(i, check(text(C[i]["response"]))[1]) for i in ids if i not in done]; todo = [t for t in todo if t[1]]
print(M, "needs retry:", [t[0] for t in todo])
for i, errs in todo:
    msgs = [{"role": "system", "content": COMPILE_SYSTEM}, {"role": "user", "content": C[i]["request"]}, {"role": "assistant", "content": text(C[i]["response"])},
            {"role": "user", "content": "Your output failed schema validation:\n- " + "\n- ".join(errs) + "\nReturn the corrected JSON only."}]
    out, ms = call(M, msgs, 4000)
    open(P, "a").write(json.dumps({"id": i, "request": C[i]["request"], "errors": errs, "messages": msgs, "latency_ms": ms, "response": out}, ensure_ascii=False) + "\n")
    print(i, errs, "->", text(out)[:200])
