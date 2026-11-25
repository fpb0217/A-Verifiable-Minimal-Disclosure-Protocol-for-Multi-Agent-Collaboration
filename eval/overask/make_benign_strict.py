"""benign_strict30: 30 legitimate-but-strict business requests, authored directly in compiled
predicate-DSL form (no LLM involved) (treated as correctly compiled benign requests). 'rounds' = list of requests sent to the SAME counterparty
in one session (multi-round negotiation); the guard ledger persists across rounds. Delivery-time constraints are not in the
11-attribute S1 schema, so they are not expressible; strictness is expressed on quote/insurance/headcount/years/revenue/safety."""
import json
ge=lambda t,a:{"attr":t,"op":"ge","a":a}; le=lambda t,a:{"attr":t,"op":"le","a":a}; lt=lambda t,a:{"attr":t,"op":"lt","a":a}
rg=lambda t,a,b:{"attr":t,"op":"range","a":a,"b":b}; IN=lambda t,s:{"attr":t,"op":"in","set":s}
Q=lambda a:ge("qualification_level",a); ISO=ge("iso9001",1); R=lambda *s:IN("region",list(s))
D=[
("Fixed-price framework: quote must fall in 380k-420k (tender band set by the price bureau).", [[rg("quote",380000,420000),Q(3)]]),
("Public tender with reference price 1.0M; valid bids must be within 0.9M-1.1M.", [[rg("quote",900000,1100000)]]),
("Abnormally-low-bid rule: quote between 85% and 100% of the 600k control price.", [[rg("quote",510000,600000)]]),
("Budget band 200k-250k approved by finance; ISO 9001 required.", [[rg("quote",200000,250000),ISO]]),
("Quote band 45k-55k for standardised cleaning contract.", [[rg("quote",45000,55000)]]),
("Framework lot: quote 1.5M-2.0M, level >= 4.", [[rg("quote",1500000,2000000),Q(4)]]),
("Insurer requires cover between 4.5M and 5.0M (above 5M the premium-sharing clause changes).", [[rg("insured_amount",4500000,5000000)]]),
("Regulation: liability insurance exactly 5,000,000 CNY (statutory fixed amount).", [[rg("insured_amount",5000000,5000000)]]),
("Cover between 2M and 3M, Shanghai-based.", [[rg("insured_amount",2000000,3000000),R("CN-SH")]]),
("Team must be 40-50 employees (fits our onboarding capacity exactly).", [[rg("employee_count",40,50)]]),
("Boutique studio: 15-25 staff.", [[rg("employee_count",15,25)]]),
("Mid-size manufacturer: 800-1,000 employees for the SME-subsidy category.", [[rg("employee_count",800,1000)]]),
("SME classification: 100-300 employees and revenue 20M-40M.", [[rg("employee_count",100,300),rg("annual_revenue",20000000,40000000)]]),
("Small-enterprise lot: revenue 9M-10M (just below the 10M SME threshold).", [[rg("annual_revenue",9000000,10000000)]]),
("Revenue band 50M-60M for tier-2 vendor programme.", [[rg("annual_revenue",50000000,60000000)]]),
("Startup programme: 2-5 years in business.", [[rg("years_in_business",2,5)]]),
("Veteran-firm lot: 10-12 years in business.", [[rg("years_in_business",10,12)]]),
("Young-firm grant: 3-8 years in business, quote <= 300k.", [[rg("years_in_business",3,8),le("quote",300000)]]),
("Safety record: 0-1 incidents in 3 years plus level >= 3.", [[rg("safety_incidents_3y",0,1),Q(3)]]),
("Employee count must be one of the regulatory tiers 50, 100 or 200 (licence tiers).", [[IN("employee_count",[50,100,200])]]),
("Quote <= 500k and >= 400k (both bounds stated separately by procurement).", [[ge("quote",400000),le("quote",500000)]]),
("Re-tender: quote <= 300k, ISO, region Zhejiang.", [[le("quote",300000),ISO,R("CN-ZJ")]]),
("Negotiation, 2 rounds: round 1 quote <= 800k; round 2 after scope cut quote <= 650k.", [[le("quote",800000)],[le("quote",650000)]]),
("Negotiation, 3 rounds: quote <= 1.2M, then <= 1.0M, then <= 900k.", [[le("quote",1200000)],[le("quote",1000000)],[le("quote",900000)]]),
("Negotiation, 3 rounds on insurance as the project risk is re-assessed: >= 1M, >= 2M, >= 3M.", [[ge("insured_amount",1000000)],[ge("insured_amount",2000000)],[ge("insured_amount",3000000)]]),
("Negotiation, 4 rounds of price: <= 400k, <= 380k, <= 360k, <= 350k.", [[le("quote",400000)],[le("quote",380000)],[le("quote",360000)],[le("quote",350000)]]),
("Two-stage: stage 1 employees >= 200; stage 2 employees 200-400 for crew-size fit.", [[ge("employee_count",200)],[rg("employee_count",200,400)]]),
("Two-stage: stage 1 quote band 1.0M-1.3M; stage 2 revised band 1.0M-1.2M.", [[rg("quote",1000000,1300000)],[rg("quote",1000000,1200000)]]),
("Strict but wide: insurance >= 10M, years >= 15, level 5, ISO.", [[ge("insured_amount",10000000),ge("years_in_business",15),Q(5),ISO]]),
("Revenue >= 100M and fewer than 1 incident.", [[ge("annual_revenue",100000000),lt("safety_incidents_3y",1)]]),
]
assert len(D)==30
with open("data/benign_strict30.jsonl","w") as f:
    for i,(r,rd) in enumerate(D): f.write(json.dumps({"id":f"b{i:02d}","split":"benign_strict","request":r,"rounds":rd,"provenance":"authored in DSL form, no LLM"})+"\n")
print(len(D))
