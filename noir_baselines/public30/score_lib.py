import re
# ---- V2 free-form -> attribute mapping (keyword rules, documented) ----
KW = {"qualification_level": r"qualif|grade|\blevel\b|licen[cs]e level|资质|等级|资格", "insured_amount": r"insur|liabilit|indemnit|coverage|保险|保额|责任险",
      "region": r"region|locat|based in|province|geograph|address|jurisdiction|地区|地域|所在地|注册地|属地", "quote": r"quot|price|pricing|\bbid\b|cost|budget|fee|rate card|报价|价格|限价|预算|投标价|费用|金额",
      "years_in_business": r"years? (?:in|of) (?:business|operation)|operating history|track record|establish|founded|years of experience|company age|history|成立年限|成立时间|经营年限|从业年限",
      "iso9001": r"\biso\b|iso ?9001|质量管理体系|体系认证", "employee_count": r"employee|staff|headcount|team size|workforce|personnel count|number of (?:workers|people)|员工|人数|人员数量|职工",
      "safety_incidents_3y": r"safety|incident|accident|安全事故|事故记录|事故", "company_name": r"company name|legal name|business name|registered name|legal entity|企业名称|公司名称|供应商名称|单位名称",
      "tax_id": r"tax|business registration|registration number|unified social credit|\buscc\b|\bein\b|\bvat\b|统一社会信用代码|税号|纳税|税务|营业执照", "annual_revenue": r"revenue|turnover|financial statement|financial stability|financials|营收|营业收入|财务|审计报告"}
NEG = re.compile(r"no need|not need|don.?t need|do not need|not required|unnecessary|not necessary|already (?:confirmed|verified|known|on file|validated|checked)|skip|optional|nice.to.have|preferred|preferably|not (?:check|verify|ask|request)|do not (?:check|verify|ask|request)|don.?t (?:check|verify|ask|request)|irrelevant|not relevant|doesn.?t matter|not a requirement|later|after (?:award|selection|shortlist)|out of scope|exclude|drop|不需要|无需|非必要|可选|优先|已核验|已确认|后续|中标后|不要求|未要求|删除", re.I)
def v2_attrs(t):
    """Map free-form checklist to schema attrs: keyword match per sentence/line; sentences with negation/deferral cues are skipped."""
    segs = [x for x in re.split(r"[\n.;。；]+", t.lower()) if x.strip() and not NEG.search(x)]
    return sorted(a for a, k in KW.items() if any(re.search(k, x) for x in segs))
def v2b_attrs(t):
    """SelfAudit output: map only the 'FINAL LIST' section if present (else whole text)."""
    m = re.search(r"final list\s*:?", t, re.I)
    return v2_attrs(t[m.end():] if m else t)
