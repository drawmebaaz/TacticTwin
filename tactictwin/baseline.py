"""Strong transparent supervised baseline: scaled logistic regression, grouped by match."""
from __future__ import annotations
import json
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from .supervision import to_xy
from .evaluation import metrics
from .spatial import pass_features,FEATURE_NAMES


def make_model():
    return Pipeline([("scale",StandardScaler()),("logistic",LogisticRegression(max_iter=1500, C=0.5))])


def lomo_evaluate(examples):
    x,y,groups=to_xy(examples)
    rows=[]; per_match=[]
    for match in sorted(set(groups)):
        train, test=groups!=match,groups==match
        if len(set(y[train]))<2:
            per_match.append({"match_id":match,"skipped":"training labels only one class"})
            continue
        model=make_model().fit(x[train],y[train])
        prediction=model.predict_proba(x[test])[:,1]
        per_match.append({"match_id":match, **metrics(y[test],prediction)})
        rows.extend((int(index),float(p)) for index,p in zip(np.flatnonzero(test),prediction))
    if not rows:
        raise ValueError("Need >= 2 matches with both classes in each training fold")
    rows.sort()
    indexes=np.array([i for i,_ in rows])
    p=np.array([p for _,p in rows])
    return {"overall":metrics(y[indexes],p),"per_match":per_match,
            "protocol":"Leave-one-MATCH-out: train on other matches; features at/before guard frame only",
            "feature_names":FEATURE_NAMES}


def train_all(examples, model_path):
    from pathlib import Path
    from joblib import dump
    x,y,groups=to_xy(examples)
    if len(set(y))<2:
        raise ValueError("Training labels must contain success and failure")
    model=make_model().fit(x,y)
    path=Path(model_path);path.parent.mkdir(parents=True,exist_ok=True)
    dump({"estimator":model,"features":FEATURE_NAMES,"provider":examples[0]["state"].source},path)
    return {"count":len(y),"matches":len(set(groups)),"model_path":str(path),
            "warning":"Training-set score is not an unbiased evaluation. Use LOMO first."}


def load_estimator(path):
    """Only load locally produced trusted .joblib! pickle-based serialization is unsafe for strangers' files."""
    from joblib import load
    bundle=load(path)
    if bundle.get("features")!=FEATURE_NAMES:
        raise ValueError("Model feature schema mismatch")
    model=bundle["estimator"]
    provider=bundle.get("provider")
    def predict(f,passer_id,receiver_id):
        if f.source != provider:
            raise ValueError(f"Provider mismatch: model={provider}, state={f.source}")
        return float(model.predict_proba(pass_features(f,passer_id,receiver_id)[None,:])[0,1])
    return predict
