#!/usr/bin/env python3
"""S1 overhead: Groth16 vs PLONK on the same S1 circuit (SIG=1,BIND=1), k in {1,2,4,8,16,32}, 5 reps.
Each op in a fresh node process; ms measured inside around the snarkjs call (excl. node startup); peak = process maxRSS."""
import subprocess, json, csv, re, statistics, os
KS = [1, 2, 4, 8, 16, 32]; REPS = 5; PROTOS = ["groth16", "plonk"]
os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")
def sh(c): return subprocess.run(c, shell=True, check=True, capture_output=True, text=True).stdout
rows = []
for k in KS:
    d = f"build/s1_k{k}_s1_b1"; sh(f"./scripts/gen_s1.sh {k} 1 1")
    r1 = int(re.search(r"# of Constraints: (\d+)", sh(f"npx snarkjs r1cs info {d}/main.r1cs")).group(1))
    for proto in PROTOS:
        pc = None
        for rep in range(REPS):
            r = {"proto": proto, "k": k, "rep": rep, "r1cs_constraints": r1}
            for op in ["setup", "prove", "verify"]:
                out = sh(f"node scripts/bench_s1.js {op} {proto} {k} {d}").strip().splitlines()[-1]; o = json.loads(out)
                r[f"{op}_ms"] = round(o["ms"], 2); r[f"{op}_peak_mb"] = round(o["maxrss_mb"], 1)
                if op == "setup": r["zkey_bytes"] = o["zkey_bytes"]
                if op == "prove": r["proof_raw_bytes"] = o["proof_raw_bytes"]; r["proof_json_bytes"] = o["proof_json_bytes"]
                if op == "verify": assert o["ok"]
            if proto == "plonk" and pc is None:
                pc = int(re.search(r"Plonk constraints: (\d+)", sh(f"npx snarkjs plonk setup {d}/main.r1cs pot16.ptau /tmp/pc.zkey 2>&1")).group(1))
            r["plonk_gates"] = pc if proto == "plonk" else ""
            rows.append(r); print(r, flush=True)
keys = list(rows[0].keys())
with open("results/s1_overhead_raw.csv", "w", newline="") as f:
    w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
num = [c for c in keys if c not in ("proto", "k", "rep", "plonk_gates", "r1cs_constraints")]
with open("results/s1_overhead_summary.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["proto", "k", "r1cs_constraints", "plonk_gates"] + [f"{c}_{s}" for c in num for s in ("mean", "std")])
    for proto in PROTOS:
        for k in KS:
            rs = [r for r in rows if r["k"] == k and r["proto"] == proto]
            w.writerow([proto, k, rs[0]["r1cs_constraints"], rs[0]["plonk_gates"]] + [x for c in num for x in (round(statistics.mean(r[c] for r in rs), 2), round(statistics.stdev(r[c] for r in rs), 2))])
