import numpy as np
import pytest
from tactictwin.synthetic import generate
from tactictwin.supervision import build_examples
from tactictwin.graph import graph_input,make_graph_dataset
from tactictwin.baseline import make_model,lomo_evaluate


def test_baseline_lomo():
    frames,labels=generate(seed=41,match_count=3,frames_per_match=150)
    examples,skipped=build_examples(frames,labels)
    assert len(examples)>=80
    stats=lomo_evaluate(examples)
    assert stats['overall']['n']==len(examples)
    assert len(stats['per_match'])==3
    assert stats['protocol'].startswith('Leave-one-MATCH-out')


def test_graph_input_only_past():
    frames,labels=generate(seed=3,match_count=1,frames_per_match=24)
    examples,_=build_examples(frames,labels)
    example=examples[-1]
    valid=[f for f in frames if f.frame<=example['decision_frame']]
    x,mask=graph_input(valid,example['state'],example['passer_id'],example['receiver_id'])
    assert x.shape==(5,24,10) and mask.shape==(5,24)
    assert mask[-1,0] and mask[-1,1]
    # Guard ensures action-frame data was excluded by dataset prep.
    assert example['decision_frame']<=example['release_frame']-2


def test_graph_forward_and_short_training(tmp_path):
    torch=pytest.importorskip('torch')
    from tactictwin.graph import make_graph_model,train_graph,graph_predict
    frames,labels=generate(seed=13,match_count=2,frames_per_match=35)
    examples,_=build_examples(frames,labels)
    model=make_graph_model(hidden=24)
    x,m=graph_input(frames,examples[0]['state'],examples[0]['passer_id'],examples[0]['receiver_id'])
    with torch.no_grad():
        out=model(torch.tensor(x[None]),torch.tensor(m[None]))
    assert out.shape==(1,) and torch.isfinite(out).all()
    info=train_graph(examples,frames,tmp_path/'small.pt',epochs=1,train_matches={'synthetic_0'},hidden=24)
    assert info['n_examples']>0
    other=next(e for e in examples if e['match_id']=='synthetic_1')
    probability=graph_predict(tmp_path/'small.pt',frames,other['state'],other['passer_id'],other['receiver_id'])
    assert 0<probability<1
