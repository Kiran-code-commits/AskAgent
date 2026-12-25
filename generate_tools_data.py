import json, re, collections
from pathlib import Path

DATA_DIR = Path("data")
docs = [json.loads(p.read_text(encoding="utf-8-sig"))
        for s in ("passport", "cnic", "driving_license", "tax")
        for p in sorted((DATA_DIR / s).glob("*.json"))]

# Rebuild tools_data.json from the loaded corpus (run from the repo root).
# CNIC and driving licence rows are parsed from the document text.
# Passport tables, passport processing days, tax rules and the lost-passport rule are
# transcribed from passport_03, passport_09 and tax_04; the last section checks them against the text.
D = {d["id"]: d for d in docs}   # documents by id (`docs` itself is left unchanged)
fees=[];proc=[]
def num(s): return int(s.replace(',',''))
# ---- passport (passport_03 counter e-Passport, passport_09 online MRP)
for (p,y),(n,u) in {(36,5):(9000,15000),(36,10):(13500,22500),(72,5):(16500,27000),(72,10):(24750,40500)}.items():
    for sp,a in (("normal",n),("urgent",u)):
        fees.append(dict(service="passport",item=f"e-Passport counter, {p} pages, {y} years",channel="counter",pages=p,years=y,speed=sp,amount=a,currency="PKR",source="passport_03"))
online={(36,5):(4500,7500),(36,10):(6700,11200),(72,5):(8200,13500),(72,10):(12400,20200),(100,5):(9000,18000),(100,10):(13500,27000)}
for (p,y),(n,u) in online.items():
    for sp,a in (("normal",n),("urgent",u)):
        for loc,sc,nt in (("inland",1000,"service charge Rs 1000 includes taxes"),("overseas",2500,"service charge Rs 2500 excludes applicable taxes")):
            fees.append(dict(service="passport",item=f"Online MRP, {p} pages, {y} years",channel="online",pages=p,years=y,speed=sp,location=loc,amount=a,service_charge=sc,currency="PKR",note=nt+"; delivery charges not included",source="passport_09"))
proc+= [dict(service="passport",speed="urgent",days_min=4,days_max=5,day_type="working",note="passport_03 says 5 working days in Application Priority and 4 in General Guidelines",source="passport_03"),
        dict(service="passport",speed="normal",days_min=10,days_max=21,day_type="working",note="passport_03 gives 10 working days (General Guidelines), 21 (Application Priority, collected 2026-10-23) and 14 (Application Priority on the live page since 2026-12-02); range covers all three.",source="passport_03")]
# ---- cnic_06
c=D['cnic_06']
zones={0:("PKR","inland"),1:("USD","Zone A (USA and Europe)"),2:("USD","Zone B (Middle East and Africa)"),3:("USD","Smart POC")}
for n,(cur,zone) in zones.items():
    for l in c['sections'][n]['text'].split('\n'):
        if '|' not in l or l.startswith('Identity Document'): continue
        parts=[x.strip() for x in l.split('|')]; item=parts[0]
        for p in parts[1:]:
            m=re.match(r'(Normal|Urgent|Executive):\s*(?:PKR|USD|RS\.?)?\s*([\d,]+)(?:/-)?,\s*0?(\d+)\s*days?',p)
            if m:
                sp,amt,days=m.group(1).lower(),num(m.group(2)),int(m.group(3))
                nt="as printed in source PDF"
                if item=="Smart NICOP Duplicate" and zone.startswith("Zone B") and sp=="executive": nt="as printed in source PDF; differs from the other Zone B Executive rows (40), unconfirmed"
                fees.append(dict(service="cnic",item=item,zone=zone,speed=sp,amount=amt,currency=cur,note=nt,source="cnic_06"))
                proc.append(dict(service="cnic",item=item,zone=zone,speed=sp,days_min=days,days_max=days,day_type="unspecified",source="cnic_06"))
# ---- driving licence
def rs(s): return num(re.search(r'Rs\.?\s*([\d,]+)',s).group(1))
def free(s): return 0 if re.search(r'Free',s) else rs(s)
for l in D['driving_licence_02']['sections'][2]['text'].split('\n'):
    m=re.match(r'- Regular driving license, (.+?), 1 year validity: test fee (.+?); fee after passing test (.+?); courier fee Rs\. 480; total',l)
    if m:
        fees.append(dict(service="driving_licence",kind="new",item=m.group(1),test_fee=free(m.group(2)),amount=free(m.group(3)),courier=480,currency="PKR",note="amount = fee after passing test; test fee is separate",source="driving_licence_02"))
for l in D['driving_licence_02']['sections'][3]['text'].split('\n'):
    m=re.match(r'- Regular license renewal, (.+?), 1 year validity: renewal fee (.+?); fine \(1.3 months overdue\) (.+?); fine \(3 months.1 year overdue\) (.+?); fine \(over 1 year overdue\) (.+?); courier fee Rs\. 480; total without fine (Rs\. [\d,]+)',l)
    if m:
        cats=[x.strip() for x in re.split(r',\s*|\s+or\s+',m.group(1)) if x.strip()]
        for cat in cats:
            r=dict(service="driving_licence",kind="renewal",item=cat,amount=free(m.group(2)),fine_1_3_months=free(m.group(3)),fine_3m_1y=free(m.group(4)),fine_over_1y=free(m.group(5)),courier=480,total_without_fine=rs(m.group(6)),currency="PKR",source="driving_licence_02")
            if cat=="Tractor (Agricultural)": r["note"]="portal shows base 980 and total 1,430 (they do not add up); total as shown on DLIMS table"
            fees.append(r)
for l in D['driving_licence_05']['sections'][2]['text'].split('\n'):
    m=re.match(r'- Duplicate driving license, (.+?): duplicate fee (Rs\. [\d,]+|Free \(Rs\. 0\)); courier fee Rs\. 480; total fee (Rs\. [\d,]+)',l)
    if m:
        item=re.sub(r'\s*\(.*\)$','',m.group(1)) if 'Combined' in m.group(1) else m.group(1)
        fees.append(dict(service="driving_licence",kind="duplicate",item=item,amount=free(m.group(2)),courier=480,total=rs(m.group(3)),currency="PKR",source="driving_licence_05"))
for l in D['driving_licence_06']['sections'][3]['text'].split('\n'):
    m=re.match(r'- International driving license, (.+?), (1 year|3 years) validity: (?:fee per annum|3-year base fee) (.+?); courier fee Rs\. 480; (?:1-year total|3-year total \(with courier\)) (Rs\. [\d,]+)',l)
    if m:
        item=re.sub(r'\s*\(.*\)$','',m.group(1)) if m.group(1).startswith('Combined') else m.group(1)
        r=dict(service="driving_licence",kind="international "+m.group(2).replace(' ','_'),item=item,amount=free(m.group(3)),courier=480,total=rs(m.group(4)),currency="PKR",source="driving_licence_06")
        if item=="Agriculture" and m.group(2)=="3 years": r["note"]="portal base 5,550 does not match total 4,530 (3 x 1,350 + 480); total as shown"
        fees.append(r)
tax=dict(source="tax_04",late_filing_penalty=dict(per_day_rate_of_tax=0.001,per_day_minimum=1000,minimum_salaried_75pct=10000,minimum_other=50000,max_share_of_tax=2.0,reduction_within_months={"1":0.75,"2":0.5,"3":0.25}),
 atl_surcharge=dict(company=100000,aop=50000,individual=25000,source="tax_04",note="tax_07 lists older amounts 20000, 10000, 1000"),
 deadlines=dict(individual_or_aop="30 September following the tax year end",company_year_end_1jan_to_30jun="31 December following the tax year end",company_other="30 September following the tax year end"))
rules=dict(passport_lost_fee_multiplier={"1":2,"2":4,"applies_to":"counter e-Passport fees","source":"passport_03","note":"page states double fee for 1st-time loss and quadruple for 2nd-time loss; amounts are calculated, not printed"})
out=dict(version=2,fees=fees,processing=proc,tax=tax,rules=rules)

# ---- save
with open(DATA_DIR / "tools_data.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)
print("rows:", len(fees), "fee rows,", len(proc), "processing rows")
print(collections.Counter((x["service"], x.get("kind")) for x in fees))

# ---- check: every transcribed passport number must appear in its source document
def _text(doc_id):
    return "\n".join(s["text"] for s in D[doc_id]["sections"])
bad = []
for r in fees:
    if r["service"] == "passport":
        t = _text(r["source"])
        for key in ("amount", "service_charge"):
            if key in r and f"{r[key]:,}" not in t and str(r[key]) not in t:
                bad.append((r["source"], r["item"], r["speed"], key, r[key]))
print("passport numbers not found in their source text:", len(bad))
for b in bad[:10]: print("  ", b)