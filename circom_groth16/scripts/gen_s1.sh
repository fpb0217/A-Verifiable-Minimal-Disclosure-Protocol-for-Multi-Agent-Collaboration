#!/bin/bash
# usage: gen_s1.sh K SIG BIND  (BIND: 1=full, 0=nonce/task_id public but unconstrained, 2=nonce/task_id not public at all) -> build/s1_k${K}_s${SIG}_b${BIND}/
set -e; K=$1; SIG=${2:-1}; BIND=${3:-1}; D=build/s1_k${K}_s${SIG}_b${BIND}; mkdir -p $D
PUB="lo, hi, whitelist, nonce, task_id, Ax, Ay"; [ "$BIND" = "2" ] && PUB="lo, hi, whitelist, Ax, Ay"
B2=$BIND; [ "$BIND" = "2" ] && B2=0
echo "pragma circom 2.1.6; include \"../../circuits/s1.circom\"; component main {public [$PUB]} = S1Proof($K, 8, $SIG, $B2);" > $D/main.circom
./circom $D/main.circom --r1cs --wasm --sym -o $D -l node_modules > $D/compile.log
