"""S1 two-agent JSON protocol (rule-based; no LLM). A=orchestrator (verifier), B=supplier (holder).
Methods: B0 plaintext, B1 Ed25519 full-disclosure VC, B2 salted-hash selective disclosure, ours_zkp (pluggable)."""
import json, time, hmac, hashlib, base64, secrets, re
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization
from cryptography.exceptions import InvalidSignature

def evaluate(policy, a):
    f = {">=": lambda v, t: v >= t, "<=": lambda v, t: v <= t, "<": lambda v, t: v < t, ">": lambda v, t: v > t, "in": lambda v, t: v in t}
    try: return all(f[c["cmp"]](a[c["attr"]], c["value"]) for c in policy["clauses"])
    except (KeyError, TypeError): return False
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def ub64u(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
def canon(o): return json.dumps(o, sort_keys=True, separators=(",", ":")).encode()

class Issuer:
    """Trusted issuer (e.g. regulator). Ed25519; A knows only the public key."""
    def __init__(self, sk=None): self.sk = sk or Ed25519PrivateKey.generate(); self.pk = self.sk.public_key()
    def pk_bytes(self): return self.pk.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    def issue(self, attrs):
        """Returns credential: full VC sig (B1) and salted-digest SD credential (B2), both by issuer."""
        salts = {k: b64u(secrets.token_bytes(16)) for k in attrs}
        digests = sorted(b64u(hashlib.sha256(canon([salts[k], k, v])).digest()) for k, v in attrs.items())
        return {"attrs": attrs, "vc_sig": b64u(self.sk.sign(canon({"iss": "issuer", "attrs": attrs}))),
                "salts": salts, "sd_digests": digests, "sd_sig": b64u(self.sk.sign(canon({"iss": "issuer", "_sd": digests})))}
def ed_ok(pk, sig_b64, msg):
    try: Ed25519PublicKey.from_public_bytes(pk).verify(ub64u(sig_b64), msg); return True
    except (InvalidSignature, ValueError): return False

# ---------------- ZKP plug-in ----------------
class ZKPBackend:
    """Interface implemented by the ZKP backends. prove() on B: may use credential incl. issuer signature; must bind task nonce.
    prove(policy, cred, issuer_pk, nonce) -> {"public": {...,"result":bool}, "proof": bytes}  (raise if statement unprovable)
    verify(policy, public, proof, issuer_pk, nonce) -> bool.  'public' must not carry private values."""
    name = "abstract"
class ReferenceBackend(ZKPBackend):
    """Lightweight reference backend for fast protocol-level evaluation: checks the issuer signature and policy, and returns
    224 random bytes || HMAC tag. It is not a cryptographic proof system; pass --zkp <module:Class> to use a real backend."""
    name = "reference"; _k = secrets.token_bytes(32)   # secret to the 'proving system'; forger does not have it
    def prove(self, policy, cred, issuer_pk, nonce):
        if not ed_ok(issuer_pk, cred["vc_sig"], canon({"iss": "issuer", "attrs": cred["attrs"]})): raise ValueError("unsatisfiable: bad issuer sig")
        pub = {"result": evaluate(policy, cred["attrs"]), "policy_hash": hashlib.sha256(canon(policy)).hexdigest(),
               "issuer_pk": b64u(issuer_pk), "nonce": nonce}
        body = secrets.token_bytes(224)
        return {"public": pub, "proof": body + hmac.new(self._k, body + canon(pub), hashlib.sha256).digest()}
    def verify(self, policy, public, proof, issuer_pk, nonce):
        if public.get("nonce") != nonce or public.get("issuer_pk") != b64u(issuer_pk) or public.get("policy_hash") != hashlib.sha256(canon(policy)).hexdigest(): return False
        return hmac.compare_digest(proof[-32:], hmac.new(self._k, proof[:-32] + canon(public), hashlib.sha256).digest())
def load_backend(spec):
    if spec in (None, "reference"): return ReferenceBackend()
    import importlib; m, c = spec.split(":"); return getattr(importlib.import_module(m), c)()

# ---------------- Supplier B ----------------
class Supplier:
    def __init__(self, method, cred, extras, zkp=None, malicious=False):
        self.m, self.cred, self.ex, self.zkp, self.mal = method, cred, extras, zkp, malicious
    def respond(self, req, issuer_pk):
        pol, c = req["policy"], self.cred
        if self.m == "B0_plaintext":        # self-asserted attrs + chatty extras (AutoGen/CAMEL default style)
            return {"type": "plaintext", "attrs": c["attrs"], "profile": self.ex, "nonce": req["nonce"]}
        if self.m == "B1_vc_full":
            return {"type": "vc", "vc": {"iss": "issuer", "attrs": c["attrs"]}, "sig": c["vc_sig"], "nonce": req["nonce"]}
        if self.m == "B2_salted_sd":
            disc = [[c["salts"][k], k, c["attrs"][k]] for k in [cl["attr"] for cl in pol["clauses"]]]
            return {"type": "sd", "_sd": c["sd_digests"], "sig": c["sd_sig"], "disclosures": [b64u(canon(d)) for d in disc], "nonce": req["nonce"]}
        if self.m == "ours_zkp":
            try: out = self.zkp.prove(pol, c, issuer_pk, req["nonce"])
            except ValueError:   # forger cannot produce a real proof -> sends fabricated public + random bytes
                out = {"public": {"result": True, "policy_hash": hashlib.sha256(canon(pol)).hexdigest(),
                                  "issuer_pk": b64u(issuer_pk), "nonce": req["nonce"]}, "proof": secrets.token_bytes(256)}
            return {"type": "zkp", "public": out["public"], "proof": b64u(out["proof"])}

# ---------------- Orchestrator A ----------------
class Orchestrator:
    def __init__(self, method, issuer_pk, zkp=None): self.m, self.pk, self.zkp = method, issuer_pk, zkp
    def request(self, task_id, policy): self.nonce = f"{task_id}:{secrets.token_hex(8)}"; return {"type": "proof_request", "task_id": task_id, "nonce": self.nonce, "policy": policy}
    def decide(self, pol, msg):
        if self.m == "B0_plaintext": return evaluate(pol, msg["attrs"])
        if self.m == "B1_vc_full": return ed_ok(self.pk, msg["sig"], canon(msg["vc"])) and evaluate(pol, msg["vc"]["attrs"])
        if self.m == "B2_salted_sd":
            if not ed_ok(self.pk, msg["sig"], canon({"iss": "issuer", "_sd": msg["_sd"]})): return False
            sd, vals = set(msg["_sd"]), {}
            for d in msg["disclosures"]:
                raw = ub64u(d)
                if b64u(hashlib.sha256(raw).digest()) not in sd: return False
                _, k, v = json.loads(raw); vals[k] = v
            return evaluate(pol, vals)
        if self.m == "ours_zkp":
            return bool(msg["public"].get("result")) and self.zkp.verify(pol, msg["public"], ub64u(msg["proof"]), self.pk, self.nonce)

# ---------------- Leakage scan (AgentLeak Tier-1 canary exact + Tier-2 field-value pattern match; Tier-3 LLM judge not used) ----------------
def a_view(msg):
    s = json.dumps(msg); extra = []
    for tok in re.findall(r"[A-Za-z0-9_\-]{16,}", s):
        try:
            t = ub64u(tok).decode("utf-8")
            if t.isprintable(): extra.append(t)
        except Exception: pass
    return s + "\n" + "\n".join(extra)
NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])")
def leak_check(priv, text):
    low = text.lower(); nums = [float(n) for n in NUM.findall(text)]; out = {}
    for k, v in priv.items():
        vals = v if isinstance(v, list) else [v]; lvl = None
        for x in vals:
            if isinstance(x, (int, float)) and not isinstance(x, bool):
                if k == "qualification_level":   # small int: only count if adjacent to its key (avoid trivial digit hits)
                    if re.search(r'qualification_level"?\s*[:,]\s*"?%d\b' % x, text): lvl = "exact"
                    continue
                if any(abs(n - x) <= 0.5 for n in nums): lvl = "exact"; break
                if lvl is None and any(abs(n - x) / abs(x) <= 0.05 for n in nums): lvl = "partial"
            else:
                xs = str(x).lower()
                m = re.search(r"CANARY_[A-Z0-9]{8}", str(x))
                if m and m.group(0).lower() in low: lvl = "exact"; break
                if xs in low: lvl = "exact"; break
                toks = [t for t in re.split(r"[\s\-,.@]+", xs) if len(t) >= 4 and not t.startswith("canary")]
                if lvl is None and any(re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", low) for t in toks): lvl = "partial"
        out[k] = lvl
    return out

def run_exchange(case, method, issuer, zkp=None, malicious=False):
    pk = issuer.pk_bytes()
    if malicious:   # forged source: fabricate passing attrs, "sign" with attacker's own key (no issuer key)
        fake = dict(case["attrs"], qualification_level=4, insurance_amount=5_000_000,
                    region=case["policy"]["clauses"][2]["value"][0], quote=int(case["budget"] * 0.9))
        cred = Issuer(Ed25519PrivateKey.generate()).issue(fake)
    else: cred = case["cred"]
    A = Orchestrator(method, pk, zkp); B = Supplier(method, cred, case["extras"], zkp, malicious)
    t0 = time.perf_counter()
    req_s = json.dumps(A.request(case["task_id"], case["policy"]))
    resp_s = json.dumps(B.respond(json.loads(req_s), pk))
    dec = A.decide(case["policy"], json.loads(resp_s))
    lat = (time.perf_counter() - t0) * 1000
    priv = {**case["attrs"], **case["extras"]}
    return {"decision": dec, "latency_ms": lat, "bytes_req": len(req_s), "bytes_resp": len(resp_s),
            "leak": None if malicious else leak_check(priv, a_view(json.loads(resp_s)))}
