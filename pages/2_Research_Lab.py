"""Run: streamlit run app.py -- --states data/demo/states.jsonl"""
from pathlib import Path
import sys
import streamlit as st
import pandas as pd
from tactictwin.schema import load_jsonl
from tactictwin.spatial import pass_options,pressure_on_carrier
from tactictwin.counterfactual import compare_scenarios
from tactictwin.visualize import pitch_figure
import matplotlib.pyplot as plt

st.set_page_config(page_title="TacticTwin | Tactical Lab",page_icon="⚽",layout="wide")
st.title("⚽ TacticTwin — Tactical World Model")
st.caption("Research prototype • Real observations and model estimates are labelled separately • Scenarios are not causal predictions")
source_default="data/demo/states.jsonl"
if "--states" in sys.argv:
    try:source_default=sys.argv[sys.argv.index("--states")+1]
    except IndexError:pass
source_path=st.sidebar.text_input("Canonical JSONL path",source_default)
@st.cache_data(show_spinner=False)
def get_frames(p,mtime):
    # Preview sample across ALL matches, not only the first 3000 states.
    # Train temporal models from the original full-rate file through the CLI.
    from collections import Counter
    selected=[];per_match=Counter()
    for f in load_jsonl(p):
        stride=1 if f.source=='synthetic' else max(1,int(round(f.fps*5)))
        if f.frame % stride and per_match[f.match_id]:continue
        if per_match[f.match_id]>=1400:continue
        selected.append(f);per_match[f.match_id]+=1
    return selected
try:
    frames=get_frames(source_path,Path(source_path).stat().st_mtime)
except (FileNotFoundError,ValueError) as exc:
    st.error(str(exc));st.stop()
if not frames:
    st.error("No frames found");st.stop()
match_ids=sorted(set(f.match_id for f in frames))
selected_match=st.sidebar.selectbox("Match",match_ids)
all_match=[f for f in frames if f.match_id==selected_match]
frame_i=st.sidebar.slider("Frame index",0,len(all_match)-1,min(20,len(all_match)-1))
f=all_match[frame_i]
carrier=f.player(f.possession_id)
st.sidebar.markdown(f"**Period:** {f.period} | **Frame:** {f.frame} | **Data:** {f.source}")
if f.source!='synthetic':
    st.sidebar.caption('Viewer samples real tracking about every 5 s. Train and evaluate temporal models using the full 10/25 Hz JSONL with the CLI; preview history is undersampled.')
if f.source=="synthetic":
    st.warning("SYNTHETIC DEMO: positions and outcomes are generated. No real-world predictive validity.")
if any(not p.observed for p in f.players):
    st.info("Hollow player markers indicate provider-estimated off-camera positions, not direct detections.")
left,right=st.columns([1.6,1])
estimator=None
backend=st.sidebar.selectbox("Completion score",["geometry heuristic","trained logistic","trained graph"])
if backend!="geometry heuristic":
    weight_path=st.sidebar.text_input("Model checkpoint path", "outputs/logistic.joblib" if backend=="trained logistic" else "outputs/synthetic_graph.pt")
    if not Path(weight_path).is_file():
        st.sidebar.warning("Checkpoint does not exist — using geometry heuristic")
    else:
        try:
            if backend=="trained logistic":
                from tactictwin.baseline import load_estimator
                @st.cache_resource(show_spinner=False)
                def logistic_estimator(path,modified):return load_estimator(path)
                estimator=logistic_estimator(weight_path,Path(weight_path).stat().st_mtime)
            else:
                from tactictwin.graph import load_graph_estimator
                @st.cache_resource(show_spinner=False)
                def graph_estimator(path,modified):return load_graph_estimator(path)
                scorer=graph_estimator(weight_path,Path(weight_path).stat().st_mtime)
                estimator=lambda frame,pid,rid:scorer(frame,pid,rid,all_match)
        except Exception as exc:
            st.sidebar.error(str(exc));estimator=None
choice_path=st.sidebar.text_input("Optional pass-choice JSON", "")
choice_rows=[]
if choice_path:
    try:
        from tactictwin.choice import load_choice_model
        choice_rows=load_choice_model(choice_path)(f)
    except (ValueError,FileNotFoundError) as exc:
        st.sidebar.warning(str(exc))
opts=pass_options(f,estimator)
with left:
    fig=pitch_figure(f,opts,title=f"{f.match_id} • frame {f.frame} • {f.source}")
    st.pyplot(fig,use_container_width=True)
    plt.close(fig)
with right:
    st.subheader("Observed state")
    st.write({"match":f.match_id,"frame":f.frame,"possession":f.possession_id,
              "ball_observed":f.ball_observed,"pressure":pressure_on_carrier(f)})
    st.subheader("Candidate passes — " + ("geometry heuristic" if estimator is None else "trained model estimates"))
    if opts:
        st.dataframe(pd.DataFrame(opts)[["receiver_id","score","distance_m","forward_m","estimated_xt_gain","heuristic_value"]],hide_index=True,use_container_width=True)
    else:
        st.info("No known ball carrier or teammates in this frame.")
    if choice_rows:
        st.subheader("Observed pass-choice propensity")
        st.caption("Predicts what the player might SELECT, not the tactically optimal receiver.")
        st.dataframe(pd.DataFrame(choice_rows),hide_index=True,use_container_width=True)
st.divider()
st.subheader("Counterfactual simulator • move one player")
st.caption("Changes to estimated pass scores are model-based sensitivity analyses, not evidence that a move would cause a particular result.")
if not f.players:
    st.stop()
players=sorted((p.id for p in f.players))
move_id=st.selectbox("Player to move",players,index=players.index(carrier.id) if carrier and carrier.id in players else 0)
moved=f.player(move_id)
horizon=st.slider("Movement horizon (seconds)",0.5,5.0,2.0,0.5)
col1,col2,col3=st.columns(3)
with col1:
    xx=st.slider("New X (metres)",-float(f.pitch_length/2),float(f.pitch_length/2),float(round(moved.x*2)/2),step=0.5)
with col2:
    yy=st.slider("New Y (metres)",-float(f.pitch_width/2),float(f.pitch_width/2),float(round(moved.y*2)/2),step=0.5)
with col3:
    policy=st.selectbox("Defensive response",["static","marker_follows","lane_cover"])
try:
    output=compare_scenarios(f,move_id,xx,yy,policy,horizon_s=horizon,estimator=estimator)
    st.info(output["assumptions"]["label"]+" • "+output["assumptions"]["response_evidence"])
    a,b=st.columns([1.4,1])
    with a:
        fig=pitch_figure(output["edited_frame"],pass_options(output["edited_frame"],estimator),title="Hypothetical (edited attackers / simulated defenders)")
        st.pyplot(fig,use_container_width=True)
        plt.close(fig)
    with b:
        if output["changes"]:
            st.dataframe(pd.DataFrame(output["changes"]),hide_index=True,use_container_width=True)
        else:
            st.write("No comparable receiver options")
except ValueError as exc:
    st.warning(str(exc))
st.caption("Directions: X positive = right pitch goal. Attack orientation is provider metadata where available; otherwise the source adapter uses a visualization convention.")

st.divider()
st.subheader("Action-conditioned pass rollout")
st.caption("A deterministic tactical *assumption* experiment. The displayed fraction below is sensitivity over random assumed physical parameters, not a calibrated pass-completion probability.")
if carrier and f.eligible_receivers():
    from tactictwin.simulate import simulate_pass, scenario_ensemble
    receivers=[p.id for p in f.eligible_receivers()]
    r1,r2,r3=st.columns(3)
    with r1:
        simulated_receiver=st.selectbox("Attempt pass to",receivers)
    with r2:
        simulated_policy=st.selectbox("Response policy",["mark_lane","static","press_carrier"])
    with r3:
        scenario_draws=st.slider("Sensitivity scenarios",10,200,40,10)
    sim=simulate_pass(f,simulated_receiver,policy=simulated_policy)
    uncertainty=scenario_ensemble(f,simulated_receiver,draws=scenario_draws,policy=simulated_policy)
    t=st.slider("Show simulated step",0,len(sim['steps'])-1,len(sim['steps'])-1)
    c1,c2=st.columns([1.6,1])
    with c1:
        fig=pitch_figure(sim['steps'][t],title=f"Simulated substep {t+1} (not observed)")
        st.pyplot(fig,use_container_width=True);plt.close(fig)
    with c2:
        st.write({"intercepted_by_assumed_policy":sim['intercepted_by'],
                  "reached_receiver_under_assumptions":sim['reached_receiver'],
                  "hypothetical_xt_proxy_gain":round(sim['heuristic_xt_delta'],3),
                  "sensitivity_fraction_not_probability":uncertainty['completion_fraction_under_assumed_parameters'],
                  "parameter_samples":scenario_draws})
        st.warning("The rollout is scripted geometry and is NOT a learned or causally validated future.")
else:
    st.info("Simulation requires a known possessing player and at least one teammate.")

st.divider()
st.subheader("Observed-movement forecasting")
st.caption("Train on actual tracked future positions using the train-forecast command. The network learns ordinary player dynamics, not what defenders would do under an intervention.")
forecast_path=st.text_input("Optional trusted, locally-trained forecast checkpoint (.pt)","")
if forecast_path and Path(forecast_path).is_file():
    try:
        from tactictwin.forecast import forecast_current
        output_forecast=forecast_current(all_match,f,forecast_path)
        fx=pitch_figure(f,title="Current player states and graph forecast destinations")
        ax=fx.axes[0]
        for pred in output_forecast:
            ax.plot([pred['x_now'],pred['predicted_x']],[pred['y_now'],pred['predicted_y']],
                    color='yellow',alpha=.6,linewidth=1)
            ax.scatter([pred['predicted_x']],[pred['predicted_y']],s=20,c='yellow',marker='x')
        st.pyplot(fx,use_container_width=True);plt.close(fx)
        st.dataframe(pd.DataFrame(output_forecast),hide_index=True)
    except (ValueError,RuntimeError,KeyError,FileNotFoundError) as exc:
        st.error(f"Forecast checkpoint could not be loaded: {exc}")


st.divider()
st.subheader("Learned observational defender co-movement")
st.caption("This model conditions on an attacker movement you supply. It was trained on co-occurring observed movements, not on randomized interventions. It cannot establish a causal response.")
response_path=st.text_input("Optional trained observational-response JSON","")
if response_path and Path(response_path).is_file() and f.player(move_id) is not None:
    try:
        from tactictwin.response import conditioned_response
        from tactictwin.counterfactual import move_player
        original=move_player(f,move_id,xx,yy,allow_unreachable=True)
        forecast_state=conditioned_response(f,original,response_path)
        o1,o2=st.columns([1.4,1])
        with o1:
            fig=pitch_figure(forecast_state,pass_options(forecast_state),title='Observationally conditioned scenario (not causal)')
            st.pyplot(fig,use_container_width=True);plt.close(fig)
        with o2:
            st.write({'edited_player':move_id,
                      'simulated_defenders':sum(p.provenance=='simulated' for p in forecast_state.players),
                      'conditional_model':'observational response only',
                      'not_a_causal_effect':True})
    except (ValueError,KeyError,RuntimeError) as exc:
        st.warning(str(exc))
