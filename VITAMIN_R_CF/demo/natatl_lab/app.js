'use strict';
const $=id=>document.getElementById(id);
const S={examples:[],index:0,graph:null,runs:null,trace:[],traceIndex:0,traceSource:'tutorial',traceLoop:2,timer:null,selected:null,explainId:null,explanation:null,llmConfigured:false};
const NS='http://www.w3.org/2000/svg';
const descriptions={
  easy_positive:['Reach a goal','A simple winning strategy','◎'],
  adversarial_trap:['Adversarial trap','One opponent can veto success','⛓'],
  history_alias:['Memory matters','The same observation, different history','◷'],
  joint_coordination:['Coalition coordination','Agents must choose together','⇄']
};
const simpleTitle=s=>s.replace(/[_-]/g,' ').replace(/\b\w/g,c=>c.toUpperCase());
function svgEl(name,attrs={}){const e=document.createElementNS(NS,name);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,String(v));return e;}
function tag(name,cls,content){const e=document.createElement(name);if(cls)e.className=cls;if(content!==undefined)e.textContent=String(content);return e;}
function number(v){return typeof v==='number'&&Number.isFinite(v)?v.toLocaleString('en-US',{maximumFractionDigits:3}):'—';}
function fixed(v){return typeof v==='number'&&Number.isFinite(v)?v.toFixed(3):'—';}
function resetRun(){S.runs=null;S.explainId=null;S.explanation=null;if($('explainRefresh')){$('explainRefresh').disabled=true;$('explainAI').disabled=true;$('explainBody').classList.add('hidden');$('explainEmpty').classList.remove('hidden');$('explainStatus').textContent='AWAITING VERIFICATION';$('explainLLMPanel').classList.add('hidden');}$('infoVerdict').textContent='NOT RUN';$('verdictSummary').className='verdict-summary pending';$('resultsBody').classList.add('hidden');$('resultPlaceholder').classList.remove('hidden');$('resultBadge').textContent='AWAITING RUN';$('resultBadge').className='tag muted-tag';setTrace(null);}
function announce(message,cls=''){$('status').textContent=message;$('status').className='run-status '+cls;}
async function request(url,data){const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const payload=await r.json();if(!r.ok)throw Error(payload.error||`HTTP ${r.status}`);return payload;}
function listExamples(){const root=$('scenarioList');root.replaceChildren();S.examples.forEach((ex,i)=>{let [title,subtitle,ico]=descriptions[ex.name]||[simpleTitle(ex.name),'NatATL scenario','◈'];let b=tag('button','scenario'+(i===S.index?' active':''));b.type='button';b.dataset.index=i;let icon=tag('span','scene-icon',ico);let label=tag('span','scene-text');label.append(tag('strong','',title),tag('small','',subtitle));b.append(icon,label);b.onclick=()=>selectExample(i);root.append(b);});}
async function selectExample(i){clearInterval(S.timer);S.timer=null;S.index=i;const ex=S.examples[i];$('formula').value=ex.formula;$('model').value=ex.text;S.selected=null;resetRun();listExamples();await refreshGraph();announce(`Scenario loaded: ${descriptions[ex.name]?.[0]||ex.name}. Ready to verify.`);}
async function refreshGraph(){try{const graph=await request('/api/graph',{model:$('model').value});S.graph=graph;$('infoStates').textContent=number(graph.nodes.length);$('infoAgents').textContent=number(graph.agents);$('infoTransitions').textContent=number(graph.edges.reduce((t,e)=>t+e.actionCount,0));$('infoFormula').textContent=$('formula').value;S.selected=graph.initial;renderGraph();}catch(e){S.graph=null;$('graph').replaceChildren();$('graphInfo').textContent=e.message;announce('Graph preview: '+e.message,'error');}}
function pointLayout(nodes){const n=nodes.length;
  if(n===1)return {[nodes[0].id]:{x:385,y:166}};
  if(n<=4){const initial=nodes.find(x=>x.initial)||nodes[0];const goals=nodes.filter(x=>x.labels.includes('goal')&&x.id!==initial.id);const goal=goals.at(-1);const remain=nodes.filter(x=>x.id!==initial.id&&x.id!==goal?.id);let map={[initial.id]:{x:118,y:166}};
    if(goal)map[goal.id]={x:644,y:166};remain.forEach((x,i)=>map[x.id]=!goal&&i===0?{x:348,y:166}:({x:370,y:i===0?76:262}));return map;}
  const o={};nodes.forEach((x,i)=>{const angle=-Math.PI/2+2*Math.PI*i/n;o[x.id]={x:385+Math.cos(angle)*270,y:170+Math.sin(angle)*112};});return o;
}
function renderGraph(){const svg=$('graph');svg.replaceChildren();const gr=S.graph;if(!gr)return;
  if(gr.nodes.length>24){const text=svgEl('text',{x:385,y:145,'text-anchor':'middle',fill:'#a9bdd5','font-size':17});text.textContent=`${gr.nodes.length} states · graph preview simplified`;svg.append(text);const secondary=svgEl('text',{x:385,y:174,'text-anchor':'middle',fill:'#7389a3','font-size':12});secondary.textContent='The backend still checks the complete model.';svg.append(secondary);return;}
  const pts=pointLayout(gr.nodes);const defs=svgEl('defs');const marker=svgEl('marker',{id:'arrow',markerWidth:8,markerHeight:8,refX:7,refY:4,orient:'auto',markerUnits:'userSpaceOnUse'});const markerPath=svgEl('path',{d:'M1 1 L7 4 L1 7',fill:'none',stroke:'#6480a0','stroke-width':1.4});marker.append(markerPath);defs.append(marker);svg.append(defs);
  const actualTrace=S.traceSource==='actual'?S.trace:[];const highlight=new Set();for(let i=0;i<actualTrace.length-1;i++)highlight.add(`${actualTrace[i]}::${actualTrace[i+1]}`);if(S.traceSource==='actual'&&S.traceLoop!==null&&actualTrace.length)highlight.add(`${actualTrace[actualTrace.length-1]}::${actualTrace[S.traceLoop]}`);
  gr.edges.slice(0,300).forEach(edge=>{let a=pts[edge.source],b=pts[edge.target];if(!a||!b)return;const active=highlight.has(`${edge.source}::${edge.target}`);let path;
    if(edge.source===edge.target){path=`M ${a.x-15} ${a.y-27} C ${a.x-59} ${a.y-72} ${a.x+60} ${a.y-73} ${a.x+16} ${a.y-27}`;}
    else{let dx=b.x-a.x,dy=b.y-a.y,len=Math.hypot(dx,dy)||1;let ax=a.x+dx/len*35,ay=a.y+dy/len*35,bx=b.x-dx/len*39,by=b.y-dy/len*39;const opposite=gr.edges.some(e=>e.source===edge.target&&e.target===edge.source);let curvature=opposite?(edge.source<edge.target?18:-18):0;let cx=(ax+bx)/2-dy/len*curvature,cy=(ay+by)/2+dx/len*curvature;path=`M ${ax} ${ay} Q ${cx} ${cy} ${bx} ${by}`;}
    const p=svgEl('path',{d:path,'class':'svg-edge'+(active?' active':''),'marker-end':'url(#arrow)'});const tt=svgEl('title');tt.textContent=`${edge.source} → ${edge.target} · ${edge.actionCount} joint-action choices`;p.append(tt);svg.append(p);
  });
  gr.nodes.forEach(n=>{const p=pts[n.id];if(!p)return;const isActive=S.traceSource==='actual'?n.id===S.trace[S.traceIndex]:n.id===S.selected;const className='svg-node'+(n.labels.includes('goal')?' goal':'')+(n.initial?' initial':'')+(isActive?' active':'');const g=svgEl('g',{class:className,tabindex:0,role:'button','aria-label':`Inspect state ${n.id}`});const c=svgEl('circle',{cx:p.x,cy:p.y,r:29});const t=svgEl('text',{x:p.x,y:p.y+5,'text-anchor':'middle'});t.textContent=n.id;g.append(c,t);
    if(n.labels.length){const text=svgEl('text',{x:p.x,y:p.y+46,'text-anchor':'middle','font-size':11,fill:n.labels.includes('goal')?'#39ebc7':'#8ca5c6'});text.textContent=n.labels.join(', ');g.append(text);}if(n.initial){const text=svgEl('text',{x:p.x,y:p.y-39,'text-anchor':'middle','font-size':9,fill:'#a4b1ff'});text.textContent='INITIAL';g.append(text);}
    g.addEventListener('click',()=>{S.selected=n.id;renderGraph();});g.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();S.selected=n.id;renderGraph();}});svg.append(g);
  });
  const inspectionId=S.traceSource==='actual'?S.trace[S.traceIndex]:S.selected;const n=gr.nodes.find(x=>x.id===inspectionId);if(n){const successors=gr.edges.filter(e=>e.source===n.id).length;$('graphInfo').textContent=`${n.id} · propositions: ${n.labels.join(', ')||'none'} · ${successors} outgoing successor${successors!==1?'s':''}`;}
  $('graphCaption').textContent=`${gr.nodes.length} states · ${gr.edges.length} edges`;
}
function tutorialTrace(){return {states:['s0','s1','s2'],loop_start:2,operator:'AF goal',tutorial:true};}
function setTrace(trace){clearInterval(S.timer);S.timer=null;$('playTrace').innerHTML='▶ <span>Replay path</span>';S.traceSource=trace&&trace.tutorial?'tutorial':trace?'actual':'tutorial';const t=trace||tutorialTrace();S.trace=Array.isArray(t.states)?t.states.map(String):[];S.traceLoop=Number.isInteger(t.loop_start)?t.loop_start:null;S.traceIndex=0;updateTrace();}
function updateTrace(){const root=$('traceSequence');root.replaceChildren();const total=S.trace.length;
  S.trace.forEach((x,i)=>{if(i){root.append(tag('span','trace-arrow','→'));}const b=tag('button','trace-pill'+(i===S.traceIndex?' active':''),x);b.type='button';b.onclick=()=>{S.traceIndex=i;updateTrace();};root.append(b);});
  if(S.traceLoop!==null)root.append(tag('span','loop-mark',`↻ repeat from ${S.trace[S.traceLoop]}`));
  $('traceStepText').textContent=total?`Step ${S.traceIndex+1} of ${total}: ${S.trace[S.traceIndex]}`:'No trace available';
  $('traceCondition').textContent=S.traceSource==='tutorial'?'Illustrative path: proposition p is always false':'Observed failure certificate · replay must preserve all required actions/monitor states';
  $('traceBadge').textContent=S.traceSource==='tutorial'?'TUTORIAL · NOT A CERTIFICATE':'BACKEND CERTIFICATE';$('traceBadge').className='tag '+(S.traceSource==='tutorial'?'muted-tag':'');
  $('traceFootnote').textContent=S.traceSource==='tutorial'?'Conceptual lasso only; it is not a counterexample extracted from the selected model. Run a check to inspect actual evidence.':'Projection of backend failure evidence onto CGS states. This refutes a candidate, not the existential NatATL formula; recall replay also checks the monitor configuration internally.';
  $('traceIntro').textContent=S.traceSource==='tutorial'?'A path that never reaches the goal refutes a candidate strategy for AF goal. This conceptual lasso illustrates reusable failure.':'This execution was extracted by the NatATL checker from a failing candidate. Step through its states and inspect their CGS labels.';
  if(S.graph)renderGraph();
}
function advance(delta){if(!S.trace.length)return;S.traceIndex=(S.traceIndex+delta+S.trace.length)%S.trace.length;updateTrace();}
function attachTraceChooser(){const sel=$('traceSelect');sel.replaceChildren();const tutorial=tag('option','','Conceptual lasso · illustration only');tutorial.value='tutorial';sel.append(tutorial);
  const evidence=[];(S.runs||[]).forEach(run=>{const cs=run.result?.['Failure Evidence'];if(Array.isArray(cs))cs.forEach((c,i)=>{if(Array.isArray(c.states)&&c.states.length){evidence.push({...c,_name:`${run.mode} · ${c.operator||'failure'} · certificate ${i+1}`});}});});
  evidence.slice(0,40).forEach((c,i)=>{let opt=tag('option','',c._name);opt.value=String(i);sel.append(opt);});sel._evidence=evidence;
  if(evidence.length){sel.value='0';setTrace(evidence[0]);}else{sel.value='tutorial';setTrace(null);}
}
function runStatus(r){if(!r)return 'ERROR';const a=r.result||{};if(a.Status)return String(a.Status);return typeof a.Satisfiability==='boolean'?(a.Satisfiability?'VERIFIED_TRUE':'VERIFIED_FALSE'):'UNKNOWN';}
function verdictTone(r){const s=runStatus(r);return s==='VERIFIED_TRUE'?'true':s==='VERIFIED_FALSE'?'false':'unknown';}
function renderResults(){const rr=S.runs;if(!rr||!rr.length)return;
  const final=rr.at(-1);const a=final.result||{};const status=runStatus(final);$('infoVerdict').textContent=status.replace('VERIFIED_','');$('verdictSummary').className='verdict-summary '+(status==='VERIFIED_TRUE'?'positive':status==='VERIFIED_FALSE'?'negative':'unknown');
  $('resultPlaceholder').classList.add('hidden');$('resultsBody').classList.remove('hidden');$('resultBadge').textContent=`${rr.length} REAL RUN${rr.length===1?'':'S'}`;$('resultBadge').className='tag';
  const head=$('resultHead');head.replaceChildren();rr.forEach((r)=>{const card=tag('div','run-card'+(r.mode==='full'?' full':''));card.append(tag('div','run-name',r.mode==='baseline'?'BASELINE':`OPTIMIZED · ${r.mode.toUpperCase()}`),tag('strong','run-time',`${fixed(r.elapsed)} s`));let s=tag('div','run-verdict',runStatus(r));card.append(s);head.append(card);});
  if(rr.length===1){head.append(tag('div','run-card','Run with Compare enabled to get paired metrics.'));}
  const bars=$('metricBars');bars.replaceChildren();const keys=[['Candidates Examined','Candidates examined'],['Products Built','Reduced models / products'],['Temporal Checks','Temporal checks'],['Counterexample Rejections','Counterexample rejections'],['Graph Cache Hits','Graph cache hits'],['Prefixes Pruned','Profile prefixes pruned']];
  keys.forEach(([key,label])=>{const values=rr.map(r=>Number(r.result?.['Search Statistics']?.[key]||0));if(values.every(v=>v===0))return;const max=Math.max(...values,1);const row=tag('div','bar-row');row.append(tag('span','bar-label',label));const tracks=tag('div','bar-lines');values.forEach((v,i)=>{const track=tag('div','bar-track');const fill=tag('div','bar-fill'+(rr[i].mode!=='baseline'?' optimized':''));fill.style.width=`${100*v/max}%`;track.append(fill);tracks.append(track);});row.append(tracks,tag('span','bar-values',values.map(number).join(' / ')));bars.append(row);});
  if(bars.childElementCount===0)bars.append(tag('p','graph-empty','No numeric solver statistics returned. See raw result.'));
  const witness=$('witness');const w=rr.find(x=>x.result?.['Winning Strategy per agent']);const ww=w?.result?.['Winning Strategy per agent'];const evidenceCount=rr.reduce((n,r)=>n+(Array.isArray(r.result?.['Failure Evidence'])?r.result['Failure Evidence'].length:0),0);
  witness.textContent=ww?`Certified strategy · cost ${w.result['Witness Complexity']??'not reported'}\n${JSON.stringify(ww,null,2)}`:`No winning witness returned in these runs.\n${evidenceCount} failing-policy certificates recorded.\nUNKNOWN/TIMEOUT is never evidence of NatATL unsatisfiability.`;
  $('rawResults').textContent=JSON.stringify(rr,null,2);
  attachTraceChooser();const definites=rr.map(r=>r.result?.Satisfiability).filter(v=>typeof v==='boolean');if(new Set(definites).size>1){announce('WARNING: Verified verdicts disagree. Inspect raw results.','error');}
  else{const baseline=rr.find(r=>r.mode==='baseline');const optimized=rr.find(r=>r.mode!=='baseline');const same=baseline&&optimized&&runStatus(baseline).startsWith('VERIFIED')&&runStatus(optimized).startsWith('VERIFIED')&&baseline.result.Satisfiability===optimized.result.Satisfiability;
    const ratio=same&&optimized.elapsed>0?baseline.elapsed/optimized.elapsed:null;
    announce(ratio?`Both verdicts certified. Paired local speedup: ${ratio.toFixed(2)}× (single measurement, not a statistical claim).`:`Verification finished. ${rr.map(x=>`${x.mode}: ${runStatus(x)}`).join(' · ')}`,'good');}
}
const explainKinds={
  RECALL_BOUNDED_EXHAUSTION_REPORTED:'Supported-grammar bounded exhaustion',
  RECALL_MINIMAL_PROFILE_REFUTATION_REPORTED:'Recall minimal-profile refutation',
  MEMORYLESS_BOUNDED_EXHAUSTION_REPORTED:'Bounded memoryless search completed',
  ATL_IMPOSSIBILITY_REPORTED:'ATL impossibility certificate',
  GLOBAL_NEGATIVE_WITHOUT_EXPORTED_CERTIFICATE:'Negative reported, proof object unavailable',
  NOT_APPLICABLE:'No global negative proof required'
};
function explanationMode(){return $('explainRun').value;}
function populateExplainModes(){const sel=$('explainRun');sel.replaceChildren();(S.runs||[]).forEach(r=>{const opt=tag('option','',r.mode==='baseline'?'Baseline':r.mode.toUpperCase());opt.value=r.mode;sel.append(opt);});if(S.runs?.length)sel.value=S.runs.at(-1).mode;}
function displayExplanation(x){S.explanation=x;
  $('explainBody').classList.remove('hidden');$('explainEmpty').classList.add('hidden');$('explainHeadline').textContent=x.headline;
  $('explainStatus').textContent=x.verdict.status;
  const global=x.facts.find(f=>f.type==='global-negative'||f.type==='global-positive'||f.type==='negative-provenance-limited'||f.type==='witness-not-exported')||x.facts[0];
  $('explainProofLabel').textContent=explainKinds[x.negative_provenance.kind]|| (x.verdict.status==='VERIFIED_TRUE'?'Positive strategy certificate':'No conclusive proof');
  $('explainProofText').textContent=global?.text||'No supported evidence';
  $('explainProofSource').textContent='Provenance: '+(global?.source||'not supplied')+' · Independent proof object: NO';
  $('explainCandidateLabel').textContent=`${x.candidate_traces.length} local failure trace${x.candidate_traces.length===1?'':'s'}`;
  $('explainCandidateText').textContent=x.facts.find(f=>f.type==='candidate-evidence'||f.type==='candidate-evidence-absent')?.text||'No candidate trace data';
  $('jumpToTrace').disabled=x.candidate_traces.length===0;
  $('explainTrust').textContent=x.trust_note;
  const root=$('explainFacts');root.replaceChildren();x.facts.forEach(f=>{const b=tag('button','explain-fact');b.type='button';b.dataset.kind=f.type;
    const id=tag('span','explain-fact-id',f.id);const right=tag('span','');right.append(document.createTextNode(f.text));
    b.append(id,right);b.title='Source: '+(f.source||'unknown');b.onclick=()=>{const source=right.querySelector('.fact-source');if(source)source.remove();else right.append(tag('small','fact-source',`\nSource: ${f.source||'unavailable'}`));};root.append(b);
  });
  $('explainAI').disabled=!S.llmConfigured;
}
async function loadExplanation(useLLM=false){if(!S.explainId)return;
  const runId=S.explainId;
  const mode=explanationMode();
  $('explainStatus').textContent=useLLM?'ASKING LOCAL MODEL…':'BUILDING EVIDENCE…';
  if(useLLM)$('explainAI').disabled=true;
  try{const x=await request('/api/explain',{run_id:runId,mode:mode,language:$('explainLanguage').value,llm:useLLM});
    if(runId!==S.explainId||mode!==explanationMode())return;
    displayExplanation(x);
    if(useLLM&&x.llm){const panel=$('explainLLMPanel');panel.classList.remove('hidden');const root=$('explainLLMText');root.replaceChildren();
      x.llm.sentences.forEach(line=>{const p=tag('p','',line.text+' ');p.append(tag('strong','',`[${line.evidence.join(', ')}]`));root.append(p);});
      $('explainLLMWarning').textContent=x.llm.warning+` · Model: ${x.llm.model}`;
    }else{$('explainLLMPanel').classList.add('hidden');}
  }catch(e){$('explainStatus').textContent='EXPLANATION UNAVAILABLE';$('explainEmpty').textContent=e.message;
    if(!useLLM){$('explainBody').classList.add('hidden');$('explainEmpty').classList.remove('hidden');}
    else{if(S.explanation)$('explainStatus').textContent=S.explanation.verdict.status;
      $('explainLLMPanel').classList.remove('hidden');$('explainLLMText').textContent='Local LLM was not available: '+e.message;
      $('explainLLMWarning').textContent='Deterministic verifier facts remain authoritative.';
    }
  }finally{$('explainAI').disabled=!S.llmConfigured;}
}
async function verify(){if(!$('model').value.trim())return announce('Supply a nonempty CGS model.','error');const btn=$('run');resetRun();btn.disabled=true;$('runLabel').textContent='Checking…';announce('Running isolated VITAMIN-R checker processes. This may take up to two timeouts…');S.runs=null;
  try{const payload={model:$('model').value,formula:$('formula').value.trim(),semantics:$('semantics').value,mode:$('mode').value,compare:$('compare').checked,atl:$('atl').checked,appropriateness:'first-match',timeout:Number($('timeout').value)};
    const data=await request('/api/check',payload);S.runs=data.runs||[];S.explainId=data.explain_id||null;renderResults();$('infoFormula').textContent=payload.formula;populateExplainModes();$('explainRefresh').disabled=!S.explainId;await loadExplanation(false);
  }catch(e){announce('Verification error: '+e.message,'error');}
  finally{btn.disabled=false;$('runLabel').textContent='Run verification';}
}
async function boot(){document.querySelectorAll('.nav-link').forEach(n=>n.onclick=()=>{document.querySelectorAll('.nav-link').forEach(x=>x.classList.remove('active'));n.classList.add('active');$(n.dataset.target).scrollIntoView({behavior:'smooth',block:'start'});});
  $('timeout').oninput=()=>{$('timeoutLabel').textContent=$('timeout').value;};$('formula').addEventListener('change',()=>{$('infoFormula').textContent=$('formula').value;resetRun();});
  $('semantics').onchange=resetRun;$('mode').onchange=resetRun;$('atl').onchange=resetRun;$('compare').onchange=resetRun;
  $('explainRefresh').onclick=()=>loadExplanation(false);$('explainAI').onclick=()=>loadExplanation(true);$('explainLanguage').onchange=()=>loadExplanation(false);$('explainRun').onchange=()=>loadExplanation(false);$('jumpToTrace').onclick=()=>{$('explain').scrollIntoView({behavior:'smooth',block:'start'});};
  $('model').addEventListener('input',resetRun);
  $('run').onclick=verify;$('refreshGraph').onclick=async()=>{resetRun();await refreshGraph();};
  $('prev').onclick=()=>advance(-1);$('next').onclick=()=>advance(1);
  $('traceSelect').onchange=e=>{const val=e.target.value;if(val==='tutorial')setTrace(null);else{const t=e.target._evidence[Number(val)];setTrace(t||null);}};
  $('playTrace').onclick=()=>{if(S.timer){clearInterval(S.timer);S.timer=null;$('playTrace').innerHTML='▶ <span>Replay path</span>';}else{advance(1);S.timer=setInterval(()=>advance(1),1200);$('playTrace').innerHTML='Ⅱ <span>Pause replay</span>';}};
  document.addEventListener('keydown',e=>{const typing=['INPUT','TEXTAREA','SELECT'].includes(document.activeElement?.tagName);if(e.key==='Enter'&&!typing&&!$('run').disabled){e.preventDefault();verify();}});
  try{const x=await (await fetch('/api/explain/status')).json();S.llmConfigured=!!x.configured;}catch(e){S.llmConfigured=false;}
  try{const res=await fetch('/api/examples');if(!res.ok)throw Error('Examples unavailable');S.examples=await res.json();if(!S.examples.length)throw Error('No example models');await selectExample(S.examples.findIndex(x=>x.name==='history_alias')>=0?S.examples.findIndex(x=>x.name==='history_alias'):0);}catch(e){announce(`Could not load examples: ${e.message}`,'error');$('scenarioList').textContent='Examples unavailable';}setTrace(null);
}
boot();
