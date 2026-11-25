"""Negative tests for the signed circuit (k=4, S1 policy). Verifier always rebuilds public inputs from ITS issuer pk,
ITS task_id/nonce and ITS policy; only the session tag output is taken from the prover's public_inputs."""
import shutil
from signed import *
k = 4; c = SignedCircuit(k); c.compile(); c.write_vk()
pol = {"predicates": [{"attr": "qualification_level", "op": "ge", "a": 3}, {"attr": "insured_amount", "op": "ge", "a": 1000000},
       {"attr": "region", "op": "in", "set": [11, 31, 44]}, {"attr": "quote", "op": "range", "a": 0, "b": 500000}]}
I = Issuer(); EVIL = Issuer(); TASK, NONCE = 1042, 987654321
def prove(cred, pk, task, nonce, result=True):
    write_prover_signed(c.d, cred, pk, task, nonce, pol, k, result)
    try: c.witness(); c.prove()
    except RuntimeError: return None
    return open(c.t + "/proof", "rb").read(), int.from_bytes(open(c.t + "/public_inputs", "rb").read()[-32:], "big")
def verify(proof, tag, pk=None, task=TASK, nonce=NONCE, result=True):
    open(c.t + "/proof", "wb").write(proof)
    open(c.t + "/public_inputs", "wb").write(public_inputs_bytes(pk or I.pk(), task, nonce, result, pol, k, tag))
    try: c.verify(); return True
    except RuntimeError: return False
out = []
def rep(name, ok): out.append(f"{'PASS' if ok else 'FAIL'}  {name}"); print(out[-1], flush=True)
cred = issue(I, [4, 2000000, 31, 420000], k)
p = prove(cred, I.pk(), TASK, NONCE); rep("honest proof (signed creds, S1 policy) verifies", p and verify(*p))
# T1 forged provenance: prover self-asserts a better value, keeps issuer's signature
fake = dict(cred, values=[5, 2000000, 31, 420000]); rep("T1 self-asserted value with original signature -> cannot prove", prove(fake, I.pk(), TASK, NONCE) is None)
# T2 forged signature: random bytes
import os as _o
bad = dict(cred, sig=list(_o.urandom(64))); rep("T2 random/forged signature -> cannot prove", prove(bad, I.pk(), TASK, NONCE) is None)
# T3 wrong issuer key: attacker self-issues a credential with own key and proves against own pk
evil = issue(EVIL, [5, 9000000, 31, 100000], k); pe = prove(evil, EVIL.pk(), TASK, NONCE)
rep("T3a attacker can prove under ITS OWN key (expected)", pe is not None)
rep("T3b verifier pinned to trusted issuer pk rejects attacker-key proof", pe is not None and not verify(*pe, pk=I.pk()))
# T4 replay: proof for (TASK, NONCE) reused for a new nonce / new task
rep("T4a replay with fresh nonce rejected", not verify(*p, nonce=NONCE + 1))
rep("T4b replay for different task_id rejected", not verify(*p, task=TASK + 1))
# T5 flipped result / tampered policy
rep("T5a flipped public result rejected", not verify(*p, result=False))
p2 = proof_ = p[0]; pol_saved = pol["predicates"][3]["b"]; pol["predicates"][3]["b"] = 400000
rep("T5b verifier with stricter budget (400k) rejects proof made for 500k", not verify(*p)); pol["predicates"][3]["b"] = pol_saved
rep("T6 tampered proof bytes rejected", not verify(bytes([p[0][0] ^ 1]) + p[0][1:], p[1]))
open(ROOT + "/results/negtest_signed.txt", "w").write("\n".join(out) + "\n")
