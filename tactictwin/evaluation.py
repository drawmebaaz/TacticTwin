"""Held-out-match evaluation. ECE bins are descriptive, not a confidence bound."""
import numpy as np
from sklearn.metrics import roc_auc_score, log_loss, brier_score_loss


def expected_calibration_error(y, probability, bins=10):
    y=np.asarray(y,int); p=np.asarray(probability,float)
    if len(y)==0:
        return float("nan")
    ids=np.minimum((p*bins).astype(int),bins-1)
    error=0.
    for b in range(bins):
        sel=ids==b
        if sel.any():
            error+=float(sel.mean())*abs(float(y[sel].mean())-float(p[sel].mean()))
    return error


def metrics(y, probability):
    y=np.asarray(y,int); p=np.clip(np.asarray(probability,float),1e-7,1-1e-7)
    result={"n":int(len(y)),"positive_rate":float(y.mean()),
            "log_loss":float(log_loss(y,p,labels=[0,1])),
            "brier":float(brier_score_loss(y,p)),
            "ece_10":float(expected_calibration_error(y,p,10)),
            "roc_auc":float(roc_auc_score(y,p)) if len(set(y))==2 else None}
    return result
