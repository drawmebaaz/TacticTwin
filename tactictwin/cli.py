"""CLI for synthetic smoke tests, real-data ingestion, geometry and supervised research."""
import argparse
import json
import sys
from pathlib import Path
from .schema import save_jsonl,load_jsonl
from .synthetic import write_demo
from .skillcorner import load_skillcorner,find_match_files
from .spatial import pass_options,pressure_on_carrier
from .visualize import save_pitch
from .supervision import load_labels,build_examples


def _emit(value):
    print(json.dumps(value,indent=2,default=str))


def _examples(a):
    states=list(load_jsonl(a.states))
    labels=load_labels(a.labels)
    if any(e["label_source"].lower()=="synthetic" for e in labels) and not a.allow_synthetic:
        raise ValueError("Labels contain synthetic outcomes: add --allow-synthetic for test/demo use only")
    examples,skipped=build_examples(states,labels,guard_frames=a.guard,max_lag_frames=a.max_lag)
    if not examples:
        raise ValueError(f"No aligned labeled passes. Skipped={skipped}. Try full 10 Hz states and check IDs.")
    sources={e["state"].source for e in examples}
    if len(sources)!=1:
        raise ValueError(f"Do not pool providers in the same training/evaluation run: {sources}")
    print(f"Aligned examples={len(examples)}; skipped={skipped}",file=sys.stderr)
    return states,examples


def main(argv=None):
    parser=argparse.ArgumentParser(description="TacticTwin football tactical modelling")
    sub=parser.add_subparsers(dest="cmd",required=True)
    p=sub.add_parser("demo",help="Generate synthetic states + labels (not real football data)")
    p.add_argument("--out",default="data/demo");p.add_argument("--frames",type=int,default=90)
    p=sub.add_parser("import-skillcorner",help="Convert native SkillCorner tracking to canonical JSONL")
    p.add_argument("--root",required=True);p.add_argument("--match",required=True)
    p.add_argument("--stride",type=int,default=10);p.add_argument("--max-frames",type=int,default=300)
    p.add_argument("--out",default="data/real_states.jsonl")
    p=sub.add_parser("import-vision-csv",help="Import prior Football Vision YOLO CSV (must be calibrated)")
    p.add_argument("--csv",required=True);p.add_argument("--match",required=True)
    p.add_argument("--team0",required=True,choices=["home","away"])
    p.add_argument("--team1",required=True,choices=["home","away"])
    p.add_argument("--fps",type=float,default=25.);p.add_argument("--out",default="data/vision_states.jsonl")
    p.add_argument("--origin",choices=["centered","corner"],default="centered",
                   help="Whether static-homography coordinates already have pitch-centre origin")
    p=sub.add_parser("import-tracker-csv",help="Import standardised pitch-coordinate tracker CSV")
    p.add_argument("--csv",required=True);p.add_argument("--fps",type=float,default=25.)
    p.add_argument("--out",default="data/tracker_states.jsonl")
    p=sub.add_parser("analyze",help="Analyze a pitch frame, save figure and JSON")
    p.add_argument("--states",default="data/demo/states.jsonl")
    p.add_argument("--index",type=int,default=20)
    p.add_argument("--png",default="outputs/pitch.png")
    p.add_argument("--json",default="outputs/options.json")
    p.add_argument("--model",help="Trusted locally-trained logistic .joblib")
    p.add_argument("--choice-model",help="Locally trained pass-choice JSON model")
    p.add_argument("--gnn-model",help="Trusted locally-trained graph .pt (requires PyTorch); mutually exclusive with --model")
    for name in ("evaluate-baseline","train-baseline","evaluate-choice","train-choice","train-gnn","evaluate-gnn"):
        p=sub.add_parser(name,help=f"{name} on explicit pass labels")
        p.add_argument("--states",required=True);p.add_argument("--labels",required=True)
        p.add_argument("--guard",type=int,default=2,help="Tracking frames to subtract from pass-release frame (10Hz=0.2s)")
        p.add_argument("--max-lag",type=int,default=2)
        p.add_argument("--allow-synthetic",action="store_true",help="Required for synthetic test labels")
        if name=="train-choice":
            p.add_argument("--out",default="outputs/choice.json")
        if name=="train-baseline":
            p.add_argument("--out",default="outputs/logistic.joblib")
        if name=="train-gnn":
            p.add_argument("--out",default="outputs/gnn.pt")
            p.add_argument("--epochs",type=int,default=8)
            p.add_argument("--holdout-match",help="EXCLUDE this match entirely during training")
        if name=="evaluate-gnn":
            p.add_argument("--model",required=True)
            p.add_argument("--test-match",required=True)
    p=sub.add_parser("import-corpus",help="Ingest local SkillCorner matches + conservative explicit line-breaking-pass labels")
    p.add_argument("--root",required=True);p.add_argument("--out",default="data/skillcorner")
    p.add_argument("--match",action="append",help="Repeat to select specific matches; default: all discovered")
    p.add_argument("--limit-matches",type=int);p.add_argument("--max-frames",type=int,default=0)
    p.add_argument("--strict",action="store_true")
    p=sub.add_parser("import-dynamic-events",help="Extract explicit line-breaking-pass labels from SkillCorner events")
    p.add_argument("--events",required=True);p.add_argument("--metadata",required=True)
    p.add_argument("--states",help="Optional canonical states for alignment audit")
    p.add_argument("--out",default="data/explicit_line_breaking_passes.csv")
    p=sub.add_parser("simulate-pass",help="Assumption-based player/ball rollout, NOT a validated counterfactual")
    p.add_argument("--states",required=True);p.add_argument("--index",type=int,default=20)
    p.add_argument("--receiver",required=True);p.add_argument("--policy",default="mark_lane",choices=["mark_lane","static","press_carrier"])
    p.add_argument("--draws",type=int,default=100);p.add_argument("--out",default="outputs/scenario.json")
    p=sub.add_parser("train-forecast",help="Train temporal social trajectory predictor; evaluate against CV on held-out match")
    p.add_argument("--states",required=True);p.add_argument("--test-match",required=True)
    p.add_argument("--horizon",type=float,default=1.);p.add_argument("--epochs",type=int,default=8)
    p.add_argument("--stride",type=int,default=5);p.add_argument("--out",default="outputs/forecaster.pt")
    p=sub.add_parser("evaluate-forecast",help="Re-evaluate held-out match; forbids training overlap")
    p.add_argument("--states",required=True);p.add_argument("--test-match",required=True)
    p.add_argument("--model",required=True);p.add_argument("--stride",type=int,default=5)
    p=sub.add_parser("evaluate-neighbors",help="Cross-match nearest-situation baseline")
    p.add_argument("--states",required=True);p.add_argument("--labels",required=True)
    p.add_argument("--guard",type=int,default=2);p.add_argument("--max-lag",type=int,default=2)
    p.add_argument("--allow-synthetic",action="store_true");p.add_argument("--k",type=int,default=35)
    p=sub.add_parser("process-video",help="YOLO/ByteTrack video pipeline; optional bridge to canonical metres")
    p.add_argument("--source",required=True)
    p.add_argument("--output",default="outputs/vision_analysis.mp4")
    p.add_argument("--model",default="yolo11n.pt")
    p.add_argument("--device",default="0")
    p.add_argument("--calibration",help="Static image->pitch homography, fixed camera only")
    p.add_argument("--origin",choices=["centered","corner"],default="centered")
    p.add_argument("--match",default="video_match")
    p.add_argument("--team0",choices=["home","away"])
    p.add_argument("--team1",choices=["home","away"])
    p.add_argument("--out-states",default="data/video_states.jsonl")
    p.add_argument("--class-map")
    p.add_argument("--tracker",choices=["bytetrack.yaml","botsort.yaml"],default="bytetrack.yaml")
    p.add_argument("--imgsz",type=int,default=640);p.add_argument("--conf",type=float,default=.2)
    p.add_argument("--iou",type=float,default=.5);p.add_argument("--team-samples",type=int,default=12)
    p.add_argument("--possession-px",type=float,default=60)
    p.add_argument("--max-frames",type=int,default=0)
    p.add_argument("--preview",action="store_true")
    p.add_argument("--browser-ready",action="store_true",help="Encode MP4 to H.264 during inference; skips extra conversion")
    p.add_argument("--filter-classes",action="store_true",help="Limit detection/tracking to desired classes")
    p.add_argument("--fp16",action="store_true",help="Half precision on CUDA; small numeric differences possible")
    p.add_argument("--camera-scale",type=float,default=1.0)
    p.add_argument("--camera-interval",type=int,default=1)
    p=sub.add_parser("benchmark",help="LOMO feature ablations, match-bootstrap CIs, calibration plots")
    p.add_argument("--states",required=True);p.add_argument("--labels",required=True)
    p.add_argument("--guard",type=int,default=2);p.add_argument("--max-lag",type=int,default=2)
    p.add_argument("--allow-synthetic",action="store_true")
    p.add_argument("--out",default="outputs/benchmark");p.add_argument("--bootstrap",type=int,default=500)
    p=sub.add_parser("train-response",help="Observational conditional defender-response ridge, match holdout")
    p.add_argument("--states",required=True);p.add_argument("--test-match",required=True)
    p.add_argument("--horizon",type=float,default=1.);p.add_argument("--stride",type=int,default=10)
    p.add_argument("--out",default="outputs/observational_response.json")
    p=sub.add_parser("simulate-response",help="Apply observational co-movement model to hypothetical player edit")
    p.add_argument("--states",required=True);p.add_argument("--index",type=int,default=20)
    p.add_argument("--player",required=True);p.add_argument("--x",required=True,type=float)
    p.add_argument("--y",required=True,type=float);p.add_argument("--model",required=True)
    p.add_argument("--out",default="outputs/learned_response.json")
    a=parser.parse_args(argv)
    if a.cmd=="process-video":
        from football_vision.pipeline import analyze
        from .vision_adapter import load_football_vision_csv
        from argparse import Namespace
        video_args=Namespace(source=a.source,output=a.output,csv=None,model=a.model,
              device=a.device,calibration=a.calibration,class_map=a.class_map,
              tracker=a.tracker,imgsz=a.imgsz,conf=a.conf,iou=a.iou,
              team_samples=a.team_samples,possession_px=a.possession_px,
              max_frames=a.max_frames,preview=a.preview,
              browser_ready=a.browser_ready,filter_classes=a.filter_classes,
              fp16=a.fp16,camera_scale=a.camera_scale,camera_interval=a.camera_interval)
        result=analyze(video_args)
        if a.calibration and a.team0 is not None and a.team1 is not None:
            states=load_football_vision_csv(result['csv'],a.match,a.team0,a.team1,
                                            fps=result['fps'],origin=a.origin)
            save_jsonl(states,a.out_states)
            result['canonical_states']=a.out_states
            result['canonical_frames']=len(states)
        else:
            result['canonical_states']=None
            result['bridge_warning']='To get research-ready metric states: supply fixed-camera --calibration, both --team0/--team1, and correct --origin. Moving cameras need per-frame calibration.'
        _emit(result)
    elif a.cmd=="benchmark":
        from .research import oof_benchmark
        _,examples=_examples(a)
        _emit(oof_benchmark(examples,a.out,samples=a.bootstrap))
    elif a.cmd=="train-response":
        from .response import train_response
        _emit(train_response(list(load_jsonl(a.states)),a.out,a.test_match,
                             horizon=a.horizon,stride=a.stride))
    elif a.cmd=="simulate-response":
        from .response import conditioned_response
        from .counterfactual import move_player
        from .schema import frame_to_dict
        frames=list(load_jsonl(a.states,max_frames=a.index+1))
        if a.index<0 or a.index>=len(frames):raise ValueError('Invalid frame index')
        original=frames[a.index]
        edited=move_player(original,a.player,a.x,a.y,allow_unreachable=True)
        result=conditioned_response(original,edited,a.model)
        path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps({'state':frame_to_dict(result),
          'warning':'Observational co-movement conditional on a hypothetical edit; NOT causal intervention.'},
                        indent=2),encoding='utf8')
        _emit({'state_path':a.out,'source':result.source,'warning':'Observational association, not causal'})
    elif a.cmd=="import-corpus":
        from .realdata import import_corpus
        _emit(import_corpus(a.root,a.out,a.match,a.limit_matches,a.max_frames,a.strict))
    elif a.cmd=="import-dynamic-events":
        from .events import extract_explicit_passes,save_passes_csv
        frames=list(load_jsonl(a.states)) if a.states else None
        labels,audit=extract_explicit_passes(a.events,a.metadata,frames)
        save_passes_csv(labels,a.out)
        _emit({"labels":len(labels),"path":a.out,"audit":audit})
    elif a.cmd=="simulate-pass":
        from .simulate import simulate_pass,scenario_ensemble
        from .schema import frame_to_dict
        states=list(load_jsonl(a.states,max_frames=a.index+1))
        if a.index<0 or a.index>=len(states):raise ValueError("Invalid frame index")
        result=simulate_pass(states[a.index],a.receiver,policy=a.policy)
        ensemble=scenario_ensemble(states[a.index],a.receiver,policy=a.policy,draws=a.draws)
        output={k:v for k,v in result.items() if k!="steps"}
        output["states"]=[frame_to_dict(f) for f in result["steps"]]
        output["assumption_sensitivity"]=ensemble
        path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(output,indent=2),encoding="utf8")
        _emit({"result":a.out,"reached_receiver":result["reached_receiver"],"sensitivity":ensemble})
    elif a.cmd=="train-forecast":
        from .forecast import train_forecaster
        _emit(train_forecaster(list(load_jsonl(a.states)),a.out,a.test_match,
                              horizon_s=a.horizon,epochs=a.epochs,stride=a.stride))
    elif a.cmd=="evaluate-forecast":
        from .forecast import evaluate_forecaster
        _emit(evaluate_forecaster(list(load_jsonl(a.states)),a.model,a.test_match,stride=a.stride))
    elif a.cmd=="evaluate-neighbors":
        from .retrieval import lomo_neighbors
        _,examples=_examples(a)
        _emit(lomo_neighbors(examples,a.k))
    elif a.cmd=="demo":
        states,labels=write_demo(a.out,frames_per_match=a.frames)
        _emit({"states":str(states),"labels":str(labels),"note":"100% SYNTHETIC; NO real-football performance claims"})
    elif a.cmd=="import-skillcorner":
        metadata,tracking=find_match_files(a.root,a.match)
        frames=load_skillcorner(metadata,tracking,stride=a.stride,max_frames=None if a.max_frames==0 else a.max_frames)
        save_jsonl(frames,a.out)
        _emit({"states":a.out,"frames":len(frames),"source":"skillcorner","native_fps":10,
               "warning":"For model training use --stride 1 and --max-frames 0 or sufficiently large."})
    elif a.cmd=="import-vision-csv":
        from .vision_adapter import load_football_vision_csv
        states=load_football_vision_csv(a.csv,a.match,a.team0,a.team1,a.fps,origin=a.origin)
        save_jsonl(states,a.out)
        _emit({"states":a.out,"frames":len(states),"source":"football_vision",
               "warning":"Static homography only valid for fixed camera; moving TV cameras require dynamic calibration."})
    elif a.cmd=="import-tracker-csv":
        from .csv_adapter import import_tracker_csv
        frames=import_tracker_csv(a.csv,default_fps=a.fps)
        save_jsonl(frames,a.out)
        _emit({"states":a.out,"frames":len(frames),"source":"tracker_csv"})
    elif a.cmd=="analyze":
        frames=list(load_jsonl(a.states,max_frames=a.index+1))
        if a.index<0 or a.index>=len(frames):
            raise ValueError("Frame index out of bounds")
        f=frames[a.index]
        estimator=None
        if a.model and a.gnn_model:
            raise ValueError("Choose either logistic --model or --gnn-model")
        if a.model:
            from .baseline import load_estimator
            estimator=load_estimator(a.model)
        elif a.gnn_model:
            from .graph import load_graph_estimator
            graph_scorer=load_graph_estimator(a.gnn_model)
            estimator=lambda state,pid,rid:graph_scorer(state,pid,rid,frames)
        options=pass_options(f,estimator)
        choice=[]
        if a.choice_model:
            from .choice import load_choice_model
            choice=load_choice_model(a.choice_model)(f)
        save_pitch(f,a.png,options)
        result={"match_id":f.match_id,"frame":f.frame,"source":f.source,
                "possession_id":f.possession_id,"pressure":pressure_on_carrier(f),
                "options":options,"observed_pass_choice_model":choice,"warning":"Options to unattempted receivers are counterfactual estimates; scores not causal"}
        Path(a.json).parent.mkdir(parents=True,exist_ok=True)
        Path(a.json).write_text(json.dumps(result,indent=2),encoding="utf8")
        _emit({"image":a.png,"analysis":a.json,"option_count":len(options)})
    else:
        states,examples=_examples(a)
        if a.cmd=="evaluate-baseline":
            from .baseline import lomo_evaluate
            result=lomo_evaluate(examples)
        elif a.cmd=="train-baseline":
            from .baseline import train_all
            result=train_all(examples,a.out)
        elif a.cmd=="evaluate-choice":
            from .choice import lomo_choices
            result=lomo_choices(examples)
        elif a.cmd=="train-choice":
            from .choice import fit_choice
            result=fit_choice(examples,a.out)
        elif a.cmd=="train-gnn":
            from .graph import train_graph
            eligible=set(e["match_id"] for e in examples)
            if a.holdout_match:
                eligible.discard(a.holdout_match)
            result=train_graph(examples,states,a.out,epochs=a.epochs,train_matches=eligible)
        elif a.cmd=="evaluate-gnn":
            from .graph import load_graph_estimator
            from .evaluation import metrics
            import torch
            ckpt=torch.load(a.model,map_location="cpu",weights_only=True)
            if a.test_match in ckpt.get("trained_matches",[]):
                raise ValueError("LEAKAGE: Requested test match appears in training checkpoint")
            test=[e for e in examples if e["match_id"]==a.test_match]
            if not test:
                raise ValueError("No test rows for that match")
            graph_scorer=load_graph_estimator(a.model)
            grouped={}
            for state in states:
                grouped.setdefault((state.match_id,state.period),[]).append(state)
            probabilities=[graph_scorer(e["state"],e["passer_id"],e["receiver_id"],
                                        grouped[(e["match_id"],e["state"].period)]) for e in test]
            result={"held_out_match":a.test_match,**metrics([e["y"] for e in test],probabilities),"model":a.model}
        _emit(result)

if __name__=="__main__":
    main()
