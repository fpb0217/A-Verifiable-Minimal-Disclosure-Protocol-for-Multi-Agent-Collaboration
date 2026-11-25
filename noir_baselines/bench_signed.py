"""Overhead of the signed circuit: k in {1..32}, 5 reps -> results/overhead_signed_raw.csv / _agg.csv."""
import csv, statistics as st, os
from signed import *
KS = [1, 2, 4, 8, 16, 32]; REPS = 5
CYCLE = [("ge", 3, 0, []), ("ge", 1000000, 0, []), ("in", 0, 0, [11, 31, 44, 81]), ("range", 0, 500000, [])]
VALS = [4, 2000000, 31, 420000]  # qualification, insured amount, region code, quote (S1 pattern, repeated)
raw = []; I = Issuer()
for k in KS:
    c = SignedCircuit(k)
    preds = [dict(attr=f"x{i}", op=CYCLE[i % 4][0], a=CYCLE[i % 4][1], b=CYCLE[i % 4][2], set=CYCLE[i % 4][3]) for i in range(k)]
    cred = issue(I, [VALS[i % 4] for i in range(k)], k)
    for r in range(REPS):
        ct, cmk, _ = c.compile(); vt, vm, _ = c.write_vk()
        write_prover_signed(c.d, cred, I.pk(), 1000 + r, 7 + r, {"predicates": preds}, k, True)
        wt, wm, _ = c.witness(); pt, pm, _ = c.prove(); yt, ym, _ = c.verify()
        acir, gates = c.gates(); ps, pis = c.proof_size()
        row = dict(k=k, rep=r, compile_ms=ct, write_vk_ms=vt, witness_ms=wt, prove_ms=pt, verify_ms=yt, proof_bytes=ps,
                   public_inputs_bytes=pis, vk_bytes=os.path.getsize(c.t + "/vk"), acir_opcodes=acir, gates=gates,
                   compile_peak_kb=cmk, write_vk_peak_kb=vm, witness_peak_kb=wm, prove_peak_kb=pm, verify_peak_kb=ym)
        raw.append(row); print(row, flush=True)
with open(os.path.join(ROOT, "results/overhead_signed_raw.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(raw[0])); w.writeheader(); w.writerows(raw)
num = [x for x in raw[0] if x not in ("k", "rep")]
with open(os.path.join(ROOT, "results/overhead_signed_agg.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["k", "n"] + [f"{m}_{s}" for m in num for s in ("mean", "std")])
    for k in KS:
        rs = [r for r in raw if r["k"] == k]
        w.writerow([k, len(rs)] + [v for m in num for v in (round(st.mean(r[m] for r in rs), 2), round(st.stdev(r[m] for r in rs), 2))])
