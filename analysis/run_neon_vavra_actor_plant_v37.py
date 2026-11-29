"""V37: actor-weight and within-actor plant allocation decomposition.
All observed counts, no latent allocation imputation; one annual cycle."""
from collections import defaultdict,Counter
from fractions import Fraction as F
from itertools import product
import json,pathlib
from analysis.neon_vavra_actor_seasonal_split_v5 import read,calendar_map,num

MONTHS=(10,12,1,4)
PLANTS=("ACSA","LON","TSCA")
ACTORS=("Peromyscus spp.","Tamias striatus","Tamiasciurus hudsonicus")
EXPECTED={10:[37,42,6],12:[35,46,10],1:[6,9,3],4:[54,11,0]}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def totals(rows,months):
    return {g:[sum(r["count"] for r in rows if r["month"]==months and r["actor"]==g and r["plant"]==p) for p in PLANTS] for g in ACTORS}
def dec(a,b):
    M0=sum(map(sum,a.values()));M1=sum(map(sum,b.values()))
    require(M0>0 and M1>0,"no recorded interactions")
    active=[g for g in ACTORS if sum(a[g])+sum(b[g])>0]
    w0={g:F(sum(a[g]),M0) for g in active};w1={g:F(sum(b[g]),M1) for g in active}
    pp=[{g:([F(x,sum(z[g])) for x in z[g]] if sum(z[g]) else None) for g in active} for z in (a,b)]
    unknown=[(j,g) for j in range(2) for g in active if pp[j][g] is None]
    P0=[F(sum(a[g][i] for g in ACTORS),M0) for i in range(3)]
    P1=[F(sum(b[g][i] for g in ACTORS),M1) for i in range(3)]
    corners=[]
    for v in product(range(3),repeat=len(unknown)):
        q=[dict(x) for x in pp]
        for (j,g),i in zip(unknown,v):q[j][g]=[F(int(k==i)) for k in range(3)]
        C=[sum((w1[g]-w0[g])*(q[0][g][i]+q[1][g][i])/2 for g in active) for i in range(3)]
        B=[sum((w0[g]+w1[g])*(q[1][g][i]-q[0][g][i])/2 for g in active) for i in range(3)]
        require(all(C[i]+B[i]==P1[i]-P0[i] for i in range(3)) and sum(C)==sum(B)==0,"decomposition identity")
        corners.append((C,B))
    def bounds(x):return [float(min(x)),float(max(x))]
    out=[]
    for i,p in enumerate(PLANTS):
        I=F(M1-M0)*(P0[i]+P1[i])/2;A=F(M0+M1,2)
        c=[q[0][i] for q in corners];within=[q[1][i] for q in corners]
        # Dominance in absolute contributions is identified by checking the
        # 1-D interval and any interior zero of either term. C+B is fixed.
        delta=P1[i]-P0[i];lo,hi=min(c),max(c)
        # |C| > |delta-C| iff delta*(2*C-delta)>0.
        dd=[delta*(2*lo-delta),delta*(2*hi-delta)]
        dom="actor_weight" if min(dd)>0 else "within_actor" if max(dd)<0 else "unresolved_or_equal"
        out.append({"plant":p,"count0":sum(a[g][i] for g in ACTORS),"count1":sum(b[g][i] for g in ACTORS),
          "share0":float(P0[i]),"share1":float(P1[i]),"delta_share":float(delta),
          "actor_weight_share_component":bounds(c),"within_actor_share_component":bounds(within),
          "intensity_count_component":float(I),"actor_weight_count_component":bounds([A*x for x in c]),
          "within_actor_count_component":bounds([A*x for x in within]),
          "absolute_share_component_dominance":dom})
        require(all(I+A*(x+y)==out[-1]["count1"]-out[-1]["count0"] for x,y in zip(c,within)),"count identity")
    return {"total0":M0,"total1":M1,"active_actors":active,"unknown_actor_session_simplexes":[list(x) for x in unknown],"n_vertices":len(corners),
      "actor_weights0":{g:float(w0[g]) for g in active},"actor_weights1":{g:float(w1[g]) for g in active},
      "actor_plant_shares0":{g:[float(x) for x in pp[0][g]] if pp[0][g] is not None else None for g in active},
      "actor_plant_shares1":{g:[float(x) for x in pp[1][g]] if pp[1][g] is not None else None for g in active},"plants":out}
def main():
    o={"status":"STOP_SOURCE_OR_SUPPORT","source_doi":"10.6084/m9.figshare.25620519.v2","boundary":"Observed taxon-by-plant handling counts, including in-situ eating. Interaction weights not population abundance; within-taxon allocation not individual plasticity, selection coefficient or natural diet. Finite seed offer, site/individual turnover, depletion and detection may affect proportions. Single forest/annual cycle, no downstream recruitment. Bounds only absent-actor allocation, not sampling intervals."}
    try:
        c,a,t=[read(k) for k in ("camera","actor","tray")];mm,date=calendar_map(c)
        tk={}
        for r in t:
            k=(r["Site"].strip(),mm[r["Collection.date"].strip()],r["Seed"]);n=num(r["Seeds.removed"])
            require(k not in tk and n is not None and 0<=n<=18,"tray duplicate/count")
            tk[k]=n
        sites=sorted({k[0] for k in tk})
        require(len(sites)==14 and set(tk)==set(product(sites,MONTHS,PLANTS)),"complete tray roster")
        ak={}
        for r in a:
            k=(r["Site"].strip(),mm[r["Collection.date"].strip()],r["Seed"],r["Species"]);n=num(r["tot.seeds"])
            require(k not in ak and n is not None,"actor duplicate/count")
            ak[k]=n
        require(set(ak)==set(product(sites,MONTHS,PLANTS,ACTORS)),"complete actor roster")
        require(all(tk[k]==sum(ak[k+(g,)] for g in ACTORS) for k in tk),"actor/tray count mismatch")
        rows=[{"site":p,"month":m,"plant":s,"actor":g,"count":v} for (p,m,s,g),v in sorted(ak.items())]
        by={m:totals(rows,m) for m in MONTHS}
        require(all([sum(by[m][g][i] for g in ACTORS) for i in range(3)]==EXPECTED[m] for m in MONTHS),"V36 session totals mismatch")
        o.update(source_support={"actor_rows":len(ak),"tray_rows":len(tk),"sites":len(sites),"total_handled":sum(tk.values()),"actor_tray_mismatches":0,"date_support":date},season_actor_plant_counts=by,contrasts=[])
        for m,n in ((10,12),(12,1),(1,4),(12,4)):
            z=dec(by[m],by[n]);z.update(month0=m,month1=n)
            shared=[]
            for g in ACTORS:
                p0={r["site"] for r in rows if r["month"]==m and r["actor"]==g and r["count"]>0}
                p1={r["site"] for r in rows if r["month"]==n and r["actor"]==g and r["count"]>0}
                q=p0&p1;aa=[sum(ak[p,m,k,g] for p in q) for k in PLANTS];bb=[sum(ak[p,n,k,g] for p in q) for k in PLANTS]
                # Descriptive support check, not a reweighted whole-community split.
                shared.append({"actor":g,"active_plots0":len(p0),"active_plots1":len(p1),"common_active_plots":len(q),"counts_on_common_plots0":aa,"counts_on_common_plots1":bb,
                "maple_share_change_common_plots":float(F(bb[0],sum(bb))-F(aa[0],sum(aa))) if q else None,
                "meets_minimum_three_common_plots":len(q)>=3})
            z["same_actor_same_plot_support"]=shared
            o["contrasts"].append(z)
        o["status"]="DESCRIPTIVE_ACTOR_PLANT_ALLOCATION"
    except Exception as e:o["reason"]=type(e).__name__+": "+str(e)[:250]
    p=pathlib.Path("build/neon_vavra_actor_plant_v37.json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2,sort_keys=True)+"\n");print(json.dumps(o,indent=2,sort_keys=True))
if __name__=="__main__":main()
