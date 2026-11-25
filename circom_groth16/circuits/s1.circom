pragma circom 2.1.6;
include "../node_modules/circomlib/circuits/poseidon.circom";
include "../node_modules/circomlib/circuits/comparators.circom";
include "../node_modules/circomlib/circuits/eddsaposeidon.circom";
include "policy.circom"; // Commit(K)

// S1 verifiable qualification recruitment.
// attrs[0]=qualification_level, [1]=insured_amount, [2]=region code, [3]=quote, [4..K)=extra issuer-signed attributes.
// Every attribute: lo[i] <= attrs[i] <= hi[i] (public, 32-bit). qual: lo=3; insured: lo=1e6; quote: hi=budget.
// Region (if K>=3): attrs[2] in whitelist[W] (public set).
// SIG=1: commitment signed by issuer (EdDSA-Poseidon, pubkey public). BIND=1: output tag = Poseidon(cm, nonce, task_id).
template S1Proof(K, W, SIG, BIND) {
    signal input attrs[K]; signal input salt;
    signal input lo[K]; signal input hi[K]; signal input whitelist[W];
    signal input nonce; signal input task_id;
    signal input Ax; signal input Ay; signal input R8x; signal input R8y; signal input S;
    signal output tag;
    component rb[K]; component ge[K]; component le[K];
    for (var i = 0; i < K; i++) {
        rb[i] = Num2Bits(32); rb[i].in <== attrs[i];
        ge[i] = GreaterEqThan(32); ge[i].in[0] <== attrs[i]; ge[i].in[1] <== lo[i]; ge[i].out === 1;
        le[i] = LessEqThan(32);    le[i].in[0] <== attrs[i]; le[i].in[1] <== hi[i]; le[i].out === 1;
    }
    if (K >= 3) {
        signal prod[W + 1]; prod[0] <== 1;
        for (var j = 0; j < W; j++) { prod[j + 1] <== prod[j] * (attrs[2] - whitelist[j]); }
        prod[W] === 0;
    } else {
        signal wdummy; wdummy <== whitelist[0] * whitelist[0];
    }
    component cm = Commit(K);
    for (var i = 0; i < K; i++) { cm.attrs[i] <== attrs[i]; }
    cm.salt <== salt;
    if (SIG == 1) {
        component v = EdDSAPoseidonVerifier();
        v.enabled <== 1; v.Ax <== Ax; v.Ay <== Ay; v.R8x <== R8x; v.R8y <== R8y; v.S <== S; v.M <== cm.out;
    } else {
        signal sdummy; sdummy <== R8x * R8y; // S, Ax, Ay left unconstrained (no binding)
    }
    if (BIND == 1) {
        component t = Poseidon(3); t.inputs[0] <== cm.out; t.inputs[1] <== nonce; t.inputs[2] <== task_id; tag <== t.out;
    } else {
        component t = Poseidon(1); t.inputs[0] <== cm.out; tag <== t.out; // nonce/task_id public but unconstrained
    }
}
