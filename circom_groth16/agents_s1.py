#!/usr/bin/env python3
"""S1 verifiable qualification recruitment: rule-based Orchestrator Agent A recruits Supplier Agent B.
Loop: recruit -> proof request {task_id, nonce, policy} -> B calls prove tool -> A calls verify tool -> dispatch.
Plaintext baseline: B discloses raw attrs + issuer signature; A checks signature and evaluates predicate."""
import json, secrets, os
from agents import ZKTools, wire, FIELD
HERE = os.path.dirname(os.path.abspath(__file__))
MAX32 = str(2**32 - 1)
WL = ["156110", "156310", "156440", "156320", "156510", "156330", "156420", "156370"]
NAMES = ["qualification_level", "insured_amount", "region", "quote"]
def s1_policy(k, budget="500000"):
    lo, hi = [], []
    for i in range(k):
        lo.append({0: "3", 1: "1000000", 3: "0"}.get(i, "0")); hi.append({0: "10", 3: budget}.get(i, MAX32))
    return {"predicate": "qualification_level>=3 AND insured_amount>=1e6 AND region in WL AND quote<=budget",
            "lo": lo, "hi": hi, "whitelist": WL}

class OrchestratorA:
    def __init__(self, tools, issuer_pub, k=4, dir="build/s1_k4_s1_b1", proto="groth16"):
        self.t, self.pub, self.k, self.dir, self.proto = tools, issuer_pub, k, dir, proto
    def make_request(self, mode="zk"):
        self.nonce, self.task_id = str(secrets.randbelow(FIELD)), str(secrets.randbelow(FIELD)); self.policy = s1_policy(self.k)
        return {"type": "proof_request", "mode": mode, "task_id": self.task_id, "nonce": self.nonce, "policy": self.policy}
    def expected_public(self):  # [tag, lo.., hi.., whitelist.., nonce, task_id, Ax, Ay]
        p = self.policy; nb = [] if self.dir.endswith("_b2") else [self.nonce, self.task_id]
        return p["lo"] + p["hi"] + p["whitelist"] + nb + list(self.pub)
    def check_zk(self, resp):
        ps = resp["publicSignals"]
        if ps[1:] != self.expected_public(): return False, "public signals mismatch (policy/nonce/task_id/issuer)"
        ok = self.t.call(cmd="verify2", dir=self.dir, proto=self.proto, proof=resp["proof"], publicSignals=ps)["ok"]
        return ok, "valid -> dispatch" if ok else "invalid proof"
    def check_plain(self, resp):
        if not self.t.call(cmd="verify_sig", attrs=resp["attrs"], salt=resp["salt"], sig=resp["sig"], pub=self.pub)["ok"]: return False, "bad sig"
        a, p = resp["attrs"], self.policy
        ok = all(int(l) <= int(x) <= int(h) for x, l, h in zip(a, p["lo"], p["hi"])) and (len(a) < 3 or a[2] in p["whitelist"])
        return ok, "plain ok" if ok else "violated"

class SupplierB:
    def __init__(self, tools, cred, dir="build/s1_k4_s1_b1", proto="groth16"):
        self.t, self.c, self.dir, self.proto = tools, cred, dir, proto
    def build_input(self, req, attrs=None, sig=None, pub=None):
        p = req["policy"]; pub = pub or self.c["issuer_pub"]
        return dict(attrs=attrs or self.c["attrs"], salt=self.c["salt"], lo=p["lo"], hi=p["hi"], whitelist=p["whitelist"],
                    nonce=req["nonce"], task_id=req["task_id"], Ax=pub[0], Ay=pub[1], **(sig or self.c["sig"]))
    def handle(self, req):
        if req["mode"] == "plain": return {"type": "disclosure", "task_id": req["task_id"], "attrs": self.c["attrs"], "salt": self.c["salt"], "sig": self.c["sig"]}
        r = self.t.call(cmd="prove2", dir=self.dir, proto=self.proto, input=self.build_input(req))
        if r["status"] != "ok": return {"type": "refuse", "reason": r["error"]}
        return {"type": "proof", "task_id": req["task_id"], "proof": r["proof"], "publicSignals": r["publicSignals"]}
