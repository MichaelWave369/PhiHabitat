import {useEffect,useRef,useState} from 'react';
import type {FormEvent,KeyboardEvent,ChangeEvent} from 'react';
import {createRoot} from 'react-dom/client';
import {CAP,PROFILES,FAULTS,config,parseRun,rows,paths,equalBytes,pretty} from './model.ts';
import type {Config,Run,Station} from './model.ts';
import {decode,request} from './api.ts';
import './style.css';

type Snapshot={run:Run;bytes:Uint8Array<ArrayBuffer>};
const INITIAL:Config={profile:'terrestrial',seed:0,ticks:24,severity:0,fault:'none'};
const errorText=(e:unknown)=>e instanceof Error?e.message:'Local operation failed.';
function Facts({values}:{values:Record<string,unknown>}){
 return <dl className="facts">{Object.entries(values).map(([k,v])=><div key={k}><dt>{k.replace(/_/g,' ')}</dt><dd>{pretty(v)}</dd></div>)}</dl>
}
function JsonRows({entries,empty}:{entries:unknown[];empty:string}){
 return entries.length?<ol className="entries">{entries.map((value,i)=><li key={i}><pre>{pretty(value)}</pre></li>)}</ol>:<p>{empty}</p>
}
function Chart({values,baseline,label}:{values:number[];baseline?:number[];label:string}){
 const p=paths(values,baseline);
 return <figure><svg viewBox="0 0 700 184" role="img" aria-label={label+' by model tick'}>
  {[31,63.5,96,128.5,161].map(y=><line key={y} x1="34" x2="674" y1={y} y2={y} className="guide"/>)}
  {p.baseline&&<polyline points={p.baseline} className="baseline"/>}
  <polyline points={p.current} className="current"/>
 </svg><figcaption>Model ticks 1–{values.length}{baseline&&baseline.length!==values.length?' (pinned: '+baseline.length+' ticks; each line spans its own run)':''}. Shared range {pretty(p.low)} to {pretty(p.high)}.
  <span className="legend">Solid: current{baseline?' · Dashed: pinned':''}</span></figcaption></figure>
}
function Flows({run}:{run:Run}){
 const named=new Map(run.stations.map(s=>[s.id,s.title]));
 const linked=new Set(run.dependencies.flatMap(edge=>[edge.from,edge.to]));
 const standalone=run.stations.filter(s=>!linked.has(s.id));
 return <>
  <p>Only the coupling reported by this run is shown. An arrow is a modeled input or dependency, not a claim of measured material transfer.</p>
  {run.dependencies.length?<ul className="flows" aria-label="Directed modeled dependencies">{run.dependencies.map((e,i)=><li key={i}><span>{named.get(e.from)??e.from}</span><span className="flow-edge"><span aria-hidden="true">→</span> {e.kind}</span><span>{named.get(e.to)??e.to}</span></li>)}</ul>:<p>No dependency edges supplied.</p>}
  <p><strong>Without a reported coupling edge:</strong> {standalone.length?standalone.map(s=>s.title).join(', '):'None'}</p>
 </>;
}
function App(){
 const [form,setForm]=useState<Config>(INITIAL);
 const [latest,setLatest]=useState<Snapshot>();
 const [pinned,setPinned]=useState<Snapshot>();
 const [imported,setImported]=useState<Snapshot>();
 const [station,setStation]=useState('');
 const [series,setSeries]=useState('');
 const [running,setRunning]=useState(false);
 const [feedback,setFeedback]=useState('');
 const [error,setError]=useState('');
 const [models,setModels]=useState<unknown>();
 const [history,setHistory]=useState<unknown>();
 const [status,setStatus]=useState('');
 const [historyStatus,setHistoryStatus]=useState('');
 const busy=useRef(false);
 const tabs=useRef<Array<HTMLButtonElement|null>>([]);
 const refreshHistory=()=>request('/api/history').then(r=>{setHistory(r.value);setHistoryStatus('')}).catch(e=>setHistoryStatus(errorText(e)));
 useEffect(()=>{
  void request('/api/models').then(r=>setModels(r.value)).catch(e=>setStatus(errorText(e)));
  void refreshHistory();
 },[]);
 const run=latest?.run;
 const active=run?.stations.find(s=>s.id===station)??run?.stations[0];
 const metric=active&&(Object.hasOwn(active.series,series)?series:Object.keys(active.series)[0]);
 const baseline=active&&pinned?.run.stations.find(s=>s.id===active.id);
 function select(s:Station){setStation(s.id);setSeries('')}
 function navigate(e:KeyboardEvent<HTMLButtonElement>,index:number){
  if(!run)return;
  const count=run.stations.length;
  const next=e.key==='ArrowRight'?(index+1)%count:e.key==='ArrowLeft'?(index+count-1)%count:e.key==='Home'?0:e.key==='End'?count-1:-1;
  if(next<0)return;e.preventDefault();select(run.stations[next]);tabs.current[next]?.focus();
 }
 async function execute(e:FormEvent){
  e.preventDefault();if(busy.current)return;
  setFeedback('');setError('');
  let exact:Config;
  try{exact=config(form)}catch(e){setError(errorText(e));return}
  busy.current=true;setRunning(true);
  try{
   const returned=await request('/api/run',exact);
   const next=parseRun(returned.value);
   if(JSON.stringify(next.configuration)!==JSON.stringify(exact))throw Error('Result does not match the requested configuration.');
   setLatest({run:next,bytes:returned.bytes});
   if(imported) {
    const match=JSON.stringify(imported.run.configuration)===JSON.stringify(exact);
    setFeedback(match?(equalBytes(imported.bytes,returned.bytes)?
     'Replay returned identical bytes. This compares outputs, not source authenticity.':
     'The replay ran but differs byte-for-byte from the imported file. Preserve both receipts.'):
     'Simulation returned nine stations. Current inputs differ from the imported replay preview.');
   }else setFeedback('Simulation returned nine stations.');
   void refreshHistory();
  }catch(e){setError(errorText(e))}
  finally{busy.current=false;setRunning(false)}
 }
 async function previewImport(e:ChangeEvent<HTMLInputElement>){
  const file=e.target.files?.[0];e.target.value='';
  if(!file||busy.current)return;
  setError('');setFeedback('');
  try{
   if(file.size>CAP)throw Error('Replay file exceeds the local display limit.');
   const bytes=new Uint8Array(await file.arrayBuffer());
   const check=parseRun(decode(bytes));setImported({run:check,bytes});setForm(check.configuration);
   setFeedback('Replay inputs loaded locally. Nothing ran; select Run simulation to replay.');
  }catch(e){setError(errorText(e))}
 }
 function exportResult(){
  if(!latest)return;
  const url=URL.createObjectURL(new Blob([latest.bytes],{type:'application/json'}));
  const link=document.createElement('a');link.href=url;
  link.download='phihabitat-'+latest.run.configuration.profile+'-'+latest.run.configuration.seed+'.json';
  link.click();window.setTimeout(()=>URL.revokeObjectURL(url),30_000);
 }
 const offered=rows(models,'profiles').filter(p=>PROFILES.some(x=>x===p));
 const profiles=offered.length?PROFILES.filter(p=>offered.includes(p)):PROFILES;
 return <main>
  <header><p className="eyebrow">PHI369 LABS · OPERATION LIVING HORIZON</p><h1>ΦHabitat Observatory</h1>
   <p>Nine stations. One shared habitat. Explore how a modeled disturbance propagates.</p></header>
  <aside aria-label="Simulation limitations">Synthetic modeling only. Outcomes, thresholds and policy decisions are not engineering approval, life-support guidance or predictions of real-world safety. No hardware is controlled.</aside>
  <section aria-labelledby="configure"><h2 id="configure">Scenario controls</h2>
   <form onSubmit={execute}><fieldset disabled={running}>
    <legend>Local simulation inputs</legend>
    <label>Scenario<select aria-label="Scenario" value={form.profile} onChange={e=>setForm({...form,profile:e.target.value as Config['profile']})}>
     {profiles.map(p=><option key={p}>{p}</option>)}</select></label>
    <label>Seed<input type="number" min="0" max="4294967295" step="1" required value={Number.isFinite(form.seed)?form.seed:''} onChange={e=>setForm({...form,seed:e.target.valueAsNumber})}/></label>
    <label>Ticks<input type="number" min="8" max="128" step="1" required value={Number.isFinite(form.ticks)?form.ticks:''} onChange={e=>setForm({...form,ticks:e.target.valueAsNumber})}/></label>
    <label>Fault<select aria-label="Fault" value={form.fault} onChange={e=>setForm({...form,fault:e.target.value as Config['fault']})}>{FAULTS.map(p=><option key={p}>{p}</option>)}</select></label>
    <label>Severity<input type="number" min="0" max="1" step="any" required value={Number.isFinite(form.severity)?form.severity:''} onChange={e=>setForm({...form,severity:e.target.valueAsNumber})}/></label>
    <button type="submit">{running?'Running…':'Run simulation'}</button>
   </fieldset></form>
   <div className="actions">
    <button onClick={exportResult} disabled={!latest}>Export exact result bytes</button>
    <button disabled={!latest||running} onClick={()=>{setPinned(latest);setFeedback('Current run pinned for comparison.')}}>Pin current run for comparison</button>
    {pinned&&<button onClick={()=>setPinned(undefined)}>Clear pinned run</button>}
    <label className="file">Preview local replay file<input disabled={running} type="file" accept=".json,application/json" onChange={previewImport}/></label>
   </div>
   {imported&&<button onClick={()=>setImported(undefined)}>Clear imported comparison</button>}
   <p role="status" aria-live="polite">{running?'Waiting for the loopback simulator…':feedback}</p>{error&&<p role="alert">{error}</p>}
   {run&&<><p>Current: {run.configuration.profile} · seed {run.configuration.seed} · {run.configuration.ticks} ticks · {run.configuration.fault} · severity {run.configuration.severity}</p>
    {pinned&&<p>Pinned: {pinned.run.configuration.profile} · seed {pinned.run.configuration.seed} · {pinned.run.configuration.ticks} ticks · {pinned.run.configuration.fault} · severity {pinned.run.configuration.severity}</p>}</>}
  </section>
  <section aria-labelledby="stations"><h2 id="stations">Nine stations</h2>
  {run&&active&&metric?<><div role="tablist" aria-label="Habitat stations" className="tabs">
   {run.stations.map((s,i)=><button key={s.id} type="button" ref={node=>{tabs.current[i]=node}} role="tab"
    id={'station-tab-'+i} aria-controls="station-panel" aria-selected={s.id===active.id} tabIndex={s.id===active.id?0:-1}
    onKeyDown={e=>navigate(e,i)} onClick={()=>select(s)}>{s.title}</button>)}
   </div><div role="tabpanel" id="station-panel" tabIndex={0} aria-labelledby={'station-tab-'+run.stations.indexOf(active)}>
    <h3>{active.title}</h3>
    <label>Metric over time<select value={metric} onChange={e=>setSeries(e.target.value)}>{Object.keys(active.series).map(x=><option key={x}>{x}</option>)}</select></label>
    <Chart values={active.series[metric]} baseline={baseline?.series[metric]} label={active.title+' '+metric}/>
    <details><summary>Exact chart values</summary><table><thead><tr><th scope="col">Tick</th><th scope="col">Current</th>{baseline?.series[metric]&&<th scope="col">Pinned</th>}</tr></thead><tbody>
     {Array.from({length:Math.max(active.series[metric].length,baseline?.series[metric]?.length??0)},(_,i)=><tr key={i}><th scope="row">{i+1}</th><td>{active.series[metric][i]??'—'}</td>{baseline?.series[metric]&&<td>{baseline.series[metric][i]??'—'}</td>}</tr>)}
    </tbody></table></details>
    <h4>Observed synthetic metrics</h4><Facts values={active.metrics}/>
    <details open><summary>Station assumptions and limitations</summary><pre>{pretty(active.limitations)}</pre></details>
    <details><summary>Conservation and accounting records</summary><JsonRows entries={active.accounting} empty="No accounting records supplied."/></details>
   </div></>:<><p>No run in this view. Select Run simulation to see computed station results.</p><JsonRows entries={rows(models,'stations')} empty="Station metadata not yet available."/></>}
  </section>
  <section aria-labelledby="policy"><h2 id="policy">Dependency and policy evidence</h2>
   {run?<><Flows run={run}/>
    <details open><summary>Guardian policy result (simulation scope only)</summary><Facts values={run.guardian}/></details>
    <details><summary>Run receipt</summary><Facts values={run.receipt}/></details></>:<p>Dependency edges and policy evidence appear after a run.</p>}
  </section>
  <section aria-labelledby="registry"><h2 id="registry">Local model registry</h2><p>{status||'Registry describes simulated capabilities, not ready or installed hardware.'}</p><JsonRows entries={rows(models,'contracts')} empty="No model contracts supplied yet."/></section>
  <section aria-labelledby="history"><h2 id="history">Local result history</h2><button type="button" onClick={()=>void refreshHistory()}>Refresh history</button>
   <p>{historyStatus||'Only the loopback backend’s available summaries are shown.'}</p>
   <JsonRows entries={rows(history,'history')} empty="No local run history returned."/></section>
 </main>
}
createRoot(document.getElementById('root')!).render(<App/>);
