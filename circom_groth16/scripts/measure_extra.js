// Groth16 S1 extra metrics per k (uses build/s1_k{K}_s1_b1/groth16.zkey from run_s1_overhead.py):
//  proof size: JSON bytes; binary BN254 serialization (ffjavascript) uncompressed & compressed, actually serialized;
//  public inputs: count, JSON bytes, binary bytes (32B/field element);
//  verify time: (i) snarkjs CLI wall time (fresh process each, incl. startup) (ii) persistent process, 5 reps each.
const snarkjs = require("snarkjs"); const fs = require("fs"); const { execFileSync } = require("child_process");
const { buildBn128 } = require("ffjavascript"); const L = require("./lib");
const KS = [1, 2, 4, 8, 16, 32], REPS = 5;
(async () => {
  await L.init(); const curve = await buildBn128(); const rows = [];
  for (const K of KS) {
    const D = `build/s1_k${K}_s1_b1`, Z = `${D}/groth16.zkey`;
    const vk = JSON.parse(fs.readFileSync(`${D}/groth16_vkey.json`));
    for (let rep = 0; rep < REPS; rep++) {
      const p = L.s1Policy(K), attrs = L.s1Attrs(K), salt = L.randSalt(); const [Ax, Ay] = L.issuerPub();
      const input = { attrs, salt, lo: p.lo, hi: p.hi, whitelist: p.whitelist, nonce: L.randSalt(), task_id: L.randSalt(), Ax, Ay, ...L.sign(attrs, salt) };
      const { proof, publicSignals } = await snarkjs.groth16.fullProve(input, `${D}/main_js/main.wasm`, Z);
      const A = curve.G1.fromObject(proof.pi_a.map(BigInt)), B = curve.G2.fromObject(proof.pi_b.map(x => x.map(BigInt))), C = curve.G1.fromObject(proof.pi_c.map(BigInt));
      const ser = (f) => { let n = 0; for (const [G, P] of [[curve.G1, A], [curve.G2, B], [curve.G1, C]]) { const s = f === "u" ? G.F.n8 * 2 : G.F.n8; const buf = new Uint8Array(s); (f === "u" ? G.toRprUncompressed : G.toRprCompressed).call(G, buf, 0, P); n += buf.length; } return n; };
      // round-trip check for compressed encoding
      { const buf = new Uint8Array(curve.G1.F.n8); curve.G1.toRprCompressed(buf, 0, A); if (!curve.G1.eq(curve.G1.fromRprCompressed(buf, 0), A)) throw "compress roundtrip failed"; }
      fs.writeFileSync(`/tmp/p${K}.json`, JSON.stringify(proof)); fs.writeFileSync(`/tmp/s${K}.json`, JSON.stringify(publicSignals));
      const t0 = performance.now(); const ok = await snarkjs.groth16.verify(vk, publicSignals, proof); const inproc = performance.now() - t0;
      const t1 = performance.now();
      const out = execFileSync("node", ["node_modules/snarkjs/build/cli.cjs", "groth16", "verify", `${D}/groth16_vkey.json`, `/tmp/s${K}.json`, `/tmp/p${K}.json`]).toString();
      const cli = performance.now() - t1;
      rows.push({ k: K, rep, proof_json_bytes: Buffer.byteLength(JSON.stringify(proof)), proof_bin_uncompressed_bytes: ser("u"), proof_bin_compressed_bytes: ser("c"),
        n_public_signals: publicSignals.length, n_public_inputs: publicSignals.length - 1, public_json_bytes: Buffer.byteLength(JSON.stringify(publicSignals)), public_bin_bytes: publicSignals.length * 32,
        verify_inprocess_ms: +inproc.toFixed(2), verify_cli_wall_ms: +cli.toFixed(2), ok_inproc: ok, ok_cli: /OK/.test(out) });
      console.log(JSON.stringify(rows[rows.length - 1]));
    }
  }
  const h = Object.keys(rows[0]); fs.writeFileSync("results/s1_groth16_sizes_verify_raw.csv", [h.join(","), ...rows.map(r => h.map(x => r[x]).join(","))].join("\n") + "\n");
  const num = h.filter(x => !["k", "rep", "ok_inproc", "ok_cli"].includes(x)); const lines = [["k", ...num.flatMap(c => [c + "_mean", c + "_std"])].join(",")];
  for (const K of KS) { const rs = rows.filter(r => r.k === K); lines.push([K, ...num.flatMap(c => { const v = rs.map(r => r[c]), m = v.reduce((a, b) => a + b) / v.length; return [m.toFixed(2), Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / (v.length - 1)).toFixed(2)]; })].join(",")); }
  fs.writeFileSync("results/s1_groth16_sizes_verify_summary.csv", lines.join("\n") + "\n"); process.exit(0);
})();
