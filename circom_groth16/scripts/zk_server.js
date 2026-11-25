// Persistent ZK tool server (JSON lines over stdin/stdout) used by the Python agents.
// cmds: issue{attrs} -> credential; prove2{dir,proto,input}; verify2{dir,proto,proof,publicSignals};
//       verify_sig{attrs,salt,sig,pub}; sign_with{attrs,salt,sk_hex}; pub_of{sk_hex}; commit{attrs,salt}
const snarkjs = require("snarkjs"); const fs = require("fs"); const L = require("./lib"); const readline = require("readline");
const vks = {};
(async () => {
  const { E } = await L.init();
  const rl = readline.createInterface({ input: process.stdin });
  for await (const line of rl) {
    const q = JSON.parse(line); let r = {};
    try {
      if (q.cmd === "issue") { const salt = L.randSalt(); r = { attrs: q.attrs, salt, sig: L.sign(q.attrs, salt), issuer_pub: L.issuerPub() }; }
      else if (q.cmd === "pub_of") { const pk = E.prv2pub(Buffer.from(q.sk_hex, "hex")); r = { pub: [E.F.toObject(pk[0]).toString(), E.F.toObject(pk[1]).toString()] }; }
      else if (q.cmd === "sign_with") { r = { sig: L.sign(q.attrs, q.salt, Buffer.from(q.sk_hex, "hex")) }; }
      else if (q.cmd === "prove2") { // generic: {dir, proto, input}
        const { proof, publicSignals } = await snarkjs[q.proto].fullProve(q.input, `${q.dir}/main_js/main.wasm`, `${q.dir}/${q.proto}.zkey`);
        r = { proof, publicSignals };
      } else if (q.cmd === "verify2") {
        const key = q.dir + q.proto; vks[key] = vks[key] || JSON.parse(fs.readFileSync(`${q.dir}/${q.proto}_vkey.json`));
        r = { ok: await snarkjs[q.proto].verify(vks[key], q.publicSignals, q.proof) };
      } else if (q.cmd === "commit") { r = { c: E.F.toObject(L.commit(q.attrs, q.salt)).toString() };
      } else if (q.cmd === "verify_sig") { r = { ok: L.verifySig(q.attrs, q.salt, q.sig, q.pub) }; }
      r.status = "ok";
    } catch (e) { r = { status: "error", error: String(e.message || e).slice(0, 200) }; }
    process.stdout.write(JSON.stringify(r) + "\n");
  }
  process.exit(0);
})();
