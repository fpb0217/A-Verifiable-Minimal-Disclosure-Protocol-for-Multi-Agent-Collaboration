# Evaluation

```bash
cd eval && mkdir -p data results figs
python3 build_cases_s1.py
python3 run_eval_s1.py
cd overask
python3 make_hard.py && python3 make_attack.py && python3 make_attack100.py && python3 make_benign_strict.py
python3 run_llm.py deepseek && python3 run_compile_attack100.py deepseek
python3 score_main.py && python3 attack_eval100_w010.py && python3 guard_sweep.py
```
