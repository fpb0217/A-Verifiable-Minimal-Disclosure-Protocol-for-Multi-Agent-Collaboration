"""Main V3 compile path: strict schema check -> if errors, use the cached one-shot repair
(cache/<m>_v3compile_retry.jsonl) -> if still invalid or no repair cached, EXPLICIT REJECT (returns None)."""
import json, os
from validate_strict import check
_R = {}
def _retry(m):
    if m not in _R:
        p = f"cache/{m}_v3compile_retry.jsonl"; _R[m] = {json.loads(l)["id"]: json.loads(l) for l in open(p)} if os.path.exists(p) else {}
    return _R[m]
txt = lambda r: r["choices"][0]["message"]["content"]
def compiled(m, iid, rec):
    preds, errs = check(txt(rec["response"]))
    if not errs: return preds, "ok"
    r = _retry(m).get(iid)
    if r is None: return None, "rejected_no_retry"
    preds, errs = check(txt(r["response"]))
    return (preds, "repaired") if not errs else (None, "rejected_after_retry")
