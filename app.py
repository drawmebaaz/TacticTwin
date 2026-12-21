"""TacticTwin 0.3 user-facing Streamlit studio.

Launch: python -m streamlit run app.py
All expensive network/model imports are on explicit button clicks.
"""
from __future__ import annotations
import json
import hashlib
import shutil
from pathlib import Path
import sys
import uuid
import streamlit as st

from tactictwin.schema import load_jsonl

st.set_page_config(page_title='TacticTwin · Football AI Studio',page_icon='⚽',layout='wide',initial_sidebar_state='expanded')
ROOT=Path(__file__).resolve().parent
DEMO=ROOT/'data'/'demo'/'states.jsonl'
OUTPUTS=ROOT/'outputs'/'user_runs'
OUTPUTS.mkdir(parents=True,exist_ok=True)

st.markdown('''<style>
.block-container {padding-top: 1.8rem;max-width:1400px}
div[data-testid="stMetricValue"]{font-size:1.55rem}
</style>''',unsafe_allow_html=True)
st.title('⚽ TacticTwin')
st.caption('Football tactical analysis • video processing • evidence-labelled recommendations • what-if simulations')

@st.cache_data(show_spinner=False,max_entries=6)
def get_frames(path,mtime):
    frames=[]; counters={}
    for f in load_jsonl(path,max_frames=12000):
        n=counters.get(f.match_id,0)
        if f.source not in ('synthetic','football_vision') and n and f.frame % max(1,int(f.fps*2)):
            continue
        if n>=1300:continue
        frames.append(f);counters[f.match_id]=n+1
    return frames


@st.cache_data(show_spinner=False,max_entries=72)
def cached_pitch_png(frame,options,title):
    import io
    import matplotlib.pyplot as plt
    from tactictwin.visualize import pitch_figure
    fig=pitch_figure(frame,options,title)
    buffer=io.BytesIO()
    fig.savefig(buffer,format='png',dpi=120,facecolor=fig.get_facecolor())
    plt.close(fig)
    return buffer.getvalue()


def make_grid(first):
    import cv2
    picture=first.copy();h,w=picture.shape[:2]
    for i in range(1,10):
        x=int(w*i/10);y=int(h*i/10)
        cv2.line(picture,(x,0),(x,h-1),(200,200,200),1)
        cv2.line(picture,(0,y),(w-1,y),(200,200,200),1)
        cv2.putText(picture,str(x),(x+2,15),cv2.FONT_HERSHEY_SIMPLEX,.45,(255,255,255),1)
        cv2.putText(picture,str(y),(2,y+14),cv2.FONT_HERSHEY_SIMPLEX,.45,(255,255,255),1)
    return cv2.cvtColor(picture,cv2.COLOR_BGR2RGB)


def store_upload(upload):
    """Content-address video imports; repeated uploads reuse their decoded preview."""
    from tactictwin.video_ui import safe_video_extension,probe_video
    suffix=safe_video_extension(upload.name)
    temporary=OUTPUTS/('incoming_'+uuid.uuid4().hex[:12])
    temporary.mkdir(parents=True,exist_ok=False)
    pending=temporary/('input'+suffix)
    digest=hashlib.sha256()
    upload.seek(0)
    try:
        with pending.open('wb') as out:
            while True:
                block=upload.read(1024*1024)
                if not block:break
                digest.update(block)
                out.write(block)
        identity=digest.hexdigest()[:20]
        folder=OUTPUTS/(identity+'_'+suffix.lstrip('.'))
        filename=folder/('input'+suffix)
        if folder.exists() and filename.is_file() and filename.stat().st_size==upload.size:
            shutil.rmtree(temporary,ignore_errors=True)
            meta_path=folder/'video_metadata.json'
            if meta_path.exists() and (folder/'preview.jpg').exists():
                return {'path':str(filename),'folder':str(folder),
                        'meta':json.loads(meta_path.read_text('utf-8')),
                        'name':upload.name,'size':upload.size,'sha256_prefix':identity}
        else:
            if folder.exists():shutil.rmtree(folder)
            temporary.rename(folder)
        meta=probe_video(filename)
        from PIL import Image
        Image.fromarray(make_grid(meta.pop('first_frame_bgr'))).save(folder/'preview.jpg',quality=86)
        (folder/'video_metadata.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
        return {'path':str(filename),'folder':str(folder),'meta':meta,
                'name':upload.name,'size':upload.size,'sha256_prefix':identity}
    finally:
        upload.seek(0)
        if temporary.exists():shutil.rmtree(temporary,ignore_errors=True)


def gpu_status():
    try:
        import torch
        return {'cuda':bool(torch.cuda.is_available()),
                'torch':str(torch.__version__),
                'gpu':torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}
    except (ImportError,RuntimeError) as exc:
        return {'cuda':False,'torch':str(exc),'gpu':None}


def session_yolo(weights):
    # Session-scoped cache: do not reload the same model on every analysis,
    # and do not share mutable ByteTrack state across other browser sessions.
    cache=st.session_state.get('_cached_detector')
    if cache and cache[0]==weights:return cache[1]
    from ultralytics import YOLO
    detector=YOLO(weights)
    st.session_state['_cached_detector']=(weights,detector)
    return detector


def get_device(preference):
    if preference=='cpu':return 'cpu'
    try:
        import torch
        if torch.cuda.is_available():return '0'
        if preference=='gpu':raise RuntimeError('CUDA is not available in this PyTorch environment. Choose CPU or reinstall CUDA PyTorch.')
    except ImportError:
        if preference=='gpu':raise RuntimeError('PyTorch is missing')
    return 'cpu'


with st.sidebar:
    st.header('Workspace')
    data_source=st.radio('Tracking data',['Synthetic demo','Processed uploaded video','Local tracking JSONL'],index=0)
    if data_source=='Synthetic demo':
        selected_path=str(DEMO)
    elif data_source=='Processed uploaded video':
        video_result=st.session_state.get('video_result')
        selected_path=video_result.get('states_path','') if video_result else ''
        if not selected_path:st.info('Upload and process a calibrated video to unlock metric tactical analysis.')
    else:
        selected_path=st.text_input('Path to canonical tracking JSONL',str(DEMO))
    estimator_path=st.text_input('Optional trusted completion model (.joblib)','',help='Only load your own trusted locally trained model files. Never load an unknown pickle.')
    st.caption('A model score is only meaningful after held-out-match evaluation. Alternative tactical outcomes remain hypothetical.')

# Streamlit tabs execute every tab body on every rerun. Only render the active page.
PAGES=['🎬 Upload & analyze video','📊 Tactical studio','🧪 Scientific verification','❓ How to use']
active_page=st.radio('Workspace page',PAGES,index=0,horizontal=True,label_visibility='collapsed',key='active_page')

if active_page=='🎬 Upload & analyze video':
    st.subheader('Analyze your own football video')
    st.write('Upload MP4/MOV/AVI/MKV/M4V footage. The local YOLO detector identifies players and the ball and produces a tracking overlay. Match-level tactical scoring additionally requires **fixed-camera pitch calibration**.')
    st.info('Start with a 10–20-second football clip. YOLO weights may download once on the first run. Moving broadcast cameras require a dedicated per-frame calibration pipeline.')
    upload=st.file_uploader('Select match video (up to 600 MB)',type=['mp4','mov','avi','mkv','m4v'],key='video_upload')
    if upload:
        prepared=st.session_state.get('prepared_video')
        same=prepared and (prepared['name'],prepared['size'])==(upload.name,upload.size)
        if not same:st.warning('New video selected. Select Prepare video before running analysis.')
        if st.button('1. Prepare video and show calibration reference',type='primary'):
            try:
                with st.spinner('Reading video header and preparing pitch reference'):
                    prepared=store_upload(upload)
                st.session_state['prepared_video']=prepared
                st.success('Video prepared. Configure detection and optional calibration below.')
            except (ValueError,OSError) as exc:st.error(f'Video error: {exc}')
    prepared=st.session_state.get('prepared_video')
    if prepared:
        meta=prepared['meta']
        c1,c2,c3,c4=st.columns(4)
        c1.metric('Resolution',f"{meta['width']}×{meta['height']}")
        c2.metric('FPS',f"{meta['fps']:.1f}")
        c3.metric('Frames (approx.)',meta['frames'])
        c4.metric('Duration',f"{meta['duration_s']} s" if meta['duration_s'] else 'unknown')
        st.image(str(Path(prepared['folder'])/'preview.jpg'),caption='Pixel coordinate grid. Landmarks must correspond to actual known pitch features.',use_container_width=True)
        st.subheader('Video detection options')
        hardware=gpu_status()
        if hardware['cuda']:
            st.success(f"NVIDIA CUDA active: {hardware['gpu']} · PyTorch {hardware['torch']}")
        else:
            st.error('⚠️ GPU NOT enabled for PyTorch. YOLO is running on CPU and may be dramatically slower. ' 
                     'Run check_gpu_windows.bat, then enable_cuda_windows.bat to opt in to installing CUDA PyTorch. ' 
                     'Restart the app afterward.')
        p1,p2,p3,p4=st.columns(4)
        with p1:weights=st.selectbox('YOLO weights',['yolo11n.pt','yolo11s.pt','Custom local weights'])
        with p2:dev=st.selectbox('Compute device',['auto','gpu','cpu'])
        with p3:max_frames=st.select_slider('Analyze up to N frames',[60,120,240,360,600,1200,2400],value=240)
        with p4:confidence=st.slider('Detection threshold',0.1,.75,.20,.05)
        quality_profile=st.radio('Performance / fidelity',
            ['Quality · original 640px, FP32, every frame',
             'Balanced · 640px, every frame, GPU FP16 + faster flow',
             'Fast preview · 512px, GPU FP16 + faster flow'],
            index=1 if hardware['cuda'] else 0,
            help='Quality preserves detector precision, resolution and all frames. Balanced preserves detector resolution/frames but makes small numerical/optical-flow changes. Fast preview may miss small objects.')
        quality_map={'Quality · original 640px, FP32, every frame':'quality',
                     'Balanced · 640px, every frame, GPU FP16 + faster flow':'balanced',
                     'Fast preview · 512px, GPU FP16 + faster flow':'fast'}
        run_profile=quality_map[quality_profile]
        use_cache=st.checkbox('Reuse completed analysis if same video and settings',value=True)
        if weights=='Custom local weights':
            custom_weights=st.text_input('Absolute local path to trusted .pt file')
            weights=custom_weights.strip()
        use_calibration=st.checkbox('I have fixed-camera footage and want pitch-metre analytics',value=False)
        calib=None;team0='home';team1='away';home_attack=1
        if use_calibration:
            st.warning('Calibration MUST be measured from real visible field landmarks. Example/default coordinates are NOT a calibrated video. Do not use for broadcast pan/zoom/cut footage.')
            st.write('Use four or more non-collinear **known pitch landmarks**, e.g. corners of the penalty area. Pixel points and pitch points must refer to exactly the same landmarks. Metric coordinates have (0,0) at pitch centre, ±52.5 m along X, ±34 m along Y.')
            choice=st.radio('Calibration source',['Upload JSON landmarks','Enter four landmark pairs'],horizontal=True)
            if choice=='Upload JSON landmarks':
                calib_upload=st.file_uploader('Calibration JSON (image_points and pitch_points_m)',type=['json'],key='calib_upload')
                if calib_upload:
                    try:calib=json.loads(calib_upload.getvalue().decode('utf8'))
                    except (ValueError,UnicodeDecodeError) as exc:st.error(f'Invalid JSON: {exc}')
            else:
                import pandas as pd
                w=meta['width'];h=meta['height']
                example=[
                    {'Landmark':'A (edit)','pixel_x':int(w*.15),'pixel_y':int(h*.2),'pitch_x_m':-52.5,'pitch_y_m':-34.},
                    {'Landmark':'B (edit)','pixel_x':int(w*.85),'pixel_y':int(h*.2),'pitch_x_m':52.5,'pitch_y_m':-34.},
                    {'Landmark':'C (edit)','pixel_x':int(w*.85),'pixel_y':int(h*.85),'pitch_x_m':52.5,'pitch_y_m':34.},
                    {'Landmark':'D (edit)','pixel_x':int(w*.15),'pixel_y':int(h*.85),'pitch_x_m':-52.5,'pitch_y_m':34.},
                ]
                editor=st.data_editor(pd.DataFrame(example),hide_index=True,num_rows='dynamic',key='calib_table')
                if len(editor)>=4:
                    calib={'image_points':editor[['pixel_x','pixel_y']].values.tolist(),
                           'pitch_points_m':editor[['pitch_x_m','pitch_y_m']].values.tolist()}
            a,b=st.columns(2)
            with a:team0=st.selectbox('Jersey cluster 0 maps to',['home','away'])
            with b:home_attack=st.selectbox('Home attacks toward',[1,-1],format_func=lambda x:'Right (+X)' if x==1 else 'Left (−X)')
            team1='away' if team0=='home' else 'home'
            confirmed=st.checkbox('I verified the landmark pairs, attack direction and team labels manually',value=False)
            if calib:
                try:
                    from tactictwin.video_ui import validate_calibration
                    calib=validate_calibration(calib,w,h)
                    st.caption(f"Calibration median reference-point error: {calib['median_reprojection_error_m']} m (in-sample; not independent accuracy).")
                except (ValueError,KeyError,TypeError) as exc:
                    st.error('Calibration invalid: '+str(exc));calib=None
        else:confirmed=True
        if st.button('2. Run YOLO analysis locally',type='primary',disabled=bool(use_calibration and (not calib or not confirmed))):
            if not weights or (weights.endswith('.pt') and weights not in ('yolo11n.pt','yolo11s.pt') and not Path(weights).is_file()):
                st.error('Choose a built-in model or a valid local model checkpoint.')
            else:
                try:
                    from tactictwin.video_ui import run_video_pipeline,ensure_browser_mp4
                    device=get_device(dev)
                    config_identity=json.dumps({'path':prepared['path'],'weights':weights,'device':device,
                        'frames':max_frames,'conf':confidence,'calibration':calib,'team0':team0,
                        'direction':home_attack,'profile':run_profile},sort_keys=True)
                    run_key=hashlib.sha256(config_identity.encode('utf-8')).hexdigest()
                    run_dir=Path(prepared['folder'])/'results'/run_key[:20]
                    manifest=run_dir/'manifest.json'
                    cached=st.session_state.get('video_result')
                    if not (cached and cached.get('run_key')==run_key) and manifest.is_file():
                        try:cached=json.loads(manifest.read_text(encoding='utf-8'))
                        except (ValueError,OSError):cached=None
                    if (use_cache and cached and cached.get('run_key')==run_key and
                            Path(cached.get('video_path','')).is_file()):
                        st.info('Reusing the completed analysis — no new YOLO run needed.')
                        st.session_state['video_result']=cached
                    else:
                        calibration_path=None
                        if calib:
                            calibration_path=Path(prepared['folder'])/'calibration.json'
                            calibration_path.write_text(json.dumps(calib,indent=2),encoding='utf8')
                        progressbar=st.progress(0,text='Loading YOLO weights (first run may download model files)')
                        detector=session_yolo(weights)
                        def track_progress(n,total):
                            if total:progressbar.progress(min(100,round(n/total*100)),text=f'Processing frame {n}/{total}')
                            else:progressbar.progress(min(99,round(100*n/max_frames)),text=f'Processing frame {n}')
                        with st.spinner('Running object detection and tracking locally'):
                            result=run_video_pipeline(prepared['path'],run_dir,model=weights,
                                    device=device,max_frames=max_frames,confidence=confidence,
                                    calibration=calibration_path,team0=team0,team1=team1,
                                    home_attacks=home_attack,progress=track_progress,
                                    injected_model=detector,profile=run_profile,browser_ready=True)
                        if result['summary'].get('browser_ready'):
                            result['browser_video']=result['video_path']
                            result['playback_message']='H.264 encoded during inference — no second video conversion.'
                        else:
                            result['browser_video'],msg=ensure_browser_mp4(Path(result['video_path']))
                            result['browser_video']=str(result['browser_video'])
                            result['playback_message']=msg
                        result['run_key']=run_key
                        manifest.parent.mkdir(parents=True,exist_ok=True)
                        manifest.write_text(json.dumps(result,indent=2,default=str),encoding='utf-8')
                        st.session_state['video_result']=result
                        progressbar.progress(100,text='Analysis complete')
                        st.success('Video processed. Review the output and, if calibrated, select Processed uploaded video from the sidebar.')
                except (ImportError,RuntimeError,ValueError,OSError) as exc:
                    st.error(f'Cannot run video analysis: {exc}')
                    st.caption('Verify: pip install -e ".[app,vision]" and install CUDA-enabled PyTorch for GPU, or select CPU.')
    result=st.session_state.get('video_result')
    if result:
        st.divider();st.subheader('Processed results')
        summary=result['summary']
        st.write({'processed_frames':summary['frames'],'video_fps':summary['fps'],
                  'pitch_calibrated':summary['calibrated'],
                  'tracking_csv':result['csv_path']})
        pcol1,pcol2,pcol3=st.columns(3)
        pcol1.metric('Processing wall time',f"{summary.get('processing_wall_s',0):.1f} s")
        pcol2.metric('Analysis throughput',f"{summary.get('effective_fps',0):.1f} frames/s")
        pcol3.metric('Profile',result.get('performance_profile','legacy').capitalize())
        with st.expander('Performance breakdown'):
            st.json(summary.get('stages_s',{}))
        for warn in result['warnings']:st.warning(warn)
        clip=Path(result['browser_video'])
        if clip.exists() and clip.stat().st_size:
            st.caption(result.get('playback_message',''))
            st.video(str(clip))
            with clip.open('rb') as vf:
                st.download_button('Download annotated MP4',vf,file_name='tactictwin_annotated.mp4',mime='video/mp4')
        csv_file=Path(result['csv_path'])
        if csv_file.exists():
            with csv_file.open('rb') as cf:
                st.download_button('Download tracking CSV',cf,file_name='tactictwin_tracks.csv',mime='text/csv')
        if result.get('states_path'):
            st.success(f"Pitch states exported: {result['states_path']}")
            with open(result['states_path'],'rb') as ff:
                st.download_button('Download pitch-state JSONL',ff,file_name='tactictwin_pitch_states.jsonl')
            st.caption('To explore tactical advice: choose “Processed uploaded video” in the left sidebar.')

if active_page=='📊 Tactical studio':
    st.subheader('Tactical decision studio')
    if not selected_path or not Path(selected_path).is_file():
        st.info('Choose the synthetic demo, import your own canonical tracking JSONL, or upload calibrated video.')
    else:
        try:
            frames=get_frames(selected_path,Path(selected_path).stat().st_mtime_ns)
        except (OSError,ValueError,KeyError,TypeError,json.JSONDecodeError) as exc:
            st.error(f'Unable to load tracking states: {exc}');frames=[]
        if not frames:st.warning('No usable tracking frames.')
        else:
            import pandas as pd
            import matplotlib.pyplot as plt
            from tactictwin.visualize import pitch_figure
            from tactictwin.spatial import pass_options,pressure_on_carrier
            from tactictwin.advisor import recommendations,evidence_status
            from tactictwin.world import ensemble_rollout,rollout_pitch_frame
            match_ids=sorted(set(f.match_id for f in frames))
            c1,c2,c3=st.columns([1,2,1])
            with c1:match_id=st.selectbox('Match',match_ids)
            subset=[f for f in frames if f.match_id==match_id]
            with c2:frame_i=st.slider('Moment',0,len(subset)-1,min(20,len(subset)-1))
            f=subset[frame_i]
            with c3:st.metric('Tracked players',len(f.players))
            from dataclasses import replace
            with st.expander('Correct missing/wrong possession or team IDs (optional)',expanded=False):
                st.caption('Manual correction of imperfect YOLO detections. These overrides are user hypotheses, not observed ground truth.')
                manual_owner=st.selectbox('Possessing player',['Use detector estimate']+[p.id for p in f.players],key='manual_owner')
                if manual_owner!='Use detector estimate':
                    chosen_manual=f.player(manual_owner)
                    f=replace(f,possession_id=manual_owner,
                              ball=f.ball if f.ball is not None else (chosen_manual.x,chosen_manual.y),ball_observed=False)
                    st.warning('Possession manually overridden; ball coordinates may be a proxy rather than a detected ball.')
                edit_teams=st.checkbox('Edit player team assignments manually',value=False)
                if edit_teams and f.players:
                    team_table=pd.DataFrame([{'player_id':p.id,'team':p.team} for p in f.players])
                    team_table=st.data_editor(team_table,hide_index=True,key=f'team_{f.match_id}_{f.frame}',disabled=['player_id'])
                    mapping={str(row['player_id']):str(row['team']) for _,row in team_table.iterrows()}
                    if any(team not in ('home','away','unknown') for team in mapping.values()):
                        st.error('Team must be home, away or unknown; ignoring edits.')
                    else:
                        f=replace(f,players=tuple(replace(p,team=mapping[p.id],provenance='estimated') for p in f.players))
            status=evidence_status(f)
            if f.source=='synthetic':st.warning('SYNTHETIC DEMO — this is invented football data, not real-match tactical evidence.')
            else:st.info(f"{status['level']} — {status['reason']}")
            estimator=None
            if estimator_path:
                if not Path(estimator_path).is_file():st.warning('Completion model file does not exist; using the spatial heuristic.')
                else:
                    try:
                        from tactictwin.baseline import load_estimator
                        estimator=load_estimator(estimator_path)
                    except Exception as exc:st.error(f'Could not load trusted model: {exc}')
            try:
                ranked=recommendations(f,estimator=estimator)
                opts=pass_options(f,estimator)
            except (ValueError,KeyError,RuntimeError) as exc:
                st.warning(f'Model could not score this provider: {exc}; reverting to geometric baseline.')
                estimator=None
                ranked=recommendations(f)
                opts=pass_options(f)
            left,right=st.columns([1.5,1],gap='large')
            with left:
                st.image(cached_pitch_png(f,opts,f'{f.match_id} | frame {f.frame} | {f.source}'),use_container_width=True)
            with right:
                carrier=f.player(f.possession_id)
                st.markdown('#### Current game state')
                st.write({'possessing_player':f.possession_id,'team':carrier.team if carrier else 'unknown',
                          'ball_visible':f.ball_observed,'carrier_pressure':pressure_on_carrier(f)})
                st.markdown('#### Ranked tactical suggestions')
                st.caption('NOT proven best actions. Expected-threat utility relies on an assumed turnover penalty and potentially uncalibrated pass scores.')
                if ranked:
                    st.dataframe(pd.DataFrame(ranked)[['rank','receiver_id','estimated_success_score','expected_threat_gain_if_completed','decision_utility_proxy','forward_metres']],
                                 hide_index=True,use_container_width=True)
                    for r in ranked[:3]:
                        st.markdown(f"**#{r['rank']} Pass to {r['receiver_id']}** — "+'; '.join(r['reasoning']))
                else:st.warning('No known possessing player and teammate candidates; cannot recommend passes.')
            st.divider();st.markdown('### Tactical what-if: reposition a player')
            st.caption('Edit positions to test changes in estimated passing value under a scripted defensive response.')
            if f.players:
                from tactictwin.counterfactual import compare_scenarios
                p1,p2,p3,p4=st.columns(4)
                with p1:chosen_id=st.selectbox('Move player',[p.id for p in f.players])
                chosen=f.player(chosen_id)
                with p2:mx=st.number_input('New X (m)',min_value=-52.5,max_value=52.5,value=float(chosen.x),step=1.)
                with p3:my=st.number_input('New Y (m)',min_value=-34.,max_value=34.,value=float(chosen.y),step=1.)
                with p4:response=st.selectbox('Defensive response',['static','marker_follows','lane_cover'])
                horizon=st.slider('Time allowed for repositioning (s)',.5,5.,2.,.5)
                if st.button('Evaluate tactical edit'):
                    try:
                        changed=compare_scenarios(f,chosen_id,mx,my,response,horizon_s=horizon,estimator=estimator)
                        new=changed['edited_frame']
                        e1,e2=st.columns([1.4,1])
                        with e1:
                            fig=pitch_figure(new,pass_options(new,estimator),title='Counterfactual: assumed repositioning')
                            st.pyplot(fig,use_container_width=True);plt.close(fig)
                        with e2:
                            st.dataframe(pd.DataFrame(changed['changes']),hide_index=True,use_container_width=True)
                        st.warning(changed['assumptions']['label']+': not a causal prediction.')
                    except (ValueError,RuntimeError) as exc:st.warning(str(exc))
            st.divider();st.markdown('### Alternative futures: uncertainty-aware pass simulation')
            st.caption('Generate physically constrained futures under multiple defender and ball-speed assumptions. Frequencies are sensitivity statistics, **not** real-world probabilities.')
            if f.player(f.possession_id) and f.eligible_receivers():
                v1,v2,v3=st.columns(3)
                receivers=[p.id for p in f.eligible_receivers()]
                with v1:receiver=st.selectbox('Hypothetical receiver',receivers)
                with v2:policy=st.selectbox('Defensive scenario',['mixed','mark_lane','press_carrier','static'])
                with v3:draws=st.select_slider('Simulation draws',[20,40,80,160,320],value=40)
                sim_key=f'{f.match_id}:{f.period}:{f.frame}:{receiver}:{policy}:{draws}'
                if st.button('Generate alternative match futures',type='primary'):
                    with st.spinner('Simulating bounded trajectories'):
                        try:
                            result_world=ensemble_rollout(f,receiver,draws=draws,defender_policy=policy)
                            st.session_state['world_ensemble']=(sim_key,result_world)
                        except (ValueError,RuntimeError) as exc:st.error(str(exc))
                saved=st.session_state.get('world_ensemble')
                if saved and saved[0]==sim_key:
                    ensemble=saved[1];samples=ensemble['examples']
                    t1,t2,t3=st.columns(3)
                    t1.metric('Under-assumption completion fraction',f"{100*ensemble['completion_fraction_under_assumptions']:.0f}%")
                    t2.metric('Median simulated duration',f"{ensemble['duration_s_p05_p50_p95'][1]:.2f} s")
                    t3.metric('Policy variants',len(ensemble['policies_used']))
                    st.warning(ensemble['warning'])
                    ex_i=st.selectbox('Inspect simulated variation',list(range(len(samples))),format_func=lambda i:f"Variation {i+1} • {samples[i]['policy']} • "+('received' if samples[i]['outcome']['reached_receiver'] else 'intercepted'))
                    sample=samples[ex_i]
                    moment=st.slider('Simulation time step',0,len(sample['trajectory'])-1,len(sample['trajectory'])-1)
                    pic=rollout_pitch_frame(f,sample,moment)
                    fig=pitch_figure(pic,[],title=f"Alternative hypothetical future @ {sample['trajectory'][moment]['t_s']:.1f}s")
                    st.pyplot(fig,use_container_width=True);plt.close(fig)
                    with st.expander('Inspect scenario assumptions and reproducible JSON'):
                        st.json({k:v for k,v in ensemble.items() if k!='examples'})
                        st.download_button('Download all alternative futures (JSON)',json.dumps(ensemble,indent=2),file_name='tactictwin_futures.json',mime='application/json')
                else:st.info('Select a receiver and generate sample futures.')
            else:st.info('An alternative pass requires a known ball carrier and at least one eligible teammate.')

if active_page=='🧪 Scientific verification':
    st.subheader('Scientific verification — real observations only')
    st.write('You can evaluate whether the spatial pass scoring and constant-velocity movement baselines predict *observed* real match events. That does **not** validate the unobserved outcomes of hypothetical passes.')
    st.caption('Minimum: canonical tracking from at least 3 matches; 30+ manually verified completed/failed passes; consistent team IDs and pitch coordinates. Synthetic data is rejected.')
    s1,s2=st.columns(2)
    with s1:states_eval=st.text_input('Real tracking JSONL',value=str(DEMO),key='eval_states')
    with s2:labels_eval=st.text_input('Verified pass labels CSV',value=str(ROOT/'data'/'passes_template.csv'))
    ev1,ev2=st.columns(2)
    with ev1:
        if st.button('Evaluate observed pass scoring'):
            try:
                from tactictwin.validation import evaluate_passes
                from tactictwin.supervision import load_labels
                states=list(load_jsonl(states_eval))
                report=evaluate_passes(states,load_labels(labels_eval))
                st.json(report)
                st.download_button('Download pass evaluation',json.dumps(report,indent=2),file_name='real_pass_evaluation.json')
            except (ValueError,KeyError,FileNotFoundError) as exc:st.error(str(exc))
    with ev2:
        if st.button('Benchmark observed 1-second trajectories'):
            try:
                from tactictwin.validation import evaluate_constant_velocity
                states=list(load_jsonl(states_eval))
                report=evaluate_constant_velocity(states,horizon_s=1.,stride=25)
                st.json(report)
                st.download_button('Download motion benchmark',json.dumps(report,indent=2),file_name='real_motion_benchmark.json')
            except (ValueError,FileNotFoundError) as exc:st.error(str(exc))
    st.divider()
    st.markdown('#### Evaluate scripted futures against observed attempted passes')
    st.caption('Compares simulated defender endpoint errors with stationary and constant-velocity baselines. The result tests only the action that actually happened, not alternatives.')
    replay_policy=st.selectbox('Defensive replay policy',['mark_lane','press_carrier','static'],key='validate_policy')
    if st.button('Audit observed-pass replay'):
        try:
            from tactictwin.validation import evaluate_observed_pass_replays
            from tactictwin.supervision import load_labels
            states=list(load_jsonl(states_eval))
            report=evaluate_observed_pass_replays(states,load_labels(labels_eval),policy=replay_policy)
            st.json(report)
            st.download_button('Download replay diagnostic',json.dumps(report,indent=2),file_name='real_replay_diagnostic.json')
        except (ValueError,KeyError,FileNotFoundError) as exc:st.error(str(exc))
    st.info('Validation of causal tactical optimality requires intervention evidence or defensible off-policy evaluation—not just an impressive diagram or a low training loss.')

if active_page=='❓ How to use':
    st.markdown('''
#### Recommended first run
1. Explore **Synthetic demo** in the Tactical studio to learn the controls.
2. Choose **Upload & analyze video**, select a short clip, prepare it, and run YOLO detection. The first YOLO invocation may download model weights.
3. Review the annotated video and detection CSV. These work without calibration.
4. For pitch-metre tactical analysis, calibrate a **stationary camera** with 4+ verified image-to-pitch landmark pairs. Then select **Processed uploaded video** in the sidebar.
5. Use the tactical rankings to form hypotheses. Test them against real-match labeled data using **Scientific verification**.

#### Data limitations
- **Most broadcast match clips pan, zoom and cut.** A single fixed homography cannot reliably cover them. These videos support YOLO overlays but not verified metre positions.
- Generic COCO YOLO models detect people and sports balls, not dedicated referee/team roles. Jersey clustering is approximate.
- Ball possession is inferred from detection proximity and can be wrong.
- Scenario futures sample physical parameters and scripted defender responses. They are *illustrations*, not known counterfactuals.

For the original graph, SkillCorner and model-training research controls, open the **Research Lab** page in the sidebar.
''')
