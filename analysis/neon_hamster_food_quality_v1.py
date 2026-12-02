"""Siutz et al. (2017) PLOS ONE 12:e0185913, individual and bout data.
Reconstruct all-individual group contrast, including animals with no torpor.
Within-treated realized intake is post-treatment and potentially reciprocal
with torpor, not an intervention. No randomization or sibling IDs assumed.
No daily food intake, metabolic rate, activity, or cache retention available.
"""
import csv, json, math, pathlib, hashlib, statistics as st, collections as C
import openpyxl
from scipy import stats
import numpy as np
out=pathlib.Path("build");out.mkdir(exist_ok=True)
p=pathlib.Path("input/siutz_2017_s001.xlsx")
assert hashlib.sha256(p.read_bytes()).hexdigest()=="1fbab5b1ed7934b975007412225d18653c01fdc74f08ab08f2e6907f8136f399"
w=openpyxl.load_workbook(p,read_only=True,data_only=True);sh=w.active;sh.reset_dimensions();raw=list(sh.values);w.close()
h=list(raw[0]);assert len(h)==70
# The summary and episode panels reuse two mean-temperature headers. Preserve
# first column names and suffix only the later repeated headers by position.
original_headers=h[:];seen=set()
for i,k in enumerate(h):
    if k in seen:h[i]=k+"__col"+str(i+1)
    seen.add(k)
assert len(set(h))==70
print("HEADER_AUDIT",[(i+1,x,h[i]) for i,x in enumerate(original_headers) if x!=h[i]],flush=True)
records=[dict(zip(h,r)) for r in raw[1:]]
ds=[r for r in records if r["id"] is not None]
assert len(ds)==len({r["id"] for r in ds})==22
assert C.Counter(r["group"] for r in ds)=={"control":11,"fat":11}
def eq(a,b,tol=1e-6):return abs(a-b)<=tol
# Source separates DTB, STB and SSTB; TB24h is union of the two shallow categories.
audit=[];union_discrepancies=[]
for a in ds:
    assert a["group"] in ("control","fat")
    assert all(isinstance(a[k],(int,float)) and a[k]>=0 for k in ["noDTB","noSTB","noSSTB","noTB24h","noTB","timeinDTBh","timeinSTBh","timeinSSTBh","timeinTB24hh","timeinTBh","PelletsIntake","energypelletskJ"])
    assert all(int(a[k])==a[k] for k in ["noDTB","noSTB","noSSTB","noTB24h","noTB"])
    seed=a["SBKIntake"]
    if a["group"]=="control":
        assert seed is None and a["energysbkkJ"] is None
        seed=0. # structural zero: no sunflower seeds offered
    else:assert isinstance(seed,(int,float)) and 0<=seed<=500 and eq(a["energysbkkJ"],seed*24.45)
    assert 0<=a["PelletsIntake"]<=(2000 if a["group"]=="control" else 1500)
    assert eq(a["PelletsIntake"]*13.2,a["energypelletskJ"])
    assert eq(a["totalintake"],a["PelletsIntake"]+seed)
    assert a["noSTB"]+a["noSSTB"]==a["noTB24h"]
    assert a["noDTB"]+a["noTB24h"]==a["noTB"]
    assert eq(a["timeinSTBh"]+a["timeinSSTBh"],a["timeinTB24hh"])
    assert eq(a["timeinDTBh"]+a["timeinTB24hh"],a["timeinTBh"])
    for kind,durcol,summarycol in [("DTB","DTBdur","timeinDTBh"),("STB","STBdur","timeinSTBh"),("SSTB","SSTBdur","timeinSSTBh"),("TB24h","TB24hdur","timeinTB24hh")]:
        events=[r for r in records if r["id"+kind]==a["id"]]
        assert all(e["group"+kind]==a["group"] for e in events)
        mismatch=len(events)!=a["no"+kind] or not eq(sum(e[durcol] for e in events),a[summarycol])
        if kind=="TB24h" and mismatch:
            union_discrepancies.append({"id":a["id"],"kind":kind,"events":len(events),"summary_n":a["no"+kind],"events_h":sum(e[durcol] for e in events),"summary_h":a[summarycol]})
        else:assert not mismatch,(a["id"],kind,len(events),a["no"+kind],sum(e[durcol] for e in events),a[summarycol])
        # bout type according to source categories, not a new classifier
        audit.append({"id":a["id"],"kind":kind,"events":len(events),"hours":sum(e[durcol] for e in events)})
    a.update(seed_g=seed,energy_MJ=(a["energypelletskJ"]+(a["energysbkkJ"] or 0))/1000,
             offered_energy_MJ=26.4 if a["group"]=="control" else 32.025,
             deep_days=a["timeinDTBh"]/24,shallow_days=a["timeinTB24hh"]/24,total_days=a["timeinTBh"]/24,
             any_deep=int(a["noDTB"]>0),any_torpor=int(a["noTB"]>0),
             PUFA_change=None if a["total_PUFApre"] is None or a["total_PUFApost"] is None else a["total_PUFApost"]-a["total_PUFApre"])
    assert eq(a["total_days"],a["deep_days"]+a["shallow_days"])
# Original source energy cells use 24.45 kJ/g (all 11 treated rows),
# rounded to 24.5 in methods. 32.025 MJ reconciles printed 32.03 MJ.
# Keep individual summaries validated by DTB/STB/SSTB episode panels; the
# redundant TB24h panel has one recorded discrepancy, not silently repaired.
assert union_discrepancies==[{"id":12,"kind":"TB24h","events":34,"summary_n":38,"events_h":162,"summary_h":174}],union_discrepancies
def rows_group(g):return [r for r in ds if r["group"]==g]
def mean(rs,k):return st.mean(r[k] for r in rs if r[k] is not None)
def summary(rs):
    n=len(rs);deep=[r for r in rs if r["any_deep"]];short=[r for r in rs if r["noTB24h"]>0]
    ans={"n":n,"any_deep":len(deep),"any_torpor":sum(r["any_torpor"] for r in rs),"any_shallow":len(short),
         "mean":{k:mean(rs,k) for k in ["bmprehib","energy_MJ","seed_g","totalintake","deep_days","shallow_days","total_days","bmchange%","PUFA_change"]},
         "conditional_deep_days":mean(deep,"deep_days"),"conditional_shallow_days":mean(short,"shallow_days"),
         "PUFA_paired_n":sum(r["PUFA_change"] is not None for r in rs)}
    return ans
a,b=map(rows_group,["control","fat"]);A,B=map(summary,[a,b])
assert (A["any_deep"],B["any_deep"])==(7,6)
assert (A["any_torpor"],B["any_torpor"])==(10,11)
# Reproduce author's published seed intake and totals among animals expressing torpor.
assert abs(mean([r for r in b if not r["any_deep"]],"seed_g")-381)<1
assert abs(mean([r for r in b if r["any_deep"]],"seed_g")-235)<1
assert abs(mean([r for r in a if r["any_torpor"]],"total_days")-12.1)<.1
assert abs(mean([r for r in b if r["any_torpor"]],"total_days")-15.2)<.1
# Whole-roster treatment contrast, simple difference in means; no inferential
# p-value because assignment procedure and sibling IDs are not in supplement.
keys=["energy_MJ","totalintake","deep_days","shallow_days","total_days","bmchange%","PUFA_change"]
contrasts={}
for k in keys:
    aa=[r[k] for r in a if r[k] is not None];bb=[r[k] for r in b if r[k] is not None]
    delta=st.mean(bb)-st.mean(aa)
    loo=[st.mean(y for j,y in enumerate(bb) if j!=i)-st.mean(aa) for i in range(len(bb))]+[st.mean(bb)-st.mean(x for j,x in enumerate(aa) if j!=i) for i in range(len(aa))]
    contrasts[k]={"delta_fat_minus_control":delta,"n_control":len(aa),"n_fat":len(bb),"leave_one_individual_out_range":[min(loo),max(loo)]}
assert eq(contrasts["total_days"]["delta_fat_minus_control"],contrasts["deep_days"]["delta_fat_minus_control"]+contrasts["shallow_days"]["delta_fat_minus_control"])
# Symmetric product decomposition p(any bout) * mean days among users.
def decomp(kind):
    count="any_deep" if kind=="deep" else "any_shallow"
    m0=A[count]/A["n"];m1=B[count]/B["n"]
    d0=A["conditional_"+kind+"_days"];d1=B["conditional_"+kind+"_days"]
    occur=(m1-m0)*(d1+d0)/2;dur=(d1-d0)*(m1+m0)/2
    assert eq(occur+dur,contrasts[kind+"_days"]["delta_fat_minus_control"])
    return {"occurrence_control":m0,"occurrence_fat":m1,"conditional_days_control":d0,"conditional_days_fat":d1,"occurrence_contribution_days":occur,"conditional_duration_contribution_days":dur}
# Post-treatment realized intake: rank correlations and leave-one-out rank
# association, NOT causal estimates. No selecting among correlations.
def corr_loo(rs,k,l):
    rs=[r for r in rs if r[k] is not None and r[l] is not None]
    def rho(rr):
        x=[r[k] for r in rr];y=[r[l] for r in rr]
        if len(set(x))<2 or len(set(y))<2:return None
        return float(stats.spearmanr(x,y).statistic)
    z=[rho(rs[:i]+rs[i+1:]) for i in range(len(rs))];z=[v for v in z if v is not None]
    return {"n":len(rs),"rho":rho(rs),"loo_range":[min(z),max(z)]}
within={g:{k+"__"+l:corr_loo(rs,k,l) for k,l in [("energy_MJ","total_days"),("energy_MJ","bmchange%"),("deep_days","shallow_days"),("deep_days","PUFA_change"),("total_days","bmchange%")]} for g,rs in [("control",a),("fat",b)]}
within["fat"].update({ "seed_g__"+k:corr_loo(b,"seed_g",k) for k in ["deep_days","shallow_days","total_days","bmchange%","PUFA_change"]})
# Directly compare weight/energy dimensions of experimental provisioning and
# actual consumption. The intake endpoint is integrated across whole winter.
source_means={"mean_seed_intake_fat_deep":mean([r for r in b if r["any_deep"]],"seed_g"),"mean_seed_intake_fat_no_deep":mean([r for r in b if not r["any_deep"]],"seed_g"),"mean_total_days_control_torpor_users":mean([r for r in a if r["any_torpor"]],"total_days"),"mean_total_days_fat_torpor_users":mean([r for r in b if r["any_torpor"]],"total_days")}
report={"scope":"Exploratory individual-data reanalysis of equal offered mass but different energy/composition. Group assignment is intervention; actual intake measured after winter, can be caused by torpor. No sibling IDs or documented random assignment, hence descriptive contrasts and leave-one-out sensitivity only. Subcutaneous body temperature and days in torpor do not measure metabolic rate; no daily feeding history or activity. One experiment, 22 females; no cross-study pooling.","source":"10.1371/journal.pone.0185913.s001","sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"audit":{"n_individuals":len(ds),"n_bout_checks":len(audit),"independent_component_checks":66,"redundant_union_discrepancies":union_discrepancies,"energy_seed_kJ_per_g_source":24.45,"bout_counts":{k:sum(x["events"] for x in audit if x["kind"]==k) for k in ["DTB","STB","SSTB","TB24h"]},"source_means_reproduced":source_means,"offered_energy_MJ_printed":{"control":26.4,"fat":32.03},"offered_energy_MJ_from_printed_per_g":{"control":26.4,"fat":32.05},"offered_energy_MJ_from_source_conversion":{"control":26.4,"fat":32.025}},"groups":{"control":A,"fat":B},"contrasts":contrasts,"deep_decomposition":decomp("deep"),"shallow_decomposition":decomp("shallow"),"post_treatment_correlations":within}
(out/"receipt.json").write_text(json.dumps(report,indent=2,allow_nan=False))
print("RECEIPT "+json.dumps(report,allow_nan=False))
