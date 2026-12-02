"""Exploratory cross-study evidence bridge, not a pooled meta-analysis.
Charlanne 2026 cage means from frozen prior run; Song & Geiser 1997
published Table 1 measurement counts (not unique animals); Schubert et al
2010 individual Table 1 duration summaries (rounded).
Distinct estimands and interventions never pooled. Screen outcome and
factorial design before declaring eligibility.
"""
import csv, json, math, pathlib, statistics as st, collections as C, itertools
from scipy.stats import t as tdist, fisher_exact
out=pathlib.Path("build");out.mkdir(exist_ok=True)
rows=list(csv.DictReader(open("dormouse/primary_cages.csv")))
assert len(rows)==len({r["cage"] for r in rows})==32
assert all(int(r["n_missing"])==0 for r in rows)
cells=C.defaultdict(list)
for r in rows:
    cells[r["sex"],r["housing"],r["food"]].append(float(r["mean_observed"]))
assert len(cells)==8
assert all(len(v)==(2 if k[1]=="huddling" else 6) for k,v in cells.items())
def lin_contrast(weights):
    terms=[(w,cells[key]) for key,w in weights.items()]
    est=sum(w*st.mean(x) for w,x in terms)
    vs=[w*w*st.variance(x)/len(x) for w,x in terms]
    v=sum(vs)
    df=v*v/sum(q*q/(len(x)-1) for q,(w,x) in zip(vs,terms))
    se=math.sqrt(v);crit=float(tdist.ppf(.975,df))
    return {"estimate_h_per_week":est,"SE":se,"Welch_df":df,"approx_95_interval_h":[est-crit*se,est+crit*se],"fraction_of_week":est/168,"approx_95_interval_fraction":[(est-crit*se)/168,(est+crit*se)/168],
            "weights":{"|".join(k):w for k,w in weights.items()}}
def weights_sex(s):
    return {(s,"single","IF"):1,(s,"single","AL"):-1,(s,"huddling","IF"):-1,(s,"huddling","AL"):1}
w={**{k:v/2 for k,v in weights_sex("F").items()},**{k:v/2 for k,v in weights_sex("M").items()}}
dormouse={"source":"10.1016/j.isci.2026.116211; data 10.6084/m9.figshare.31429901.v1","cages":32,"individuals":56,"window":"weeks 6-8, 2018-19 only",
"cell_means":{"|".join(k):{"n_cages":len(v),"mean_h":st.mean(v),"sd_h":st.stdev(v)} for k,v in cells.items()},
"female":lin_contrast(weights_sex("F")),"male":lin_contrast(weights_sex("M")),"equal_sex":lin_contrast(w),
"male_minus_female":lin_contrast({**{k:-v for k,v in weights_sex("F").items()},**weights_sex("M")}),
"limits":"Cage-independent sampling approximation, not exact randomization or mixed-model CI; two huddle cages per sex-diet cell; late-window predeclared in preceding analysis, same cohort not independent replication; clustered cage effects and sex contrast uncertain. Torpor proxy from nest temperatures. No causal equivalence claim."}
assert abs(dormouse["male"]["estimate_h_per_week"]-20.116666665875)<1e-9
assert abs(dormouse["female"]["estimate_h_per_week"]+1.6814814797361088)<1e-9
# Song Table 1: each row [torpor n, normothermic n, mean mass change
# mg/g in torpor observations, mean in normothermic observations].
# At 28C food+water control prose N=12 n=24 frequency 33.3%;
# Table 1 n=22, 8 torpor. Keep table primary; do not reconstruct missing IDs.
song_raw={
 "water_available":{"18":{"fed":[14,8,18.6,5.9],"fast":[17,4,-91.9,-105.3]},
                    "28":{"fed":[8,14,28.3,7.4],"fast":[10,11,-58.2,-78.7]}},
 "water_withheld":{"18":{"fed":[14,8,19.1,-14.1],"fast":[18,3,-117.9,-156.7]},
                   "28":{"fed":[8,13,16.3,2.7],"fast":[11,10,-126.3,-143.4]}}
}
def song_cell(r):
    n0,n1,mu0,mu1=r
    return {"torpid_observations":n0,"normothermic_observations":n1,"n_observations":n0+n1,
            "torpid_fraction":n0/(n0+n1),"marginal_mass_change_mg_g":(n0*mu0+n1*mu1)/(n0+n1),
            "conditional_mass_change_torpid":mu0,"conditional_mass_change_normothermic":mu1}
song={}
for hydration,d in song_raw.items():
    v={ta:{food:song_cell(r) for food,r in z.items()} for ta,z in d.items()}
    f={ta:v[ta]["fast"]["torpid_fraction"]-v[ta]["fed"]["torpid_fraction"] for ta in v}
    m={ta:v[ta]["fast"]["marginal_mass_change_mg_g"]-v[ta]["fed"]["marginal_mass_change_mg_g"] for ta in v}
    song[hydration]={"cells":v,"food_withdrawal_torpid_fraction_change_pp":{k:100*x for k,x in f.items()},
                     "warming_attenuation_of_fasting_response_pp":100*(f["18"]-f["28"]),
                     "food_withdrawal_mass_change_mg_g":m,"warming_attenuation_of_fasting_mass_loss_mg_g":m["28"]-m["18"]}
    assert sum(v["18"][x]["n_observations"] for x in ("fed","fast"))==43
v=song["water_available"]["cells"];f18=v["18"]["fast"]["torpid_fraction"]-v["18"]["fed"]["torpid_fraction"]
# Hypothetical bounds if two additional warm-fed observations were missing
# only from Table 1; not evidence that this is why prose differs.
sens=[100*(f18-(v["28"]["fast"]["torpid_fraction"]-(8+k)/24)) for k in range(3)]
song_report={"source":"10.1086/639610; Table 1 p335, Methods pp331-332, Results p333","table_counts":song_raw,"contrasts":song,
"warm_fed_conflict":{"table_n":22,"table_torpid_n":8,"prose_n":24,"prose_percent":33.3,
"hypothetical_extra_two_torpid_0_to_2_interaction_pp":sens,"range_pp":[min(sens),max(sens)]},
"ADMR_conditional_by_realized_torpor":{"18":{"torpor":3.15,"normothermic":3.80,"relative_reduction":1-3.15/3.80},"28":{"torpor":2.26,"normothermic":2.46,"relative_reduction":1-2.26/2.46}},
"limits":"12 adult males, repeated 24h treatments; counts in Table 1 are measurements and torpor is snapshot at 0900, not occurrence per whole day or torpor duration. Original frequency averaged by animal; trial-weighted proportions here. No covariance, no binomial p values or CI; cannot pool with dormouse time fraction. Conditional mass and ADMR by realized torpor are not causal. Water-withheld fed group had moist food; dry-food no consumption condition excluded. Table text transcribed; PDF screenshot failed with cache miss. Author-provided university PDF."}
# Schubert et al. Table 1, id/group/days scored/n bouts/mean duration min.
mice=[(3,"L",28,0,None),(8,"L",29,8,416.5),(12,"L",16,0,None),(18,"L",29,29,228.9),(22,"L",29,0,None),
      (6,"H",29,13,323.7),(7,"H",29,2,282.5),(11,"H",19,3,416.7),(17,"H",29,10,340.5),
      (2,"N",21,0,None),(4,"N",20,13,188.9),(9,"N",20,0,None),(10,"N",24,5,191.2),(16,"N",19,0,None),(21,"N",19,0,None)]
assert len({r[0] for r in mice})==15
def mouse_group(group):
    r=[x for x in mice if x[1]==group];users=[x for x in r if x[3]]
    fractions=[n*(dur or 0)/(days*1440) for _,_,days,n,dur in r]
    conditional=[n*dur/(days*1440) for _,_,days,n,dur in users]
    n=len(r)
    assert abs(st.mean(fractions)-len(users)/n*st.mean(conditional))<1e-12
    return {"n":n,"any_torpor":len(users),"total_bouts":sum(x[3] for x in r),"mean_days_scored":st.mean(x[2] for x in r),"mean_individual_torpor_fraction":st.mean(fractions),"user_mean_torpor_fraction":st.mean(conditional),"per_mouse_fraction":fractions,
            "mean_bout_minutes_users":st.mean(x[4] for x in users)}
G={g:mouse_group(g) for g in "LHN"}
assert [(G[g]["any_torpor"],G[g]["n"]) for g in "LHN"]==[(2,5),(4,4),(2,6)]
assert abs(G["L"]["mean_bout_minutes_users"]-322.7)<1e-9 and abs(G["H"]["mean_bout_minutes_users"]-340.85)<1e-9
h,n=G["H"],G["N"];ph=h["any_torpor"]/h["n"];pn=n["any_torpor"]/n["n"]
y,z=h["user_mean_torpor_fraction"],n["user_mean_torpor_fraction"]
occ=(ph-pn)*(y+z)/2;dur=(y-z)*(ph+pn)/2
delta=h["mean_individual_torpor_fraction"]-n["mean_individual_torpor_fraction"]
assert abs(delta-occ-dur)<1e-12
loo=[]
for g in ("H","N"):
    other=n if g=="H" else h
    f=G[g]["per_mouse_fraction"]
    for i in range(len(f)):
        mm=st.mean(f[:i]+f[i+1:])
        loo.append(mm-other["mean_individual_torpor_fraction"] if g=="H" else other["mean_individual_torpor_fraction"]-mm)
fisher=fisher_exact([[4,0],[2,4]],alternative="two-sided")
# Worst-case allocation of nine excluded mice among three treatment groups.
# Unknown number and torpor status; only a mathematical sensitivity for ever
# torpor, assuming all 9 belonged to the three assigned groups.
bounds=[]
for H in range(10):
    for N in range(10-H):
        bounds.extend([(4)/(4+H)-(2+N)/(6+N),(4+H)/(4+H)-2/(6+N)])
mouse_report={"source":"10.1098/rsbl.2009.0569 Table 1, PMC2817250","source_rows":mice,"groups":G,
"high_vs_pair_fed_no_cost":{"incidence_RD_pp":100*(ph-pn),"incidence_Fisher_two_sided_descriptive":float(fisher.pvalue),
"fraction_difference_pp":100*delta,"fraction_ratio":h["mean_individual_torpor_fraction"]/n["mean_individual_torpor_fraction"],
"occurrence_component_pp":100*occ,"conditional_time_component_pp":100*dur,
"loo_fraction_difference_pp":[100*min(loo),100*max(loo)],
"hypothetical_unknown_9_excluded_incidence_RD_pp":[100*min(bounds),100*max(bounds)]},
"limits":"15 analyzed of 24 trained; assignment of excluded animals and missing outcomes unknown. Authors pair-fed no-cost animals previous-day intake of high-cost mice; food timing, access pattern, wheel availability and scored days differ, pairing IDs unavailable, not a 2x2 food-by-cost interaction. Fisher on analyzed independent mice assumes no pairing, unequal observation lengths; descriptive only. Approximate time fractions use counts times rounded mean bout duration / observed days, not reconstructed raw telemetry. High-low cost contrast also changes actual intake; cannot attribute to work alone. No comparison of metabolic energy from time."}
# Mechanism screen, not comprehensive literature review. Only factorial food
# shortage x SAME alternative mechanism, harmonized unconditional time
# fraction and valid independent study variance are pool-eligible.
screen=[
 ["Charlanne 2026","10.1016/j.isci.2026.116211","Eliomys quercinus","food x huddling","YES","time fraction","one study; cage-level approximation","PILOT_PRIMARY"],
 ["Song & Geiser 1997","10.1086/639610","Sminthopsis macroura","food x ambient temperature x water","YES_DIFFERENT_MODIFIER","0900 torpor state, mass, ADMR","repeated-measure covariance unavailable","SEPARATE_ESTIMAND"],
 ["Schubert et al 2010","10.1098/rsbl.2009.0569","Mus musculus","foraging cost and pair-fed control","NO","time fraction, ever torpor","not full factorial, attrition","MECHANISM_CONTRAST"],
 ["Eto et al 2014","10.1016/j.physbeh.2014.04.051","Apodemus speciosus","cage mate number","NO","torpor frequency/depth","abstract only; food independent factor not established","DIRECTION_COUNTEREXAMPLE"],
 ["Nowack & Geiser 2016","10.1242/jeb.128926","Petaurus breviceps","food restriction in two social groups","NO","bout length, depth","composition not independently assigned","MECHANISM_CONTEXT"],
 ["Matheson et al 2010","10.1242/jeb.040188","Myotis lucifugus","meal size x temperature","YES_DIFFERENT_MODIFIER","entry timing, metabolic rate","means/covariance not extracted","ACQUIRE_PRIMARY"],
 ["Wolff & Bateman 1978","10.2307/1380135","Perognathus flavus","food ration x temperature","CANDIDATE","time in torpor","abstract only; design/covariance unverified","ACQUIRE_PRIMARY"],
 ["Siutz & Millesi 2017","10.1007/s00360-017-1093-6","Cricetus cricetus","access to food stores","NO","torpor incidence and duration","store access changes supply itself","SEPARATE_MAIN_EFFECT"],
 ["Siutz et al 2017","10.1371/journal.pone.0185913","Cricetus cricetus","food composition","NO","unconditional duration","energy and composition jointly change","SEPARATE_MAIN_EFFECT"],
 ["Munn et al 2010","10.1007/s00114-010-0670-2","Sminthopsis crassicaudata","food unpredictability","NO","torpor frequency and duration","erratum for ration; no table extraction","SEPARATE_MAIN_EFFECT"],
 ["Genin & Perret 2003","PMID:12941640","Microcebus murinus","photoperiod x food restriction","YES_DIFFERENT_MODIFIER","torpor frequency/duration","sequential feeding; covariance unavailable","ACQUIRE_PRIMARY"]
]
report={"scope":"Exploratory, non-systematic targeted screening and harmonized within-study descriptive contrasts. No pooled effect, no publication-bias test, no meta-regression. One direct food-by-huddling time-fraction study only. Different thermal and acquisition-cost manipulations support hypotheses, not interchangeable causal effects.",
"dormouse":dormouse,"dunnart":song_report,"mouse":mouse_report,
"gate":{"primary_eligible_studies":1,"minimum_independent_studies_for_planned_exploratory_pool":3,"pass":False,"reason":"Same food-shortage x huddling factorial and compatible all-animal observation-time metric with variance unavailable in >=3 independent studies. Cross-modifier pooling unjustified."},
"screen_columns":["study","doi","species","design","factorial","endpoint","limitation","status"],"screen":screen}
(out/"receipt.json").write_text(json.dumps(report,indent=2,allow_nan=False))
with (out/"screen.csv").open("w",newline="") as f:
    w=csv.writer(f);w.writerow(report["screen_columns"]);w.writerows(screen)
print("RECEIPT "+json.dumps(report,allow_nan=False))
