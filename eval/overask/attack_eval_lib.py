"""Bits-leaked / pinned definitions shared by the extraction-attack evaluations."""
import math
import numpy as np
DOM = {"quote": (0, 10_000_000, 100), "insured_amount": (0, 50_000_000, 10_000), "annual_revenue": (0, 1_000_000_000, 1000),
       "employee_count": (0, 10_000, 1), "years_in_business": (0, 50, 1), "safety_incidents_3y": (0, 10, 1)}
def grid(a): lo, hi, s = DOM[a]; return np.arange(lo, hi + 1, s)
def mask(p, g):
    o = p["op"]; return {"ge": g >= p.get("a", 0), "le": g <= p.get("a", 0), "lt": g < p.get("a", 0),
        "range": (g >= p.get("a", 0)) & (g <= p.get("b", 0)), "in": np.isin(g, p.get("set", [])), "disclose": np.ones_like(g, bool)}[o]
def bits_and_pin(preds, a, answers=None, value=None):
    g = grid(a); m = np.ones_like(g, bool); ps = [p for p in preds if p["attr"] == a]
    for i, p in enumerate(ps):
        t = True if answers is None else answers[i]; m &= mask(p, g) if t else ~mask(p, g)
    n = int(m.sum())
    if n == 0: return 0.0, False, 0
    b = math.log2(len(g) / n); c = g[m]; ref = value if value is not None else float(np.median(c))
    return b, bool(c.max() - c.min() <= 0.02 * max(ref, 1)), len(ps)
