"""ZKP backends for eval/framework_s1.py (S1 recruiting).
  NoirHonkBackend : Noir generic k-predicate circuit + in-circuit ECDSA-secp256k1 issuer signature over a Pedersen
                    commitment + task/nonce binding, UltraHonk (bb 0.87, --zk, keccak oracle).
  B3Backend       : baseline B3 = zk-proof-gateway (arXiv 2608.30083) Rust Bulletproofs 'zkrp' range_leq on the single
                    S1 threshold `quote <= budget`; value is prover-asserted (no issuer binding).
Run (from eval/):  PYTHONPATH=../noir_baselines python3 run_eval_s1.py --zkp zkp_backends:NoirHonkBackend --methods ours_zkp --tag _noir
                   PYTHONPATH=../noir_baselines python3 run_eval_s1.py --zkp zkp_backends:B3Backend --methods ours_zkp --tag _b3"""
import hashlib, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from framework_s1 import ZKPBackend, ed_ok, canon, evaluate, b64u
from zkpred import P
from signed import SignedCircuit, Issuer as EcdsaIssuer, issue, write_prover_signed, public_inputs_bytes

K = 4
def _fe(s): return int.from_bytes(hashlib.sha256(str(s).encode()).digest(), "big") % P
def _val(v):  # integers as-is; categorical strings -> 56-bit code
    return int.from_bytes(hashlib.sha256(v.encode()).digest()[:7], "big") if isinstance(v, str) else int(v)
def _policy(policy):
    out = []
    for c in policy["clauses"]:
        a, cmp, v = c["attr"], c["cmp"], c["value"]
        if cmp == "in": out.append({"attr": a, "op": "in", "set": [_val(x) for x in v]}); continue
        x = _val(v)
        out.append({">=": {"op": "ge", "a": x}, ">": {"op": "ge", "a": x + 1}, "<": {"op": "lt", "a": x},
                    "<=": {"op": "range", "a": 0, "b": x}}[cmp] | {"attr": a})
    return {"predicates": out}
def _session(nonce):
    task = nonce.split(":")[0]; return _fe("task:" + task), _fe("nonce:" + nonce)

class NoirHonkBackend(ZKPBackend):
    name = "noir_ultrahonk_ecdsa"
    def __init__(self):
        self.c = SignedCircuit(K); self.c.compile(); self.c.write_vk()
        self.registry = {}   # trusted issuer Ed25519 pk -> its ECDSA credential key (issuer-side; A only uses .pk())
    def _issuer(self, pk): return self.registry.setdefault(pk, EcdsaIssuer())
    def prove(self, policy, cred, issuer_pk, nonce):
        pol = _policy(policy); attrs = cred["attrs"]
        vals = [_val(attrs[p["attr"]]) for p in pol["predicates"]]
        if ed_ok(issuer_pk, cred["vc_sig"], canon({"iss": "issuer", "attrs": attrs})):
            signer = self._issuer(issuer_pk)      # issuer (re)issues the attrs as an ECDSA-signed commitment
        else:
            signer = EcdsaIssuer()                # forger: no issuer key -> self-signs with its own key
        c = issue(signer, vals, K); res = evaluate(policy, attrs); task, nf = _session(nonce)
        write_prover_signed(self.c.d, c, signer.pk(), task, nf, pol, K, res)
        self.c.witness(); self.c.prove()
        tag = int.from_bytes(open(self.c.t + "/public_inputs", "rb").read()[-32:], "big")
        return {"public": {"result": res, "session_tag": "0x%064x" % tag}, "proof": open(self.c.t + "/proof", "rb").read()}
    def verify(self, policy, public, proof, issuer_pk, nonce):
        if issuer_pk not in self.registry: return False
        task, nf = _session(nonce)
        try: pi = public_inputs_bytes(self.registry[issuer_pk].pk(), task, nf, bool(public["result"]), _policy(policy), K, int(public["session_tag"], 16))
        except Exception: return False
        open(self.c.t + "/proof", "wb").write(proof); open(self.c.t + "/public_inputs", "wb").write(pi)
        try: self.c.verify(); return True
        except RuntimeError: return False

ZKRP = os.path.join(HERE, "b3/zk-proof-gateway/rust/zkrp/target/release/zkrp")
class B3Backend(ZKPBackend):
    """B3: proves only `quote <= budget` with a prover-made Pedersen commitment (32-bit Bulletproof). Other S1 clauses are
    asserted in `result` but NOT proven; issuer_pk is ignored by construction (no source binding)."""
    name = "B3_zkgateway_bulletproofs"
    def prove(self, policy, cred, issuer_pk, nonce):
        cap = next(c["value"] for c in policy["clauses"] if c["attr"] == "quote" and c["cmp"] == "<=")
        p = subprocess.run([ZKRP, "prove", "32", str(cap), str(int(cred["attrs"]["quote"])), nonce], capture_output=True, text=True)
        if p.returncode != 0:   # quote over budget: honest prover refuses; reply with an unproven 'false'
            return {"public": {"result": False, "commit_v_hex": ""}, "proof": b""}
        j = json.loads(p.stdout)
        return {"public": {"result": evaluate(policy, cred["attrs"]), "commit_v_hex": j["commit_v_hex"]}, "proof": bytes.fromhex(j["proof_hex"])}
    def verify(self, policy, public, proof, issuer_pk, nonce):
        cap = next(c["value"] for c in policy["clauses"] if c["attr"] == "quote" and c["cmp"] == "<=")
        if not proof: return False
        p = subprocess.run([ZKRP, "verify", "32", str(cap), proof.hex(), public.get("commit_v_hex", ""), nonce], capture_output=True, text=True)
        try: return json.loads(p.stdout)["ok"] is True
        except Exception: return False
