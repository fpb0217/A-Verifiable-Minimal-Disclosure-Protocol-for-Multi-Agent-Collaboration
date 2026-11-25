# Circom / Groth16 Backend

```bash
cd circom_groth16 && npm ci && mkdir -p results
python3 scripts/run_s1_overhead.py
python3 scripts/run_s1_e2e_ablation.py
python3 scripts/run_s1_replay.py
```

A powers-of-tau file (`pot16.ptau`) is required; generate one with `snarkjs powersoftau`.
