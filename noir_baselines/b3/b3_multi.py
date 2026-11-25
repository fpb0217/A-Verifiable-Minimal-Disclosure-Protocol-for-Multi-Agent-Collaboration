"""B3 (zk-proof-gateway Rust 'zkrp', Bulletproofs, 32-bit) multi-clause cost: one independent proof per clause.
zkrp natively supports ONLY range_leq (v <= cap). Encodings:
  quote <= budget            : native range_leq
  qual >= 3, insured >= 1e6  : NOT native; encoded via the same CLI as range_leq on v' = (2^32-1) - v, cap' = (2^32-1) - t
                               (prover-side transform, no code change; marked 'ge_via_complement')
  region in whitelist        : UNSUPPORTED (no set-membership predicate) -> no proof, marked 'unsupported'
k=1..4: cumulative S1 clauses in order [qual, insured, region, quote]; k=8/16/32: k synthetic range_leq proofs. 5 reps, all measured.
Out: results/b3_multi.csv (per k x rep) and results/b3_multi_agg.csv. No LLM calls."""
import csv, json, os, subprocess, time, statistics as st
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "results")
Z = os.path.join(H, "zk-proof-gateway/rust/zkrp/target/release/zkrp"); M = (1 << 32) - 1
S1 = [("qualification_level>=3", "ge_via_complement", 4, 3), ("insurance_amount>=1000000", "ge_via_complement", 2_000_000, 1_000_000),
      ("region in whitelist", "unsupported", None, None), ("quote<=500000", "native_range_leq", 420_000, 500_000)]
def one(v, cap, ctx):
    t = time.perf_counter(); p = subprocess.run([Z, "prove", "32", str(cap), str(v), ctx], capture_output=True, text=True); pc = (time.perf_counter() - t) * 1000
    j = json.loads(p.stdout)
    t = time.perf_counter(); q = subprocess.run([Z, "verify", "32", str(cap), j["proof_hex"], j["commit_v_hex"], ctx], capture_output=True, text=True); vc = (time.perf_counter() - t) * 1000
    o = json.loads(q.stdout); assert o["ok"] is True
    return j["prove_us"] / 1000, o["verify_us"] / 1000, pc, vc, len(j["proof_hex"]) // 2, len(j["commit_v_hex"]) // 2
rows = []
for k in [1, 2, 3, 4, 8, 16, 32]:
    if k <= 4: clauses = S1[:k]; kind = "S1_cumulative"
    else: clauses = [(f"synthetic_{i}: x<=cap", "native_range_leq", 1000 + i, 5000 + i) for i in range(k)]; kind = "synthetic"
    for r in range(5):
        acc = [0.0] * 6; n_proofs = 0
        for i, (name, enc, v, t) in enumerate(clauses):
            if enc == "unsupported": continue
            vv, cap = (M - v, M - t) if enc == "ge_via_complement" else (v, t)
            for j, x in enumerate(one(vv, cap, f"task-1042:k{k}:r{r}:c{i}")): acc[j] += x
            n_proofs += 1
        rows.append(dict(k=k, rep=r, set=kind, clauses="|".join(c[0] for c in clauses), encodings="|".join(c[1] for c in clauses),
            n_proofs=n_proofs, n_unsupported=sum(c[1] == "unsupported" for c in clauses),
            prove_total_ms_internal=acc[0], verify_total_ms_internal=acc[1], prove_total_ms_cli=acc[2], verify_total_ms_cli=acc[3],
            proof_total_bytes=acc[4], commitments_total_bytes=acc[5], data_source="measured"))
f = os.path.join(R, "b3_multi.csv")
with open(f, "w", newline="") as fh: w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
num = ["prove_total_ms_internal", "verify_total_ms_internal", "prove_total_ms_cli", "verify_total_ms_cli", "proof_total_bytes", "commitments_total_bytes"]
with open(os.path.join(R, "b3_multi_agg.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["k", "set", "n_proofs", "n_unsupported", "encodings"] + [f"{m}_{s}" for m in num for s in ("mean", "std")] + ["data_source"])
    for k in dict.fromkeys(r["k"] for r in rows):
        rs = [r for r in rows if r["k"] == k]; a = rs[0]
        w.writerow([k, a["set"], a["n_proofs"], a["n_unsupported"], a["encodings"] if k <= 4 else "native_range_leq x k"] +
                   [round(x, 3) for m in num for x in (st.mean(r[m] for r in rs), st.stdev(r[m] for r in rs))] + ["measured"])
print(open(os.path.join(R, "b3_multi_agg.csv")).read())
