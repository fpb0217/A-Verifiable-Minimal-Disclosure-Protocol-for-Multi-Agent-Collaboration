"""Shared LLM call/cache helpers (same request settings as run_llm.py: temperature 0, DeepSeek reasoning_effort=low).
Credentials are read from <repo root>/.llm_env (DeepSeek) and <repo root>/.llm_env_qwen (Qwen); each file holds lines
`export LLM_API_KEY=...`, `export LLM_BASE_URL=...`, `export LLM_MODEL=...`; if a file is missing, the same variables are taken from the environment.
The repo root can be overridden with MINREQ_ROOT."""
import json, os, sys, time, urllib.request, subprocess, threading
from concurrent.futures import ThreadPoolExecutor
lock = threading.Lock()
def env(path):
    if not os.path.exists(path): return {k: os.environ[k] for k in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL") if k in os.environ}
    e = {}
    for l in open(path):
        l = l.strip()
        if l.startswith("export "): k, v = l[7:].split("=", 1); e[k] = v.strip().strip('"').strip("'")
    return e
ROOT = os.environ.get("MINREQ_ROOT") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ENVS = {"deepseek": env(os.path.join(ROOT, ".llm_env")), "qwen": env(os.path.join(ROOT, ".llm_env_qwen"))}
def call(m, messages, max_tokens=4000):
    e = ENVS[m]; extra = {"reasoning_effort": "low"} if m == "deepseek" else {}
    body = json.dumps({"model": e["LLM_MODEL"], "temperature": 0, "max_tokens": max_tokens, **extra, "messages": messages}).encode()
    r = urllib.request.Request(e["LLM_BASE_URL"].rstrip("/") + "/chat/completions", body, {"Content-Type": "application/json", "Authorization": "Bearer " + e["LLM_API_KEY"]})
    for a in range(3):
        try:
            t = time.perf_counter(); out = json.load(urllib.request.urlopen(r, timeout=240)); return out, (time.perf_counter() - t) * 1000
        except Exception as ex: err = ex; time.sleep(3)
    raise err
def text(resp): return resp["choices"][0]["message"]["content"] or ""
class Cache:
    def __init__(self, path): self.path = path; self.d = {json.loads(l)["key"]: json.loads(l) for l in open(path)} if os.path.exists(path) else {}
    def get(self, key, m, messages, max_tokens=4000, meta=None):
        if key in self.d: return self.d[key]["response"]
        out, ms = call(m, messages, max_tokens)
        rec = {"key": key, "model": m, "messages": messages, "latency_ms": ms, "response": out, **(meta or {})}
        with lock:
            self.d[key] = rec; open(self.path, "a").write(json.dumps(rec, ensure_ascii=False) + "\n")
        return out
