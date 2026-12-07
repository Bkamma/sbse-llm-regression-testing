import json
from pathlib import Path
from vp8sbse.experiments import run_batch
from vp8sbse.analysis import _front, hypervolume
from statistics import mean

base = {'data_dir':'../data/VP8','pairs':[['v0.9.1','v0.9.2'],['v1.2.0','v1.3.0']],
        'methods':['nsga2'],'seeds':[1,2,3], 'thresholds':[0.05], 'budget':120}
rows=[]
for population in (10,20,40):
    for mutation in (0.0002,0.0004,0.0008):
        label=f'p{population}_m{mutation}'
        cfg=dict(base, population_size=population, mutation_rate=mutation)
        path=Path('experiments')/f'tune_{label}.json'
        path.write_text(json.dumps(cfg,indent=2),encoding='utf-8')
        out=Path('results/tuning')/label
        print('Running',label,flush=True)
        run_batch(path,out)
        runs=[json.loads(p.read_text(encoding='utf-8')) for p in out.glob('v*.json')]
        score=mean(hypervolume(_front(r['front'],r['cost_upper_bound'])) for r in runs if r['regressions_in_instance'])
        rows.append({'population_size':population,'mutation_rate':mutation,'mean_hypervolume':score})
        print(label,score,flush=True)
best=max(rows,key=lambda r:r['mean_hypervolume'])
Path('results/tuning/selection.json').write_text(json.dumps({'criteria':'highest mean normalized hypervolume over six training runs; ties favor first listed','runs':rows,'selected':best},indent=2),encoding='utf-8')
print('SELECTED',best,flush=True)
