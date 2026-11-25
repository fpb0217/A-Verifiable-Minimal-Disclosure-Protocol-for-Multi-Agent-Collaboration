"""Generate a Noir project for the generic k-attribute predicate circuit."""
import sys, os
S = 8  # max set size per attribute
TPL = '''global K: u32 = {k};
global S: u32 = {S};
// op codes: 0 = (v >= a), 1 = (v < a), 2 = (a <= v <= b), 3 = (v in set), 4 = unused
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
fn main(values: [Field; K], salt: Field,
        commitment: pub Field,
        ops: pub [u8; K], a: pub [u64; K], b: pub [u64; K], sets: pub [[u64; S]; K]) {{
    // bind private attributes to a public commitment (issued with the credential)
    let mut pre: [Field; K + 1] = [0; K + 1];
    for i in 0..K {{ pre[i] = values[i]; }}
    pre[K] = salt;
    assert(std::hash::pedersen_hash(pre) == commitment);
    for i in 0..K {{
        values[i].assert_max_bit_size::<64>();
        assert(ops[i] <= 4);
        assert(check(values[i], ops[i], a[i], b[i], sets[i]));
    }}
}}
'''
TPL_R = TPL.replace("commitment: pub Field,", "commitment: pub Field, result: pub bool,").replace(
    "    for i in 0..K {{\n        values[i].assert_max_bit_size::<64>();\n        assert(ops[i] <= 4);\n        assert(check(values[i], ops[i], a[i], b[i], sets[i]));\n    }}",
    "    let mut all = true;\n    for i in 0..K {{\n        values[i].assert_max_bit_size::<64>();\n        assert(ops[i] <= 4);\n        all = all & check(values[i], ops[i], a[i], b[i], sets[i]);\n    }}\n    assert(all == result);")
assert TPL_R != TPL and "all == result" in TPL_R
def gen(k, root, result_out=False):
    name = f"predr_k{k}" if result_out else f"pred_k{k}"
    d = os.path.join(root, name)
    os.makedirs(os.path.join(d, "src"), exist_ok=True)
    open(os.path.join(d, "Nargo.toml"), "w").write(f'[package]\nname = "{name}"\ntype = "bin"\nauthors = [""]\n\n[dependencies]\n')
    open(os.path.join(d, "src/main.nr"), "w").write((TPL_R if result_out else TPL).format(k=k, S=S))
    return d
if __name__ == "__main__":
    for k in map(int, sys.argv[1:]): print(gen(k, "circuits"))
