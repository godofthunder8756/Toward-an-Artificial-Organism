"""Erratum E1: the single permitted post-discovery revision (decoupled_sticky) on the engineering seeds. Exploratory; no freeze."""
import sys, json, time
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))))
from concurrent.futures import ProcessPoolExecutor
from embodied_predictive_field_v2 import organism_v2 as o2
from embodied_predictive_field_v2.runner import KNOWN_FAMILIES, ENG_SEEDS, provenance
jobs=[(f,'decoupled_sticky',s) for f in KNOWN_FAMILIES for s in ENG_SEEDS]
def run(j):
    r=o2.run_trial(*j); r['arm']='decoupled_sticky'; r['lever']=None; return r
t0=time.time()
with ProcessPoolExecutor(4) as ex: res=list(ex.map(run,jobs))
out=__import__('os').path.join(sys.path[0],'embodied_predictive_field_results_v2')+'/engineering_erratum_E1/raw_trials.json'
import os; os.makedirs(os.path.dirname(out),exist_ok=True)
json.dump({'phase':'engineering_erratum_E1','seeds':ENG_SEEDS,'provenance':provenance(),'wall_s':time.time()-t0,'trials':res},open(out,'w'),indent=1,sort_keys=True)
for f in KNOWN_FAMILIES:
    rs=[r for r in res if r['family']==f]
    print(f[:2], sum(r['passed'] for r in rs),'/',len(rs), 'Pi med', sorted(round(r['final_Pi_good'],2) for r in rs)[4])
print('wall',time.time()-t0)
