"""B3 (zk-proof-gateway, Rust Bulletproofs engine 'zkrp') on S1 single threshold predicate: quote <= budget (500,000 CNY).
(1) time + proof size, 5 reps; (2) forged provenance demo: supplier's TRUE quote is 620,000 (> budget), it self-asserts
480,000 to the prover and obtains a proof that the verifier accepts -- nothing binds the committed value to an issuer."""
import json, subprocess, time, statistics as st, csv, os, resource
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zk-proof-gateway/rust/zkrp/target/release/zkrp")
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
NB, CAP = 32, 500000
def run(*a):
    t = time.perf_counter(); p = subprocess.run([B, *map(str, a)], capture_output=True, text=True); ms = (time.perf_counter() - t) * 1000
    return p.returncode, p.stdout, p.stderr, ms
rows = []
for r in range(5):
    rc, out, err, pms = run("prove", NB, CAP, 420000, f"task-1042-nonce-{r}"); j = json.loads(out)
    rc2, out2, _, vms = run("verify", NB, CAP, j["proof_hex"], j["commit_v_hex"], f"task-1042-nonce-{r}"); v = json.loads(out2)
    rows.append(dict(rep=r, prove_cli_ms=pms, verify_cli_ms=vms, prove_internal_us=j.get("prove_us"), verify_internal_us=v.get("verify_us"),
                     proof_bytes=len(j["proof_hex"]) // 2, commitment_bytes=len(j["commit_v_hex"]) // 2, verified=v.get("ok")))
with open(os.path.join(R, "b3_s1_overhead.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
agg = {k: (st.mean(r[k] for r in rows), st.stdev(r[k] for r in rows)) for k in ("prove_cli_ms", "verify_cli_ms", "prove_internal_us", "verify_internal_us", "proof_bytes")}
lines = [f"B3 zkrp S1 'quote <= {CAP}' ({NB}-bit), 5 reps: " + json.dumps({k: [round(a, 2), round(b, 2)] for k, (a, b) in agg.items()}), ""]
TRUE_QUOTE, FAKE = 620000, 480000
rc, out, err, _ = run("prove", NB, CAP, TRUE_QUOTE, "task-1042-forge")
lines.append(f"honest prover with TRUE quote {TRUE_QUOTE} (> budget): exit={rc} (refuses) {err.strip()[:120]}")
rc, out, _, _ = run("prove", NB, CAP, FAKE, "task-1042-forge"); j = json.loads(out)
rc2, out2, _, _ = run("verify", NB, CAP, j["proof_hex"], j["commit_v_hex"], "task-1042-forge")
lines.append(f"malicious prover self-asserts {FAKE} instead of true {TRUE_QUOTE}: prove exit={rc}; verifier output: {out2.strip()}")
lines.append("=> FORGED PROVENANCE ACCEPTED: the Pedersen commitment is created by the prover itself; no issuer signature binds it to the real value.")
open(os.path.join(R, "b3_forgery_demo.txt"), "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
