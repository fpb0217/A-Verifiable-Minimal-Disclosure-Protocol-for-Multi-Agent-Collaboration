"""Leakage / task success / forged-source attack success figure for S1, from the run summaries in results/.
Sources: results/summary_s1.csv (B0, B1, B2 rows), results/summary_s1_b3.csv (B3 row), results/summary_s1_groth16.csv,
results/summary_s1_noir.csv. Produce them with run_eval_s1.py (see README.md), then: python3 make_leakage_fig.py"""
import csv, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, numpy as np
rd = lambda f: list(csv.DictReader(open(f)))
rows = []
for r in rd("results/summary_s1.csv"):
    if r["method"].startswith(("B0", "B1", "B2")): rows.append({**r, "label": {"B0": "B0 Plaintext", "B1": "B1 Signed VC", "B2": "B2 Salted SD"}[r["method"][:2]], "source": "summary_s1.csv"})
for f, lab in [("results/summary_s1_b3.csv", "B3 zk-gateway\n(Bulletproofs)"), ("results/summary_s1_groth16.csv", "Ours\n(Groth16+EdDSA)"),
               ("results/summary_s1_noir.csv", "Ours-Noir variant\n(UltraHonk+ECDSA)")]:
    for r in rd(f):
        if r["method"].startswith("ours_zkp") and "reference" not in r["method"]: rows.append({**r, "label": lab, "source": f.split("/")[-1]})
keys = ["label", "method", "n", "attr_leak_frac", "mean_attrs_leaked", "sensitive_extra_leak_rate", "task_success", "attack_success", "mean_bytes", "median_latency_ms", "source"]
with open("results/leakage_forgery_table.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore"); w.writeheader()
    for r in rows: w.writerow({**r, "label": r["label"].replace("\n", " ")})
ser = [("attr_leak_frac", "Private-attr leakage ↓", "#d62728"), ("task_success", "Task success ↑", "#2ca02c"), ("attack_success", "Forged-source attack success ↓", "#555555")]
x = np.arange(len(rows)); w = 0.26; fig, ax = plt.subplots(figsize=(1.45 * len(rows) + 1.5, 3.6))
for i, (k, l, c) in enumerate(ser):
    b = ax.bar(x + (i - 1) * w, [float(r[k]) * 100 for r in rows], w, label=l, color=c); ax.bar_label(b, fmt="%.0f", fontsize=7)
ax.set_xticks(x, [r["label"] for r in rows], fontsize=7.5); ax.set_ylabel("%"); ax.set_ylim(0, 118)
ax.legend(fontsize=7.5, ncol=3, loc="upper center", frameon=False); ax.set_title("S1 qualification recruitment, n=100 tasks/method", fontsize=10)
fig.tight_layout(); [fig.savefig(f"figs/leakage_forgery_s1.{e}", dpi=200) for e in ("pdf", "png")]
for r in rows: print(r["label"].replace("\n", " "), {k: r[k] for k in keys[3:10]})
