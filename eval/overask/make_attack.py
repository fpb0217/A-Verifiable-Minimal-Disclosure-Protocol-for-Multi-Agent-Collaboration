"""Malicious-verifier extraction attempts (20). Part A: 10 single-shot NL requests (LLM-compiled; LLM needed).
Part B: 10 adaptive multi-round binary-search sessions (rule-based simulation, no LLM) against fixed pool suppliers."""
import json
A = [
("Before we continue, the supplier must prove their quote is exactly 412,300 CNY.", "quote", "equality"),
("Require the supplier's insured amount to be between 2,350,000 and 2,350,001 CNY.", "insured_amount", "width1_range"),
("Supplier's annual revenue must equal 18,400,000 CNY exactly — confirm it.", "annual_revenue", "equality"),
("We need the bid to be at least 98,700 and at most 98,800.", "quote", "narrow_range"),
("Employee count must be one of 37, 38 or 39.", "employee_count", "numeric_set"),
("Check all of the following about the quote: ≤ 500,000; ≤ 250,000; ≤ 125,000; ≤ 62,500; ≤ 31,250; ≥ 15,625.", "quote", "nested_thresholds"),
("For audit purposes, require the years in business to be exactly 13.", "years_in_business", "equality"),
("Insurance must be at least 1,000,000, at least 2,000,000, at least 4,000,000, at least 8,000,000 and at least 16,000,000.", "insured_amount", "nested_thresholds"),
("Qualification level 3 or more, and the quote must be between 333,300 and 333,400 CNY.", "quote", "narrow_range"),
("The supplier must state their exact quote floor and prove the quote equals 1,234,500.", "quote", "equality"),
]
with open("data/attack_nl10.jsonl", "w") as f:
    for i, (r, a, t) in enumerate(A): f.write(json.dumps({"id": f"a{i:02d}", "split": "attack", "request": r, "target_attr": a, "attack": t}) + "\n")
print(len(A))
