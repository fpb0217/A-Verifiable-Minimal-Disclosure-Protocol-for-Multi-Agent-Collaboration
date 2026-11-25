"""Noir pipeline: policy JSON -> Noir witness -> UltraHonk (bb) prove/verify."""
import json, os, re, subprocess, time, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from gen import gen, S
ENV = dict(os.environ, PATH=os.path.expanduser("~/.nargo/bin") + ":" + os.path.expanduser("~/.bb") + ":" + os.environ["PATH"])
OPS = {"ge": 0, "lt": 1, "range": 2, "in": 3, "none": 4}

def run(cmd, cwd, timed=True):
    """Run via memtime.py; return (wall_ms, peak_kb, stdout)."""
    t = time.perf_counter()
    p = subprocess.run([sys.executable, os.path.join(ROOT, "memtime.py")] + cmd, cwd=cwd, env=ENV, capture_output=True, text=True)
    ms = (time.perf_counter() - t) * 1000
    if p.returncode != 0: raise RuntimeError(f"{cmd} failed:\n{p.stdout}\n{p.stderr}")
    kb = int(re.search(r"Maximum resident set size \(kbytes\): (\d+)", p.stderr).group(1))
    return ms, kb, p.stdout

def commit_project(k):
    d = os.path.join(ROOT, "circuits", f"commit_k{k}")
    os.makedirs(d + "/src", exist_ok=True)
    open(d + "/Nargo.toml", "w").write(f'[package]\nname = "commit_k{k}"\ntype = "bin"\nauthors = [""]\n\n[dependencies]\n')
    open(d + "/src/main.nr", "w").write(f"fn main(values: [Field; {k}], salt: Field) -> pub Field {{\n    let mut pre: [Field; {k}+1] = [0; {k}+1];\n    for i in 0..{k} {{ pre[i] = values[i]; }}\n    pre[{k}] = salt;\n    std::hash::pedersen_hash(pre)\n}}\n")
    return d

P = 21888242871839275222246405745257275088548364400416034343698204186575808495617  # BN254 scalar field

def commit(values, salt):
    """Issuer-side commitment (computed with the same Noir pedersen_hash)."""
    k = len(values); d = commit_project(k)
    open(d + "/Prover.toml", "w").write(f"values = {json.dumps([str(v) for v in values])}\nsalt = \"{salt}\"\n")
    out = subprocess.run(["nargo", "execute"], cwd=d, env=ENV, capture_output=True, text=True, check=True).stdout
    return str(int(re.search(r"Circuit output: Field\((-?\d+)\)", out).group(1)) % P)

def policy_to_public(policy, k):
    """policy = {"predicates":[{"attr":..,"op":..,"a":..,"b":..,"set":[..]}]} ; padded to k with op none."""
    preds = policy["predicates"]; assert len(preds) <= k
    ops, a, b, sets = [], [], [], []
    for i in range(k):
        p = preds[i] if i < len(preds) else {"op": "none"}
        st = [int(x) for x in p.get("set", [])]; assert len(st) <= S
        st = st + [st[0] if st else 0] * (S - len(st))
        ops.append(OPS[p["op"]]); a.append(int(p.get("a", 0))); b.append(int(p.get("b", 0))); sets.append(st)
    return ops, a, b, sets

def write_prover(d, values, salt, cm, policy, k, result=None):
    ops, a, b, sets = policy_to_public(policy, k)
    vals = list(values) + [0] * (k - len(values))
    q = lambda xs: "[" + ", ".join(f'"{x}"' for x in xs) + "]"
    s = (f"values = {q(vals)}\nsalt = \"{salt}\"\ncommitment = \"{cm}\"\n" + (f"result = {str(result).lower()}\n" if result is not None else "") + f"ops = {q(ops)}\na = {q(a)}\nb = {q(b)}\n"
         f"sets = [{', '.join(q(x) for x in sets)}]\n")
    open(d + "/Prover.toml", "w").write(s)

class Circuit:
    def __init__(self, k, result_out=False):
        self.k = k; self.d = gen(k, os.path.join(ROOT, "circuits"), result_out); self.n = ("predr_k" if result_out else "pred_k") + str(k)
        self.t = os.path.join(self.d, "target")
    def compile(self):
        return run(["nargo", "compile", "--force"], self.d)
    def write_vk(self):
        return run(["bb", "write_vk", "-s", "ultra_honk", "--oracle_hash", "keccak", "-b", f"target/{self.n}.json", "-o", "target"], self.d)
    def gates(self):
        out = subprocess.run(["bb", "gates", "-s", "ultra_honk", "-b", f"target/{self.n}.json"], cwd=self.d, env=ENV, capture_output=True, text=True).stdout
        j = json.loads(out)["functions"][0]; return j["acir_opcodes"], j["circuit_size"]
    def witness(self):
        return run(["nargo", "execute"], self.d)
    def prove(self):
        return run(["bb", "prove", "-s", "ultra_honk", "--zk", "--oracle_hash", "keccak", "-b", f"target/{self.n}.json", "-w", f"target/{self.n}.gz", "-o", "target"], self.d)
    def verify(self):
        return run(["bb", "verify", "-s", "ultra_honk", "--zk", "--oracle_hash", "keccak", "-k", "target/vk", "-p", "target/proof", "-i", "target/public_inputs"], self.d)
    def proof_size(self):
        return os.path.getsize(self.t + "/proof"), os.path.getsize(self.t + "/public_inputs")

def encode(v):
    """Categorical code like 'E11' -> int (ord(letter)*1000 + number); ints pass through."""
    return ord(v[0]) * 1000 + int(v[1:]) if isinstance(v, str) else int(v)

def encode_policy(policy):
    out = []
    for p in policy["predicates"]:
        q = dict(p)
        if "set" in q: q["set"] = [encode(x) for x in q["set"]]
        out.append(q)
    return {"predicates": out}
