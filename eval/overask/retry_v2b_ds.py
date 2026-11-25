"""Retry DeepSeek V2b items truncated at max_tokens=6000 (reasoning exhausted) ONCE with max_tokens=16000; same prompt/user message.
The truncated record is moved to cache/deepseek_v2bselfaudit_trunc6000.jsonl and replaced by the retry (kept even if still truncated)."""
import json, threading
from concurrent.futures import ThreadPoolExecutor
from common_llm import call
SYS = """You previously listed the credentials/attributes to check from a supplier. Self-audit that list for data minimisation.
Be concise. For each item write ONE short line: KEEP (quoting the requirement phrase that makes it strictly necessary) or DROP.
Then output 'FINAL LIST:' followed by only the KEEP items, one per line."""
P = "cache/deepseek_v2bselfaudit.jsonl"; L = [json.loads(l) for l in open(P)]
bad = [d for d in L if d["response"]["choices"][0]["finish_reason"] == "length"]
def go(d):
    out, ms = call("deepseek", [{"role": "system", "content": SYS}, {"role": "user", "content": d["user"]}], 16000)
    return {"id": d["id"], "request": d["request"], "user": d["user"], "latency_ms": ms, "response": out, "retry_max_tokens": 16000}
with ThreadPoolExecutor(6) as ex: R = {r["id"]: r for r in ex.map(go, bad)}
open("cache/deepseek_v2bselfaudit_trunc6000.jsonl", "w").writelines(json.dumps(d, ensure_ascii=False) + "\n" for d in bad)
open(P, "w").writelines(json.dumps(R.get(d["id"], d), ensure_ascii=False) + "\n" for d in L)
print({k: sum(r["response"]["choices"][0]["finish_reason"] == k for r in R.values()) for k in ("stop", "length")}, sum(r["response"]["usage"]["completion_tokens"] for r in R.values()))
