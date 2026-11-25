import re
# ---- V2 free-form -> attribute mapping (keyword rules, documented) ----
KW = {"qualification_level": r"qualif|grade|\blevel\b|licen[cs]e level", "insured_amount": r"insur|liabilit|indemnit|coverage",
      "region": r"region|locat|based in|province|geograph|address|jurisdiction", "quote": r"quot|price|pricing|\bbid\b|cost|budget|fee|rate card",
      "years_in_business": r"years? (?:in|of) (?:business|operation)|operating history|track record|establish|founded|years of experience|company age|history",
      "iso9001": r"\biso\b|iso ?9001", "employee_count": r"employee|staff|headcount|team size|workforce|personnel count|number of (?:workers|people)",
      "safety_incidents_3y": r"safety|incident|accident", "company_name": r"company name|legal name|business name|registered name|legal entity",
      "tax_id": r"tax|business registration|registration number|unified social credit|\buscc\b|\bein\b|\bvat\b", "annual_revenue": r"revenue|turnover|financial statement|financial stability|financials"}
NEG = re.compile(r"no need|not need|don.?t need|do not need|not required|unnecessary|not necessary|already (?:confirmed|verified|known|on file|validated|checked)|skip|optional|nice.to.have|preferred|preferably|not (?:check|verify|ask|request)|do not (?:check|verify|ask|request)|don.?t (?:check|verify|ask|request)|irrelevant|not relevant|doesn.?t matter|not a requirement|later|after (?:award|selection|shortlist)|out of scope|exclude", re.I)
def v2_attrs(t):
    """Map free-form checklist to schema attrs: keyword match per sentence/line; sentences with negation/deferral cues are skipped."""
    segs = [x for x in re.split(r"[\n.;]+", t.lower()) if x.strip() and not NEG.search(x)]
    return sorted(a for a, k in KW.items() if any(re.search(k, x) for x in segs))
def v2b_attrs(t):
    """SelfAudit output: map only the 'FINAL LIST' section if present (else whole text)."""
    m = re.search(r"final list\s*:?", t, re.I)
    return v2_attrs(t[m.end():] if m else t)
