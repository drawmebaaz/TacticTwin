"""Research benchmarking: match-isolated OOF predictions, ablations, CI and plots."""
from pathlib import Path
import csv
import json
import numpy as np
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from .spatial import FEATURE_NAMES
from .supervision import to_xy
from .evaluation import metrics
from .retrieval import paired_cluster_bootstrap

ABLATIONS={
    'geometry_only':['pass_distance','forward_m','lateral_m','target_goal_distance',
                     'carrier_goal_distance','receiver_x_attacking','distance_to_sideline'],
    'no_defender':['pass_distance','forward_m','lateral_m','target_goal_distance',
                   'carrier_goal_distance','receiver_speed_toward_goal',
                   'receiver_speed_toward_carrier','carrier_speed','forwardness_cos',
                   'receiver_x_attacking','distance_to_sideline'],
    'all_spatial':FEATURE_NAMES,
}


def _base_estimator():
    return Pipeline([('scale',StandardScaler()),('reg',LogisticRegression(max_iter=1500,C=.5))])


def oof_benchmark(examples,out,samples=500):
    x,y,match=to_xy(examples)
    if len(np.unique(match))<3:
        raise ValueError('Research benchmark needs >=3 independent matches')
    if len(set(e['state'].source for e in examples))>1:
        raise ValueError('Never pool tracking providers in a primary benchmark')
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    preds={name:np.full(len(y),np.nan) for name in ABLATIONS}
    preds['base_rate']=np.full(len(y),np.nan)
    heldout=[]
    for m in sorted(set(match)):
        train=match!=m;test=~train
        if len(set(y[train]))<2:
            raise ValueError(f'Fold {m} training set has only one outcome; cannot benchmark')
        preds['base_rate'][test]=y[train].mean()
        for name,cols in ABLATIONS.items():
            subset=[FEATURE_NAMES.index(c) for c in cols]
            model=_base_estimator().fit(x[train][:,subset],y[train])
            preds[name][test]=model.predict_proba(x[test][:,subset])[:,1]
        heldout.append({'match_id':str(m),'n':int(test.sum()),
             **{name:metrics(y[test],p[test]) for name,p in preds.items()}})
    result={'provenance':examples[0]['state'].source,
       'protocol':'leave_one_MATCH_out; leakage guard inherited from event-aligned training examples',
       'label_sources':sorted({str(e['label_source']) for e in examples}),
       'n_events':len(y),'matches':len(set(match)),'per_match':heldout,
       'summary':{name:metrics(y,p) for name,p in preds.items()},
       'delta_full_vs_geometry':paired_cluster_bootstrap(y,preds['all_spatial'],
                                                         preds['geometry_only'],match,samples=samples),
       'delta_full_vs_no_defenders':paired_cluster_bootstrap(y,preds['all_spatial'],
                                                         preds['no_defender'],match,samples=samples),
       'warning':'Only selected ATTEMPTED passes; selection bias. Non-causal alternatives are not labeled. Synthetic input is not research evidence.'}
    (out/'benchmark.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    names=['match_id','decision_frame','passer_id','receiver_id','outcome']+list(preds)
    with (out/'oof_predictions.csv').open('w',newline='',encoding='utf8') as file:
        writer=csv.writer(file);writer.writerow(names)
        for i,e in enumerate(examples):
            writer.writerow([e['match_id'],e['decision_frame'],e['passer_id'],
                             e['receiver_id'],int(y[i])]+[float(p[i]) for p in preds.values()])
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(7,5))
    for name in ('base_rate','geometry_only','all_spatial'):
        p=preds[name]
        bins=np.digitize(p,np.linspace(0,1,11))-1
        points=[]
        for b in range(10):
            mask=(bins==b)
            if mask.sum()>=3:points.append((p[mask].mean(),y[mask].mean()))
        if points:
            pts=np.asarray(points);ax.plot(pts[:,0],pts[:,1],marker='o',label=name)
    ax.plot([0,1],[0,1],linestyle='--',color='black',label='perfect calibration')
    ax.set(xlim=(0,1),ylim=(0,1),xlabel='Estimated completion probability',
           ylabel='Observed completion frequency',title='Out-of-match calibration (attempted passes)')
    ax.legend(fontsize=8);fig.tight_layout();fig.savefig(out/'calibration.png',dpi=130);plt.close(fig)
    return {'report':str(out/'benchmark.json'),'oof_csv':str(out/'oof_predictions.csv'),
            'calibration_figure':str(out/'calibration.png'),
            'n':len(y),'matches':len(set(match)),
            'summary':result['summary'],'delta_full_vs_geometry':result['delta_full_vs_geometry']}
