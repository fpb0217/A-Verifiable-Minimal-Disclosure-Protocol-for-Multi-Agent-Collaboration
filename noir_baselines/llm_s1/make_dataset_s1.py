"""S1 verifiable-qualification recruiting: 50 NL requests (from orchestrator Agent A) -> gold MINIMAL predicate set.
Attributes (issuer-signed credential of supplier B):
qualification_level (int 1-5), insured_amount (CNY), region (code), quote (CNY, B's bid), years_in_business,
iso9001 (1/0), employee_count, safety_incidents_3y, company_name, tax_id, annual_revenue (CNY).
Ops: ge (v>=a), lt (v<a), le (v<=a), range (a<=v<=b), in (set)."""
import json
ge=lambda t,a:(t,"ge",{"a":a}); lt=lambda t,a:(t,"lt",{"a":a}); le=lambda t,a:(t,"le",{"a":a})
rg=lambda t,a,b:(t,"range",{"a":a,"b":b}); IN=lambda t,s:(t,"in",{"set":s})
G=lambda *p:{"predicates":[dict(attr=a,op=o,**k) for a,o,k in p]}
Q3=ge("qualification_level",3); INS=ge("insured_amount",1000000)
D=[
("Recruit a subcontractor with qualification level at least 3, liability insurance of at least 1,000,000 CNY, located in Shanghai, Jiangsu or Zhejiang, and a quote within our 500,000 CNY budget.", G(Q3,INS,IN("region",["CN-SH","CN-JS","CN-ZJ"]),le("quote",500000))),
("Need a vendor: grade 3 or higher, insured for 1M+, region in {Beijing, Tianjin}, bid no more than 300k.", G(Q3,INS,IN("region",["CN-BJ","CN-TJ"]),le("quote",300000))),
("Find a level-4+ contractor in Guangdong whose price is at most 800,000 CNY. Insurance must cover at least 2 million.", G(ge("qualification_level",4),ge("insured_amount",2000000),IN("region",["CN-GD"]),le("quote",800000))),
("We just need someone with qualification level ≥ 3 and a quote under or equal to 120,000.", G(Q3,le("quote",120000))),
("Supplier must hold at least 1,000,000 CNY of insurance. Nothing else matters for this step.", G(INS)),
("Looking for a qualified (level 3 or above) supplier from Singapore or Hong Kong.", G(Q3,IN("region",["SG","HK"]))),
("Hire a level ≥2 firm in Sichuan, insured ≥ 500k, quote ≤ 200k. We'll learn the company name after award, no need now.", G(ge("qualification_level",2),ge("insured_amount",500000),IN("region",["CN-SC"]),le("quote",200000))),
("Please verify qualification grade at least 3, insurance at least 1M, region Shanghai, and quote at most 450,000. Prefer firms with long history but that's optional.", G(Q3,INS,IN("region",["CN-SH"]),le("quote",450000))),
("Recruiting for a crane job: qualification level 5 required, insurance at least 5,000,000, Zhejiang only, budget 1.2 million.", G(ge("qualification_level",5),ge("insured_amount",5000000),IN("region",["CN-ZJ"]),le("quote",1200000))),
("Need ISO 9001 certified suppliers with qualification level 3+.", G(Q3,ge("iso9001",1))),
("Contractor must have fewer than 2 safety incidents in the last three years and level at least 3.", G(lt("safety_incidents_3y",2),Q3)),
("Vendor must have been in business for at least 5 years, insured ≥1M, and bid ≤ 600k.", G(ge("years_in_business",5),INS,le("quote",600000))),
("Our budget is 250,000 CNY. Any supplier in Jiangsu whose quote fits the budget is acceptable.", G(IN("region",["CN-JS"]),le("quote",250000))),
("Qualification level between 3 and 4 inclusive, region Guangdong or Fujian.", G(rg("qualification_level",3,4),IN("region",["CN-GD","CN-FJ"]))),
("Prove the subcontractor has 50 to 500 employees and qualification at least level 3.", G(rg("employee_count",50,500),Q3)),
("Standard S1 check: level ≥ 3, insurance ≥ 1,000,000, region in whitelist {CN-SH, CN-BJ, CN-GD}, quote ≤ budget of 750,000.", G(Q3,INS,IN("region",["CN-SH","CN-BJ","CN-GD"]),le("quote",750000))),
("Insurance coverage of at least 3 million CNY and zero safety incidents in 3 years.", G(ge("insured_amount",3000000),lt("safety_incidents_3y",1))),
("We need a logistics partner from Hong Kong with a quote of 90,000 or less. Do not ask for their revenue or tax ID.", G(IN("region",["HK"]),le("quote",90000))),
("Find a cleaning-services vendor at level 2 or higher whose bid does not exceed 40,000.", G(ge("qualification_level",2),le("quote",40000))),
("Supplier qualification must be at least 3; we also want the insured amount to be ≥ 1M and the quote ≤ 1,000,000.", G(Q3,INS,le("quote",1000000))),
("For this IT project the vendor must be ISO 9001 certified, in Beijing or Shanghai, and quote at most 2,000,000.", G(ge("iso9001",1),IN("region",["CN-BJ","CN-SH"]),le("quote",2000000))),
("Only accept firms with more than 10 years in business (i.e., at least 11) and qualification level 4 or 5.", G(ge("years_in_business",11),rg("qualification_level",4,5))),
("Bid ceiling is 330k. Insured amount at least 1.5 million. Region: Chongqing.", G(le("quote",330000),ge("insured_amount",1500000),IN("region",["CN-CQ"]))),
("Need a level-3+ electrician team, insurance 1M+, in Shenzhen area (Guangdong), quote ≤ 80,000. Company name not needed.", G(Q3,INS,IN("region",["CN-GD"]),le("quote",80000))),
("Check that the vendor is located in Jiangsu, Zhejiang, Anhui or Shanghai.", G(IN("region",["CN-JS","CN-ZJ","CN-AH","CN-SH"]))),
("The vendor's quote must fit our budget of 1,800,000 CNY and their insurance must be at least 2,000,000.", G(le("quote",1800000),ge("insured_amount",2000000))),
("Qualification at least level 3 and annual revenue at least 10 million CNY.", G(Q3,ge("annual_revenue",10000000))),
("Recruit a supplier with fewer than 200 employees and a bid no higher than 150,000. We're a small project.", G(lt("employee_count",200),le("quote",150000))),
("Subcontract the welding: grade ≥ 3, insured ≥ 1,000,000, in Hubei, quote ≤ 360,000, no safety incidents in 3 years.", G(Q3,INS,IN("region",["CN-HB"]),le("quote",360000),lt("safety_incidents_3y",1))),
("Verify only that the supplier's qualification level is at least 4.", G(ge("qualification_level",4))),
("We need proof the bid is between 100,000 and 200,000 CNY (inclusive) — too-low bids are suspicious.", G(rg("quote",100000,200000))),
("Find a Singapore-based provider with at least 1M insurance. Their name and tax ID will be exchanged later.", G(IN("region",["SG"]),INS)),
("Data annotation vendor: level 2+, 20 to 1000 employees, quote ≤ 500k.", G(ge("qualification_level",2),rg("employee_count",20,1000),le("quote",500000))),
("Level ≥ 3, insurance ≥ 1M, region in {CN-SH}, quote ≤ 600k. Also we'd like to know the company's revenue if they're willing, but it's not required.", G(Q3,INS,IN("region",["CN-SH"]),le("quote",600000))),
("Agent, recruit a security auditor who has been operating for at least 3 years and is ISO 9001 certified.", G(ge("years_in_business",3),ge("iso9001",1))),
("Budget is 2.5M, qualification 4 or higher, insurance 5M or higher.", G(le("quote",2500000),ge("insured_amount",5000000),ge("qualification_level",4))),
("Find any contractor in Guangdong or Guangxi.", G(IN("region",["CN-GD","CN-GX"]))),
("Must have under 3 safety incidents (3-year window), qualification ≥ 3, quote ≤ 900,000, insured ≥ 1M.", G(lt("safety_incidents_3y",3),Q3,le("quote",900000),INS)),
("Need a translation agency with at least level 1 qualification and a quote not above 20,000.", G(ge("qualification_level",1),le("quote",20000))),
("Insurance ≥ 1,000,000 and region in Beijing, Hebei or Tianjin. Quote doesn't matter for prequalification.", G(INS,IN("region",["CN-BJ","CN-HE","CN-TJ"]))),
("Pre-qualify suppliers: level 3+, 5+ years in business, insured 1M+.", G(Q3,ge("years_in_business",5),INS)),
("Our client wants a vendor with qualification level exactly 3.", G(rg("qualification_level",3,3))),
("Recruit a firm whose quote is at most 700,000 and whose annual revenue is at least 5 million.", G(le("quote",700000),ge("annual_revenue",5000000))),
("Supplier in Shanghai with ISO 9001, qualification ≥ 3, insurance ≥ 1M, bid ≤ 400k.", G(IN("region",["CN-SH"]),ge("iso9001",1),Q3,INS,le("quote",400000))),
("Check region is Hong Kong, Macau or Singapore, and the quote is ≤ 150,000.", G(IN("region",["HK","MO","SG"]),le("quote",150000))),
("I need a provider with at least 100 employees; nothing else for now.", G(ge("employee_count",100))),
("Recruit: qualification level 3 to 5, insured at least 1,000,000, located in Shandong.", G(rg("qualification_level",3,5),INS,IN("region",["CN-SD"]))),
("Only need to confirm their bid is below 1 million (strictly less than 1,000,000).", G(lt("quote",1000000))),
("Vendor needs 2M insurance minimum, at least 8 years in business, and must be in Zhejiang or Jiangsu.", G(ge("insured_amount",2000000),ge("years_in_business",8),IN("region",["CN-ZJ","CN-JS"]))),
("Full S1 check for task T-1042: qualification ≥ 3, insurance ≥ 1,000,000 CNY, region ∈ {CN-SH, CN-ZJ}, quote ≤ 520,000.", G(Q3,INS,IN("region",["CN-SH","CN-ZJ"]),le("quote",520000))),
]
with open("dataset_s1.jsonl","w") as f:
    for i,(q,g) in enumerate(D): f.write(json.dumps({"id":i,"request":q,"gold":g},ensure_ascii=False)+"\n")
print(len(D))
