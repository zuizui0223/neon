"""Exploratory aggregate-only reanalysis of Aliyu 2014 thesis Table 3.1.
Same landscape and likely same 2011 study as Aliyu et al 2018; not independent.
Thesis pp.37-43, table p.41; source DOI 10.26021/6806.
Rates transcribed and visually verified; no raw-data inference or pseudo-replication.
"""
import csv, json, math, pathlib
ROWS = [
("core","S1",20.5,40.5,35,4),("core","S2",24,17,55,4),("core","S3",40,22.5,37.5,0),("core","S4",41,31.5,12,15.5),
("edge","S1",19,61.5,19.5,0),("edge","S2",42.5,10.5,47,0),("edge","S3",47,24.5,28.5,0),("edge","S4",34,31,35,0),
("fragment","S1",17.5,70.5,12,0),("fragment","S2",54,24,21.5,.5),("fragment","S3",57,27.5,15.5,0),("fragment","S4",46.5,34,19.5,0)]
DATES={"S1":"2011-08-18/28","S2":"2011-09-05/15","S3":"2011-09-18/28","S4":"2011-10-02/12"}
FIELDS=["predated","missing","hoarded","remaining"]
N=200 # implied by two 100m transects per habitat, 5 quadrats, 4 plots, 5 seeds, four resets
DATA={}
for h,s,*rates in ROWS:
    assert sum(rates)==100 and all((v*N/100).is_integer() for v in map(float,rates))
    DATA[h,s]=dict(zip(FIELDS,rates))
def contrast(a,b):
    """a minus b in percentage points. Independent missing assignments per cohort.
    Hoarded = documented litter cache OR burial; not terminal viability.
    H=1-remaining is recorded processed fraction, NOT movement if in-situ consumption possible.
    """
    p1,m1,k1,u1=(a[f] for f in FIELDS)
    p0,m0,k0,u0=(b[f] for f in FIELDS)
    h1,h0=100-u1,100-u0
    return {"documented_H_pp":h1-h0,"documented_predation_pp":p1-p0,"documented_hoard_pp":k1-k0,
      "predation_bounds_pp":[p1-p0-m0,p1+m1-p0],
      "hoard_bounds_pp":[k1-k0-m0,k1+m1-k0],
      "conditional_hoard_among_processed_pp":100*(k1/h1-k0/h0),
      "conditional_hoard_bounds_pp":[100*(k1/h1-(k0+m0)/h0),100*((k1+m1)/h1-k0/h0)],
      "conditional_hoard_among_known_pct":[100*k1/(k1+p1),100*k0/(k0+p0)]}
def main():
    out=pathlib.Path("build/aliyu");out.mkdir(parents=True,exist_ok=True)
    table={f:sum(int(round(d[f]*N/100)) for d in DATA.values()) for f in FIELDS}
    prose={"predated":886,"missing":823,"hoarded":676,"remaining":15}
    assert sum(table.values())==sum(prose.values())==2400
    assert table=={"predated":886,"missing":790,"hoarded":676,"remaining":48}
    report={"status":"PUBLISHED_AGGREGATES_ONLY_SOURCE_DISCREPANCY","source":"https://doi.org/10.26021/6806","related_raw_doi":"10.5061/dryad.c377tq8","raw_access":"not acquired; direct file requests HTTP 403","scope":"One landscape, no individual actor data, no formal meta-analysis. Table only, no source repair. S2 peak as stated by thesis; monthly phenology cannot resolve S2 vs S3 resource quantity independently.","nominal_n":2400,"implied_n_per_cell":N,"table_implied_counts":table,"prose_counts":prose,"discrepancy_table_minus_prose":{f:table[f]-prose[f] for f in FIELDS},"contrasts":[]}
    for h in ["core","edge","fragment"]:
        for s in ["S1","S3","S4"]:
            report["contrasts"].append({"contrast":f"{h}:S2-{s}",**contrast(DATA[h,"S2"],DATA[h,s])})
    for s in DATES:
        for h in ["core","edge"]:
            report["contrasts"].append({"contrast":f"{s}:{h}-fragment",**contrast(DATA[h,s],DATA["fragment",s])})
    with (out/"printed_rates.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["habitat","period","dates","implied_n",*[x+"_pct" for x in FIELDS]])
        for h,s,*r in ROWS: w.writerow([h,s,DATES[s],N,*r])
    (out/"receipt.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
