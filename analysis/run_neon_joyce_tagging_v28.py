"""V28: literal recorded state comparison, not a causal survival model."""
import argparse,csv,hashlib,io,json,math,zipfile
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean
ZIP_SHA='334a72b18767888ae339504777837f8c04ed53301ae9fa9703c5747ae9702b03'
FILE_SHA='b475eb7c30f1701f05906cb4bd318eeb3cbf47ea6ae06972d4cdd784ffd812e9'
README_SHA='c5eec604c20449c697da6674acd5dd674ea32a9922faf2d4d5bdbf756bb1a7c5'
LOCK='e6f043d362535ba2c34cfd0e3b9445eed170cdfb'
FIELDS=('species','site','trt','quadrat','seed_id')
EXCLUDE={('PSE_MOL','LL','Remnant','LL-P-5','1'),('PSE_MOL','LL','Remnant','LL-R-5','1')}
def req(v,msg):
    if not v:raise ValueError(msg)
def load(path):
    req(hashlib.sha256(Path(path).read_bytes()).hexdigest()==ZIP_SHA,'archive drift')
    with zipfile.ZipFile(path) as z:
        b=z.read('seed_tagging.csv');r=z.read('README.md')
        req(len(b)==60891 and hashlib.sha256(b).hexdigest()==FILE_SHA and hashlib.sha256(r).hexdigest()==README_SHA,'file drift')
    groups=defaultdict(dict)
    rows=list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline='')))
    req(len(rows)==1440,'row count')
    for x in rows:
        k=tuple(x[c] for c in FIELDS);day=int(x['day_of_experiment']);p=x['present'];i=x['intact'];d=None if x['distance_m']=='NA' else float(x['distance_m'])
        req(day not in groups[k] and p in ('0','1','NA') and i in ('0','1','NA') and (d is None or math.isfinite(d) and d>=0),'invalid key/state')
        groups[k][day]=(p,i,d,x['notes'])
    req(len(groups)==281 and EXCLUDE<=set(groups) and sum(len(groups[k]) for k in EXCLUDE)==6,'identity support drift')
    for k in EXCLUDE:del groups[k]
    req(len(groups)==279 and sum(map(len,groups.values()))==1434,'complete cohort drift')
    for k,v in groups.items():
        sp,s,f,q,i=k
        req(q.startswith(s+('-P-' if f=='Restored' else '-R-')),'quadrat/forest conflict')
        expected=[7,14,21] if sp=='QUE_BEN' else ([7,14,22,29,36,42] if s=='JG' else [7,14,21,29,36,43])
        req(sorted(v)==expected,'schedule drift')
    return {k:dict(sorted(v.items())) for k,v in sorted(groups.items())}
def damage(r,notes_only=False):
    if notes_only and r[3]!='NA':return 'unknown'
    return {'0':'damage','1':'intact','NA':'unknown'}[r[1]]
def moved(r,inclusive=False,notes_only=False):
    return r[1]=='1' and r[2] is not None and r[2]>0 and (inclusive or r[0]=='0') and (not notes_only or r[3]=='NA')
def origin(r,notes_only=False):
    return r[:3]==('1','1',0) and (not notes_only or r[3]=='NA')
def bounds(vals):
    return [mean(v=='damage' for v in vals),mean(v!='intact' for v in vals)]
def estimate(cases,key):
    cases=[c for c in cases if c['references']]
    if not cases:return None
    C=[c[key]['case'] for c in cases];R=[c[key]['reference'] for c in cases]
    cb=bounds(C);rb=[mean(bounds(v)[j] for v in R) for j in (0,1)]
    return {'cases':len(cases),'case_counts':dict(Counter(C)),'case_damage_bounds':cb,'reference_damage_bounds':rb,'difference_bounds':[cb[0]-rb[1],cb[1]-rb[0]],'confirmed_damage_difference':cb[0]-rb[0],'mean_references_per_case':mean(map(len,R))}
def analyze(g,inclusive=False,notes_only=False):
    cases=[];allfirst=[];excluded=Counter();refs=set()
    for k,h in g.items():
        ds=list(h); ix=next((i for i,d in enumerate(ds) if moved(h[d],inclusive,notes_only)),None)
        if ix is None:continue
        d=ds[ix];r=h[d];tail=ds[ix+1:];prev=ds[:ix]
        allfirst.append({'key':list(k),'first_day':d,'distance_m':r[2],'previous_damage':any(h[t][1]=='0' for t in prev),'subsequent_visits':len(tail),'next':damage(h[tail[0]],notes_only) if tail else None,'terminal':damage(h[ds[-1]],notes_only),'later_damage':any(damage(h[t],notes_only)=='damage' for t in tail),'later_unknown':any(damage(h[t],notes_only)=='unknown' for t in tail),'damage_then_intact_later':any(damage(h[t],notes_only)=='damage' and any(damage(h[u],notes_only)=='intact' for u in tail if u>t) for t in tail)})
        if any(h[t][1]=='0' for t in prev):excluded['previous_damage']+=1;continue
        if not tail:excluded['no_subsequent_visit']+=1;continue
        ref=[]
        for q,v in g.items():
            if q[:3]!=k[:3] or q==k or d not in v or not origin(v[d],notes_only):continue
            past=[v[t] for t in v if t<d]
            if any(x[1]=='0' or (x[2] is not None and x[2]>0) for x in past):continue
            req(tail[0] in v and ds[-1] in v,'reference visit missing')
            ref.append(q);refs.add(q)
        if not ref:excluded['no_origin_reference']+=1
        case={'key':list(k),'index_day':d,'distance_m':r[2],'next_day':tail[0],'terminal_day':ds[-1],'references':len(ref),'next':{'case':damage(h[tail[0]],notes_only),'reference':[damage(g[q][tail[0]],notes_only) for q in ref]},'terminal':{'case':damage(h[ds[-1]],notes_only),'reference':[damage(g[q][ds[-1]],notes_only) for q in ref]}}
        cases.append(case)
    valid=[c for c in cases if c['references']]
    bysite={s:{'next':estimate([c for c in valid if c['key'][1]==s],'next'),'terminal':estimate([c for c in valid if c['key'][1]==s],'terminal')} for s in ('JG','LL')}
    return {'all_first_intact_displacements':allfirst,'first_displacements_n':len(allfirst),'later_damage_n':sum(c['later_damage'] for c in allfirst),'terminal_states':dict(Counter(c['terminal'] for c in allfirst)),'exclusions':dict(excluded),'matched_cases':len(valid),'unique_reference_seeds':len(refs),'next':estimate(valid,'next'),'terminal':estimate(valid,'terminal'),'by_site':bysite,'cross_site_support':all(sum(c['key'][1]==s for c in valid)>=3 for s in ('JG','LL')),'cases':cases}
def run(p):
    g=load(p); audit=Counter();bycontext=Counter();rev=[]
    for k,v in g.items():
        bycontext['|'.join(k[:3])]+=1
        for d,r in v.items():
            if r[0]=='0' and r[1]=='1' and r[2]==0:audit['absent_intact_distance_zero']+=1
            if r[0]=='1' and r[2] is not None and r[2]>0:audit['present_positive_distance']+=1
        ds=list(v)
        if any(v[t][1]=='0' and any(v[u][1]=='1' for u in ds if u>t) for t in ds):rev.append(list(k))
    return {'status':'DESCRIPTIVE_RECORDED_STATE_ANALYSIS','source_doi':'10.5061/dryad.05qfttfb9','lock_commit':LOCK,'source_sha256':{'archive':ZIP_SHA,'tagging':FILE_SHA,'readme':README_SHA},'support':{'original_rows':1440,'literal_ids':281,'excluded_literal_ids':sorted(map(list,EXCLUDE)),'excluded_rows':6,'complete_histories':len(g),'rows':sum(map(len,g.values())),'context_seed_counts':dict(bycontext),'coding_ambiguities':dict(audit),'histories_code0_then_code1':len(rev),'reversal_keys':rev},'primary':analyze(g),'inclusive_distance_sensitivity':analyze(g,True),'no_notes_sensitivity':analyze(g,False,True),'boundary':'First recorded intact positive-distance displacement; not verified burial, true survival, consumption, identified animal, or a causal comparison. Next/terminal intact codes may conflict with narrative notes; no absorbing mortality. Missing-label bounds, not confidence intervals. Reference reuse, only two purpose-selected sites, staggered species schedules; no season test or independent geographic inference. Original exclosure cohorts not joined.'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=run(a.input);Path(a.out).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n'); print(json.dumps({k:v for k,v in out.items() if k not in ('primary','inclusive_distance_sensitivity','no_notes_sensitivity')},indent=2));
    for k in ('primary','inclusive_distance_sensitivity','no_notes_sensitivity'):
        x=out[k];print(k,json.dumps({z:v for z,v in x.items() if z not in ('cases','all_first_intact_displacements')},indent=2))
