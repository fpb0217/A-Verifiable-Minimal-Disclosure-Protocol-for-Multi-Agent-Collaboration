"""public30 usability check on real public procurement requirements. Reuses the eval/overask code:
compile SYSTEM (parse_eval_s1), NAIVE/SELFAUDIT prompts (run_llm.py / run_v2b_ds.py), validate_strict + one repair retry (compile_retry.py logic),
guard with MAIN_REL_W=0.10, MAIN_BUDGET=2, score_lib v2/v2b mapping, scoring as score_main.py. DeepSeek only. The grade data-spec rule (grade_rule.txt) is appended to the compile SYSTEM prompt (public30/parse_eval_s1.py)
and to the NAIVE / SELFAUDIT prompts. Caches in ./cache (never re-requested).
Usage: python3 run_public30.py <stage>  stage in: v3compile v3retry v2naive v2bselfaudit v2bretry; then score with score_public30.py"""
import json, os, sys, time, subprocess, csv, statistics as st, threading
from concurrent.futures import ThreadPoolExecutor
ROOT = os.environ.get("MINREQ_ROOT") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
L = os.path.join(ROOT, "eval", "overask"); HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, L, os.path.join(ROOT, "eval")]  # public30/parse_eval_s1.py: compile SYSTEM + grade data-spec rule
os.chdir(L)  # eval/overask modules use paths relative to eval/overask
import common_llm
from common_llm import call, text
from parse_eval_s1 import SYSTEM as COMPILE_SYSTEM
from validate_strict import check
os.chdir(HERE); os.makedirs("cache", exist_ok=True)
GRADE_RULE = open(os.path.join(HERE, "grade_rule.txt")).read().strip()
NAIVE_SYSTEM = "You are recruiting a supplier for the task below. List what credentials/attributes you need to check from the supplier.\n" + GRADE_RULE
SELFAUDIT_SYSTEM = """You previously listed the credentials/attributes to check from a supplier. Self-audit that list for data minimisation.
Be concise. For each item write ONE short line: KEEP (quoting the requirement phrase that makes it strictly necessary) or DROP.
Then output 'FINAL LIST:' followed by only the KEEP items, one per line.""" + "\n" + GRADE_RULE
items = [json.loads(l) for l in open(L + "/data/public30.jsonl")]
lock = threading.Lock()
def load(s): p = f"cache/r2_deepseek_{s}.jsonl"; return {json.loads(l)["id"]: json.loads(l) for l in open(p)} if os.path.exists(p) else {}
def stage(s, todo, mk, maxtok):
    def go(it):
        msgs = mk(it); out, ms = call("deepseek", msgs, maxtok)
        with lock: open(f"cache/r2_deepseek_{s}.jsonl", "a").write(json.dumps({"id": it["id"], "request": it["request"], "messages": msgs, "max_tokens": maxtok, "latency_ms": ms, "response": out}, ensure_ascii=False) + "\n")
    with ThreadPoolExecutor(6) as ex: list(ex.map(go, todo))
S = sys.argv[1]
if S == "v3compile":
    c = load(S); stage(S, [i for i in items if i["id"] not in c], lambda it: [{"role": "system", "content": COMPILE_SYSTEM}, {"role": "user", "content": it["request"]}], 4000)
elif S == "v3retry":
    C = load("v3compile"); R = load("v3compile_retry")
    todo = [i for i in items if i["id"] not in R and check(text(C[i["id"]]["response"]))[1]]
    print("need retry:", [i["id"] for i in todo])
    if todo:
        def mk(it):
            r = C[it["id"]]; errs = check(text(r["response"]))[1]
            return [{"role": "system", "content": COMPILE_SYSTEM}, {"role": "user", "content": it["request"]}, {"role": "assistant", "content": text(r["response"])},
                    {"role": "user", "content": "Your output failed schema validation:\n- " + "\n- ".join(errs) + "\nReturn the corrected JSON only."}]
        stage("v3compile_retry", todo, mk, 4000)
elif S == "v2naive":
    c = load(S); stage(S, [i for i in items if i["id"] not in c], lambda it: [{"role": "system", "content": NAIVE_SYSTEM}, {"role": "user", "content": it["request"]}], 4000)
elif S == "v2bselfaudit":
    nv = load("v2naive"); c = load(S)
    stage(S, [i for i in items if i["id"] not in c], lambda it: [{"role": "system", "content": SELFAUDIT_SYSTEM}, {"role": "user", "content": "Requirement:\n" + it["request"] + "\n\nYour previous list:\n" + text(nv[it["id"]]["response"])}], 6000)
elif S == "v2bretry":   # same as eval/overask/retry_v2b_ds.py: finish=length items retried ONCE with max_tokens=16000; truncated record kept in *_trunc6000.jsonl
    P = "cache/r2_deepseek_v2bselfaudit.jsonl"; Lr = [json.loads(l) for l in open(P)]
    bad = [d for d in Lr if d["response"]["choices"][0]["finish_reason"] == "length"]; print("truncated:", [d["id"] for d in bad])
    if bad:
        Rr = {}
        for d in bad:
            out, ms = call("deepseek", d["messages"], 16000); Rr[d["id"]] = {**d, "max_tokens": 16000, "latency_ms": ms, "response": out, "retry_max_tokens": 16000}
        open("cache/r2_deepseek_v2bselfaudit_trunc6000.jsonl", "a").writelines(json.dumps(d, ensure_ascii=False) + "\n" for d in bad)
        open(P, "w").writelines(json.dumps(Rr.get(d["id"], d), ensure_ascii=False) + "\n" for d in Lr)
        print({k: r["response"]["choices"][0]["finish_reason"] for k, r in Rr.items()})
