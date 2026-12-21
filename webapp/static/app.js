/* TacticTwin local-first website: browser UI; all analysis is done by Python on this computer. */
'use strict';
const $ = (id) => document.getElementById(id);
const icons = (id) => `<svg class="icon"><use href="#i-${id}"/></svg>`;
const state = {route:'home', dataset:'demo', meta:null, snapshot:null, frameIndex:20, carrierOverride:'', selectedReceiver:'', videoFile:null, calibration:null, currentJob:null, polling:null, sending:false, movePreview:null, scenarioPreview:null,simFastCache:null,hardwareRequested:false,datasetsRequested:false,simTimer:null,simPlaying:false,simPlaybackT:0,simSpeed:1};
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let toastTimer;
function toast(message, error=false){const t=$('toast'); t.textContent=message;t.classList.toggle('error',error);t.setAttribute('role',error?'alert':'status');t.classList.add('visible');clearTimeout(toastTimer);toastTimer=setTimeout(()=>t.classList.remove('visible'),4700)}
async function api(url,opts={}){const res=await fetch(url,{cache:'no-store',...opts});let data;try{data=await res.json()}catch{throw new Error(`Server returned ${res.status} without JSON`)}if(!res.ok){let err=data.detail || data.message || `Request failed (${res.status})`;if(Array.isArray(err))err=err.map(e=>e.msg).join(', ');throw new Error(err)}return data}
async function postJson(path,body){return api(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})}
function showRoute(next){if(next!=='tactics'){haltScenarioMotion();const hud=$('scenarioHud');if(hud)hud.hidden=true}const dialog=$('commandDialog');if(dialog?.open)dialog.close();if(!['home','video','tactics','guide'].includes(next))return;state.route=next;document.querySelectorAll('.page').forEach(e=>e.classList.toggle('shown',e.id==='page-'+next));document.querySelectorAll('.nav-item').forEach(e=>{const active=e.dataset.route===next;e.classList.toggle('active',active);if(active)e.setAttribute('aria-current','page');else e.removeAttribute('aria-current')});$('crumbPage').textContent=({home:'Overview',video:'Video analysis',tactics:'Tactical board',guide:'Getting started'})[next];$('sidebar').classList.remove('open');$('menuBtn').setAttribute('aria-expanded','false');document.title=({home:'Home',video:'Video lab',tactics:'Tactical board',guide:'Help & methods'})[next]+' · TacticTwin';window.location.hash=next;window.scrollTo({top:0,behavior:'smooth'});if(next==='tactics'){if(!state.datasetsRequested){state.datasetsRequested=true;loadDatasetList()}else if(!state.snapshot){loadSnapshot()}}if(next==='video'&&!state.hardwareRequested){state.hardwareRequested=true;loadHardware().catch(()=>{})}}
function bindNav(){document.querySelectorAll('[data-route]').forEach(button=>button.addEventListener('click',()=>showRoute(button.dataset.route)));$('menuBtn').addEventListener('click',()=>($('menuBtn').setAttribute('aria-expanded', String($('sidebar').classList.toggle('open')))));window.addEventListener('hashchange',()=>{const route=window.location.hash.slice(1);if(route&&route!==state.route)showRoute(route)});document.addEventListener('pointerdown',e=>{if($('sidebar').classList.contains('open')&&!$('sidebar').contains(e.target)&&!$('menuBtn').contains(e.target))$('sidebar').classList.remove('open')})}
async function loadHardware(){try{const hw=await api('/api/hardware');$('hardwareChip').innerHTML=icons('cpu')+(hw.cuda?esc(hw.gpu):'CPU mode');$('gpuInfo').textContent=hw.cuda?`✓ ${hw.gpu} · CUDA ready`:'CPU mode · CUDA not detected';$('gpuInfo').style.color=hw.cuda?'#235943':'#985c37';if(hw.cuda)$('profileSelect').value='balanced'}catch(e){$('hardwareChip').textContent='Device status unknown';$('gpuInfo').textContent=e.message}}
function bytes(size){if(!size)return'0 B';return size>=1024*1024?`${(size/1024/1024).toFixed(1)} MB`:`${Math.round(size/1024)} KB`}
function setFile(file){if(!file)return;const allow=['.mp4','.mov','.avi','.mkv','.m4v'];if(!allow.some(ext=>file.name.toLowerCase().endsWith(ext))){toast('Please select an MP4, MOV, AVI, MKV or M4V video.',true);return}if(file.size>600*1024*1024){toast('Choose a video smaller than 600 MB.',true);return}state.videoFile=file;if(state.previewUrl)URL.revokeObjectURL(state.previewUrl);state.previewUrl=URL.createObjectURL(file);$('uploadPreview').src=state.previewUrl;$('uploadPreview').classList.remove('hidden');$('dropTitle').textContent=file.name;$('dropSub').textContent=bytes(file.size)+' · Ready to analyze';$('videoFileInfo').classList.remove('hidden');$('videoFileInfo').innerHTML=`${icons('check')}<span>${esc(file.name)} · ${esc(bytes(file.size))}</span>`;$('analyzeBtn').disabled=false;$('analysisHint').textContent='Ready. Review settings and start processing.'}
function initUpload(){const dz=$('dropzone'),input=$('videoFile');dz.addEventListener('click',()=>input.click());dz.addEventListener('keydown',(e)=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();input.click()}});input.addEventListener('change',()=>setFile(input.files[0]));for(const event of ['dragenter','dragover'])dz.addEventListener(event,e=>{e.preventDefault();dz.classList.add('dragging')});for(const event of ['dragleave','drop'])dz.addEventListener(event,e=>{e.preventDefault();dz.classList.remove('dragging')});dz.addEventListener('drop',e=>setFile(e.dataTransfer.files[0]));$('calibrationToggle').addEventListener('change',e=>$('calibrationFields').classList.toggle('hidden',!e.target.checked));$('analyzeBtn').addEventListener('click',startVideo);$('openVideoTactics').addEventListener('click',async()=>{if(state.currentJob?.result?.dataset_id){await loadDatasetList(state.currentJob.result.dataset_id);showRoute('tactics')}})}
async function startVideo(){if(state.sending||!state.videoFile)return;let calibration='';if($('calibrationToggle').checked){if(!$('calibrationConfirmed').checked){toast('Please verify the calibration landmarks and team labels first.',true);return}const file=$('calibrationFile').files[0];if(!file){toast('Choose a verified calibration JSON file.',true);return}if(file.size>50000){toast('Calibration JSON must be smaller than 50 KB.',true);return}calibration=await file.text();try{const c=JSON.parse(calibration);if(!c.image_points||!c.pitch_points_m)throw Error('Image and pitch points required')}catch(e){toast('Calibration JSON invalid: '+e.message,true);return}}
  state.sending=true;$('analyzeBtn').disabled=true;$('analyzeBtn').innerHTML=icons('refresh')+' Submitting video…';$('jobPanel').classList.remove('hidden');$('resultsPanel').classList.add('hidden');$('jobTitle').textContent='Preparing your analysis';$('jobStage').textContent='Uploading to your local server…';$('jobPercent').textContent='0%';$('jobBar').style.width='0%';
  const form=new FormData();form.append('file',state.videoFile);form.append('model',$('modelSelect').value);form.append('profile',$('profileSelect').value);form.append('device',$('deviceSelect').value);form.append('max_frames',$('framesSelect').value);form.append('confidence','0.20');form.append('team0',$('clusterSelect').value);form.append('home_attacks',$('directionSelect').value);form.append('calibration_json',calibration);
  try{const job=await api('/api/videos/analyze',{method:'POST',body:form});state.currentJob=job;updateJob(job);if(job.status!=='complete')schedulePoll(job.id);else displayResults(job)}catch(e){$('jobTitle').textContent='Could not start';$('jobStage').textContent=e.message;toast(e.message,true)}finally{state.sending=false;$('analyzeBtn').disabled=false;$('analyzeBtn').innerHTML=icons('play')+' Analyze video'}
}
function updateJob(job){state.currentJob=job;const percent=Math.max(0,Math.round((job.progress||0)*100));$('jobPercent').textContent=percent+'%';$('jobBar').style.width=percent+'%';$('jobBar').setAttribute('aria-valuenow',String(percent));$('jobTitle').textContent=job.status==='complete'?'Analysis complete':job.status==='error'?'Processing failed':'Analyzing your video';$('jobStage').textContent=job.status==='error'?(job.error||'Unexpected error'):(job.stage||job.status);$('jobStats').textContent=job.status==='running'?`${job.processed||0} / ${job.total||0} frames analyzed · ${job.device==='0'?'NVIDIA GPU': 'CPU'}`:job.status==='queued'?'Waiting for the processing slot…':job.status==='complete'?'Results ready to explore':job.status==='error'?'Please check your model, CUDA and video codec.':''}
function schedulePoll(id){if(state.polling)clearTimeout(state.polling);async function poll(){try{const job=await api('/api/jobs/'+encodeURIComponent(id));updateJob(job);if(job.status==='complete'){displayResults(job);return}if(job.status==='error'){toast(job.error||'Video processing failed',true);return}state.polling=setTimeout(poll,800)}catch(e){toast('Could not read job progress: '+e.message,true)}}state.polling=setTimeout(poll,500)}
function displayResults(job){if(!job.result)return;const r=job.result;$('resultsPanel').classList.remove('hidden');$('jobPanel').classList.add('hidden');const summary=r.summary||{};$('resultsMetrics').innerHTML=[['Analyzed frames',summary.frames||0],['Speed',`${summary.effective_fps||'?'} FPS`],['Time',`${summary.processing_wall_s||'?'} sec`]].map(([label,val])=>`<div class="metric-tile"><strong>${esc(val)}</strong><span>${esc(label)}</span></div>`).join('');const stageNames={infer_s:'YOLO + tracking',camera_s:'Camera motion',team_s:'Team colours',drawing_s:'Video overlay',writing_s:'Encoder writes',finalize_s:'Encoder finish',projection_s:'Pitch projection',csv_s:'CSV export'};const worst=Object.entries(summary.stages_s||{}).filter(([k,v])=>stageNames[k]&&v>0).sort((a,b)=>b[1]-a[1]).slice(0,4);$('perfBreakdown').innerHTML=worst.length?`<strong>Where processing time went</strong>${worst.map(([key,value])=>`<span>${esc(stageNames[key])}: ${Number(value).toFixed(2)} s</span>`).join('')}`:'';$('resultVideo').src=r.video_url+'?v='+encodeURIComponent(job.id);$('videoDownload').href=r.video_url;$('tracksDownload').href=r.csv_url;$('openVideoTactics').disabled=!r.dataset_id;$('resultsWarnings').innerHTML=(r.warnings||[]).map(w=>`<p>${esc(w)}</p>`).join('');if(!r.dataset_id)$('resultsWarnings').insertAdjacentHTML('beforeend','<p>To unlock metric pitch tactics for this video, provide verified fixed-camera calibration before processing.</p>');toast('Video analysis completed successfully')}
async function loadDatasetList(select){state.datasetsRequested=true;try{const data=await api('/api/datasets');const box=$('datasetSelect');box.innerHTML=data.datasets.map(d=>`<option value="${esc(d.id)}">${esc(d.title)}</option>`).join('');if(select&&data.datasets.some(d=>d.id===select))box.value=select;else if(data.datasets.some(d=>d.id===state.dataset))box.value=state.dataset;state.dataset=box.value;await loadMeta()}catch(e){toast('Could not load tracking datasets: '+e.message,true)}}
async function loadMeta(){try{state.meta=await api(`/api/datasets/${encodeURIComponent(state.dataset)}/meta`);$('frameRange').max=Math.max(0,state.meta.frames-1);state.frameIndex=Math.min(state.frameIndex,state.meta.frames-1);$('frameRange').value=state.frameIndex;$('sideDataset').textContent=state.dataset==='demo'?'Demo Match':state.dataset.startsWith('video')?'Processed Video':'Imported Tracking';$('sideDatasetSub').textContent=state.dataset==='demo'?'Synthetic · Ready to explore':state.meta.source;state.carrierOverride='';if(state.route==='tactics')await loadSnapshot();else state.snapshot=null}catch(e){toast(e.message,true)}}
let snapshotSequence=0, snapshotAbort=null;
async function loadSnapshot(){haltScenarioMotion();const hud=$('scenarioHud');if(hud)hud.hidden=true;const sequence=++snapshotSequence;if(snapshotAbort)snapshotAbort.abort();snapshotAbort=new AbortController();try{const query=new URLSearchParams({index:String(state.frameIndex)});if(state.carrierOverride)query.set('carrier_id',state.carrierOverride);const data=await api(`/api/datasets/${encodeURIComponent(state.dataset)}/frame?${query}`,{signal:snapshotAbort.signal});if(sequence!==snapshotSequence)return;state.snapshot=data;state.movePreview=null;state.scenarioPreview=null;renderSnapshot()}catch(e){if(e.name!=='AbortError'&&sequence===snapshotSequence)toast('Could not display frame: '+e.message,true)}}
function renderSnapshot(){const snap=state.snapshot;if(!snap)return;const f=snap.frame;$('frameRange').max=String(snap.dataset_count-1);$('frameCounter').textContent=`${snap.dataset_index+1} / ${snap.dataset_count}`;$('pitchSource').textContent=f.source==='synthetic'?'Synthetic demo':f.source.replace(/_/g,' ');$('pitchFooterInfo').textContent=`${f.pitch_length} × ${f.pitch_width} metres`;$('statCarrier').textContent=f.possession_id||'Not detected';$('statOptions').textContent=String(snap.options.length);$('statPressure').textContent=snap.pressure?.nearest_defender_m!=null?`${snap.pressure.nearest_defender_m.toFixed(1)} m`:'Unknown';$('statTime').textContent=(f.frame/f.fps).toFixed(1)+' s';const prevCarrier=$('carrierSelect').value;$('carrierSelect').innerHTML=`<option value="">Auto-detected${f.possession_id?' ('+esc(f.possession_id)+')':''}</option>`+f.players.filter(p=>p.team==='home'||p.team==='away').map(p=>`<option value="${esc(p.id)}">${esc(p.id)} · ${esc(p.team)}</option>`).join('');$('carrierSelect').value=state.carrierOverride||'';const options=snap.recommendations.length?snap.recommendations.map(r=>({...r,receiver_id:r.receiver_id,score:r.estimated_success_score,estimated_xt_gain:r.expected_threat_gain_if_completed,forward_m:r.forward_metres,distance_m:r.distance_metres,reasoning:r.reasoning})):snap.options; if(!options.some(o=>o.receiver_id===state.selectedReceiver))state.selectedReceiver=options[0]?.receiver_id||'';
 $('receiverSelect').innerHTML=options.map(o=>`<option value="${esc(o.receiver_id)}">Player ${esc(o.receiver_id)}</option>`).join('');$('receiverSelect').value=state.selectedReceiver;
 $('optionsList').innerHTML=options.length?options.slice(0,7).map((o,i)=>{const score=Math.round(o.score*100);return `<button class="option-row ${o.receiver_id===state.selectedReceiver?'selected':''}" data-receiver="${esc(o.receiver_id)}"><span class="option-rank">${i+1}</span><div><div class="option-name">Pass to ${esc(o.receiver_id)} <span class="status-pill">${o.forward_m>0?`+${esc(o.forward_m)} m forward`:esc(o.forward_m)+' m'}</span></div><div class="option-reason">${esc(o.reasoning?.slice(0,2).join(' · ')||`${o.distance_m} m pass`)}</div></div><div class="option-bar-container"><div class="option-bar"><span style="width:${Math.min(100,Math.max(0,score))}%"></span></div></div><div class="option-score">${score}<small>model score</small></div></button>`}).join(''):'<div class="notice subtle">No pass options yet. Choose a tracked home or away player as the ball carrier.</div>';
 document.querySelectorAll('[data-receiver]').forEach(b=>b.addEventListener('click',()=>selectReceiver(b.dataset.receiver)));
 const lastPlayer=$('movePlayerSelect').value;$('movePlayerSelect').innerHTML=f.players.filter(p=>p.team==='home'||p.team==='away').map(p=>`<option value="${esc(p.id)}">Player ${esc(p.id)} · ${esc(p.team)}</option>`).join('');$('movePlayerSelect').value=f.players.some(p=>p.id===lastPlayer)?lastPlayer:(snap.options[0]?.receiver_id||f.players[0]?.id||'');setMoveCoordinates();$('simResults').classList.add('hidden');$('moveResults').classList.add('hidden');renderPitch(f,snap.options)}
function selectReceiver(id){state.selectedReceiver=id;$('receiverSelect').value=id;document.querySelectorAll('[data-receiver]').forEach(b=>b.classList.toggle('selected',b.dataset.receiver===id));renderPitch(state.movePreview?.edited_frame||state.snapshot.frame,state.snapshot.options)}
function setMoveCoordinates(){const p=state.snapshot?.frame.players.find(p=>p.id===$('movePlayerSelect').value);if(!p)return;$('moveX').value=p.x.toFixed(1);$('moveY').value=p.y.toFixed(1)}
function pitchPoint(f,x,y){return {x:50+(x+f.pitch_length/2)/f.pitch_length*1000,y:38+(f.pitch_width/2-y)/f.pitch_width*640}}
function renderPitch(f,options=[]){state.simFastCache=null;const carrier=f.players.find(p=>p.id===f.possession_id);const id=state.selectedReceiver;const paths=[];if(carrier){const source=pitchPoint(f,carrier.x,carrier.y);const highlight=f.players.find(p=>p.id===id);const targets=highlight?[highlight]:options.slice(0,3).map(o=>f.players.find(p=>p.id===o.receiver_id)).filter(Boolean);for(const target of targets){const point=pitchPoint(f,target.x,target.y);paths.push(`<g><path d="M${source.x.toFixed(1)} ${source.y.toFixed(1)} L${point.x.toFixed(1)} ${point.y.toFixed(1)}" fill="none" stroke="#d9f57a" stroke-width="8" stroke-linecap="round" opacity=".18"/><path d="M${source.x.toFixed(1)} ${source.y.toFixed(1)} L${point.x.toFixed(1)} ${point.y.toFixed(1)}" fill="none" stroke="#e9ffb0" stroke-width="3.6" stroke-dasharray="11 9" stroke-linecap="round" marker-end="url(#pitchArrow)" opacity=".96"/></g>`)} }
 const players=f.players.map(p=>{const c=p.team==='home'?'#73d4ff':p.team==='away'?'#ffa57d':'#d4d9d7',pt=pitchPoint(f,p.x,p.y),carrierCircle=p.id===f.possession_id?`<circle cx="${pt.x}" cy="${pt.y}" r="23" stroke="#d9f57a" stroke-width="3" fill="none" opacity=".92"/><circle cx="${pt.x}" cy="${pt.y}" r="28" fill="none" stroke="#d9f57a" stroke-width="2" opacity=".18"/>`:'' ,selected=p.id===id?`<circle cx="${pt.x}" cy="${pt.y}" r="19" stroke="#fff5a8" stroke-width="2.5" fill="none" stroke-dasharray="4 4"/>`:'';return `<g class="pitch-player" data-player="${esc(p.id)}" data-origin-x="${pt.x.toFixed(3)}" data-origin-y="${pt.y.toFixed(3)}" style="cursor:pointer" tabindex="0" role="button" aria-label="Select player ${esc(p.id)}"><title>${esc(p.team)} player ${esc(p.id)} · ${p.x.toFixed(1)}, ${p.y.toFixed(1)} m</title>${carrierCircle}${selected}<circle cx="${pt.x}" cy="${pt.y}" r="15.8" fill="rgba(0,0,0,.22)"/><circle cx="${pt.x}" cy="${pt.y}" r="12.5" fill="${c}" stroke="#133229" stroke-width="2.3" filter="url(#playerGlow)"/><circle cx="${pt.x-3.8}" cy="${pt.y-4.2}" r="3.3" fill="rgba(255,255,255,.22)"/><text x="${pt.x}" y="${pt.y+3.5}" text-anchor="middle" fill="#0f1720" font-size="9.8" font-family="sans-serif" font-weight="800">${esc(p.id).slice(-3)}</text></g>`}).join('');let ball='';if(f.ball){const p=pitchPoint(f,f.ball[0],f.ball[1]);ball=`<g data-sim-ball data-origin-x="${p.x.toFixed(3)}" data-origin-y="${p.y.toFixed(3)}"><circle cx="${p.x}" cy="${p.y}" r="12" fill="#f6f7cd" opacity=".12"/><circle cx="${p.x}" cy="${p.y}" r="6.3" fill="#fff6b1" stroke="#0d2423" stroke-width="2.2"/><circle cx="${p.x-1.3}" cy="${p.y-1.2}" r="2.3" fill="rgba(255,255,255,.56)"/></g>`}
 $('pitchContainer').innerHTML=`<svg viewBox="0 0 1100 715" xmlns="http://www.w3.org/2000/svg" aria-label="Interactive football pitch"><defs><marker id="pitchArrow" markerWidth="10" markerHeight="10" refX="7" refY="4" orient="auto"><path d="M0 0 L7 4 L0 8" fill="none" stroke="#eefbb5" stroke-width="1.5"/></marker><linearGradient id="grassFade" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#215f4e"/><stop offset="55%" stop-color="#1c5749"/><stop offset="100%" stop-color="#123b30"/></linearGradient><radialGradient id="pitchGlow" cx="50%" cy="50%" r="70%"><stop offset="0%" stop-color="rgba(255,255,255,.10)"/><stop offset="100%" stop-color="rgba(0,0,0,.00)"/></radialGradient><pattern id="grass" width="160" height="715" patternUnits="userSpaceOnUse"><rect width="80" height="715" fill="#245f4f"/><rect x="80" width="80" height="715" fill="#1b5547"/></pattern><filter id="playerGlow" x="-60%" y="-60%" width="220%" height="220%"><feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#06120d" flood-opacity=".45"/></filter></defs><rect x="8" y="8" width="1084" height="699" rx="22" fill="#0d211a"/><rect x="18" y="18" width="1064" height="679" rx="18" fill="#0c1712"/><image href="/assets/visuals/pitch_grass.webp" x="50" y="38" width="1000" height="640" preserveAspectRatio="none"/><rect x="50" y="38" width="1000" height="640" rx="12" fill="url(#grass)" opacity=".25"/><rect x="50" y="38" width="1000" height="640" rx="12" fill="url(#grassFade)" opacity=".68"/><rect x="50" y="38" width="1000" height="640" rx="12" fill="url(#pitchGlow)" opacity=".6"/><path d="M550 38v640 M50 38H1050V678H50z" fill="none" stroke="#deecd7" stroke-width="2.4" opacity=".94"/><circle cx="550" cy="358" r="91" stroke="#deecd7" stroke-width="2.2" fill="none" opacity=".94"/><circle cx="550" cy="358" r="4" fill="#deecd7"/><rect x="50" y="168" width="157" height="380" stroke="#deecd7" stroke-width="2.2" fill="none" opacity=".94"/><rect x="893" y="168" width="157" height="380" stroke="#deecd7" stroke-width="2.2" fill="none" opacity=".94"/><rect x="50" y="272" width="52" height="172" stroke="#deecd7" stroke-width="2.2" fill="none" opacity=".94"/><rect x="998" y="272" width="52" height="172" stroke="#deecd7" stroke-width="2.2" fill="none" opacity=".94"/><circle cx="155" cy="358" r="4" fill="#deecd7"/><circle cx="945" cy="358" r="4" fill="#deecd7"/><rect x="50" y="38" width="1000" height="640" rx="12" fill="none" stroke="rgba(255,255,255,.06)" stroke-width="12"/><g>${paths.join('')}</g><g>${players}</g>${ball}</svg>`;
 $('pitchContainer').querySelectorAll('[data-player]').forEach(el=>{const handler=()=>{const clicked=f.players.find(p=>p.id===el.dataset.player);if(clicked?.team===carrier?.team&&clicked.id!==carrier.id)selectReceiver(clicked.id);else if(clicked?.team==='home'||clicked?.team==='away'){state.carrierOverride=clicked.id;loadSnapshot()}};el.addEventListener('click',handler);el.addEventListener('keydown',e=>{if(e.key==='Enter'){handler()}})})}

/* During simulation playback, move the existing SVG actors rather than recreating
   the textured pitch and re-registering all 22 player listeners each step. */
function prepareSimPitch(frame){
  renderPitch(frame,[]);
  const svg=$('pitchContainer').querySelector('svg');
  if(!svg)return;
  const players=new Map();
  svg.querySelectorAll('.pitch-player[data-player]').forEach(el=>players.set(el.dataset.player,{
    el,x:Number(el.dataset.originX),y:Number(el.dataset.originY)
  }));
  const ball=svg.querySelector('[data-sim-ball]');
  state.simFastCache={svg,players,ball,ballX:ball?Number(ball.dataset.originX):0,ballY:ball?Number(ball.dataset.originY):0};
}
function fastSimPitch(frame){
  const cache=state.simFastCache;
  if(!cache||cache.svg!==$('pitchContainer').querySelector('svg')){
    prepareSimPitch(frame);return;
  }
  for(const player of frame.players){
    const actor=cache.players.get(player.id);
    if(!actor)continue;
    const pt=pitchPoint(frame,player.x,player.y);
    actor.el.setAttribute('transform',`translate(${(pt.x-actor.x).toFixed(3)} ${(pt.y-actor.y).toFixed(3)})`);
  }
  if(cache.ball&&frame.ball){
    const pt=pitchPoint(frame,frame.ball[0],frame.ball[1]);
    cache.ball.setAttribute('transform',`translate(${(pt.x-cache.ballX).toFixed(3)} ${(pt.y-cache.ballY).toFixed(3)})`);
  }
}
/* Render backend trajectories with continuous interpolation. This changes only
   presentation: the physics, positions and outcomes come from Python. */
function haltScenarioMotion(){
  if(state.simTimer!==null){cancelAnimationFrame(state.simTimer);state.simTimer=null}
  state.simPlaying=false;
  const play=$('simPlay');if(play){play.textContent='▶ Play sequence';play.setAttribute('aria-pressed','false')}
}
function scenarioPointAt(trajectory, seconds){
  if(!trajectory.length)return null;
  const last=trajectory.length-1;
  if(seconds<=Number(trajectory[0].t_s))return {...trajectory[0]};
  if(seconds>=Number(trajectory[last].t_s))return {...trajectory[last]};
  let hi=1;
  while(hi<trajectory.length && Number(trajectory[hi].t_s)<seconds)hi++;
  const before=trajectory[hi-1],after=trajectory[hi];
  const dt=Math.max(1e-6,Number(after.t_s)-Number(before.t_s));
  const alpha=Math.max(0,Math.min(1,(seconds-Number(before.t_s))/dt));
  const lerp=(a,b)=>Number(a)+(Number(b)-Number(a))*alpha;
  const positions={};
  for(const id of new Set([...Object.keys(before.player_positions||{}),...Object.keys(after.player_positions||{})])){
    const a=(before.player_positions||{})[id]||(after.player_positions||{})[id];
    const b=(after.player_positions||{})[id]||a;
    if(a&&b)positions[id]=[lerp(a[0],b[0]),lerp(a[1],b[1])];
  }
  return {t_s:seconds,ball_x:lerp(before.ball_x,after.ball_x),ball_y:lerp(before.ball_y,after.ball_y),player_positions:positions};
}
function buildScenarioTrail(example,base){
  const svg=$('pitchContainer').querySelector('svg');
  if(!svg)return;
  svg.querySelector('#sim-trajectory')?.remove();
  const steps=example.trajectory||[];
  if(steps.length<2)return;
  const pathData=steps.map((point,i)=>{
    const xy=pitchPoint(base,point.ball_x,point.ball_y);
    return `${i===0?'M':'L'}${xy.x.toFixed(2)} ${xy.y.toFixed(2)}`;
  }).join(' ');
  const ns='http://www.w3.org/2000/svg',layer=document.createElementNS(ns,'g');
  layer.setAttribute('id','sim-trajectory');
  const make=(cls)=>{
    const path=document.createElementNS(ns,'path');
    path.setAttribute('class',cls);path.setAttribute('d',pathData);layer.appendChild(path);return path;
  };
  make('sim-trajectory-glow');make('sim-trajectory-track');const progress=make('sim-trajectory-progress');
  const playerLayer=svg.querySelector('.pitch-player')?.parentNode;
  if(playerLayer&&playerLayer.parentNode)playerLayer.parentNode.insertBefore(layer,playerLayer);
  else svg.appendChild(layer);
  const length=progress.getTotalLength();progress.dataset.length=String(length);
  progress.style.strokeDasharray=String(length);
  progress.style.strokeDashoffset=String(length);
}
function renderScenarioAt(example,seconds){
  const positions=example.trajectory||[];
  if(!positions.length||!state.snapshot)return;
  const end=Math.max(0,Number(positions[positions.length-1].t_s)||0);
  const t=Math.max(0,Math.min(end,Number(seconds)||0));
  const point=scenarioPointAt(positions,t);
  if(!point)return;
  const base=state.snapshot.frame;
  const players=base.players.map(p=>{
    const xy=point.player_positions?.[p.id];return xy?{...p,x:xy[0],y:xy[1]}:p;
  });
  fastSimPitch({...base,players,ball:[point.ball_x,point.ball_y],possession_id:null});
  const slider=$('simStep');if(slider)slider.value=end?String(Math.round(1000*t/end)):'0';
  const label=$('simStepLabel');if(label)label.textContent=`${t.toFixed(2)} seconds · hypothetical movement`;
  const hud=$('scenarioHud');if(hud){hud.hidden=false;$('scenarioHudTime').textContent=`${t.toFixed(2)} s`}
  const progress=$('pitchContainer').querySelector('#sim-trajectory .sim-trajectory-progress');
  if(progress){const length=Number(progress.dataset.length)||0;progress.style.strokeDashoffset=String(length*(1-(end?t/end:1)))}
}
async function simulatePass(){
  haltScenarioMotion();
  if(!state.snapshot||!state.selectedReceiver){toast('Select a pass target first.',true);return}
  const btn=$('simulateBtn');btn.disabled=true;btn.textContent='Simulating alternatives…';
  try{
    const result=await postJson('/api/what-if/pass',{dataset_id:state.dataset,index:state.frameIndex,carrier_id:state.carrierOverride||null,receiver_id:state.selectedReceiver,policy:$('policySelect').value,draws:60});
    state.scenarioPreview=result;
    const box=$('simResults');box.classList.remove('hidden');
    const percent=Math.round(100*result.completion_fraction_under_assumptions);
    const examples=result.examples||[];
    box.innerHTML=`<div class="simulation-result">
      <strong>${percent}%</strong><span>of sampled scenarios reached the receiver</span>
      <p>60 simulated assumptions, not historical completion probabilities. The defender responses are hypothetical.</p>
      <div class="simulation-timeline" id="simulationChoices">${examples.map((s,i)=>`<button type="button" class="sim-choice ${i===0?'active':''}" data-sample="${i}" aria-pressed="${i===0}">${i+1}. ${esc(s.policy)} · ${s.outcome.reached_receiver?'Receiver reached':'Intercepted / incomplete'}</button>`).join('')}</div>
      <div class="sim-playback-shell">
        <div class="sim-playback-top"><strong>Scenario playback</strong><span>MODELLED · NOT MATCH VIDEO</span></div>
        <label for="simStep" class="sr-only">Scrub simulated movement</label>
        <input id="simStep" type="range" value="0" min="0" max="1000" step="1" aria-label="Scrub modelled trajectory"/>
        <div class="scenario-playback">
          <button type="button" id="simPlay" class="scenario-play" aria-pressed="false">▶ Play sequence</button>
          <button type="button" id="simRewind" class="scenario-rewind">↶ Restart</button>
          <select id="simSpeed" aria-label="Playback speed"><option value="0.5">0.5×</option><option value="1" selected>1×</option><option value="1.5">1.5×</option><option value="2">2×</option></select>
        </div>
        <div class="status-pill" id="simStepLabel">0.00 seconds · hypothetical movement</div>
      </div>
      <button type="button" class="text-button" id="resetPitch">Return to original pitch ${icons('refresh')}</button>
    </div>`;
    if(!examples.length){toast('No simulated trajectories returned.',true);return}
    let selected=0;
    state.simPlaybackT=0;
    state.simSpeed=1;
    const current=()=>examples[selected];
    const duration=()=>Math.max(0,Number(current().trajectory.at(-1)?.t_s)||0);
    function restartScenario(){
      haltScenarioMotion();state.simPlaybackT=0;
      const base=state.snapshot.frame;
      prepareSimPitch({...base,ball:base.ball});
      buildScenarioTrail(current(),base);
      renderScenarioAt(current(),0);
      $('scenarioHudTag').textContent=`${current().policy} · modelled movement`;
    }
    $('simulationChoices').querySelectorAll('[data-sample]').forEach(button=>button.addEventListener('click',()=>{
      selected=Number(button.dataset.sample);
      $('simulationChoices').querySelectorAll('button').forEach(b=>{const active=b===button;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active))});
      restartScenario();
    }));
    $('simStep').addEventListener('input',e=>{
      haltScenarioMotion();state.simPlaybackT=duration()*Number(e.target.value)/1000;
      renderScenarioAt(current(),state.simPlaybackT);
    });
    $('simSpeed').addEventListener('change',e=>{state.simSpeed=Math.max(.25,Math.min(3,Number(e.target.value)||1))});
    $('simPlay').addEventListener('click',()=>{
      if(state.simPlaying){haltScenarioMotion();return}
      const end=duration();if(end<=0)return;
      if(state.simPlaybackT>=end)state.simPlaybackT=0;
      state.simPlaying=true;$('simPlay').textContent='Ⅱ Pause';$('simPlay').setAttribute('aria-pressed','true');
      let lastTime=null;
      const animate=timestamp=>{
        if(!state.simPlaying)return;
        if(lastTime!==null)state.simPlaybackT=Math.min(end,state.simPlaybackT+(timestamp-lastTime)*.001*state.simSpeed);
        lastTime=timestamp;
        renderScenarioAt(current(),state.simPlaybackT);
        if(state.simPlaybackT>=end){haltScenarioMotion();return}
        state.simTimer=requestAnimationFrame(animate);
      };
      state.simTimer=requestAnimationFrame(animate);
    });
    $('simRewind').addEventListener('click',restartScenario);
    $('resetPitch').addEventListener('click',()=>{
      haltScenarioMotion();$('scenarioHud').hidden=true;
      renderPitch(state.snapshot.frame,state.snapshot.options);
    });
    restartScenario();
  }catch(e){toast(e.message,true)}
  finally{btn.disabled=false;btn.innerHTML=icons('spark')+' Explore this pass'}
}
async function simulateMove(){haltScenarioMotion();const hud=$('scenarioHud');if(hud)hud.hidden=true;const btn=$('moveBtn');btn.disabled=true;btn.textContent='Reading the new shape…';try{const result=await postJson('/api/what-if/move',{dataset_id:state.dataset,index:state.frameIndex,carrier_id:state.carrierOverride||null,player_id:$('movePlayerSelect').value,x:Number($('moveX').value),y:Number($('moveY').value),policy:$('movePolicySelect').value,horizon_s:2});state.movePreview=result;const box=$('moveResults');box.classList.remove('hidden');const top=result.changes.slice(0,3);box.innerHTML=`<div class="simulation-result"><strong>Compared</strong><p>Edited positions are hypothetical. The scores reflect geometry, not a causal prediction.</p>${top.map(d=>`<div style="padding:8px 0;border-bottom:1px solid #32505b;color:#c6d7db;font-size:11px">Pass to ${esc(d.receiver_id)} <span style="float:right;color:${d.delta_score>=0?'#235943':'#a13f36'}">${d.delta_score>=0?'+':''}${(d.delta_score*100).toFixed(1)} score pts</span></div>`).join('')}<button class="text-button" id="undoMove" style="margin-top:14px">Restore original players ${icons('refresh')}</button></div>`;renderPitch(result.edited_frame,result.changes.map(c=>({receiver_id:c.receiver_id,score:c.after_score})));$('undoMove').addEventListener('click',()=>{state.movePreview=null;renderPitch(state.snapshot.frame,state.snapshot.options)})}catch(e){toast(e.message,true)}finally{btn.disabled=false;btn.innerHTML='Compare movement '+icons('arrow')}}
function initTactics(){$('perspectiveToggle').addEventListener('click',()=>{const enabled=$('pitchContainer').classList.toggle('broadcast-view');$('perspectiveToggle').setAttribute('aria-pressed',String(enabled));$('perspectiveToggle').textContent=enabled?'Top-down view':'Angled view'});$('datasetSelect').addEventListener('change',async e=>{state.dataset=e.target.value;state.frameIndex=20;await loadMeta()});let frameTimer;$('frameRange').addEventListener('input',e=>{state.frameIndex=Number(e.target.value);$('frameCounter').textContent=`${state.frameIndex+1} / ${state.meta?.frames||'?'}`;clearTimeout(frameTimer);frameTimer=setTimeout(loadSnapshot,140)});$('framePrev').addEventListener('click',()=>{state.frameIndex=Math.max(0,state.frameIndex-1);$('frameRange').value=state.frameIndex;loadSnapshot()});$('frameNext').addEventListener('click',()=>{state.frameIndex=Math.min((state.meta?.frames||1)-1,state.frameIndex+1);$('frameRange').value=state.frameIndex;loadSnapshot()});$('carrierSelect').addEventListener('change',e=>{state.carrierOverride=e.target.value;loadSnapshot()});$('receiverSelect').addEventListener('change',e=>selectReceiver(e.target.value));$('simulateBtn').addEventListener('click',simulatePass);$('movePlayerSelect').addEventListener('change',setMoveCoordinates);$('moveBtn').addEventListener('click',simulateMove);$('trackingFile').addEventListener('change',importTracking)}
async function importTracking(e){const file=e.target.files[0];if(!file)return;if(file.size>40*1024*1024){toast('Tracking JSONL must be smaller than 40 MB.',true);return}const form=new FormData();form.append('file',file);try{const result=await api('/api/datasets/import',{method:'POST',body:form});toast(`Loaded ${result.frame_count} tracking frames`);state.frameIndex=0;await loadDatasetList(result.dataset_id)}catch(ex){toast(ex.message,true)}finally{e.target.value=''}}
function initCommand(){const dialog=$('commandDialog');const open=()=>{if(!dialog.open){dialog.showModal();const first=dialog.querySelector('.command-options button');first?.focus()}};$('commandButton').addEventListener('click',open);$('commandClose').addEventListener('click',()=>dialog.close());dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()});document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();if(dialog.open)dialog.close();else open();return}if(e.key==='Escape'&&dialog.open)dialog.close();if(!dialog.open&&e.altKey&&!e.ctrlKey&&!e.metaKey&&['g','v','t'].includes(e.key.toLowerCase())){e.preventDefault();showRoute({g:'home',v:'video',t:'tactics'}[e.key.toLowerCase()])}})}
function init(){bindNav();initCommand();initUpload();initTactics();document.addEventListener('visibilitychange',()=>{if(document.hidden)haltScenarioMotion()});const route=location.hash.slice(1);showRoute(['home','video','tactics','guide'].includes(route)?route:'home')}
document.addEventListener('DOMContentLoaded',init);
