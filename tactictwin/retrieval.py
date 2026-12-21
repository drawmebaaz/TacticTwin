"""Cross-match nearest-neighbour pass completion baseline and uncertainty diagnostics."""
from __future__ import annotations
import numpy as np
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler
from .evaluation import metrics
from .supervision import to_xy


def lomo_neighbors(examples,k=35,smoothing=1.):
    if k<1:raise ValueError('k must be >=1')
    x,y,groups=to_xy(examples)
    if len(set(groups))<2:raise ValueError('Need >=2 matches')
    pred=np.full(len(y),np.nan)
    constant=np.full(len(y),np.nan)
    folds=[]
    for match in sorted(set(groups)):
        train=np.flatnonzero(groups!=match);test=np.flatnonzero(groups==match)
        scale=StandardScaler().fit(x[train])
        xtrain=scale.transform(x[train]);xtest=scale.transform(x[test])
        nn=NearestNeighbors(n_neighbors=min(k,len(train)),algorithm='auto').fit(xtrain)
        neighbors=nn.kneighbors(xtest,return_distance=False)
        base=float(y[train].mean())
        # Prior strength 2 reduces chance of extreme zero/one from small neighbour sets.
        positives=y[train][neighbors].sum(1)
        p=(positives+2.*base)/(neighbors.shape[1]+2.)
        pred[test]=p;constant[test]=base
        folds.append({'match_id':str(match),'retrieval':metrics(y[test],p),
                      'train_prevalence_baseline':metrics(y[test],np.full(len(test),base))})
    return {'overall':metrics(y,pred),'base_rate':metrics(y,constant),
            'per_match':folds,'k':k,'protocol':'Neighbour indices and scaler fit on OTHER matches only',
            'warning':'Observed pass outcomes are selection-biased; nearest matches not causal analogues.'}


def paired_cluster_bootstrap(y,p_a,p_b,groups,samples=1000,seed=0):
    """95% percentile interval of logloss(A)-logloss(B), matches resampled."""
    from sklearn.metrics import log_loss
    y=np.asarray(y,int); a=np.asarray(p_a,float);b=np.asarray(p_b,float);groups=np.asarray(groups)
    matches=np.unique(groups)
    if len(matches)<2:raise ValueError('Need >=2 independent matches')
    rng=np.random.default_rng(seed);deltas=[]
    for _ in range(samples):
        draw=rng.choice(matches,size=len(matches),replace=True)
        ix=np.concatenate([np.flatnonzero(groups==g) for g in draw])
        deltas.append(float(log_loss(y[ix],np.clip(a[ix],1e-7,1-1e-7),labels=[0,1])-
                            log_loss(y[ix],np.clip(b[ix],1e-7,1-1e-7),labels=[0,1])))
    return {'delta_logloss_a_minus_b':float(np.mean(deltas)),
            'interval_95_pct':np.quantile(deltas,[.025,.975]).tolist(),
            'bootstrap_unit':'MATCH','samples':samples}
