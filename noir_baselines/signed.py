"""Issuer (ECDSA secp256k1) + prover/verifier helpers for the signed circuit."""
import os, random
from cryptography.hazmat.primitives.asymmetric import ec, utils
from cryptography.hazmat.primitives import hashes
from zkpred import Circuit, commit, policy_to_public, P, ROOT, run
from gen_signed import gen_signed
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141  # secp256k1 order

class Issuer:
    def __init__(self): self.sk = ec.generate_private_key(ec.SECP256K1())
    def pk(self):
        n = self.sk.public_key().public_numbers(); return list(n.x.to_bytes(32, "big")), list(n.y.to_bytes(32, "big"))
    def sign(self, cm):
        """sign the 32-byte big-endian commitment as a prehashed digest; low-s normalised."""
        r, s = utils.decode_dss_signature(self.sk.sign(int(cm).to_bytes(32, "big"), ec.ECDSA(utils.Prehashed(hashes.SHA256()))))
        if s > N // 2: s = N - s
        return list(r.to_bytes(32, "big") + s.to_bytes(32, "big"))

def issue(issuer, vals, k):
    """issuer side: pad, commit, sign. returns credential (kept by prover)."""
    v = list(vals) + [0] * (k - len(vals)); salt = random.getrandbits(128); cm = commit(v, salt)
    return {"values": v, "salt": salt, "cm": cm, "sig": issuer.sign(cm)}

class SignedCircuit(Circuit):
    def __init__(self, k):
        self.k = k; self.d = gen_signed(k, os.path.join(ROOT, "circuits")); self.n = f"preds_k{k}"; self.t = self.d + "/target"

def q(xs): return "[" + ", ".join(f'"{x}"' for x in xs) + "]"

def write_prover_signed(d, cred, pk, task_id, nonce, policy, k, result):
    ops, a, b, sets = policy_to_public(policy, k)
    s = (f"values = {q(cred['values'])}\nsalt = \"{cred['salt']}\"\nsignature = {q(cred['sig'])}\n"
         f"issuer_pk_x = {q(pk[0])}\nissuer_pk_y = {q(pk[1])}\ntask_id = \"{task_id}\"\nnonce = \"{nonce}\"\nresult = {str(result).lower()}\n"
         f"ops = {q(ops)}\na = {q(a)}\nb = {q(b)}\nsets = [{', '.join(q(x) for x in sets)}]\n")
    open(d + "/Prover.toml", "w").write(s)

def public_inputs_bytes(pk, task_id, nonce, result, policy, k, session_tag):
    """verifier rebuilds public inputs from ITS OWN pk/task/nonce/policy (+ prover's session tag output)."""
    ops, a, b, sets = policy_to_public(policy, k)
    f = list(pk[0]) + list(pk[1]) + [task_id, nonce, int(result)] + ops + a + b + [x for s in sets for x in s] + [session_tag]
    return b"".join(int(x % P).to_bytes(32, "big") for x in f)
