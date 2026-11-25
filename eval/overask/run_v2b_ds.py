"""V2b SelfAudit on DeepSeek: identical SYSTEM prompt / user template as run_llm.py (Qwen run); max_tokens 6000 because
deepseek-flash reasoning tokens can exhaust a 2000-token cap. Cached per item in cache/deepseek_v2bselfaudit.jsonl.
Usage: python3 run_v2b_ds.py <split> [limit]"""
import json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
from common_llm import call, text
SELFAUDIT_SYSTEM = """You previously listed the credentials/attributes to check from a supplier. Self-audit that list for data minimisation.
Be concise. For each item write ONE short line: KEEP (quoting the requirement phrase that makes it strictly necessary) or DROP.
Then output 'FINAL LIST:' followed by only the KEEP items, one per line."""
P = "cache/deepseek_v2bselfaudit.jsonl"; lock = threading.Lock()
done = {json.loads(l)["id"] for l in open(P)} if os.path.exists(P) else set()
split = sys.argv[1]; lim = int(sys.argv[2]) if len(sys.argv) > 2 else 10**9
files = {"hard": "data/hard60.jsonl", "easy": "data/easy50.jsonl", "attack": "data/attack_nl10.jsonl"}
items = [json.loads(l) for l in open(files[split])]
nv = {json.loads(l)["id"]: json.loads(l) for l in open("cache/deepseek_v2naive.jsonl")}
todo = [it for it in items if it["id"] not in done][:lim]
def go(it):
    user = "Requirement:\n" + it["request"] + "\n\nYour previous list:\n" + text(nv[it["id"]]["response"])
    out, ms = call("deepseek", [{"role": "system", "content": SELFAUDIT_SYSTEM}, {"role": "user", "content": user}], 6000)
    with lock: open(P, "a").write(json.dumps({"id": it["id"], "request": it["request"], "user": user, "latency_ms": ms, "response": out}, ensure_ascii=False) + "\n")
with ThreadPoolExecutor(6) as ex: list(ex.map(go, todo))
L = [json.loads(l) for l in open(P)]
print("finish:", {k: sum(d["response"]["choices"][0]["finish_reason"] == k for d in L) for k in ("stop", "length")}, "tok:", sum(d["response"]["usage"]["completion_tokens"] for d in L[-len(todo):]) if todo else 0)
