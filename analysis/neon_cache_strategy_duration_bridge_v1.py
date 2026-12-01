"""Cache strategy and reported residence-time bridge.
Exploratory source-table reanalysis; distinct endpoints, no pooled meta-effect.
White 2008 thesis Appendix 5 (same study series White & Geluso 2012).
Tamura 2001 Table 1, Fig 2. Haugaasen 2010 Tables 1/2; Persson 2010 Tables 1/2.
Source counts transcribed from web-accessible text. PDF screenshot attempts failed;
no claim of independent visual validation. Adult, observed harvest/cache trials only.
"""
import csv, json, math, statistics as st, pathlib, collections
out=pathlib.Path("build");out.mkdir(exist_ok=True)
# tray, sex, % gathered, strategy, number scatter caches, trips to larder.
# Exclude subadults, unidentified individuals, non-harvesting/no identified cache trials.
groups={
"summer2006":[(2,"F",93,"both",2,3),(5,"F",91,"S",4,0),(9,"F",93,"both",1,6),(11,"M",91,"S",4,0),(12,"M",36,"S",1,0),(27,"F",86,"S",6,0),(28,"M",67,"S",1,0),(30,"F",91,"S",4,0),(33,"M",100,"S",6,0),(35,"F",23,"S",2,0),(36,"F",91,"both",4,4),(38,"M",100,"S",4,0),(40,"F",89,"S",2,0),(52,"M",83,"S",5,0),(54,"F",100,"S",5,0),(57,"F",100,"S",7,0),(58,"M",46,"S",2,0),(60,"M",94,"S",5,0),(61,"M",92,"S",10,0),(62,"M",99,"S",3,0),(64,"M",97,"S",5,0)],
"summer2007":[(1,"F",98,"S",5,0),(2,"M",96,"S",3,0),(3,"M",96,"S",6,0),(5,"F",99,"both",1,4),(6,"M",98,"S",6,0),(14,"F",100,"S",4,0),(16,"M",26,"S",1,0),(17,"F",97,"S",5,0),(18,"F",17,"S",1,0),(19,"M",98,"S",5,0),(22,"M",98,"S",6,0),(23,"F",99,"S",3,0),(26,"M",99,"S",5,0),(27,"M",69,"S",6,0),(39,"F",97,"S",1,0),(40,"M",42,"S",1,0),(42,"F",72,"S",5,0),(43,"M",87,"S",5,0)],
"winter2007":[(2,"F",99,"L",0,5),(4,"F",59,"L",0,4),(5,"F",97,"L",0,5),(6,"M",94,"L",0,5),(8,"F",99,"L",0,6),(9,"F",100,"both",3,1),(13,"M",12,"L",0,1),(14,"F",99,"L",0,6)],
"winter2008":[(3,"M",100,"L",0,6),(4,"F",100,"L",0,6),(6,"M",81,"L",0,4),(10,"F",94,"both",1,3),(16,"F",11,"L",0,2),(22,"F",None,"L",0,4),(23,"M",54,"S",4,0)]
}
def summarize(rows):
 n=len(rows);s=sum(x[3] in ("S","both") for x in rows);l=sum(x[3] in ("L","both") for x in rows)
 g=[x[2] for x in rows if x[2] is not None]
 return {"n":n,"S_only":sum(x[3]=="S" for x in rows),"L_only":sum(x[3]=="L" for x in rows),"both":sum(x[3]=="both" for x in rows),"any_S":s/n,"any_L":l/n,"scatter_cache_count":sum(x[4] for x in rows),"larder_trip_count":sum(x[5] for x in rows),"harvest_known_n":len(g),"mean_harvest_pct":st.mean(g),"harvest_mean_bounds_pct":[sum(g)/n,(sum(g)+100*(n-len(g)))/n]}
for k,rows in groups.items():
 assert len({x[0] for x in rows})==len(rows)
 assert all((x[3]=="S")== (x[4]>0 and x[5]==0) for x in rows)
 assert all((x[3]=="L")== (x[4]==0 and x[5]>0) for x in rows)
 assert all((x[3]=="both")== (x[4]>0 and x[5]>0) for x in rows)
summer=groups["summer2006"]+groups["summer2007"]
winter=groups["winter2007"]+groups["winter2008"]
a,b=summarize(summer),summarize(winter)
assert (a["n"],a["S_only"],a["L_only"],a["both"])==(39,35,0,4)
assert (b["n"],b["S_only"],b["L_only"],b["both"])==(15,1,12,2)
assert a["scatter_cache_count"]+b["scatter_cache_count"]==160
assert a["larder_trip_count"]+b["larder_trip_count"]==75
contrasts=[]
for k,h in [("summer2006","winter2007"),("summer2007","winter2008")]:
 x,y=summarize(groups[k]),summarize(groups[h])
 contrasts.append({"contrast":h+" minus "+k,"any_S_pp":100*(y["any_S"]-x["any_S"]),"any_L_pp":100*(y["any_L"]-x["any_L"]),"harvest_delta_bounds_pp":[y["harvest_mean_bounds_pct"][0]-x["harvest_mean_bounds_pct"][1],y["harvest_mean_bounds_pct"][1]-x["harvest_mean_bounds_pct"][0]]})
white={"source":"https://hdl.handle.net/10415/1146","article":"https://academic.oup.com/jmammal/article-abstract/93/1/149/894983","groups":{k:summarize(v) for k,v in groups.items()},"summer":a,"winter":b,"winter_minus_summer_any_S_pp":100*(b["any_S"]-a["any_S"]),"winter_minus_summer_any_L_pp":100*(b["any_L"]-a["any_L"]),"winter_minus_summer_harvest_bounds_pp":[b["harvest_mean_bounds_pct"][0]-a["harvest_mean_bounds_pct"][1],b["harvest_mean_bounds_pct"][1]-a["harvest_mean_bounds_pct"][0]],"year_pairs":contrasts,"sex_sensitivity":{sex:{"summer":summarize([x for x in summer if x[1]==sex]),"winter":summarize([x for x in winter if x[1]==sex])} for sex in ["F","M"]},"limitations":"Different adults per source, one landscape. Conditional on identified harvesting/caching, not population prevalence. One missing harvest amount bounded [0,100]. Caches/trips are not comparable seed counts. No winter cache life measurements; no within-individual switching claim."}
with (out/"white_adult_trials.csv").open("w",newline="") as f:
 w=csv.writer(f);w.writerow(["cohort","tray","sex","harvest_pct","strategy","scatter_caches","larder_trips"])
 for k,v in groups.items():
  for row in v:w.writerow([k,*row])
# Tamura: conditional handled events, NOT individual-level data; no offered denominator by season.
tamura=[]
for year,fall,wint in [("1996-97",(28,2,20),(0,0,43)),("1999-2000",(13,3,1),(6,14,16))]:
  def p(x):return [100*v/sum(x) for v in x]
  aa,bb=p(fall),p(wint)
  tamura.append({"period":year,"autumn_counts_S_L_eaten":fall,"winter_counts_S_L_eaten":wint,"winter_minus_autumn_pp":[v-u for u,v in zip(aa,bb)]})
# 7 of 28 observed caches surviving to germination; fate of larder unobserved.
japan={"source":"https://dl.ndl.go.jp/view/prepareDownload?itemId=info:ndljp/pid/10775331","seasonal_contrasts":tamura,"initially_scatter_cached_1996":28,"mouse_consumed":20,"squirrel_consumed":1,"germinated":7,"germinated_fraction_among_scatter":7/28,"germinated_fraction_offered":7/95,"larder_fate_unknown":2,"limitations":"Only first period fate tracked; larder fate not tracked; no independent seasonal offered denominators."}
# Descriptive product, NOT a survival integral. Different follow-up and unresolved terminal fates.
# Denominator is offered seeds, not source-specific fraction among handled seeds.
amazon=[]
for name,N,W,D,tw,td,hiddenW,hiddenD,hw,hd in [
 ("Haugaasen_primary_2006",900,637,244,38.7,11.3,38,75,17.4,12.5),
 ("Persson_secondary_2009",450,196,111,99.7,24.1,90,33,36.3,32.7)]:
  p0,p1=D/N,W/N;d0,d1=td,tw
  I0,I1=p0*d0,p1*d1
  enter=(p1-p0)*(d1+d0)/2;duration=(d1-d0)*(p0+p1)/2
  assert abs(enter+duration-(I1-I0))<1e-10
  amazon.append({"source":name,"offered_per_season":N,"initial_burial_counts":{"wet":W,"dry":D},"reported_final_removal_days":{"wet":tw,"dry":td},"burial_fraction_ratio":p1/p0,"reported_duration_ratio":d1/d0,"documented_burial_duration_index":{"wet":I1,"dry":I0,"ratio":I1/I0},"log_ratio_components":{"entry":math.log(p1/p0),"reported_duration":math.log(d1/d0)},"symmetric_difference_contributions":{"entry":enter,"duration":duration},"include_hidden_sensitivity_ratio":(W*tw+hiddenW*hw)/(D*td+hiddenD*hd),"limitations":"Product of published initial frequency and mean reported time until final removal, not measured cache stock or restricted mean survival. Later relocation, censoring and missing fates unresolved; wet/dry follow-up unequal in Persson, Table 2 wet burial outcome count mismatch. No sampling CI, no causal interpretation. Two studies in same landscape, not independent."})
report={"scope":"Separate exploratory evidence of cache allocation and reported duration; no species-wide strategy-duration meta-analysis.","white":white,"tamura":japan,"amazon":amazon,"source_gate":{"Cao2018":"Dryad 10.5061/dryad.4vh37hn 3 spreadsheets, 68.56 KB, not acquired. Paper confirms different year/species responses; larder residence time not reported. Figure screenshots unavailable.","Cha2025":"Public author-linked Figshare share URL returned HTTP 403. No raw data acquired."}}
(out/"receipt.json").write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
