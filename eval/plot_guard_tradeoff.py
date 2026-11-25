"""Guard privacy-utility trade-off figure from overask/results/guard_sweep.csv (run overask/guard_sweep.py first)."""
# X: w in percent of the upper bound (guard_sweep.csv REL_W x 100)
import csv, matplotlib.pyplot as plt, palette as P
P.use(); R = list(csv.DictReader(open("overask/results/guard_sweep.csv")))
X = [5, 10, 15, 25, 35, 50]; sty = {1: ("#8a8a8a", "v", ":"), 2: ("#1a1a1a", "o", "-"), 3: ("#555555", "s", "--"), 4: ("#a8a8a8", "D", "-.")}
fig, (a, b) = plt.subplots(1, 2, figsize=(P.SINGLE, 2.05), sharex=True)
for bd, (c, m, ls) in sty.items():
    rr = sorted([r for r in R if int(r["BUDGET"]) == bd], key=lambda r: float(r["REL_W"]))
    kw = dict(color=c, marker=m, linestyle=ls, markerfacecolor=c if bd == 2 else "white", markeredgewidth=0.5, markersize=2.2, label=f"$\\beta$={bd}")
    a.plot(X, [100 * float(r["FR_benign_strict30"]) for r in rr], **kw)
    b.plot(X, [float(r["adapt_worst_bits"]) for r in rr], **kw)
a.set_ylabel("False rejection (%)"); a.set_ylim(10, 85); a.set_yticks([25, 50, 75]); b.set_ylabel("Bits leaked"); b.set_ylim(0.4, 4.5); b.set_yticks([1, 2, 3, 4])
for ax, t in ((a, "(a)"), (b, "(b)")):
    ax.set_xlabel("Min. range width $w$ (%)"); ax.set_xticks([10, 25, 50])
    ax.text(0.02, 1.0, t, transform=ax.transAxes, va="bottom")
h, l = a.get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=4, fontsize=7, frameon=False, handlelength=2.2, columnspacing=1.4, handletextpad=0.4, borderaxespad=0.1)
fig.tight_layout(w_pad=1.0, rect=(0, 0, 1, 0.92)); P.save(fig, "fig_guard_tradeoff")
