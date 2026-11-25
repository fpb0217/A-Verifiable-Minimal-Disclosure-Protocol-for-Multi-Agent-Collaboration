// node bench_s1.js <setup|prove|verify> <groth16|plonk> <K> [dir]  -> JSON {ms, maxrss_mb,...}
const snarkjs = require("snarkjs"); const fs = require("fs"); const L = require("./lib");
const [op, proto, K] = [process.argv[2], process.argv[3], +process.argv[4]];
const D = process.argv[5] || `build/s1_k${K}_s1_b1`; const Z = `${D}/${proto}.zkey`;
(async () => {
  let ms, extra = {};
  if (op === "setup") {
    const t = performance.now();
    if (proto === "groth16") {
      await snarkjs.zKey.newZKey(`${D}/main.r1cs`, "pot16.ptau", `${D}/g0.zkey`);
      await snarkjs.zKey.contribute(`${D}/g0.zkey`, Z, "minreq", "entropy" + Math.random());
    } else { await snarkjs.plonk.setup(`${D}/main.r1cs`, "pot16.ptau", Z); }
    const vk = await snarkjs.zKey.exportVerificationKey(Z);
    ms = performance.now() - t; fs.writeFileSync(`${D}/${proto}_vkey.json`, JSON.stringify(vk));
    if (fs.existsSync(`${D}/g0.zkey`)) fs.unlinkSync(`${D}/g0.zkey`);
    extra.zkey_bytes = fs.statSync(Z).size;
  } else if (op === "prove") {
    await L.init(); const p = L.s1Policy(K); const attrs = L.s1Attrs(K); const salt = L.randSalt();
    const [Ax, Ay] = L.issuerPub();
    const input = { attrs, salt, lo: p.lo, hi: p.hi, whitelist: p.whitelist, nonce: L.randSalt(), task_id: L.randSalt(), Ax, Ay, ...L.sign(attrs, salt) };
    const t = performance.now();
    const { proof, publicSignals } = await snarkjs[proto].fullProve(input, `${D}/main_js/main.wasm`, Z);
    ms = performance.now() - t;
    fs.writeFileSync(`${D}/${proto}_proof.json`, JSON.stringify(proof)); fs.writeFileSync(`${D}/${proto}_public.json`, JSON.stringify(publicSignals));
    extra.proof_json_bytes = Buffer.byteLength(JSON.stringify(proof));
    // raw size: count field/curve coordinates actually present (32 B each, uncompressed affine)
    let n = 0; const walk = o => { if (Array.isArray(o)) o.forEach(walk); else if (o && typeof o === "object") { for (const [kk, v] of Object.entries(o)) if (!["protocol", "curve"].includes(kk)) walk(v); } else if (typeof o === "string") n++; };
    const pr = JSON.parse(JSON.stringify(proof));
    for (const kk of Object.keys(pr)) { const v = pr[kk]; if (Array.isArray(v)) { // drop projective z=1 coordinate
      if (Array.isArray(v[0])) pr[kk] = v.slice(0, 2); else if (v.length === 3) pr[kk] = v.slice(0, 2); } }
    walk(pr); extra.proof_raw_bytes = n * 32;
  } else {
    const vk = JSON.parse(fs.readFileSync(`${D}/${proto}_vkey.json`)); const proof = JSON.parse(fs.readFileSync(`${D}/${proto}_proof.json`)); const pub = JSON.parse(fs.readFileSync(`${D}/${proto}_public.json`));
    const t = performance.now(); extra.ok = await snarkjs[proto].verify(vk, pub, proof); ms = performance.now() - t;
  }
  console.log(JSON.stringify({ op, proto, K, ms, maxrss_mb: process.resourceUsage().maxRSS / 1024, ...extra })); process.exit(0);
})();
