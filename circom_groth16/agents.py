#!/usr/bin/env python3
"""ZK tool client used by the S1 agents (agents_s1.py) and experiment scripts.
ZKTools talks to scripts/zk_server.js (JSON lines over stdin/stdout): issue / sign credentials, prove / verify with snarkjs.
wire() simulates a network hop (serialize + parse) and returns the message size in bytes."""
import json, subprocess, secrets, os
HERE = os.path.dirname(os.path.abspath(__file__))
FIELD = 21888242871839275222246405745257275088548364400416711392607194306260021505617  # BN254 scalar field (r)

class ZKTools:
    def __init__(self):
        self.p = subprocess.Popen(["node", f"{HERE}/scripts/zk_server.js"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=HERE)
    def call(self, **q):
        self.p.stdin.write(json.dumps(q) + "\n"); self.p.stdin.flush(); return json.loads(self.p.stdout.readline())
    def close(self): self.p.stdin.close(); self.p.wait()

def wire(msg):  # simulate a network hop: serialize + parse; return (obj, bytes)
    s = json.dumps(msg); return json.loads(s), len(s.encode())
