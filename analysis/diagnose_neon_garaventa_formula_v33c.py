"""V33c: verify literal Excel formula references; no preferred table choice.
Accept an uncached duplicate only if its formula is an exact direct reference
to the corresponding numeric source cell. Otherwise preserve STOP.
"""
import io,re,json,pathlib,hashlib
import openpyxl
from openpyxl.utils import get_column_letter
from analysis.audit_neon_garaventa_source_v32 import get
from analysis.diagnose_neon_garaventa_timing_v32b import SHA
from analysis.run_neon_garaventa_timing_v33 import calculate,BIRDS,RODENTS,num
def main():
    o={"status":"STOP_SOURCE_OR_SUPPORT","source_sha256":SHA,"effect_opened":False}
    try:
        b,_,_=get()
        if hashlib.sha256(b).hexdigest()!=SHA:raise ValueError("source hash drift")
        raw=openpyxl.load_workbook(io.BytesIO(b),data_only=False)
        values=openpyxl.load_workbook(io.BytesIO(b),data_only=True)
        a=raw["Animal Frequency Visits"];v=values["Animal Frequency Visits"]
        checks=[];unsupported=[];reconstructed=[]
        for ids,copyrows in ((BIRDS,range(26,34)),(RODENTS,range(38,41))):
            for i,j in zip(ids,copyrows):
                for k in range(9):
                    orig=v.cell(i,10+k);copy=v.cell(j,3+k);formula=a.cell(j,3+k).value
                    # Top and bottom rows need not be duplicates: do not
                    # interpret blank cells as copies or evaluate arbitrary formulas.
                    direct=isinstance(formula,str) and formula.replace("$","").upper()==("="+orig.coordinate).upper()
                    same=num(orig.value,True)==num(copy.value,True)
                    item={"upper":orig.coordinate,"lower":copy.coordinate,"upper_record":orig.value,"lower_cached":copy.value,"lower_formula_or_literal":formula,"direct_formula":direct}
                    if same:checks.append(item)
                    elif direct and copy.value is None and orig.value is not None:
                        reconstructed.append(item)
                        copy.value=orig.value
                    else:unsupported.append(item)
        o.update(equal_cells=len(checks),direct_uncached_references=reconstructed,unresolved_cells=unsupported)
        if unsupported:raise ValueError("duplicate table mismatch not explained by exact direct cell references")
        # Only accept the original frozen calculation if all the duplicate
        # differences are provably uncached copies and original totals agree.
        o["result"]=calculate(values)
        o["status"]="FORMULA_RESOLVED_DESCRIPTIVE_MONTH_LABEL_TIMING_ONLY"
        o["effect_opened"]=True
    except Exception as e:o["reason"]=type(e).__name__+": "+str(e)[:300]
    p=pathlib.Path("build/neon_garaventa_formula_v33c.json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2,default=str)+"\n");print(json.dumps(o,indent=2,default=str))
if __name__=="__main__":main()
