"""Shared method encoding for every paper figure: same method -> same color + hatch (bars) + marker/linestyle (lines).
Main method (Ours-Groth16) is dark; other ZK variants mid-tone; non-ZK baselines muted gray/light. Grayscale-safe."""
import os, matplotlib.pyplot as plt
STYLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "paper.mplstyle")
def use(): plt.style.use(STYLE)
M = {  # key: (label, facecolor, hatch, marker, linestyle)
    "B0":          ("B0 Plaintext",     "#f2f2f2", "....", "x", ":"),
    "B1":          ("B1 Signed VC",     "#d9d9d9", "////", "+", ":"),
    "B2":          ("B2 Salted SD",     "#bdbdbd", "\\\\\\\\", "v", ":"),
    "B3":          ("B3 zk-gateway",    "#969696", "xxxx", "D", "--"),
    "Ours-Noir":   ("MinReq-Noir",        "#5a7fa6", "----", "^", "-."),
    "Ours-PLONK":  ("MinReq-PLONK",       "#6b6b6b", "", "s", "--"),
    "Ours-Groth16":("MinReq-Groth16",     "#1a1a1a", "", "o", "-"),
}
# verifier conditions for the over-asking ablation (V3 = ours = dark)
V = {"V0": ("V0 fixed (B3)", "#f2f2f2", "...."), "V1": ("V1 static full", "#d9d9d9", "////"), "V2": ("V2 naive LLM", "#bdbdbd", "\\\\\\\\"),
     "V2b": ("V2b self-audit", "#969696", "xxxx"), "V3": ("V3 ours", "#1a1a1a", ""), "V3p": ("V3 + LLM prune", "#6b6b6b", "")}
FULL, SINGLE = 7.16, 3.5
def bar_kw(key, table=M):
    t = table[key]; return dict(facecolor=t[1], hatch=t[2], edgecolor="#333333", linewidth=0.5)
def line_kw(key):
    t = M[key]; return dict(color=t[1] if key != "Ours-Noir" else t[1], marker=t[3], linestyle=t[4], markerfacecolor="white" if key not in ("Ours-Groth16",) else t[1], markeredgewidth=0.7)
def save(fig, name):
    d = os.path.join(os.path.dirname(STYLE), "figs")
    for e in ("pdf", "png"): fig.savefig(os.path.join(d, f"{name}.{e}"))
