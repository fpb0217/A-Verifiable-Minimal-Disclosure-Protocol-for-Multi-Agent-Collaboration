pragma circom 2.1.6;
include "../node_modules/circomlib/circuits/poseidon.circom";
include "../node_modules/circomlib/circuits/comparators.circom";
include "../node_modules/circomlib/circuits/eddsaposeidon.circom";

// Commitment over K attributes + salt, chunked Poseidon (<=15 inputs per chunk) then Poseidon of chunk digests.
template Commit(K) {
    signal input attrs[K];
    signal input salt;
    signal output out;
    var N = K + 1;
    var C = (N + 14) \ 15;
    component h[C];
    for (var c = 0; c < C; c++) {
        var len = (c == C - 1) ? N - 15 * c : 15;
        h[c] = Poseidon(len);
        for (var j = 0; j < len; j++) {
            var idx = 15 * c + j;
            if (idx < K) { h[c].inputs[j] <== attrs[idx]; } else { h[c].inputs[j] <== salt; }
        }
    }
    if (C == 1) { out <== h[0].out; }
    else {
        component top = Poseidon(C);
        for (var c = 0; c < C; c++) { top.inputs[c] <== h[c].out; }
        out <== top.out;
    }
}
