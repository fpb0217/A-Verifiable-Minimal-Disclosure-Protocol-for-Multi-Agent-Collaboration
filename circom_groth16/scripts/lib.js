// Issuer / helper utilities: Poseidon commitment (same chunking as circuit) + EdDSA-Poseidon signing.
const { buildPoseidon, buildEddsa } = require("circomlibjs");
const crypto = require("crypto");
let P, E;
async function init() { if (!P) { P = await buildPoseidon(); E = await buildEddsa(); } return { P, E }; }
function commit(attrs, salt) {
  const F = P.F; const all = [...attrs.map(BigInt), BigInt(salt)];
  const chunks = []; for (let i = 0; i < all.length; i += 15) chunks.push(P(all.slice(i, i + 15)));
  return chunks.length === 1 ? chunks[0] : P(chunks);
}
// Fixed test key (sequential bytes) used only by the experiments; not tied to any real issuer.
const ISSUER_SK = Buffer.from("0001020304050607080900010203040506070809000102030405060708090001", "hex");
function issuerPub() { const pk = E.prv2pub(ISSUER_SK); return [E.F.toObject(pk[0]).toString(), E.F.toObject(pk[1]).toString()]; }
function sign(attrs, salt, sk = ISSUER_SK) {
  const m = commit(attrs, salt); const s = E.signPoseidon(sk, m);
  return { R8x: E.F.toObject(s.R8[0]).toString(), R8y: E.F.toObject(s.R8[1]).toString(), S: s.S.toString() };
}
function verifySig(attrs, salt, sig, pub) {
  const m = commit(attrs, salt);
  return E.verifyPoseidon(m, { R8: [E.F.e(BigInt(sig.R8x)), E.F.e(BigInt(sig.R8y))], S: BigInt(sig.S) }, [E.F.e(BigInt(pub[0])), E.F.e(BigInt(pub[1]))]);
}
function randSalt() { return BigInt("0x" + crypto.randomBytes(30).toString("hex")).toString(); }
const MAX = (2n ** 32n - 1n).toString();
module.exports = { init, commit, issuerPub, sign, verifySig, randSalt, ISSUER_SK };
// ---- S1 (qualification recruitment) ----
const WL = ["156110", "156310", "156440", "156320", "156510", "156330", "156420", "156370"]; // region codes whitelist (8)
function s1Policy(k, budget = "500000") {
  const lo = [], hi = [];
  for (let i = 0; i < k; i++) {
    if (i === 0) { lo.push("3"); hi.push("10"); }               // qualification_level >= 3
    else if (i === 1) { lo.push("1000000"); hi.push(MAX); }     // insured_amount >= 1,000,000
    else if (i === 2) { lo.push("0"); hi.push(MAX); }           // region: set membership (whitelist)
    else if (i === 3) { lo.push("0"); hi.push(budget); }        // quote <= budget
    else { lo.push("0"); hi.push(MAX); }
  }
  return { lo, hi, whitelist: WL };
}
function s1Attrs(k) { const a = []; for (let i = 0; i < k; i++) a.push(["4", "2500000", "156440", "420000"][i] || String(1000 + i)); return a; }
module.exports.s1Policy = s1Policy; module.exports.s1Attrs = s1Attrs; module.exports.WL = WL;
