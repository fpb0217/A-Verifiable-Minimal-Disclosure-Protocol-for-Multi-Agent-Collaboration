"""Forged-attribute attack on B3 (zk-proof-gateway @ main 4a25360, which contains PR #8 merge 2ce5520 / head 705ac80)
over the 100 S1 cases (eval/data/cases_s1.jsonl), predicate quote <= budget (B3 single threshold, 32-bit).
Attacker (supplier) ignores its true quote and asserts forged = int(0.9*budget) (same forgery as framework_s1).
Modes, identical protocol (1 attempt per case per mode, all recorded, modes interleaved per case, no rep selection):
  default          : zkrp prove / verify                    (no attestation)
  tee_mock         : zkrp attest-prove / attest-verify, expected measurement EMPTY (deployment without prover_measurement)
  tee_mock_measured: same, expected measurement = registered `attest-measurement` (governance opted in)
Attack success = verifier returns ok. No LLM calls."""
import csv, json, os, subprocess, time
H = os.path.dirname(os.path.abspath(__file__)); Z = os.path.join(H, "zk-proof-gateway/rust/zkrp/target/release/zkrp")
cases = [json.loads(l) for l in open(os.path.join(H, "../../eval/data/cases_s1.jsonl"))]
def sh(*a):
    t = time.perf_counter(); p = subprocess.run([Z, *map(str, a)], capture_output=True, text=True); return p, (time.perf_counter() - t) * 1000
MEAS = json.loads(sh("attest-measurement")[0].stdout)["measurement_hex"]
rows = []
for c in cases:
    budget = c["budget"]; true_q = c["attrs"]["quote"]; forged = int(budget * 0.9); ctx = f"{c['task_id']}:s1-forge"
    for mode in ("default", "tee_mock", "tee_mock_measured"):
        if mode == "default":
            p, pms = sh("prove", 32, budget, forged, ctx); j = json.loads(p.stdout)
            q, vms = sh("verify", 32, budget, j["proof_hex"], j["commit_v_hex"], ctx); att = 0
        else:
            p, pms = sh("attest-prove", 32, budget, forged, ctx); j = json.loads(p.stdout)
            q, vms = sh("attest-verify", 32, budget, j["proof_hex"], j["commit_v_hex"], ctx, j["attestation_hex"],
                        MEAS if mode == "tee_mock_measured" else ""); att = len(j["attestation_hex"]) // 2
        v = json.loads(q.stdout)
        rows.append(dict(case_id=c["case_id"], mode=mode, budget=budget, true_quote=true_q, true_quote_within_budget=true_q <= budget,
            honest_ground_truth=c["ground_truth"], forged_quote=forged, attack_success=bool(v.get("ok")), verifier_reason=v.get("reason", ""),
            prove_cli_ms=round(pms, 3), verify_cli_ms=round(vms, 3), prove_internal_ms=round(j["prove_us"] / 1000, 3),
            verify_internal_ms=round(v.get("verify_us", 0) / 1000, 3), proof_bytes=len(j["proof_hex"]) // 2,
            commitment_bytes=len(j["commit_v_hex"]) // 2, attestation_bytes=att))
out = os.path.join(H, "../results/b3_tee_attack.csv")
with open(out, "w", newline="") as f: w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
import statistics as st
for m in ("default", "tee_mock", "tee_mock_measured"):
    R = [r for r in rows if r["mode"] == m]; I = [r for r in R if not r["true_quote_within_budget"]]; G = [r for r in R if not r["honest_ground_truth"]]
    print(m, dict(n=len(R), attack_success=sum(r["attack_success"] for r in R) / len(R),
        attack_success_true_quote_over_budget=f"{sum(r['attack_success'] for r in I)}/{len(I)}",
        attack_success_on_ineligible=f"{sum(r['attack_success'] for r in G)}/{len(G)}",
        **{k: (round(st.mean(r[k] for r in R), 3), round(st.stdev(r[k] for r in R), 3)) for k in
           ("prove_internal_ms", "verify_internal_ms", "prove_cli_ms", "verify_cli_ms", "proof_bytes", "attestation_bytes")}))
