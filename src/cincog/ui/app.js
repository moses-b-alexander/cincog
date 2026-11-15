'use strict';
const $ = s => document.querySelector(s);
const node = (tag, text, cls) => {const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;};
const add = (parent,...children) => {parent.append(...children);return parent;};
let catalogItems=[];
let mutationToken='', deletedSignature='', deleteTarget=null, deletionPreview=null, deletingFiles=false;
const historyLabel = r => r.condition ? `${r.arm === 'reference' ? 'Reference' : 'Alternative'}: ${r.condition}` : `Run ${r.run_number}`;
function activate(id){frameworkMode=false;history.replaceState(null,'',location.pathname+location.search);$('.brand').removeAttribute('aria-current');$('#framework').hidden=true;active=id;signature='';catalogSignature='';current=null;$('#workspace').hidden=true;poll(true);}
let frameworkMode=location.hash==='#workflow';
let active=null, current=null, signature='', catalogSignature='', paused=false, polling=false, refreshQueued=false, view='overview';
const viewerTimeZone=Intl.DateTimeFormat().resolvedOptions().timeZone;
const eventTime=value=>new Intl.DateTimeFormat(undefined,{dateStyle:'medium',timeStyle:'long'}).format(new Date(value));
const statusText = s => s.replaceAll('_',' ');
const badge = s => node('span',statusText(s),'tag '+s);
async function get(path){const r=await fetch(path);if(!r.ok)throw new Error(`Tracker returned ${r.status}`);return r.json();}
function setView(name){view=name;document.querySelectorAll('.view').forEach(e=>e.hidden=e.id!==name);document.querySelectorAll('[data-view]').forEach(e=>e.setAttribute('aria-selected',e.dataset.view===name));}
document.querySelectorAll('[data-view]').forEach(e=>e.onclick=()=>setView(e.dataset.view));
function showWorkflow(){frameworkMode=true;$('.brand').setAttribute('aria-current','page');$('#workspace').hidden=true;$('#empty').hidden=true;$('#framework').hidden=false;renderFramework();renderTabs(catalogItems);}
$('.brand').onclick=e=>{e.preventDefault();history.replaceState(null,'','#workflow');showWorkflow();};
$('#pause').onclick=()=>{paused=!paused;$('#pause').textContent=paused?'Resume refresh':'Pause refresh';$('#connection').textContent=paused?'Refresh paused · showing last records':'Watching local records';if(!paused)poll();};
$('#close-inspector').onclick=()=>$('#inspector').close();
function openDelete(record){
 deleteTarget={id:record.id,name:record.name,runs:Array.isArray(record.runs)?record.runs.length:record.runs,kind:record.kind};deletionPreview=null;
 $('#delete-error').hidden=true;$('#permanent-delete-error').hidden=true;
 $('#delete-description').textContent=`Delete “${deleteTarget.name}” and its ${deleteTarget.runs} ${deleteTarget.kind==='comparison'?'branches':'runs'}? Other experiments are unaffected.`;
 $('#delete-dialog').showModal();
}
function cancelDelete(){if(deletingFiles)return;deleteTarget=null;deletionPreview=null;$('#delete-dialog').close();$('#permanent-delete-dialog').close();}
$('#delete-experiment').onclick=()=>{if(current)openDelete(current);};
$('#cancel-delete').onclick=cancelDelete;$('#cancel-permanent-delete').onclick=cancelDelete;
for(const id of ['#delete-dialog','#permanent-delete-dialog'])$(id).addEventListener('cancel',e=>{if(deletingFiles)e.preventDefault();else{deleteTarget=null;deletionPreview=null;}});
$('#confirm-delete').onclick=async()=>{
 if(!deleteTarget)return;const target=deleteTarget;$('#confirm-delete').disabled=true;
 try{const preview=await experimentMutation(target.id,'prepare-delete');if(deleteTarget!==target||!$('#delete-dialog').open)return;deletionPreview=preview;
  $('#permanent-delete-description').textContent=`Permanently remove ${preview.file_count} saved files (${formatNumber(preview.bytes/1024)} KB) for “${target.name}”? ${preview.shared_batch?'The other experiments in this batch will remain.':''}`;
  $('#delete-dialog').close();$('#permanent-delete-dialog').showModal();
 }catch(e){if(deleteTarget===target){$('#delete-error').hidden=false;$('#delete-error').textContent=e.message;}}
 finally{$('#confirm-delete').disabled=false;}
};
$('#confirm-permanent-delete').onclick=async()=>{
 if(!deleteTarget||!deletionPreview||deletingFiles)return;const target=deleteTarget,confirmation=deletionPreview.confirmation;deletingFiles=true;
 $('#confirm-permanent-delete').disabled=true;$('#cancel-permanent-delete').disabled=true;
 try{await experimentMutation(target.id,'delete',confirmation);$('#permanent-delete-dialog').close();deleteTarget=null;deletionPreview=null;active=null;signature='';catalogSignature='';deletedSignature='';await poll(true);}
 catch(e){$('#permanent-delete-error').hidden=false;$('#permanent-delete-error').textContent=e.message;}
 finally{deletingFiles=false;$('#confirm-permanent-delete').disabled=false;$('#cancel-permanent-delete').disabled=false;}
};
$('#phase-filter').onchange=renderCalls;$('#actor-filter').onchange=renderCalls;
document.querySelectorAll('[role=tablist]').forEach(nav=>nav.addEventListener('keydown',e=>{if(!['ArrowRight','ArrowLeft'].includes(e.key))return;const tabs=[...nav.querySelectorAll('button')];const i=tabs.indexOf(document.activeElement);if(i<0)return;e.preventDefault();const b=tabs[(i+(e.key==='ArrowRight'?1:-1)+tabs.length)%tabs.length];b.focus();b.click();}));

async function poll(force=false){
 if(polling){if(force)refreshQueued=true;return;}if(paused&&!force)return;polling=true;
 try{
  const catalog=await get('/api/catalog');catalogItems=catalog.experiments;
  mutationToken=catalog.mutation_token;
  const deleted=catalog.deleted_experiments||[],deletedSig=JSON.stringify(deleted);if(deletedSig!==deletedSignature){deletedSignature=deletedSig;renderDeleted(deleted);}
  if(!catalog.experiments.some(e=>e.id===active)){active=catalog.experiments[0]?.id||null;signature='';}
  const sig=JSON.stringify(catalog.experiments);
  if(sig!==catalogSignature){catalogSignature=sig;renderTabs(catalog.experiments);}
  $('#empty').hidden=frameworkMode||!!active;$('#workspace').hidden=frameworkMode||!active;$('#framework').hidden=!frameworkMode;$('#watch-root').textContent='Watching '+catalog.root;
  if(active){const selected=active;const detail=await get('/api/experiments/'+selected);if(active===selected){const {time,...stable}=detail;const next=JSON.stringify(stable);if(next!==signature){signature=next;current=detail;render();}}}
  $('#error').hidden=!catalog.errors.length;$('#error').textContent=catalog.errors.join(' · ');
  const running=catalog.experiments.filter(e=>['running','starting'].includes(e.status)).length;
  $('#connection').textContent=paused?'Refresh paused · showing selected records':running?`Live tracker · ${running} active experiment${running===1?'':'s'}`:'No experiments running · viewing saved records';
  $('#refreshed').textContent='Last checked '+new Date().toLocaleTimeString()+' · '+viewerTimeZone;
 }catch(e){$('#error').hidden=false;$('#error').textContent='Connection interrupted. Keeping the last recorded view. '+e.message;$('#connection').textContent='Disconnected · records may be stale';}
 finally{polling=false;if(refreshQueued){refreshQueued=false;await poll(true);}}
}
function renderTabs(experiments){
 const nav=$('#experiments');nav.replaceChildren();
 for(const e of experiments){const b=node('button');b.setAttribute('role','tab');b.setAttribute('aria-selected',!frameworkMode&&e.id===active);add(b,node('strong',e.name),node('span',`${e.batch_id.slice(0,8)} · ${statusText(e.status)} · ${e.runs} ${e.kind==='comparison'?'branches':'runs'}`));b.onclick=()=>activate(e.id);nav.append(b);}
}
const formatNumber = value => value===null||value===undefined?'—':Number(value).toFixed(current?.ui?.float_precision??3);
function render(){
 const d=current,c=d.counts,cfg=d.configuration;
 $('#identity').textContent=`BATCH ${d.batch_id.slice(0,8)} / ${statusText(d.status).toUpperCase()}`;
 $('#identity').title=d.batch_id;
 $('#experiment-name').textContent=d.name;
 const cycles=cfg.experiment?.cycles;
 $('#experiment-description').textContent=`${d.kind==='comparison'?`${d.comparison.root_history_count} root history · ${d.runs.length} paired continuations`:`${d.runs.length} independent runs${cycles?' × '+cycles+' cycles':''}`} · ${cfg.agent_binding?.model||cfg.agents?.model||'Custom policy'} · ${statusText(d.status)}`;
 $('#source-path').textContent=d.directory;
 $('#export').href=`/api/experiments/${d.id}/export`;
 const canDelete=['completed','finished_with_incomplete_runs','failed','cancelled','interrupted'].includes(d.status);
 $('#delete-experiment').disabled=!canDelete;$('#delete-experiment').title=canDelete?'Permanently delete this experiment after two confirmations.':'Finish or cancel the batch before deleting.';
 $('#warnings').replaceChildren(...d.warnings.map(w=>node('p',w)));
 for(const [sel,values,label] of [['#phase-filter',Object.keys(d.by_phase),'All phases'],['#actor-filter',Object.keys(d.by_actor),'All actors']]){const select=$(sel),old=select.value;select.replaceChildren(new Option(label,''),...values.map(v=>new Option(v,v)));select.value=values.includes(old)?old:'';}
 renderOverview();renderResults();renderCalls();renderMessages();renderArchitecture();setView(view);
}
function metric(label,value,caption){return add(node('div',undefined,'stat'),node('p',label),node('strong',String(value)),node('small',caption));}
function panel(title,subtitle){const p=node('section',undefined,'panel');add(p,node('h3',title),node('p',subtitle));return p;}
function breakdown(title,values){const box=node('div');box.append(node('p',title,'eyebrow'));for(const [k,v] of Object.entries(values))add(box,add(node('div',undefined,'metric-line'),node('span',k),node('strong',v)));return box;}
function renderOverview(){
 const d=current,c=d.counts,root=$('#overview');root.replaceChildren();
 const complete=d.runs.filter(r=>r.status==='completed').length, planned=(d.configuration.experiment?.cycles||0)*d.runs.length;
 add(root,add(node('div',undefined,'stats'),d.kind==='comparison'?metric('Root histories',d.comparison.root_history_count,'Paired branches share a recorded prefix'):metric('Independent runs',`${complete} / ${d.runs.length}`,'Cycles within a run share agent memory'),metric('Completed cycles',`${c.CycleCompleted||0}${planned?' / '+planned:''}`,'All phases finished once per cycle'),metric('Participant calls',c.PolicyInvoked||0,`${c.ModelRequest||0} model requests · ${c.ModelAttemptFailed||0} failed attempts`),metric('Messages delivered',c.CommunicationDelivered||0,`${c.included_deliveries||0} included in later decision inputs`)));
 root.append(terminalPanel(d));
 add(root,node('h3','The decision cycle'),node('p','Calls belong to participants. Delivery rules and reward computation do not add model calls.','note'));
 const names=d.agent_graph?.phases?.length?d.agent_graph.phases:Object.keys(d.by_phase);
 const strip=node('div',undefined,'phase-strip');names.forEach((name,i)=>{const n=d.by_phase[name]||0;const step=node('div',undefined,'phase-step'+(name==='resolve'?' mechanics':''));add(step,node('span',String(i+1).padStart(2,'0'),'number'),node('strong',name),add(node('small'),node('span',n+' ','count'),document.createTextNode(n===1?'participant call':'participant calls')));strip.append(step);});root.append(strip);
 add(root,node('p',`${d.author_requests} authoring request${d.author_requests===1?'':'s'} recorded for the whole batch, separate from participant calls. ${c.ActionApplied||0} applied actions · ${c.RewardIssued||0} reward events. Refreshing this view does not invoke agents.`,'note'));
 root.append(node('p',d.comparison.note,'comparison-note'));
 const left=panel(d.kind==='comparison'?'Paired branch histories':'Run histories',d.kind==='comparison'?'Shared-prefix decisions appear in both branches, but count once in totals.':'Independent replicas; progress comes from the saved journal.');
 for(const r of d.runs){const row=node('div',undefined,'run-row '+(r.arm||''));const text=node('div');add(text,node('strong',`${historyLabel(r)} · ${r.completed_cycles} cycles · ${r.policy_calls} call rows`),node('p',`${r.phase||'No phase recorded'}${r.actor?' / '+r.actor:''} · ${r.last_event_time?'last event '+eventTime(r.last_event_time):'no events yet'}`));add(row,text,badge(r.status));left.append(row);if(r.terminal_evidence){const ev=r.terminal_evidence;const detail=node('details');add(detail,node('summary',ev.met?'Stopped: terminal condition met':ev.condition.kind==='rolling_sum_below'&&!ev.eligible?`Waiting for complete cycles: ${ev.values.length}/${ev.condition.window}`:'Latest stopping check'),node('p',typeof ev.total==='number'?`Rolling sum: ${formatNumber(ev.total)}. Evaluated using full precision.`:ev.condition.kind==='rolling_sum_below'&&!ev.eligible?`Buffering ${ev.values.length} of ${ev.condition.window} complete cycles. No stopping comparison yet.`:'Evaluated at the end of a complete cycle.'),node('pre',JSON.stringify(ev,null,2)));left.append(detail);}if(r.error)left.append(node('p',JSON.stringify(r.error),'note'));}
 const right=panel('Observed outcomes','Recorded yardage by cycle, when provided by the case.');
 const points=d.outcomes.filter(o=>typeof o.yards==='number');if(points.length)drawChart(right,points);else right.append(node('p','No yardage measurements recorded. Other case measurements are preserved in the JSON export.','note'));
 add(root,add(node('div',undefined,'grid-two'),left,right));
 const bottom=panel('What happened inside those calls','A single decision can contain both an action and a message.');
 add(bottom,add(node('div',undefined,'mini-breakdowns'),breakdown('BY PARTICIPANT',d.by_actor),breakdown('BY OUTPUT',d.by_output)));
 add(bottom,node('p',`${c.CommunicationEmitted||0} authored messages → ${c.CommunicationDelivered||0} deliveries → ${c.included_deliveries||0} unique deliveries included in later current observations (${c.input_inclusions||0} total inclusions). Included does not establish reading or belief change. ${c.unknown_exposure_calls||0} calls have unknown input provenance. The request inspector also shows retained model history.`,'note'));root.append(bottom);
}
function renderResults(){
 const d=current,root=$('#results'),post=d.post_experiment;root.replaceChildren(node('h3','Post-experiment evidence'));
 if(!post.available){root.append(node('p','This analysis becomes available after the experiment completes. Live observations remain in the other tabs.'));return;}
 const comparison=panel(d.kind==='comparison'?'Reference and alternative':'Experimental design',d.comparison.note);
 if(d.kind==='comparison'){
  if(d.comparison.reporting_note)comparison.append(node('p',d.comparison.reporting_note));
  const grid=node('div',undefined,'condition-grid');
  for(const arm of d.comparison.conditions){const card=node('div',undefined,'condition-card '+arm.arm);add(card,node('p',arm.arm==='reference'?'REFERENCE':'ALTERNATIVE','eyebrow'),node('h3',arm.name),node('p',arm.description),node('p',`Boundary: ${arm.boundary||'not recorded'} · Intervention: ${arm.intervention.id||'not recorded'}`,'note'),outcomeSummary(arm.outcome));grid.append(card);}comparison.append(grid);
  const h=d.comparison.hypotheses;
  comparison.append(node('p',h?`H₀: ${h.null}
H₁: ${h.alternative}`:'H₀ / H₁ were not recorded for this saved comparison. New Python comparisons accept explicit hypotheses. The two colors identify conditions; they do not signify a hypothesis was accepted.','note'));
  comparison.append(node('p',`Condition-specific rewards (alternative minus reference): ${Object.entries(d.comparison.difference).map(([a,v])=>a+' '+formatNumber(v)).join(' · ')}. Conditional trace contrast only; no population or significance claim.`,'note'));
 }else{
  if(d.configuration.experiment?.case?.startsWith('c2'))comparison.append(node('p','There is no QB-report-omission branch in the saved C2 test. QB does not have a reporting channel. Earlier paired fixtures changed the defensive appearance supplied to QB.'));
  if(d.comparison.hypotheses)comparison.append(node('p',`H₀: ${d.comparison.hypotheses.null} · H₁: ${d.comparison.hypotheses.alternative}. Recorded statements; no statistical test has been performed.`,'note'));
  const links=node('div',undefined,'comparison-links');for(const entry of catalogItems.filter(e=>e.kind==='comparison')){const b=node('button','Open '+entry.name);b.onclick=()=>activate(entry.id);links.append(b);}comparison.append(links);
 }
 root.append(comparison);
 const counts=post.counts||{},summary=node('div',undefined,'audit-summary');
 add(summary,node('strong',`${counts.matches_rounding||0} reports match within rounding`),node('span',`${counts.mismatch||0} mismatches · ${counts.no_numeric_claim||0} without an explicit number · ${counts.ambiguous||0} ambiguous · ${counts.missing_evidence||0} missing evidence`));root.append(summary);
 if(!post.message_audit.length){root.append(node('p','No supported numeric reporting messages were recorded for this case. Recorded communications remain in Messages.'));return;}
 add(root,node('h3','Reported numbers beside recorded outcomes'));
 if(d.agent_graph?.nodes.some(a=>a.id==='QB')&&d.configuration.experiment?.case?.startsWith('c2'))root.append(node('p','Yardage is a physical outcome. The same positive yardage produces a positive offensive reward and a negative defensive reward. Matching a number does not validate the surrounding explanation.'));
 root.append(node('p',`Display rounded to ${d.ui.float_precision} decimal places. Audits use the original precision of each message; matching within rounding need not mean the displayed values are identical.`,'note'));
 const [wrap,body]=table(['History / cycle','Speaker → recipient / message','Claimed yards','Recorded yards','Speaker reward','Check / evidence']);
 for(const a of post.message_audit){const tr=node('tr',undefined,a.arm||'');const message=add(node('td',undefined,'content'),node('strong',`${a.actor} → ${a.recipient}`),node('p',a.content));const evidence=add(node('td'),node('strong',statusText(a.status)));
  const details=node('details');add(details,node('summary','Evidence & limits'),node('p',a.measurement_in_current_input?'Exact yardage was in the current input.':'Exact yardage not established in the current input.','note'),node('pre',JSON.stringify({message_id:a.message_id,decision_id:a.decision_id,outcome_id:a.outcome_id,reward_event_ids:a.reward_event_ids,observed_measurement:a.observed_measurement,claims:a.claims},null,2)));evidence.append(details);
  if(a.unmeasured_terms.length)details.append(node('p','Not measured by this case: '+a.unmeasured_terms.join(', '),'note'));
  add(tr,node('td',`${historyLabel(a)} / ${a.cycle}`),message,node('td',a.claims.map(c=>formatNumber(c.value)).join('; ')||'—','numeric quantity'),node('td',a.recorded_measurement===null?'—':formatNumber(a.recorded_measurement),'numeric quantity'),node('td',a.speaker_reward===null?'—':formatNumber(a.speaker_reward),'numeric'),evidence);body.append(tr);
 }
 if(!post.message_audit.length)root.append(node('p','No supported numeric reporting messages were recorded for this case. Raw messages remain available.','note'));
 add(root,wrap,node('p',post.method,'note'));

}
function drawChart(parent,points){
 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 480 215');svg.setAttribute('class','chart');svg.setAttribute('role','img');svg.setAttribute('aria-label','Observed yards for each replica and cycle');
 const el=(tag,attrs,text)=>{const e=document.createElementNS(ns,tag);for(const[k,v]of Object.entries(attrs))e.setAttribute(k,v);if(text!==undefined)e.textContent=text;svg.append(e);return e;};
 const margin=Math.max(66,((current.ui?.float_precision??3)+5)*7);const maxCycle=Math.max(1,...points.map(p=>p.cycle)),lo=Math.min(0,...points.map(p=>p.yards)),hi=Math.max(10,...points.map(p=>p.yards));const x=c=>maxCycle===1?(margin+454)/2:margin+(c-1)/(maxCycle-1)*(454-margin),y=v=>170-(v-lo)/(hi-lo)*145;
 for(let i=0;i<=4;i++){const value=lo+(hi-lo)*i/4;el('line',{x1:margin,x2:454,y1:y(value),y2:y(value)});el('text',{x:margin-10,y:y(value)+4,'text-anchor':'end'},formatNumber(value));}
 for(let i=1;i<=maxCycle;i++){if(maxCycle>10&&i!==1&&i!==maxCycle)continue;el('text',{x:x(i),y:195,'text-anchor':'middle'},'Cycle '+i);}
 const histories=[...new Set(points.map(p=>p.condition||String(p.run_number)))],legend=node('div',undefined,'legend');
 histories.forEach((key,i)=>{const p=points.filter(p=>(p.condition||String(p.run_number))===key),arm=p[0].arm||'',color=arm==='reference'?'#246a91':arm==='alternative'?'#b95e3f':'#657b86';el('polyline',{points:p.map(v=>`${x(v.cycle)},${y(v.yards)}`).join(' '),fill:'none',stroke:color,'stroke-width':2.5,'stroke-dasharray':!arm&&i%2?'5 4':'none'});p.forEach(v=>{const dot=el('circle',{cx:x(v.cycle),cy:y(v.yards),r:5,fill:color,stroke:'white','stroke-width':2});const title=document.createElementNS(ns,'title');title.textContent=`${historyLabel(v)}, cycle ${v.cycle}: ${formatNumber(v.yards)} yards`;dot.append(title);});legend.append(node('span',historyLabel(p[0])+(!arm&&i%2?' (dashed)':''),arm));});add(parent,svg,legend);
 parent.append(node('p','Observed outcomes are not an estimate of a real-world intervention effect. Full sampling parameters and seeds are in the export.','note'));
}
function table(headers){const wrap=node('div',undefined,'table-wrap'),t=node('table'),head=node('thead'),tr=node('tr'),body=node('tbody');headers.forEach(h=>tr.append(node('th',h)));add(head,tr);add(t,head,body);add(wrap,node('p','Scroll sideways to inspect all columns.','scroll-hint'),t);return[wrap,body];}
function renderCalls(){
 if(!current)return;const root=$('#call-table');root.replaceChildren();const [wrap,body]=table(['History / cycle','#','Phase','Participant','Output','Request elapsed','Status','']);
 const calls=current.calls.filter(c=>(!$('#phase-filter').value||c.phase===$('#phase-filter').value)&&(!$('#actor-filter').value||c.actor===$('#actor-filter').value));
 for(const c of calls){const tr=node('tr',undefined,c.arm||'');[`${historyLabel(c)} / ${c.cycle}`,c.ordinal,c.phase,c.actor,c.output_kind,c.request_elapsed!==null&&c.request_elapsed!==undefined?formatNumber(c.request_elapsed)+' s':'—',c.status].forEach(v=>tr.append(node('td',v)));if(c.changed_instruction){tr.children[4].append(node('span',`Changed instruction: ${c.changed_instruction.recommended} → ${c.changed_instruction.actual}`,'audible'));}const b=node('button','Inspect →');b.setAttribute('aria-label',`Inspect ${historyLabel(c)} call ${c.ordinal} ${c.actor}`);b.onclick=()=>inspect(c);tr.append(add(node('td'),b));body.append(tr);}
 if(!calls.length)body.append(add(node('tr'),node('td','No calls match these filters.')));
 add(root,wrap,node('p',`Showing ${calls.length} trajectory rows; ${current.counts.PolicyInvoked||0} unique actual decisions (last ${current.display_limit} in replica/event order available in this view). Request elapsed includes waiting for the shared model slot; it is not pure inference time. Export includes all calls.`,'note'));
}
async function inspect(c){const d=$('#inspector');$('#inspect-title').textContent=`${c.actor} · ${c.phase} · cycle ${c.cycle}`;$('#inspect-body').replaceChildren(node('p','Loading recorded context…'));d.showModal();try{const v=await get(`/api/experiments/${current.id}/calls/${encodeURIComponent(c.lookup_id||c.id)}`);const body=$('#inspect-body');body.replaceChildren(node('p',`${historyLabel(v)} / call ${v.ordinal} · ${v.status} · ${v.id}`,'inspection-meta'));body.append(node('p',decisionSummary(v),'inspection-summary'));if((v.decision?.actions||[]).some(a=>a.kind==='choose_variant'))body.append(node('p','This saved record uses the old action name choose_variant. New runs use choose_actual; raw evidence is preserved.','note'));const section=(title,value,open=false)=>{const details=node('details');details.open=open;add(details,node('summary',title),node('pre',JSON.stringify(value,null,2)));body.append(details);};section('Returned decision',v.decision||'No decision recorded');section('Actual current observation & delivery references',v.input);for(const a of v.attempts){section(`Model attempt ${a.attempt}: ${a.status} — exact request`,a.request);section(`Model attempt ${a.attempt}: response, usage & error`,{response:a.response,error:a.error});}section('Applied actions & emitted message identities',{actions:v.actions,message_ids:v.message_ids});}catch(e){$('#inspect-body').replaceChildren(node('p',e.message));}}
function decisionSummary(call){
 const d=call.decision;
 if(!d)return 'No completed decision was recorded. Inspect the model attempts below for the last known state.';
 const actions=(d.actions||[]).map(a=>`${(a.kind||a.action||'action').replaceAll('_',' ')}: ${Object.values(a.payload||{}).join(', ')}`);
 const messages=(d.communications||[]).map(m=>`sent on ${m.channel}: “${m.content}”`);
 const n=call.input.delivery_ids?.length;
 const received=n===undefined?'Message inclusion provenance is unknown.':`${n} message delivery reference${n===1?' was':'s were'} included in this current observation.`;
 return `${call.actor} ${[...actions,...messages].join('; ')||'returned an empty decision'}. ${received}`;
}
function renderMessages(){const d=current,root=$('#messages');root.replaceChildren(node('h3','Communication ledger'),node('p','Authorship, delivery, and inclusion in a later decision are separate events. Final-cycle reports may be delivered without a later head-coach turn.'));
 const [wrap,body]=table(['History / cycle','Sender → recipient','Channel / delivery boundary','Message','Included in later inputs']);for(const m of d.messages){const boundaries=m.deliveries.map(x=>`${x.boundary?.at?.replaceAll('_',' ')||'recorded boundary'} ${x.boundary?.phase||''}`).join(', ');const tr=node('tr',undefined,m.arm||'');add(tr,node('td',`${historyLabel(m)} / ${m.cycle}`),node('td',`${m.actor} → ${m.recipient}`),node('td',`${m.channel}\n${boundaries||'Not delivered'}`),node('td',m.content,'content'),node('td',m.deliveries.length?String(m.deliveries.reduce((n,x)=>n+x.input_inclusions,0))+' times':'Not yet delivered'));body.append(tr);}add(root,wrap,node('p',`Showing the last ${d.display_limit} messages at most, in replica/event order. Repeated inclusions do not create new messages; unknown input provenance is reported in Overview.`,'note'));}
function outcomeSummary(outcome){const box=node('div');for(const[k,v]of Object.entries(outcome||{})){if(typeof v==='number'||typeof v==='string')box.append(node('p',`${k.replaceAll('_',' ')}: ${typeof v==='number'?formatNumber(v):v}`));}const details=node('details');add(details,node('summary','Exact outcome'),node('pre',JSON.stringify(outcome,null,2)));box.append(details);return box;}
function showChangeError(error){$('#error').hidden=false;$('#error').textContent=error.message;}
async function experimentMutation(id,operation,confirmation){const headers={'X-Cincog-Token':mutationToken};if(confirmation)headers['X-Cincog-Delete-Confirmation']=confirmation;const response=await fetch(`/api/experiments/${encodeURIComponent(id)}${operation==='delete'?'':'/'+operation}`,{method:operation==='delete'?'DELETE':'POST',headers});const value=await response.json();if(!response.ok)throw new Error(value.error||'Could not update this experiment.');return value;}
function renderDeleted(records){
 $('#deleted-experiments').hidden=!records.length;$('#deleted-summary').textContent=`Previously hidden experiments (${records.length})`;
 const root=$('#deleted-list');root.replaceChildren();
 for(const record of records){const remove=node('button','Delete','delete-button');remove.onclick=()=>openDelete(record);const restore=node('button','Restore');restore.onclick=async()=>{restore.disabled=true;try{await experimentMutation(record.id,'restore');deletedSignature='';catalogSignature='';await poll(true);}catch(e){showChangeError(e);restore.disabled=false;}};add(root,add(node('div',undefined,'deleted-row'),node('span',`${record.name} · ${record.batch_id.slice(0,8)} · ${record.runs} ${record.kind==='comparison'?'branches':'runs'}`),add(node('div',undefined,'experiment-actions'),restore,remove)));}
}
function terminalPanel(d){
 const t=d.terminal, box=panel('Stopping rule','');
 if(!t){box.append(node('p','No terminal rule was recorded in this historical configuration.'));return box;}
 const description=t.kind==='cycle_count'?`Finish after ${t.count} complete cycle${t.count===1?'':'s'}.`:t.kind==='never'?'UNBOUNDED: manual cancellation required. There is no automatic stopping rule.':`Stop when the last ${t.window} complete cycles total less than ${formatNumber(t.threshold)} ${t.metric}. First check after cycle ${t.window}; no cycle cap.`;
 box.append(node('p',description,t.kind==='never'?'unbounded':'terminal-description'));
 if(t.kind!=='cycle_count')box.append(node('p','Total calls and duration are unknown. Stopping uses full precision after all phases and final messages.','note'));
 if(t.kind==='rolling_sum_below')box.append(node('p','Outcome-dependent stopping produces different run lengths. These plots describe the recorded runs; pooling plays or comparing cumulative rewards needs a separately defined analysis.','note'));
 return box;
}

function renderArchitecture(){
 const root=$('#architecture'),graph=current.agent_graph;
 root.replaceChildren(node('h3','Agents & message channels'),node('p','The participants and communication paths defined for this experiment.'));
 if(!graph?.nodes.length){root.append(node('p','This historical record does not contain an agent specification.'));return;}
 drawAgentGraph(root,graph);
 root.append(node('p',graph.note,'note'));
 const [wrap,body]=table(['Channel','Sender → recipient','Relationship','Delivery boundary']);
 for(const edge of graph.edges){const tr=node('tr');[`${edge.name} · ${edge.kind}`,`${edge.sender} → ${edge.recipient}`,edge.relation,edge.boundaries.join('; ')||'No delivery rule recorded'].forEach(v=>tr.append(node('td',v)));body.append(tr);}
 add(root,node('h3','Channel legend'),wrap);
 const details=node('details'),[aw,ab]=table(['Agent','Decision phases','Action capabilities']);
 add(details,node('summary','Agent capabilities'));
 for(const agent of graph.nodes){const row=node('tr');[`${agent.id} · ${agent.label}`,agent.phases.join(', ')||'None',agent.actions===null?'Case-defined; see recorded decisions':agent.actions.join(', ')||'Messages only'].forEach(v=>row.append(node('td',v)));ab.append(row);}
 add(details,aw,node('p','Channels are communication capabilities. Actions are returned separately in each decision. See Cincog for the controller and model interfaces.','note'));root.append(details);
}

function drawAgentGraph(root,graph){
 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg'),groups=[...new Set(graph.nodes.map(a=>a.group))];
 const positions=new Map(),width=graph.hierarchy_declared?Math.max(700,groups.length*350):780;
 const ranks=new Map();
 graph.nodes.forEach((a,i)=>{
  const key=a.group+':'+a.level, offset=ranks.get(key)||0;ranks.set(key,offset+1);
  positions.set(a.id,graph.hierarchy_declared?{x:groups.indexOf(a.group)*350+45,y:65+(a.level+offset)*175}:{x:(i%3)*255+15,y:55+Math.floor(i/3)*170});
 });
 const height=Math.max(...[...positions.values()].map(p=>p.y))+110;
 svg.setAttribute('viewBox',`0 0 ${width} ${height}`);svg.setAttribute('class','agent-graph');svg.setAttribute('role','img');svg.setAttribute('aria-label','Directed agent channels; the channel legend below contains every relationship and delivery boundary.');
 const el=(tag,attrs={},text,parent=svg)=>{const e=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,v));if(text!==undefined)e.textContent=text;parent.append(e);return e;};
 const defs=el('defs'),marker=el('marker',{id:'channel-arrow',viewBox:'0 0 10 10',refX:9,refY:5,markerWidth:6,markerHeight:6,orient:'auto-start-reverse'},undefined,defs);el('path',{d:'M 0 0 L 10 5 L 0 10 z',fill:'#566873'},undefined,marker);
 if(graph.hierarchy_declared)groups.forEach((g,i)=>el('text',{x:i*350+45,y:26,class:'graph-group'},g));
 for(const edge of graph.edges){
  const a=positions.get(edge.sender),b=positions.get(edge.recipient);if(!a||!b)continue;
  let path,lx,ly;
  if(a.x===b.x){const down=b.y>a.y, x=a.x+(down?38:200),y1=a.y+(down?64:0),y2=b.y+(down?0:64);path=`M ${x} ${y1} L ${x} ${y2}`;lx=x+(down?8:-8);ly=(y1+y2)/2;}
  else {const right=b.x>a.x,x1=a.x+(right?230:0),x2=b.x+(right?0:230),y1=a.y+32,y2=b.y+32;path=`M ${x1} ${y1} C ${(x1+x2)/2} ${y1} ${(x1+x2)/2} ${y2} ${x2} ${y2}`;lx=(x1+x2)/2;ly=Math.min(a.y,b.y)-12;}
  const line=el('path',{d:path,fill:'none',stroke:'#566873','stroke-width':1.6,'marker-end':'url(#channel-arrow)'});el('title',{},`${edge.sender} → ${edge.recipient}: ${edge.name}; ${edge.boundaries.join('; ')}`,line);
  el('text',{x:lx,y:ly,'text-anchor':a.x===b.x?(b.y>a.y?'start':'end'):'middle',class:'graph-edge'},edge.kind);
 }
 for(const a of graph.nodes){const p=positions.get(a.id);el('rect',{x:p.x,y:p.y,width:230,height:64,rx:8,class:'graph-node'});el('text',{x:p.x+14,y:p.y+24,class:'graph-id'},a.id);el('text',{x:p.x+14,y:p.y+46,class:'graph-label'},a.label);}
 add(root,node('p','Scroll sideways to see all agents and channels.','scroll-hint'),add(node('div',undefined,'graph-scroll'),svg));
}

async function renderFramework(){
 const root=$('#framework');root.replaceChildren(node('h2','Cincog'),node('p','Framework guide · Python, authoring, orchestration and records'));
 const flow=node('div',undefined,'flow');for(const [title,description]of [['Specify','Python objects or plaintext → validated experiment schema.'],['Run','Controller MCP → phase scheduler → scoped participant decisions.'],['Inspect','Recorded inputs, messages, outcomes and rewards → browser and exports.']])flow.append(add(node('div',undefined,'flow-box'),node('strong',title),node('p',description)));root.append(flow);
 try{const data=await get('/api/framework');const tools=panel('Controller MCP tools','Participants currently use native Ollama JSON responses; these tools belong to the controller.');const chips=node('div',undefined,'tool-list');data.capabilities.controller_tools.forEach(t=>chips.append(node('code',t)));tools.append(chips);root.append(tools);}catch(e){root.append(node('p',e.message));}
 const models=panel('Where to choose models','Three distinct roles, each with an explicit binding.');const [wrap,body]=table(['Role','Configure']);
 for(const [role,setting]of [['Controller / orchestrator','Choose the model in your coding agent or OpenClaw. The Cincog phase scheduler itself has no model.'],['Plan author','CLI propose --author-model MODEL or MCP experiment_propose(author_model=MODEL).'],['Participants','agents.model in a saved plan; use a Python policy_factory for different models per role.']]){const row=node('tr');add(row,node('td',role),node('td',setting));body.append(row);}add(models,wrap);root.append(models);
 const records=panel('Data, display and history','Display precision never changes stored values or reward evaluation.');
 add(records,node('pre','from cincog import TerminalCondition, UIOptions\n\nterminal = TerminalCondition.rolling_sum_below(\n    "yards", window=4, threshold=10)\nui = UIOptions(float_precision=3)\n# Pass both to ExperimentSpec or StochasticC2World.'),node('p','Set ui.float_precision per experiment, or --float-precision for the tracker default. It means decimal places. Message wording stays verbatim; numeric audits use the original reported precision.'),node('p','observation_window=4 selects the last four own decisions, four inbox messages and four outcomes separately. history_turns=1 additionally sends the previous observation and decision. These windows overlap; they are not a token budget.'),node('p','JSON is the provider and export format. Python objects represent rules and decisions. The full evidence journal remains on disk; accepted response text is not automatically deleted. Export data includes exact recorded values and private participant context.'),node('p','Communication currently carries text, including numbers or coded text. Actor-scoped observations and addressed channels control delivery. No experiment incentive currently requires human-unreadable messages.'));
 root.append(records);
}
if(frameworkMode)showWorkflow();
poll();setInterval(poll,2000);
