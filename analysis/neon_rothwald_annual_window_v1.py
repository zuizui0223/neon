"""Rothwald annual resource-consumer contrast, exploratory.
DOI 10.1002/ece3.7955, original Figshare 13860167 v2.
Source Fig.3 dates seed rain at July of the year AFTER seed production.
Use only PFs and PFb where measured locally; June-August sessions only.
Literal seed column and mean captures per sampled grid-night; not density.
Same paired crop years for production-year and next-year counts.
"""
import csv, pathlib, collections, statistics as st, datetime as dt, json, math
root=pathlib.Path("input")
out=pathlib.Path("build");out.mkdir(exist_ok=True)
def read(i):
    with (root/f"austria_sheet_{i}.csv").open(encoding="utf8",newline="") as f:return list(csv.reader(f))
night1,night2,nightidx=read(1),read(2),read(3)
assert len(night1)==len(night2)==len(nightidx)==116
assert night1[0]==night2[0]==list("12345")
raw=[read(i) for i in range(6,12)]
assert all(len(r)==115 and all(len(x)==1 for x in r) for r in raw)
season=collections.defaultdict(list);supply=collections.defaultdict(set)
total=[0,0];nnight=0
for i in range(115):
    b,c,j,o,site,y=[r[i][0] for r in raw];b,c,o=float(b),float(c),float(o);y,j=int(y),int(j)
    d=dt.date(y,1,1)+dt.timedelta(days=j-1)
    v=night1[i+1];w=night2[i+1];assert len(v)==len(w)==5
    assert [bool(x) for x in v]==[bool(x) for x in w]
    a=[(int(x),int(z)) for x,z in zip(v,w) if x!=""]
    assert a and all(x>=0 and z>=0 for x,z in a)
    total[0]+=sum(x for x,z in a);total[1]+=sum(z for x,z in a);nnight+=len(a)
    if site not in {"PFs","PFb"}:continue
    supply[site,y-1].add((b,c))
    if d.month in (6,7,8):
        season[site,y].extend(a)
assert nnight==455 and total==[2195,2385],(nnight,total)
assert all(len(s)==1 for s in supply.values()),[(k,v) for k,v in supply.items() if len(v)>1]
def ranks(a):
    return [(sum(x<z for x in a)+(sum(x==z for x in a)-1)/2)/(len(a)-1) for z in a]
def score(s,m):
    a,b=ranks(s),ranks(m)
    return {"spearman":st.correlation(a,b) if len(set(a))>1 and len(set(b))>1 else None,"mean_abs_rank_gap":st.mean(abs(x-y) for x,y in zip(a,b)),
       "high_low":sum(x>=.75 and y<=.25 for x,y in zip(a,b)),"low_high":sum(x<=.25 and y>=.75 for x,y in zip(a,b))}
report={"scope":"exploratory descriptive, single landscape, no p value, no density estimate; same support across offsets; plot-year means of summer recorded captures per grid-night, no gap imputation","night_records":nnight,"total_captures":total,"sites":[]}
export=[]
for site in ["PFs","PFb"]:
    years=sorted(y for s,y in supply if s==site and (site,y) in season and (site,y+1) in season)
    info={"site":site,"n":len(years),"years":years,"status":"GO" if len(years)>=5 else "INSUFFICIENT_SUPPORT","contrasts":[]}
    report["sites"].append(info)
    if len(years)<5:continue
    for y in years:
        (b,c),=supply[site,y]
        same,nexty=season[site,y],season[site,y+1]
        export.append([site,y,b,c,len(same),len(nexty),st.mean(x for x,z in same),st.mean(x for x,z in nexty),st.mean(z for x,z in same),st.mean(z for x,z in nexty)])
    for resource in ["beech","beech_plus_conifers"]:
        s=[next(iter(supply[site,y]))[0] if resource=="beech" else sum(next(iter(supply[site,y])) ) for y in years]
        for consumer in ["combined","Myodes","Apodemus"]:
            measures=[]
            for off in [0,1]:
                vals=[st.mean(x+z if consumer=="combined" else x if consumer=="Myodes" else z for x,z in season[site,y+off]) for y in years]
                measures.append(score(s,vals))
            info["contrasts"].append({"resource":resource,"consumer":consumer,"same_production_year":measures[0],"next_year":measures[1]})
with (out/"rothwald_annual.csv").open("w",newline="") as f:
    w=csv.writer(f);w.writerow(["site","crop_year","beech_seed","conifer_seed","sampled_nights_same","sampled_nights_next","myodes_same","myodes_next","apodemus_same","apodemus_next"]);w.writerows(export)
(out/"receipt.json").write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
