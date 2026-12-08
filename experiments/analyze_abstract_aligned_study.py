"""Analyze abstract-aligned raw runs and regenerate figures/statistics."""
from __future__ import annotations
import argparse,csv,json,math
from collections import defaultdict
from pathlib import Path
from statistics import median
import numpy as np
from scipy.stats import wilcoxon
from vp8sbse.data import revision_key
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

LABELS={'random_search':'Random Search','coverage_greedy':'Coverage-greedy','nsga2':'Standard NSGA-II',
 'matched_random_seed_nsga2':'Random-seeded NSGA-II','llm_seed_nsga2':'LLM-seeded NSGA-II',
 'interactive_llm_nsga2':'Interactive LLM-seeded NSGA-II'}
COLORS={'random_search':'#66798A','coverage_greedy':'#D19B2C','nsga2':'#245E9B',
 'matched_random_seed_nsga2':'#A66B21','llm_seed_nsga2':'#00877D','interactive_llm_nsga2':'#C2524E'}
MAXIMIZE={'hypervolume','target_recall','target_severity_recall','target_coverage','preference_satisfaction'}
METRICS=['hypervolume','igd','target_recall','target_severity_recall','target_coverage','target_cost_fraction','preference_satisfaction']

def load_runs(paths):
 runs=[]
 for root in paths:
  for f in sorted((Path(root)/'runs').glob('*.json')):
   d=json.loads(f.read_text(encoding='utf8')); d['_file']=f.name; runs.append(d)
 return runs

def objectives(point,has_regressions,scale):
 if has_regressions:
  det=point.get('detection_score')
  if det is None:return None
  return (1-float(det),1-float(point['coverage']),float(point['cost'])/scale)
 return (1-float(point['coverage']),float(point['cost'])/scale)

def nondominated(points):
 if not points:return []
 pts=np.unique(np.asarray(points,dtype=float),axis=0)
 # Sorting and maintaining the skyline avoids the quadratic Python scan over
 # all pooled points (the main study has well over 100k archive points).
 pts=pts[np.lexsort(tuple(pts[:,j] for j in reversed(range(pts.shape[1]))))]
 if pts.shape[1]==2:
  out=[];best_y=float('inf')
  for p in pts:
   if p[1]<best_y:
    out.append(p);best_y=p[1]
  return [tuple(map(float,p)) for p in out]
 skyline=[]
 for p in pts:
  if skyline:
   a=np.asarray(skyline)
   if np.any(np.all(a<=p,axis=1)):continue
   skyline=[q for q in skyline if not np.all(p<=q)]
  skyline.append(p)
 return [tuple(map(float,p)) for p in skyline]

def hv(points,ref=1.01):
 if not points:return 0.0
 dim=len(points[0]); pts=nondominated([p for p in points if all(0<=x<ref for x in p)])
 if not pts:return 0.0
 if dim==1:return max(0.0,ref-min(p[0] for p in pts))
 if dim==2:
  # Exact 2-D sweep: x ascends while the nondominated y coordinate descends.
  ordered=sorted(pts,key=lambda p:p[0]);area=0.0
  for i,p in enumerate(ordered):
   nxt=ordered[i+1][0] if i+1<len(ordered) else ref
   area+=(nxt-p[0])*(ref-p[1])
  return area
 # Exact 3-D sweep, updating the active 2-D skyline at each x coordinate.
 ordered=sorted(pts,key=lambda p:p[0]);active=[];volume=0.0;i=0
 while i<len(ordered):
  x=ordered[i][0]
  while i<len(ordered) and ordered[i][0]==x:
   active.append((ordered[i][1],ordered[i][2]));i+=1
  next_x=ordered[i][0] if i<len(ordered) else ref
  if next_x>x and active:volume+=(next_x-x)*hv(active,ref)
 return volume

def dist(a,b):return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))
def igd(front,reference):
 if not front or not reference:return None
 # Vectorized nearest-neighbour distances; Python's nested loops made analysis
 # unnecessarily slow for thousands of run fronts.
 a=np.asarray(front,dtype=float);b=np.asarray(reference,dtype=float)
 total=0.0
 for start in range(0,len(b),512):
  block=b[start:start+512]
  d=np.sqrt(np.sum((block[:,None,:]-a[None,:,:])**2,axis=2))
  total+=float(np.min(d,axis=1).sum())
 return total/len(b)

def front_vectors(front,has_reg,scale):
 return [v for p in front if (v:=objectives(p,has_reg,scale)) is not None]

def mean_preference(front,cap):
 feasible=[p for p in front if float(p['cost'])<=cap]
 if not feasible:return 0.0
 return max(.5*float(p['coverage'])+.5*max(0.,1-float(p['cost'])/cap) for p in feasible)

def bootstrap_median_ci(values,seed=1977,n_boot=2000):
 if not values:return (None,None)
 arr=np.asarray(values,dtype=float);rng=np.random.default_rng(seed)
 sims=np.median(arr[rng.integers(0,len(arr),size=(n_boot,len(arr)))],axis=1)
 return float(np.quantile(sims,.025)),float(np.quantile(sims,.975))

def a12_better(x,y,metric):
 if metric in ('igd','target_cost_fraction'):x=[-v for v in x];y=[-v for v in y]
 return sum((a>b)+.5*(a==b) for a in x for b in y)/(len(x)*len(y)) if x and y else None

def holm(rows,group_fields=('threshold','metric')):
 groups=defaultdict(list)
 for row in rows:
  if row.get('p_value') is not None:groups[tuple(row.get(k) for k in group_fields)].append(row)
 for group in groups.values():
  ordered=sorted(group,key=lambda r:r['p_value']);adj=0.0;m=len(ordered)
  for i,row in enumerate(ordered):
   adj=max(adj,min(1.0,(m-i)*row['p_value']));row['p_holm']=adj
 return rows

def csv_write(path,rows):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 if not rows:return
 with path.open('w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),extrasaction='ignore');w.writeheader();w.writerows(rows)

def build_metrics(runs):
 groups=defaultdict(list)
 for r in runs:groups[(r['instance'],float(r['threshold']))].append(r)
 # One pooled non-dominated reference front per target and threshold for IGD.
 refs={}
 for key,grp in groups.items():
  hasreg=bool(grp[0]['training_regressions']);scale=float(grp[0]['training_full_cost'])
  points=[v for r in grp for v in front_vectors(r['front'],hasreg,scale)]
  refs[key]=nondominated(points)
 metrics=[]
 for (instance,threshold),grp in groups.items():
  hasreg=bool(grp[0]['training_regressions']);scale=float(grp[0]['training_full_cost'])
  cap=float(grp[0]['fixed_preference_profile']['max_cost'])
  for r in grp:
   vec=front_vectors(r['front'],hasreg,scale)
   selected=r['selected_heldout']
   row={'instance':instance,'training_pair':r['training_pair'],'threshold':threshold,'method':r['method'],'seed':int(r['seed']),
    'budget':int(r['budget']),'evaluations':int(r['evaluations']),'search_seconds':float(r['search_seconds']),
    'training_regressions':int(r['training_regressions']),'heldout_regressions':int(r['heldout_regressions']),
    'hypervolume':hv(vec),'igd':igd(vec,refs[(instance,threshold)]),'front_size':len(vec),
    'target_recall':selected.get('recall'),'target_severity_recall':selected.get('severity_recall'),
    'target_coverage':float(selected['coverage']),'target_cost_fraction':float(selected['cost_fraction']),
    'preference_satisfaction':mean_preference(r['front'],cap),
    'initial_seed_recall':None,'initial_seed_severity_recall':None,'initial_seed_coverage':None,'initial_seed_cost_fraction':None,
    'review_evaluation':r.get('review',{}).get('evaluations') if r.get('review') else None,
    'review_front_size':len(r.get('review',{}).get('front',[])) if r.get('review') else None}
   if r['method'] in ('llm_seed_nsga2','interactive_llm_nsga2'):
    seed=r['initial_llm_seed_heldout'];row.update({'initial_seed_recall':seed.get('recall'),
      'initial_seed_severity_recall':seed.get('severity_recall'),'initial_seed_coverage':seed.get('coverage'),
      'initial_seed_cost_fraction':seed.get('cost_fraction')})
   metrics.append(row)
 return metrics,groups,refs

def comparisons(metrics):
 groups=defaultdict(dict)
 for r in metrics:
  for metric in METRICS:groups[(r['threshold'],metric)][(r['instance'],r['method'],r['seed'])]=r[metric]
 methods=list(LABELS);rows=[]
 # Pair by transition and seed, then test over all transitions. This avoids a
 # separate test for every transition and keeps the 13×30 matched observations.
 for (threshold,metric),runs in sorted(groups.items()):
  for i,a in enumerate(methods):
   for b in methods[i+1:]:
    common=sorted((pair,seed) for (pair,m,seed) in runs if m==a and (pair,b,seed) in runs)
    pairs=[(runs[(pair,a,seed)],runs[(pair,b,seed)]) for pair,seed in common]
    pairs=[(u,v) for u,v in pairs if u is not None and v is not None and math.isfinite(float(u)) and math.isfinite(float(v))]
    if len(pairs)<2:continue
    x=[float(u) for u,v in pairs];y=[float(v) for u,v in pairs]
    diffs=[u-v for u,v in pairs]
    test=wilcoxon(diffs,zero_method='pratt',alternative='two-sided',method='auto') if any(diffs) else None
    lo,hi=bootstrap_median_ci(diffs,seed=sum(map(ord,metric+a+b))+int(threshold*1000))
    rows.append({'scope':'all_transitions','threshold':threshold,'metric':metric,'first':a,'second':b,'n_paired':len(pairs),
     'median_first':median(x),'median_second':median(y),'median_paired_difference':median(diffs),
     'paired_median_ci95_low':lo,'paired_median_ci95_high':hi,'a12_first_better':a12_better(x,y,metric),
     'p_value':float(test.pvalue) if test else 1.0,'p_holm':None})
 return holm(rows)

def write_summaries(metrics,out):
 groups=defaultdict(list)
 for r in metrics:groups[(r['instance'],r['threshold'],r['method'])].append(r)
 transition=[]
 for (pair,t,m),rows in sorted(groups.items(),key=lambda item:(item[0][1],revision_key(item[0][0].split('__')[0]),revision_key(item[0][0].split('__')[1]),item[0][2])):
  row={'instance':pair,'threshold':t,'method':m,'runs':len(rows),'training_regressions':rows[0]['training_regressions'],'heldout_regressions':rows[0]['heldout_regressions']}
  for key in METRICS+['initial_seed_recall','initial_seed_severity_recall','initial_seed_coverage','initial_seed_cost_fraction']:
   vals=[float(r[key]) for r in rows if r.get(key) is not None]
   row[key+'_median']=median(vals) if vals else None
  row['search_seconds_median']=median(float(r['search_seconds']) for r in rows)
  transition.append(row)
 csv_write(out/'transition_summary.csv',transition)
 # Equal transition weighting; recall/severity exclude transitions with no target regressions.
 agg=defaultdict(lambda:defaultdict(list))
 for row in transition:
  for key in METRICS:
   v=row.get(key+'_median')
   if v is not None:agg[(row['threshold'],row['method'])][key].append(float(v))
 method_summary=[]
 for (t,m),values in sorted(agg.items()):
  row={'threshold':t,'method':m,'transitions':len(next(iter(values.values())))}
  for k,v in values.items():row[k+'_median_of_transition_medians']=median(v)
  method_summary.append(row)
 csv_write(out/'method_summary.csv',method_summary)
 return transition,method_summary

def plot_all(runs,metrics,groups,refs,out):
 figdir=out/'figures';figdir.mkdir(parents=True,exist_ok=True)
 # Plot objective trajectories directly. This is a clearer view of the three
 # competing goals and avoids recomputing hypervolume thousands of times.
 thresholds=sorted({float(r['threshold']) for r in metrics});threshold=.05 if .05 in thresholds else thresholds[0]
 grid=list(range(40,601,40)); series=defaultdict(lambda:defaultdict(list))
 for r in runs:
  if float(r['threshold'])!=threshold:continue
  scale=float(r['training_full_cost'])
  hist=r.get('history',[])
  vals=[];best_detection=0.0;best_coverage=0.0;best_cost=1.0
  for step in grid:
   snaps=[h for h in hist if int(h['evaluations'])<=step]
   if snaps:
    front=snaps[-1]['front']
    best_detection=max(best_detection,max((float(p.get('detection_score') or 0.) for p in front),default=0.))
    best_coverage=max(best_coverage,max((float(p['coverage']) for p in front),default=0.))
    best_cost=min(best_cost,min((float(p['cost'])/scale for p in front),default=1.))
   vals.append((best_detection,best_coverage,best_cost))
  series[r['method']][r['instance']].append(vals)
 fig,axs=plt.subplots(1,3,figsize=(14,4.8),layout='constrained')
 specs=[(0,'Detection score (larger is better)','Detection convergence'),(1,'Feature-pair coverage (larger is better)','Coverage convergence'),(2,'Suite cost / full-suite cost (smaller is better)','Cost convergence')]
 curve=[]
 for m,by_pair in series.items():
  pair_curves=[np.median(np.asarray(curves),axis=0) for curves in by_pair.values()]
  med=np.median(np.asarray(pair_curves),axis=0)
  for j,(col,ylabel,title) in enumerate(specs):
   axs[j].plot(grid,med[:,col],marker='o',label=LABELS.get(m,m),color=COLORS.get(m))
   for step,val in zip(grid,med[:,col]):curve.append({'method':m,'objective':title,'evaluations':step,'median_transition_value':float(val)})
 for j,(_,ylabel,title) in enumerate(specs):
  axs[j].set(xlabel='Objective evaluations',ylabel=ylabel,title=title);axs[j].grid(alpha=.25)
 axs[0].legend(frameon=False,fontsize=8)
 fig.savefig(figdir/'objective_convergence.png',dpi=180);plt.close(fig)

 # Held-out outcome distributions; each datapoint is one run on one target transition with regressions.
 primary=[r for r in metrics if float(r['threshold'])==threshold]
 methods=[m for m in LABELS if any(r['method']==m for r in primary)]
 fig,axs=plt.subplots(2,2,figsize=(13,8),layout='constrained')
 chart=[('target_recall','Held-out regression recall',True),('target_severity_recall','Held-out severity recall',True),
        ('target_coverage','Held-out feature-pair coverage',False),('target_cost_fraction','Held-out cost / full-suite cost',False)]
 for ax,(field,title,needsreg) in zip(axs.ravel(),chart):
  vals=[];labs=[]
  for m in methods:
   x=[float(r[field]) for r in primary if r['method']==m and r.get(field) is not None and (not needsreg or r['heldout_regressions']>0)]
   if x:vals.append(x);labs.append(LABELS[m])
  if vals:ax.boxplot(vals,tick_labels=labs,showfliers=False,showmeans=True);ax.tick_params(axis='x',labelrotation=28)
  ax.set_title(title);ax.grid(axis='y',alpha=.2)
 fig.suptitle(f'Held-out suite outcomes at the {threshold*100:g}% regression threshold',fontweight='bold')
 fig.savefig(figdir/'heldout_metric_distributions.png',dpi=180);plt.close(fig)

 # Transition medians so the reader can see where performance varied.
 summ=[]
 for r in primary:
  if r['method'] in ('nsga2','llm_seed_nsga2','interactive_llm_nsga2'):
   summ.append(r)
 pairs=sorted({r['instance'] for r in summ},key=lambda pair:(revision_key(pair.split('__')[0]),revision_key(pair.split('__')[1])));fig,axs=plt.subplots(2,1,figsize=(13,8),sharex=True,layout='constrained')
 for ax,field,title in [(axs[0],'target_recall','Held-out regression recall'),(axs[1],'target_cost_fraction','Held-out cost fraction')]:
  for m in ('nsga2','llm_seed_nsga2','interactive_llm_nsga2'):
   ys=[]
   for pair in pairs:
    vals=[float(r[field]) for r in summ if r['instance']==pair and r['method']==m and r.get(field) is not None and (field!='target_recall' or r['heldout_regressions']>0)]
    ys.append(median(vals) if vals else np.nan)
   ax.plot(range(len(pairs)),ys,marker='o',label=LABELS[m],color=COLORS[m])
  ax.set_ylabel(title);ax.grid(axis='y',alpha=.25)
 axs[0].legend(frameon=False,ncol=3);axs[-1].set_xticks(range(len(pairs)),[p.replace('v','').replace('__',' → ') for p in pairs],rotation=35,ha='right')
 fig.savefig(figdir/'transition_case_comparison.png',dpi=180);plt.close(fig)

 # One saved run illustrates the midpoint review and post-review continuation.
 candidates=[r for r in runs if r['method']=='interactive_llm_nsga2' and r['instance']=='v1.3.0__v1.4.0' and float(r['threshold'])==threshold and int(r['seed'])==101]
 if candidates:
  r=candidates[0];cap=float(r['fixed_preference_profile']['max_cost']);scale=float(r['training_full_cost'])
  review=r.get('review');fig,ax=plt.subplots(figsize=(8.5,5.7),layout='constrained')
  for points,label,color,marker in [(review.get('front',[]) if review else [],'Front at review checkpoint', '#2463A6','o'),
      (r['front'],'Final front after continuation','#00877D','x')]:
   xs=[float(p['coverage']) for p in points];ys=[float(p['cost'])/scale for p in points]
   ax.scatter(xs,ys,s=30,alpha=.55,label=label,color=color,marker=marker)
  chosen=r['selected_suite'];ax.scatter([chosen['coverage']],[chosen['cost']/scale],s=160,marker='*',color='#C2524E',label='Selected under preference')
  ax.axhline(cap/scale,color='#D19B2C',linestyle='--',label='10% training cost limit')
  ax.set(xlabel='Feature-pair coverage',ylabel='Suite cost / full training-suite cost',title='Interactive NSGA-II before and after the midpoint preference')
  ax.grid(alpha=.25);ax.legend(frameon=False);fig.savefig(figdir/'midpoint_preference_example.png',dpi=180);plt.close(fig)

 # Convergence table uses exact stored archive snapshots.
 csv_write(out/'convergence_summary.csv',curve)

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--input',action='append',required=True,help='Study output root, repeat for main and sensitivity');ap.add_argument('--output',default='results/abstract_aligned_study/analysis');args=ap.parse_args()
 out=Path(args.output);out.mkdir(parents=True,exist_ok=True);print('Loading raw run histories...',flush=True);runs=load_runs(args.input)
 if not runs:raise SystemExit('No aligned raw run files were found')
 print(f'Loaded {len(runs)} runs; computing per-run metrics...',flush=True);metrics,groups,refs=build_metrics(runs)
 print('Computing paired statistics...',flush=True);comps=comparisons(metrics)
 csv_write(out/'run_metrics.csv',metrics);csv_write(out/'comparisons.csv',comps)
 print('Writing summaries and charts...',flush=True);transition,method=write_summaries(metrics,out);plot_all(runs,metrics,groups,refs,out)
 summary={'raw_run_count':len(runs),'transition_threshold_groups':len(groups),'methods':sorted({r['method'] for r in runs}),
  'thresholds':sorted({float(r['threshold']) for r in runs}),'targets':sorted({r['instance'] for r in runs}),
  'statistical_test':'paired two-sided Wilcoxon signed-rank over matching run seeds; paired median-difference bootstrap CI; Vargha-Delaney A12; Holm adjustment within threshold x metric families',
  'hypervolume':'exact 3D (or 2D for training transitions with no qualifying regressions), cost normalized by eligible full-suite cost, fixed reference point 1.01 in each minimization dimension',
  'interpretation':'transition medians are summarized with equal weight; related release transitions are not treated as independent projects',
  'output_dir':str(out)}
 (out/'analysis_manifest.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
 print(json.dumps(summary,indent=2))
 for row in method:
  if row['threshold']==.05:print('5% summary',row)
if __name__=='__main__':main()

