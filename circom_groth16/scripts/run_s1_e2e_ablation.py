#!/usr/bin/env python3
"""S1 (k=4): (a) E2E single-round latency ZK(Groth16 & PLONK) vs plaintext, N runs (+1 warm-up discarded);
(b) ablation forged-source (SIG=0 vs full), (c) ablation replay (BIND=0 vs full). Groth16 for ablations."""
import sys, os, time, csv, random, secrets, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)) + "/.."; os.chdir(HERE); sys.path.insert(0, HERE)
from agents import ZKTools, wire
from agents_s1 import OrchestratorA, SupplierB
def sh(c): return subprocess.run(c, shell=True, check=True, capture_output=True, text=True).stdout
for s, b in ((1, 1), (0, 1), (1, 0)):
    d = f"build/s1_k4_s{s}_b{b}"
    if not os.path.exists(f"{d}/main.r1cs"): sh(f"./scripts/gen_s1.sh 4 {s} {b}")
    for proto in ("groth16",):
        if not os.path.exists(f"{d}/{proto}_vkey.json"): sh(f"node scripts/bench_s1.js setup {proto} 4 {d}")
FULL = "build/s1_k4_s1_b1"
t = ZKTools(); cred = t.call(cmd="issue", attrs=["4", "2500000", "156440", "420000"])
N = int(os.environ.get("E2E_N", 20)); rows = []
for mode, proto in (("plain", "groth16"), ("zk", "groth16")):
    A, B = OrchestratorA(t, cred["issuer_pub"], dir=FULL, proto=proto), SupplierB(t, cred, dir=FULL, proto=proto)
    for i in range(N + 1):
        t0 = time.perf_counter(); req, n1 = wire(A.make_request(mode)); t1 = time.perf_counter()
        resp, n2 = wire(B.handle(req)); t2 = time.perf_counter()
        ok, _ = (A.check_zk if mode == "zk" else A.check_plain)(resp); t3 = time.perf_counter()
        if i == 0: continue
        rows.append(dict(method="plaintext+sig" if mode == "plain" else f"zk-{proto}", run=i, total_ms=round((t3-t0)*1e3, 2),
                         prove_or_disclose_ms=round((t2-t1)*1e3, 2), verify_ms=round((t3-t2)*1e3, 2), req_bytes=n1, resp_bytes=n2,
                         accepted=ok, private_attrs_disclosed=4 if mode == "plain" else 0))
    print(mode, proto, "done", flush=True)
with open("results/s1_e2e_latency.csv", "w", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
NA = int(os.environ.get("ABL_N", 100)); random.seed(2027); out = []
# (b) forged source: B's genuine credential FAILS policy; B fabricates passing attrs.
atk_sk = secrets.token_hex(32); atk_pub = t.call(cmd="pub_of", sk_hex=atk_sk)["pub"]
for d, label in (("build/s1_k4_s0_b1", "no-signature-binding"), (FULL, "full")):
    for strat in ("reuse_genuine_sig", "self_signed", "random_sig"):
        acc = wf = rej = 0
        for i in range(NA):
            true_a = [str(random.randint(1, 2)), str(random.randint(100000, 999999)), "110000", str(random.randint(500001, 900000))]
            real = t.call(cmd="issue", attrs=true_a)
            fake = [str(random.randint(3, 10)), str(random.randint(1000000, 9000000)), random.choice(["156110", "156440"]), str(random.randint(100000, 500000))]
            A = OrchestratorA(t, real["issuer_pub"], dir=d); B = SupplierB(t, real, dir=d); req = A.make_request()
            pub = None
            if strat == "reuse_genuine_sig": sig = real["sig"]
            elif strat == "self_signed": sig = t.call(cmd="sign_with", attrs=fake, salt=real["salt"], sk_hex=atk_sk)["sig"]; pub = atk_pub
            else: sig = {"R8x": str(random.getrandbits(250)), "R8y": str(random.getrandbits(250)), "S": str(random.getrandbits(250))}
            r = t.call(cmd="prove2", dir=d, proto="groth16", input=B.build_input(req, attrs=fake, sig=sig, pub=pub))
            if r["status"] != "ok": wf += 1; continue
            ok, _ = A.check_zk(r); acc += ok; rej += (not ok)
        out.append(dict(ablation="forged_source", circuit=label, attack=strat, trials=NA, accepted=acc, witness_gen_failed=wf, rejected_by_A=rej, success_rate=acc / NA))
        print(out[-1], flush=True)
# (c) replay: capture honest proof for request 1, A issues fresh request 2 (new nonce, task_id); attacker resends.
for d, label in (("build/s1_k4_s1_b0", "no-nonce/task_id-binding"), (FULL, "full")):
    res = {"verbatim": 0, "rewrite_public": 0}
    for i in range(NA):
        A = OrchestratorA(t, cred["issuer_pub"], dir=d); B = SupplierB(t, cred, dir=d)
        old = B.handle(A.make_request()); A.make_request()  # new request
        res["verbatim"] += A.check_zk(old)[0]
        forged = dict(old); ps = list(old["publicSignals"]); ps[1:] = A.expected_public(); forged["publicSignals"] = ps
        res["rewrite_public"] += A.check_zk(forged)[0]
    for k_, v in res.items():
        out.append(dict(ablation="replay", circuit=label, attack=k_, trials=NA, accepted=v, witness_gen_failed=0, rejected_by_A=NA - v, success_rate=v / NA))
        print(out[-1], flush=True)
with open("results/s1_ablation.csv", "w", newline="") as f:
    w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
with open("results/s1_ablation_forgery.csv", "w", newline="") as f:
    w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(r for r in out if r["ablation"] == "forged_source")
t.close()
