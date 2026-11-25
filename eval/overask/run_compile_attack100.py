"""Compile attack_nl100 with the V3 compiler (same COMPILE_SYSTEM, same settings as run_llm.py). a00-a09 already cached; appends a10-a99
to cache/<model>_v3compile.jsonl (id-keyed, same record format)."""
import json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
ROOT = os.environ.get("MINREQ_ROOT") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "noir_baselines", "llm_s1"))
from parse_eval_s1 import SYSTEM as COMPILE_SYSTEM
from common_llm import call
lock = threading.Lock(); M = sys.argv[1]; P = f"cache/{M}_v3compile.jsonl"
done = {json.loads(l)["id"] for l in open(P)}
todo = [json.loads(l) for l in open("data/attack_nl100.jsonl") if json.loads(l)["id"] not in done]
def go(it):
    out, ms = call(M, [{"role": "system", "content": COMPILE_SYSTEM}, {"role": "user", "content": it["request"]}], 4000)
    with lock: open(P, "a").write(json.dumps({"id": it["id"], "request": it["request"], "user": it["request"], "latency_ms": ms, "response": out}, ensure_ascii=False) + "\n")
with ThreadPoolExecutor(6) as ex: list(ex.map(go, todo))
print(M, "new calls", len(todo))

