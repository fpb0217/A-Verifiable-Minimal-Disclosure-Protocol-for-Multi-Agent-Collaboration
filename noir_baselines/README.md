# Noir Backend and Baselines

```bash
cd noir_baselines && mkdir -p results
python3 bench_signed.py
python3 negtest_signed.py
cd llm_s1 && python3 make_dataset_s1.py && python3 parse_eval_s1.py
```

The `b3/` scripts require [zk-proof-gateway](https://github.com/45h0kg/zk-proof-gateway) (commit `4a25360`) cloned into `b3/`.
