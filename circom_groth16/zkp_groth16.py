"""Groth16 / PLONK backend for eval/framework_s1.py: circom2 + snarkjs, S1 circuit (k=4) with in-circuit EdDSA-Poseidon
issuer-signature check, Poseidon commitment, and nonce/task_id binding. Groth16Backend / PlonkBackend.
Issuer bridge: eval/framework_s1.py issues Ed25519 VCs. We simulate the issuer also issuing a BabyJubJub EdDSA-Poseidon
credential: a per-process IssuerBridge (holds its own random BabyJub key, never exposed to B) re-signs cred['attrs']
ONLY if the Ed25519 vc_sig verifies under issuer_pk. Verifier A looks up the BabyJub pubkey registered for issuer_pk."""
import os, sys, json, hashlib, secrets, base64, subprocess, atexit
TA = os.path.dirname(os.path.abspath(__file__))
FIELD = 21888242871839275222246405745257275088548364400416711392607194306260021505617
MAX32 = 2**32 - 1
sys.path.insert(0, os.path.join(TA, "..", "eval"))
from framework_s1 import ZKPBackend, ed_ok, canon

class _Tools:
    _p = None
    @classmethod
    def call(cls, **q):
        if cls._p is None:
            cls._p = subprocess.Popen(["node", f"{TA}/scripts/zk_server.js"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=TA)
            atexit.register(lambda: cls._p.stdin.close())
        cls._p.stdin.write(json.dumps(q) + "\n"); cls._p.stdin.flush(); return json.loads(cls._p.stdout.readline())

def fe(s): return str(int.from_bytes(hashlib.sha256(str(s).encode()).digest(), "big") % FIELD)
def enc(v):  # attribute -> 32-bit integer
    if isinstance(v, bool): return int(v)
    if isinstance(v, int): return v
    if isinstance(v, float): return int(round(v * 10000))
    return int.from_bytes(hashlib.sha256(str(v).encode()).digest()[:4], "big") >> 1

class IssuerBridge:
    _keys = {}  # issuer_pk -> babyjub sk hex (kept on issuer side)
    @classmethod
    def bjj_pub(cls, ipk):
        sk = cls._keys.setdefault(ipk, secrets.token_hex(32)); return _Tools.call(cmd="pub_of", sk_hex=sk)["pub"]
    @classmethod
    def issue(cls, cred, ipk, attrs_enc):
        if not ed_ok(ipk, cred["vc_sig"], canon({"iss": "issuer", "attrs": cred["attrs"]})): raise ValueError("issuer refuses: Ed25519 VC invalid")
        sk = cls._keys.setdefault(ipk, secrets.token_hex(32)); salt = fe(cred["vc_sig"])  # deterministic per-credential salt
        return salt, _Tools.call(cmd="sign_with", attrs=attrs_enc, salt=salt, sk_hex=sk)["sig"]

def layout(policy):
    """Map policy clauses onto S1 circuit slots [range, range, set, range]. Returns (slot_attrs, lo, hi, whitelist)."""
    rng = [c for c in policy["clauses"] if c["cmp"] != "in"]; st = [c for c in policy["clauses"] if c["cmp"] == "in"]
    if len(rng) > 3 or len(st) > 1: raise ValueError("policy exceeds k=4 S1 circuit")
    slots = [None] * 4; lo = ["0"] * 4; hi = [str(MAX32)] * 4
    for idx, c in zip([0, 1, 3], rng):
        v = enc(c["value"]); slots[idx] = c["attr"]
        if c["cmp"] == ">=": lo[idx] = str(v)
        elif c["cmp"] == ">": lo[idx] = str(v + 1)
        elif c["cmp"] == "<=": hi[idx] = str(v)
        elif c["cmp"] == "<": hi[idx] = str(v - 1)
    wl = [str(enc(x)) for x in (st[0]["value"] if st else [0])][:8]
    if st: slots[2] = st[0]["attr"]
    wl += [wl[0]] * (8 - len(wl))
    return slots, lo, hi, wl

class Groth16Backend(ZKPBackend):
    name = "groth16"; DIR = os.path.join(TA, "build", "s1_k4_s1_b1")
    def _pub(self, policy, issuer_pk, nonce):
        slots, lo, hi, wl = layout(policy); task = nonce.split(":")[0]
        return slots, lo + hi + wl + [fe(nonce), fe(task)] + self.bjjpub(issuer_pk)
    def bjjpub(self, ipk): return IssuerBridge.bjj_pub(ipk)
    def prove(self, policy, cred, issuer_pk, nonce):
        slots, lo, hi, wl = layout(policy)
        attrs = [str(enc(cred["attrs"][s])) if s else (wl[0] if i == 2 else "0") for i, s in enumerate(slots)]
        salt, sig = IssuerBridge.issue(cred, issuer_pk, attrs)
        Ax, Ay = self.bjjpub(issuer_pk)
        inp = dict(attrs=attrs, salt=salt, lo=lo, hi=hi, whitelist=wl, nonce=fe(nonce), task_id=fe(nonce.split(":")[0]), Ax=Ax, Ay=Ay, **sig)
        r = _Tools.call(cmd="prove2", dir=self.DIR, proto=self.name, input=inp)
        if r["status"] != "ok": raise ValueError("unprovable: " + r["error"][:80])
        ps = r["publicSignals"]
        return {"public": {"result": True, "tag": hex(int(ps[0])), "proto": self.name},
                "proof": json.dumps({"proof": r["proof"], "tag": ps[0]}).encode()}
    def verify(self, policy, public, proof, issuer_pk, nonce):
        try:
            d = json.loads(proof); _, exp = self._pub(policy, issuer_pk, nonce)
            if hex(int(d["tag"])) != public.get("tag"): return False
            return _Tools.call(cmd="verify2", dir=self.DIR, proto=self.name, proof=d["proof"], publicSignals=[d["tag"]] + exp)["ok"]
        except Exception: return False

class PlonkBackend(Groth16Backend):
    name = "plonk"
