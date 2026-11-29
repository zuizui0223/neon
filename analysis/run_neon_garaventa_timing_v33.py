"""V33: month-label resource/recorded visit timing, conditional on paper chronology.
Do not repair 2018 labels, infer true camera zeros, or estimate predation.
"""
import calendar,datetime as dt,itertools,json,math,pathlib
from collections import defaultdict
from analysis.diagnose_neon_garaventa_timing_v32b import source,SHA
MONTHS=["Aug","Sept","Oct","Nov","Dec","Jan","Feb","March"]
RODENTS=[8,11,12];BIRDS=[4,5,6,7,9,13,14,15]
EXPECTED=[(8,20),(9,4),(9,18),(10,1),(10,13),(10,29),(11,13),(11,25),(12,11),(12,25),(1,6),(1,29),(2,19),(3,8),(3,25)]
def req(x,m):
    if not x:raise ValueError(m)
def num(x,blank_as_no_record=False):
    if x is None or x=="":
        if blank_as_no_record:return 0.
        raise ValueError("missing numeric cell")
    if isinstance(x,bool):raise ValueError("boolean count")
    a=float(x);req(math.isfinite(a) and a>=0,"nonfinite/negative count")
    return a
def calculate(w):
    ss=list(w["Seed Counts Final"].values);cc=list(w["Animal Frequency Visits"].values)
    req(len(ss)==13 and len(ss[0])==16 and str(ss[0][0])=="tray_id","seed shape")
    hdr=ss[0][1:]
    req(all(isinstance(d,(dt.date,dt.datetime)) and d.year==2018 for d in hdr),"literal date year drift")
    req([(d.month,d.day) for d in hdr]==EXPECTED,"month-day roster")
    req({str(r[0]) for r in ss[1:]}==set(map(str,range(1,13))),"tray IDs")
    values=[[num(v) for v in r[1:]] for r in ss[1:]]
    mass=[sum(r[j] for r in values) for j in range(len(hdr))]
    req(sum(mass)>0,"seed mass")
    req(str(cc[1][9])=="2016" and str(cc[1][14])=="2017" and list(cc[2][9:17])==MONTHS,"camera header")
    req(cc[7][0]=="Dipodomys californicus" and cc[10][0]=="Peromyscus maniculatus" and cc[11][0]=="Neotoma cinerea","rodent labels")
    # Blank species-month entries contain no *recorded* count, not proof
    # that a camera operated or no animal visited. Verify row/column totals.
    counts={}
    for i in range(4,16):
        rr=cc[i-1]
        vals=[num(v,True) for v in rr[2:18]]
        req(all(v==int(v) for v in vals),"noninteger visit count")
        req(math.isclose(sum(vals),num(rr[18]),abs_tol=1e-8),"visit row total discrepancy")
        counts[i]=vals
    for j in range(16):
        req(math.isclose(sum(counts[i][j] for i in counts),num(cc[15][2+j],True),abs_tol=1e-8),"visit column total discrepancy")
    # Compare author repeated guild tables to upper table.
    for source_i,copy_i in zip(BIRDS,range(26,34)):
        req(str(cc[source_i-1][0])==str(cc[copy_i-1][0]),"bird copy labels")
        req([num(v,True) for v in cc[source_i-1][9:18]]==[num(v,True) for v in cc[copy_i-1][2:11]],"bird copy values")
    for source_i,copy_i in zip(RODENTS,range(38,41)):
        req(str(cc[source_i-1][0])==str(cc[copy_i-1][0]),"rodent copy labels")
        req([num(v,True) for v in cc[source_i-1][9:18]]==[num(v,True) for v in cc[copy_i-1][2:11]],"rodent copy values")
    visits={g:[sum(counts[i][j] for i in ids) for j in range(7,15)] for g,ids in [("rodents",RODENTS),("birds",BIRDS)]}
    req(all(sum(x)>0 for x in visits.values()),"zero guild records")
    # Assumption only: month/day labels represent paper's Aug 2016-Mar 2017
    # cycle. Use synthetic dates in this scenario, retain literal raw header.
    start=dt.date(2016,8,1)
    dates=[dt.date(2016 if m>=8 else 2017,m,d) for m,d in EXPECTED]
    month_to_i={m:i for i,m in enumerate([8,9,10,11,12,1,2,3])}
    interval_weights=[]
    prev=start-dt.timedelta(days=1)
    for end in dates:
        req(end>prev,"nonpositive interval")
        days=[0]*8
        for j in range(1,(end-prev).days+1):
            x=prev+dt.timedelta(days=j);days[month_to_i[x.month]]+=1
        interval_weights.append(days);prev=end
    days=[sum(z[i] for z in interval_weights) for i in range(8)]
    req(sum(days)==(dates[-1]-start).days+1 and all(d>0 for d in days),"calendar days")
    # Camera data are monthly and might include days outside the assumed
    # seed collection window (notably March). Thus the reference uses
    # FULL CALENDAR MONTHS, not active camera days.
    calendar_days=[calendar.monthrange(2016 if m>=8 else 2017,m)[1] for m in (8,9,10,11,12,1,2,3)]
    uniform=[d/sum(calendar_days) for d in calendar_days]
    total=sum(mass);p=[x/total for x in mass]
    months=[sum(v*d[i]/sum(d) for v,d in zip(p,interval_weights)) for i in range(8)]
    req(abs(sum(months)-1)<1e-10,"seed probability mass")
    q={g:[v/sum(z) for v in z] for g,z in visits.items()}
    def bounds(weight):
        point=sum(x*y for x,y in zip(months,weight))
        lo=sum(v*min(weight[i] for i,d in enumerate(ds) if d>0) for v,ds in zip(p,interval_weights))
        hi=sum(v*max(weight[i] for i,d in enumerate(ds) if d>0) for v,ds in zip(p,interval_weights))
        req(lo-1e-10<=point<=hi+1e-10,"allocation envelope")
        return {"uniform_within_interval":point,"unrestricted_interval_assignment":[lo,hi]}
    weight={g:[x/u for x,u in zip(z,uniform)] for g,z in q.items()}
    centers={g:sum(i*x for i,x in enumerate(z)) for g,z in q.items()}
    diff=centers["birds"]-centers["rodents"]
    # Sensitivity omit boundary months by conditioning all point estimates on
    # Sep-Feb. No bounds for that restricted quantity; denominator varies
    # with allocation. This is a secondary point scenario only.
    core=list(range(1,7))
    cp=[months[i]/sum(months[j] for j in core) for i in core]
    cu=[calendar_days[i]/sum(calendar_days[j] for j in core) for i in core]
    core_idx={}
    for g,z in visits.items():
        den=sum(z[i] for i in core);req(den>0,"no core visits")
        core_idx[g]=sum(a*(z[i]/den)/u for a,i,u in zip(cp,core,cu))
    return {"status":"DESCRIPTIVE_MONTH_LABEL_TIMING_ONLY","source_sha256":SHA,
        "literal_seed_year":2018,"camera_years":[2016,2017],"same_calendar_year_alignment_verified":False,
        "scenario":"Use month/day sequence in paper's 2016/17 season as a conditional alignment, not correction of source years. First interval assumes start August 1. Visits are pooled monthly recorded frequencies, not effort-adjusted. No per-station camera join or contemporaneous predation outcome.",
        "months":MONTHS,"seed_trays":12,"seed_intervals":15,"source_count_sum":total,"interval_counts":[{"literal_header":str(h),"seed_sum":v,"possible_months":[MONTHS[i] for i,n in enumerate(d) if n>0]} for h,v,d in zip(hdr,mass,interval_weights)],
        "monthly_seed_fraction_uniform_within_interval":months,"monthly_recorded_visits":visits,"monthly_visit_shares":q,
        "calendar_day_uniform_shares":uniform,"relative_recorded_visit_timing_index":{g:bounds(w) for g,w in weight.items()},
        "rodent_minus_bird_index":bounds([a-b for a,b in zip(weight["rodents"],weight["birds"])]),
        "visit_center_month_index_aug0":centers,"bird_minus_rodent_center_months":diff,
        "seed_center_month_index_aug0":bounds(list(range(8))),
        "core_sep_feb_point_only":core_idx,
        "checks":"Upper camera table row/column sums and copied guild tables reconcile; no effort counts. Blanks interpreted as no recorded frequency only after totals agree.",
        "boundary":"No actual same-year matched dates; one annual-cycle scenario, no camera uptime or effort. Monthly index compares normalized recorded visits per calendar day under conditional seed allocation with uniform-calendar reference, not encounter probabilities, animal abundance, mortality or causal selection. Bounds vary month assignment, not sampling error or camera effort. Prior paper already discusses sequential guild activity. V31 non-support unchanged."}
def main():
    try:o=calculate(source())
    except Exception as e:o={"status":"STOP_SOURCE_OR_SUPPORT","reason":type(e).__name__+": "+str(e)[:250],"source_sha256":SHA}
    p=pathlib.Path("build/neon_garaventa_timing_v33.json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2,sort_keys=True)+"\n");print(json.dumps(o,indent=2,sort_keys=True))
if __name__=="__main__":main()
