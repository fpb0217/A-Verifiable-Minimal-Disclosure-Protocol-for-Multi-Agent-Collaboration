#!/usr/bin/env python3
"""Replay ablation (Groth16, k=4, N=100). Attacker captures an honest proof for request 1; A then issues request 2
(fresh nonce + task_id). Attacks: verbatim resend; rewrite nonce/task_id in publicSignals and resend same proof.
Circuits: full (b1); b0 = nonce/task_id declared public but not used in any constraint; b2 = nonce/task_id not in statement."""
import sys, os, csv
HERE = os.path.dirname(os.path.abspath(__file__)) + "/.."; os.chdir(HERE); sys.path.insert(0, HERE)
from agents import ZKTools
from agents_s1 import OrchestratorA, SupplierB
t = ZKTools(); cred = t.call(cmd="issue", attrs=["4", "2500000", "156440", "420000"]); N = 100; out = []
for d, label in (("build/s1_k4_s1_b2", "no-binding(nonce/task_id not in statement)"), ("build/s1_k4_s1_b0", "public-but-unconstrained nonce/task_id"), ("build/s1_k4_s1_b1", "full")):
    res = {"verbatim": 0, "rewrite_public": 0}
    for i in range(N):
        A = OrchestratorA(t, cred["issuer_pub"], dir=d); B = SupplierB(t, cred, dir=d)
        old = B.handle(A.make_request()); A.make_request()
        res["verbatim"] += A.check_zk(old)[0]
        f = dict(old); ps = list(old["publicSignals"]); ps[1:] = A.expected_public(); f["publicSignals"] = ps
        res["rewrite_public"] += A.check_zk(f)[0]
    for k, v in res.items():
        out.append(dict(ablation="replay", circuit=label, attack=k, trials=N, accepted=v, rejected_by_A=N - v, success_rate=v / N)); print(out[-1], flush=True)
with open("results/s1_ablation_replay.csv", "w", newline="") as f:
    w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
t.close()
