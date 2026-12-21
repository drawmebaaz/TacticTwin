from tactictwin.synthetic import generate
from tactictwin.supervision import build_examples
from tactictwin.choice import choice_examples,fit_choice,load_choice_model,lomo_choices


def test_choice_train_predict_and_lomo(tmp_path):
    states,labels=generate(seed=32,match_count=3,frames_per_match=100)
    examples,_=build_examples(states,labels)
    choices=choice_examples(examples)
    assert choices and len(choices[0]['receiver_ids'])==10
    result=lomo_choices(examples)
    assert result['overall']['n']==len(examples)
    assert result['overall']['chosen_receiver_nll']>0
    path=tmp_path/'choice.json'
    info=fit_choice(examples,path)
    assert path.exists() and info['attempts']==len(examples)
    p=load_choice_model(path)(examples[0]['state'])
    assert abs(sum(row['selection_probability'] for row in p)-1)<1e-8
    assert all('not optimal' in row['meaning'] for row in p)
