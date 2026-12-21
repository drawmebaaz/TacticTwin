"""Multinomial conditional-logit pass *choice* baseline.

Different target from completion: it estimates which teammate was selected, NOT
which is tactically optimal. Trained from observed pass decisions only.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp,softmax
from sklearn.preprocessing import StandardScaler
from .spatial import pass_features,FEATURE_NAMES


def choice_examples(attempted_passes):
    result=[]
    for e in attempted_passes:
        f=e['state'];candidates=f.eligible_receivers(e['passer_id'])
        ids=[p.id for p in candidates]
        if e['receiver_id'] not in ids or len(ids)<2:
            continue
        x=np.stack([pass_features(f,e['passer_id'],id_) for id_ in ids])
        result.append({'x':x,'y':ids.index(e['receiver_id']),'receiver_ids':ids,
                       'match_id':e['match_id'],'provider':f.source,'state':f,
                       'passer_id':e['passer_id']})
    return result


def _train(choices,l2=0.1):
    if not choices:
        raise ValueError('No valid pass-choice examples')
    scaler=StandardScaler().fit(np.concatenate([e['x'] for e in choices]))
    xs=[np.clip(scaler.transform(e['x']),-8,8) for e in choices]
    targets=[e['y'] for e in choices]
    d=len(FEATURE_NAMES)
    def loss_grad(w):
        total=0.;gradient=np.zeros(d)
        for xi,y in zip(xs,targets):
            score=xi@w
            total+=logsumexp(score)-score[y]
            probability=softmax(score)
            gradient+=probability@xi-xi[y]
        total=total/len(xs)+l2*0.5*np.dot(w,w)
        gradient=gradient/len(xs)+l2*w
        return float(total),gradient
    result=minimize(loss_grad,np.zeros(d),method='L-BFGS-B',jac=True,
                    options={'maxiter':300,'ftol':1e-10})
    return {'weights':np.asarray(result.x,float),'mean':scaler.mean_,'scale':scaler.scale_,
            'features':FEATURE_NAMES,'provider':choices[0]['provider'],
            'objective':'observed_receiver_choice_not_optimal_play','success':bool(result.success)}


def _predict_choice(model,raw_x):
    x=np.clip((raw_x-model['mean'])/model['scale'],-8,8)
    return softmax(x@model['weights'])


def choice_metrics(choices, probabilities):
    if not choices:
        raise ValueError('No choice rows')
    nll=[];accuracy=[];mrr=[];top3=[]
    for e,p in zip(choices,probabilities):
        order=np.argsort(-p)
        rank=int(np.flatnonzero(order==e['y'])[0])+1
        nll.append(float(-np.log(max(1e-10,p[e['y']]))))
        accuracy.append(rank==1);top3.append(rank<=3);mrr.append(1/rank)
    return {'n':len(choices),'chosen_receiver_nll':float(np.mean(nll)),
            'top1_accuracy':float(np.mean(accuracy)),
            'top3_accuracy':float(np.mean(top3)),
            'mean_reciprocal_rank':float(np.mean(mrr))}


def lomo_choices(attempted_passes):
    rows=choice_examples(attempted_passes)
    matches=sorted(set(e['match_id'] for e in rows))
    if len(matches)<2:
        raise ValueError('Choice evaluation needs >=2 matches')
    scored=[];scored_prob=[];folds=[]
    for heldout in matches:
        train=[e for e in rows if e['match_id']!=heldout]
        test=[e for e in rows if e['match_id']==heldout]
        if not train or not test:continue
        model=_train(train)
        preds=[_predict_choice(model,e['x']) for e in test]
        folds.append({'match_id':heldout,**choice_metrics(test,preds)})
        scored.extend(test);scored_prob.extend(preds)
    return {'overall':choice_metrics(scored,scored_prob),'per_match':folds,
            'protocol':'Leave-one-match-out, only pre-kick frames, receiver choice only'}


def fit_choice(attempted_passes,path):
    choices=choice_examples(attempted_passes)
    providers=set(e['provider'] for e in choices)
    if len(providers)!=1:
        raise ValueError('Do not pool tracking providers')
    model=_train(choices)
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    portable={k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in model.items()}
    portable['trained_matches']=sorted({str(e['match_id']) for e in choices})
    path.write_text(json.dumps(portable,indent=2),encoding='utf8')
    return {'model_path':str(path),'attempts':len(choices),
            'warning':'Behaviour/choice model. Does not establish optimal pass choice.'}


def load_choice_model(path):
    model=json.loads(Path(path).read_text(encoding='utf8'))
    if model['features']!=FEATURE_NAMES:
        raise ValueError('Feature version mismatch')
    model={**model,'mean':np.asarray(model['mean'],float),
           'scale':np.asarray(model['scale'],float),
           'weights':np.asarray(model['weights'],float)}
    def score_frame(f,passer_id=None):
        if f.source!=model['provider']:
            raise ValueError(f'Provider mismatch: {f.source} != {model["provider"]}')
        p=f.player(passer_id or f.possession_id)
        if p is None:return []
        ids=[q.id for q in f.eligible_receivers(p.id)]
        if not ids:return []
        raw=np.stack([pass_features(f,p.id,rid) for rid in ids])
        probs=_predict_choice(model,raw)
        return [{'receiver_id':rid,'selection_probability':float(prob),
                 'meaning':'estimated observational choice, not optimal action'} for rid,prob in zip(ids,probs)]
    return score_frame
