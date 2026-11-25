"""Signed circuit: generic k-predicate circuit + in-circuit issuer signature (ECDSA secp256k1, bb black-box) over a
Pedersen commitment to the attributes + task_id/nonce binding as public inputs. Proves result = AND(predicates)."""
import os
from gen import S
TPL = '''global K: u32 = {k};
global S: u32 = {S};
fn check(v: Field, op: u8, a: u64, b: u64, set: [u64; S]) -> bool {{
    let x = v as u64;
    let mut ok = true;
    if op == 0 {{ ok = x >= a; }}
    else if op == 1 {{ ok = x < a; }}
    else if op == 2 {{ ok = (x >= a) & (x <= b); }}
    else if op == 3 {{
        let mut m = false;
        for j in 0..S {{ m = m | (set[j] == x); }}
        ok = m;
    }}
    ok
}}
fn main(values: [Field; K], salt: Field, signature: [u8; 64],
        issuer_pk_x: pub [u8; 32], issuer_pk_y: pub [u8; 32],
        task_id: pub Field, nonce: pub Field, result: pub bool,
        ops: pub [u8; K], a: pub [u64; K], b: pub [u64; K], sets: pub [[u64; S]; K]) -> pub Field {{
    // 1) attributes are committed and the commitment is signed by the issuer (provenance)
    let mut pre: [Field; K + 1] = [0; K + 1];
    for i in 0..K {{ pre[i] = values[i]; }}
    pre[K] = salt;
    let cm = std::hash::pedersen_hash(pre);
    let msg: [u8; 32] = cm.to_be_bytes();
    assert(std::ecdsa_secp256k1::verify_signature(issuer_pk_x, issuer_pk_y, signature, msg));
    // 2) predicates
    let mut all = true;
    for i in 0..K {{
        values[i].assert_max_bit_size::<64>();
        assert(ops[i] <= 4);
        all = all & check(values[i], ops[i], a[i], b[i], sets[i]);
    }}
    assert(all == result);
    // 3) session binding: proof is tied to (task_id, nonce); output a per-session tag
    std::hash::pedersen_hash([cm, task_id, nonce])
}}
'''
def gen_signed(k, root):
    n = f"preds_k{k}"; d = os.path.join(root, n); os.makedirs(d + "/src", exist_ok=True)
    open(d + "/Nargo.toml", "w").write(f'[package]\nname = "{n}"\ntype = "bin"\nauthors = [""]\n\n[dependencies]\n')
    open(d + "/src/main.nr", "w").write(TPL.format(k=k, S=S)); return d
