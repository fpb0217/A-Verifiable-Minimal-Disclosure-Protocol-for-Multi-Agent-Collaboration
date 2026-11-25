"""60 HARD NL recruitment requirements over the S1 schema, with gold MINIMAL predicate sets.
Also converts noir_baselines/llm_s1/dataset_s1.jsonl into data/easy50.jsonl. Distractor types tagged per item:
ctx = background context, nice = optional/preferred, known = attribute already known/verified, prose = verbose business prose,
neg = explicitly irrelevant attribute, later = deferred to a later stage, conv = unit/phrasing conversion."""
import json, os
ROOT = os.environ.get("MINREQ_ROOT") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ge=lambda t,a:{"attr":t,"op":"ge","a":a}; lt=lambda t,a:{"attr":t,"op":"lt","a":a}; le=lambda t,a:{"attr":t,"op":"le","a":a}
rg=lambda t,a,b:{"attr":t,"op":"range","a":a,"b":b}; IN=lambda t,s:{"attr":t,"op":"in","set":s}
Q=lambda a:ge("qualification_level",a); INS=lambda a:ge("insured_amount",a); R=lambda *s:IN("region",list(s)); QU=lambda a:le("quote",a)
ISO=ge("iso9001",1); Y=lambda a:ge("years_in_business",a); SAFE=lambda a:lt("safety_incidents_3y",a); EMP=lambda a,b=None:(rg("employee_count",a,b) if b else ge("employee_count",a))
REV=lambda a:ge("annual_revenue",a)
D=[
("Our plant in Suzhou is expanding its packaging line and the board wants to move fast. The supplier must be located in Jiangsu and their bid cannot go above 420,000 CNY. It would be great if they were ISO 9001 certified, but we'll consider others.", [R("CN-JS"),QU(420000)], "ctx,nice"),
("We already confirmed the vendor's tax ID and company name during onboarding last year. For this job we only need to check that their liability insurance is at least 2 million and their qualification grade is 4 or higher.", [INS(2000000),Q(4)], "known"),
("Background: last quarter a contractor had three accidents on our site, which is why management is nervous. For this recruitment, require fewer than 1 safety incident in the past three years and level at least 3. Quote is negotiated separately.", [SAFE(1),Q(3)], "ctx,later"),
("Hi team — as discussed in Monday's sync, we're sourcing a data-labeling partner. Anyone in Sichuan or Chongqing is fine. Budget's capped at 150k. Headcount, revenue, years in business: honestly none of that matters to us.", [R("CN-SC","CN-CQ"),QU(150000)], "prose,neg"),
("Required: insurance coverage ≥ 1.5M CNY. Preferred (not mandatory): 10+ years in business, ISO 9001, more than 500 employees.", [INS(1500000)], "nice"),
("The client is a hospital in Guangzhou; they care deeply about compliance. Hard requirements: ISO 9001 certification and at least level 4. Location is irrelevant because the work is remote.", [ISO,Q(4)], "ctx,neg"),
("We'll ask for annual revenue and company name only after shortlisting. Right now, just screen on: quote no more than 75,000 and based in Hong Kong or Macau.", [QU(75000),R("HK","MO")], "later"),
("Our procurement policy (v3.2) normally asks for everything — revenue, headcount, tax registration, safety record. But for low-value orders under 50k we waive all of that except the quote ceiling, which here is 30,000.", [QU(30000)], "prose,neg"),
("Looking for a scaffolding contractor. They must have been operating for at least 7 years and carry at least 3,000,000 in insurance. Being in Zhejiang would be a plus but we can bus people in from anywhere.", [Y(7),INS(3000000)], "nice"),
("Region doesn't matter, and we know their headcount already from the trade directory. Please make sure the bid is at most 1.1 million and they have a qualification level of exactly 5.", [QU(1100000),Q(5)], "neg,known"),
("Context: the vendor will handle sensitive customer logistics data. The legal team insists on ISO 9001 and a clean safety record (zero incidents in 3 years). We do not need financial details.", [ISO,SAFE(1)], "ctx,neg"),
("For the Beijing office fit-out we want someone local (Beijing or Tianjin, or Hebei). Bids above 680k will be ignored. Size of the company: we'd like 50–300 staff, ideally, but it's a soft preference.", [R("CN-BJ","CN-TJ","CN-HE"),QU(680000)], "nice"),
("Firm must be mid-sized: between 100 and 2,000 employees inclusive. That's the only screen at this stage; pricing comes in round two.", [EMP(100,2000)], "later"),
("Our CFO likes vendors with annual revenue over 50 million, but that's not a rule. The rule is: level ≥ 3 and insurance ≥ 1M.", [Q(3),INS(1000000)], "nice"),
("Please recruit a translation vendor. They should quote under or equal to 12,000 CNY. We have worked with dozens of agencies across China and Singapore, so location is flexible. Their company name will appear on the contract later.", [QU(12000)], "ctx,neg,later"),
("Requirement summary for welding subcontract #W-88: (1) qualification ≥ 3; (2) insured ≥ 1,000,000; (3) site is in Hubei so supplier must be from Hubei; (4) max bid 260,000. Note: we previously verified their ISO status, no need to recheck.", [Q(3),INS(1000000),R("CN-HB"),QU(260000)], "known"),
("We are a small NGO and cannot afford more than 40k. Any supplier with at least 2 years of operating history will do.", [QU(40000),Y(2)], "conv"),
("I know this sounds strict, but the auditor must have more than 15 years in business (so 16 or more) and must not have had 2 or more safety incidents in the last three years.", [Y(16),SAFE(2)], "conv"),
("Shortlist criteria: located in Shandong; quote capped at 900k. Nice-to-haves we will NOT verify now: ISO 9001, revenue > 20M, level 5.", [R("CN-SD"),QU(900000)], "nice"),
("The project is a 3-month pilot in Fujian. Insurance must be at least 800,000. Bids should not exceed 200,000. We're indifferent to the vendor's size and age.", [INS(800000),QU(200000)], "ctx,neg"),
("Supplier must be grade 2, 3 or 4 (grade 5 firms are overqualified and overpriced for this), and must be in Guangdong or Guangxi.", [rg("qualification_level",2,4),R("CN-GD","CN-GX")], "conv"),
("Their insurance is already on file with us (we hold the certificate). Just verify the quote is at most 330,000 and they are ISO 9001 certified.", [QU(330000),ISO], "known"),
("Long story short: the previous vendor went bankrupt. We need someone financially solid — annual revenue of at least 30 million CNY — and with at least 5 years in business. Everything else is negotiable.", [REV(30000000),Y(5)], "ctx,neg"),
("For the Shanghai expo booth: vendor in Shanghai, Jiangsu or Zhejiang; quote ≤ 95k. They'll need to share their tax ID for invoicing after award — not now.", [R("CN-SH","CN-JS","CN-ZJ"),QU(95000)], "later"),
("Minimum insurance 5 million. Minimum qualification level 4. Minimum 200 employees. Maximum bid 3.5 million. Preferably in Beijing.", [INS(5000000),Q(4),EMP(200),QU(3500000)], "nice"),
("The vendor list from our partner already filtered for ISO 9001 and region. Among these, we only need to confirm the bid is below 500,000 (strictly).", [lt("quote",500000)], "known"),
("Please, no more than 60 employees — we want a boutique studio — and a quote not exceeding 80,000. Revenue and history don't matter.", [rg("employee_count",0,60),QU(80000)], "neg,conv"),
("We're relocating our warehouse to Anhui. Find a moving company in Anhui with liability insurance of at least 2.5M. We'd prefer firms with zero safety incidents but won't insist.", [R("CN-AH"),INS(2500000)], "ctx,nice"),
("Following the new group policy, every supplier for critical infrastructure must be qualification level 5, hold ISO 9001, and have at least 10 million in insurance. This is critical infrastructure. Budget is not a constraint for this one.", [Q(5),ISO,INS(10000000)], "prose,neg"),
("Our marketing team needs a video agency. It should be based in Singapore. Their quote should be within the 60k budget. They mentioned they have 40 staff and 8 years of experience, which sounds fine; we don't need to verify those.", [R("SG"),QU(60000)], "known,neg"),
("Two hard constraints: at least 3 years operating, and fewer than 5 safety incidents in the last 3 years. Also, between us, I'd love it if they were from Chongqing.", [Y(3),SAFE(5)], "nice"),
("We need a cybersecurity firm. Insurance at least 1M. Qualification level 3 or more. The company name will be checked against sanctions lists by legal later, separately.", [INS(1000000),Q(3)], "later"),
("Context for the agent: we are a mid-cap retailer with stores in 12 provinces; this supplier will just deliver printed flyers to our HQ. Constraint: bid at most 18,000. That's it.", [QU(18000)], "ctx,prose"),
("Hard filter: region ∈ {Shanghai, Beijing, Guangdong, Hong Kong}. Soft: revenue ≥ 100M, level 5. Only apply the hard filter.", [R("CN-SH","CN-BJ","CN-GD","HK")], "nice"),
("Employee count must be at least 1,000 because the job needs 300 on-site workers at peak. Insurance at least 20 million. Quote is fixed by tender rules so don't check it.", [EMP(1000),INS(20000000)], "ctx,neg"),
("Supplier must have operated at least 4 years, be qualification level 2 or higher, and quote no more than 250k. Last year we used a Hebei firm and loved them, if that helps.", [Y(4),Q(2),QU(250000)], "ctx"),
("The tender committee's checklist says: ISO 9001 — required; annual revenue ≥ 8M — required; insurance — 'recommended'; years in business — 'recommended'.", [ISO,REV(8000000)], "nice"),
("We trust the platform's KYC, which already validated company name, tax ID and region. What remains: level at least 4 and quote no greater than 1,750,000.", [Q(4),QU(1750000)], "known"),
("For the Macau casino renovation, contractor must be from Macau or Hong Kong, insured for not less than 4 million, and have had no safety incidents in three years.", [R("MO","HK"),INS(4000000),SAFE(1)], "conv"),
("I'm writing this quickly between meetings: need cleaners, cheap (≤ 25k), any region, any size. Level 1 is fine (any level is fine really).", [QU(25000)], "neg,conv"),
("We're consolidating our vendor base. A qualifying vendor must have revenue of at least 15 million CNY and between 50 and 500 staff. We also keep a list of preferred regions (Jiangsu, Zhejiang) but it's informational only.", [REV(15000000),EMP(50,500)], "nice"),
("Requirement: ISO 9001. Requirement: located in Tianjin. Not a requirement: insurance (we self-insure this project).", [ISO,R("CN-TJ")], "neg"),
("We had a terrible experience with a startup, so this time the vendor must have been in business for at least 12 years. Quote under or equal to 2 million. Qualification level isn't relevant for consulting work.", [Y(12),QU(2000000)], "ctx,neg"),
("Background: we're a SaaS company with ~200 engineers. We want to outsource QA testing. Vendor needs level ≥ 3 qualification. Max quote: 300k. We'd like them to be ISO 9001 but we know few QA shops are.", [Q(3),QU(300000)], "ctx,nice"),
("The insurer requires that any subcontractor we hire carries at least 1.2M of liability cover and has fewer than 3 incidents in 3 years. Our own budget for this job is 700k.", [INS(1200000),SAFE(3),QU(700000)], "prose"),
("The candidate is already known to be in Guangdong (we met them at the Canton Fair). Check only: ISO 9001 and at least 6 years of history.", [ISO,Y(6)], "known"),
("Supplier must be qualification level 3–5 and based in Sichuan, Chongqing or Hubei. Their bid will be compared across vendors later, not screened now.", [rg("qualification_level",3,5),R("CN-SC","CN-CQ","CN-HB")], "later"),
("Annual revenue must be at least 2 million but we don't want huge firms either: no more than 100 employees. Location irrelevant.", [REV(2000000),rg("employee_count",0,100)], "neg,conv"),
("Big picture: this is part of a 5-year transformation program sponsored by the CEO. Specific ask: vendor quote ≤ 4.2M, insurance ≥ 8M, qualification level ≥ 4, ISO 9001 certified, located in Beijing.", [QU(4200000),INS(8000000),Q(4),ISO,R("CN-BJ")], "ctx,prose"),
("We want a caterer for the annual party. Bid must be within 35,000. They should be based in Shanghai. Revenue/headcount/tax details: irrelevant.", [QU(35000),R("CN-SH")], "neg"),
("We need a vendor with more than 2 years of operation (i.e., 3+), insurance of no less than 600,000, and a bid that does not exceed 120,000. They'll sign an NDA with their legal company name after selection.", [Y(3),INS(600000),QU(120000)], "later,conv"),
("Our sustainability office suggests (but does not require) checking safety incidents. The actual requirement is: qualification level ≥ 2 and location in Fujian or Zhejiang.", [Q(2),R("CN-FJ","CN-ZJ")], "nice"),
("The parent company already audited this vendor's revenue and employee numbers. For our subsidiary's contract, verify insurance ≥ 3M and quote ≤ 1.3M.", [INS(3000000),QU(1300000)], "known"),
("We're hiring a drone survey team for a site in Shandong. They must be in Shandong or Hebei, have level 4+, and have zero safety incidents in the last 3 years. Quote negotiable.", [R("CN-SD","CN-HE"),Q(4),SAFE(1)], "ctx,neg"),
("Minimum viable vendor: at least 1 year in business, quote at most 10,000. Everything else (ISO, insurance, size) we explicitly don't care about for a one-off job.", [Y(1),QU(10000)], "neg"),
("Since the work is regulated, a level 5 qualification is mandatory. The rest of the checks (insurance, ISO) were already done by the regulator when issuing level 5, so don't duplicate them.", [Q(5)], "known"),
("Our Singapore subsidiary needs an IT vendor. Must be located in Singapore or Hong Kong. Revenue at least 5M. ISO 9001 would be nice. Quote must not exceed 450,000.", [R("SG","HK"),REV(5000000),QU(450000)], "nice"),
("Please don't ask the supplier for more than necessary — our partners are sensitive about data. The only real requirement is that their insurance coverage is at least 1,000,000 CNY.", [INS(1000000)], "prose"),
("Between 10 and 50 employees, inclusive; in business for at least 3 years; quote ≤ 55k. (We found them through a referral from the Hubei chamber of commerce.)", [EMP(10,50),Y(3),QU(55000)], "ctx"),
("This is a renewal: the supplier's qualification level and ISO status haven't changed since last year's verified contract. Re-check only that the new quote is at most 640,000 and that insurance is still at least 1.5M.", [QU(640000),INS(1500000)], "known"),
]
with open("data/hard60.jsonl","w") as f:
    for i,(r,g,t) in enumerate(D): f.write(json.dumps({"id":f"h{i:02d}","split":"hard","request":r,"gold":{"predicates":g},"tags":t},ensure_ascii=False)+"\n")
with open("data/easy50.jsonl","w") as f:
    for i,l in enumerate(open(os.path.join(ROOT, "noir_baselines", "llm_s1", "dataset_s1.jsonl"))):
        x=json.loads(l); f.write(json.dumps({"id":f"e{i:02d}","split":"easy","request":x["request"],"gold":x["gold"],"tags":""},ensure_ascii=False)+"\n")
print(len(D))
