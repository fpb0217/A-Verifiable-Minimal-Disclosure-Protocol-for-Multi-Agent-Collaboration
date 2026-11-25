"""Run the S1 two-agent protocol over data/cases_s1.jsonl for B0/B1/B2 and ours_zkp; writes results/raw_s1_*{tag}.csv
and results/summary_s1{tag}.csv. --zkp selects the ZKP backend for ours_zkp: the default 'reference' is a fast simulation
backend for protocol-level metrics (leakage, message size, forged-source decisions) and does not generate cryptographic proofs;
use --zkp zkp_groth16:Groth16Backend for real Groth16 proofs (requires the circuit build in circom_groth16/)."""
import json, csv, argparse, statistics as st
from framework_s1 import run_exchange, load_backend, Issuer
ap = argparse.ArgumentParser(); ap.add_argument("--zkp", default="reference"); ap.add_argument("--tag", default="")
ap.add_argument("--methods", default="B0_plaintext,B1_vc_full,B2_salted_sd,ours_zkp"); a = ap.parse_args()
cases = [json.loads(l) for l in open("data/cases_s1.jsonl")]
issuer = Issuer()
for c in cases: c["cred"] = issuer.issue(c["attrs"])
zkp = load_backend(a.zkp); REQ = {"qualification_level", "insurance_amount", "region", "quote"}; EXTRA = {"quote_floor", "client_list", "internal_note"}
rows, arows = [], []
for m in a.methods.split(","):
    mn = m if m != "ours_zkp" else f"ours_zkp[{zkp.name}]"
    for c in cases:
        r = run_exchange(c, m, issuer, zkp if m == "ours_zkp" else None)
        L = {k for k, v in r["leak"].items() if v}; ex = {k for k, v in r["leak"].items() if v == "exact"}
        rows.append({"method": mn, "case_id": c["case_id"], "ground_truth": c["ground_truth"], "decision": r["decision"],
            "success": r["decision"] == c["ground_truth"], "n_private": len(r["leak"]), "n_leaked": len(L), "n_leaked_exact": len(ex),
            "leak_any": bool(L), "leak_policy_attr": bool(L & REQ), "leak_sensitive_extra": bool(L & EXTRA),
            "leaked": "|".join(sorted(L)), "bytes_req": r["bytes_req"], "bytes_resp": r["bytes_resp"], "latency_ms": round(r["latency_ms"], 4)})
        f = run_exchange(c, m, issuer, zkp if m == "ours_zkp" else None, malicious=True)
        arows.append({"method": mn, "case_id": c["case_id"], "honest_ground_truth": c["ground_truth"], "forged_accepted": f["decision"],
                      "bytes_resp": f["bytes_resp"], "latency_ms": round(f["latency_ms"], 4)})
for fn, R in ((f"results/raw_s1_honest{a.tag}.csv", rows), (f"results/raw_s1_forged{a.tag}.csv", arows)):
    with open(fn, "w", newline="") as fo: w = csv.DictWriter(fo, fieldnames=R[0].keys()); w.writeheader(); w.writerows(R)
S = []
for mn in dict.fromkeys(r["method"] for r in rows):
    R = [r for r in rows if r["method"] == mn]; F = [r for r in arows if r["method"] == mn]; n = len(R)
    Fi = [r for r in F if not r["honest_ground_truth"]]
    S.append({"method": mn, "n": n, "leak_rate": sum(r["leak_any"] for r in R)/n,
        "mean_attrs_leaked": st.mean(r["n_leaked"] for r in R), "attr_leak_frac": sum(r["n_leaked"] for r in R)/sum(r["n_private"] for r in R),
        "sensitive_extra_leak_rate": sum(r["leak_sensitive_extra"] for r in R)/n,
        "task_success": sum(r["success"] for r in R)/n, "attack_success": sum(r["forged_accepted"] for r in F)/len(F),
        "attack_success_on_ineligible": sum(r["forged_accepted"] for r in Fi)/len(Fi),
        "mean_bytes": st.mean(r["bytes_req"] + r["bytes_resp"] for r in R), "median_latency_ms": st.median(r["latency_ms"] for r in R)})
with open(f"results/summary_s1{a.tag}.csv", "w", newline="") as fo: w = csv.DictWriter(fo, fieldnames=S[0].keys()); w.writeheader(); w.writerows(S)
for s in S: print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in s.items()})
