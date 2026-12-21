export const PROFILES = ['terrestrial','remote','underwater','orbital','lunar','interplanetary'] as const;
export const FAULTS = ['none','resource','crop','blackout','single','shared','maintenance'] as const;
export type Profile = typeof PROFILES[number];
export type Fault = typeof FAULTS[number];
export type Config = {profile:Profile; seed:number; ticks:number; severity:number; fault:Fault};
export type RecordValue = Record<string,unknown>;
export type Station = {id:string; title:string; series:Record<string,number[]>; metrics:RecordValue; accounting:unknown[]; limitations:unknown};
export type Edge = {from:string;to:string;kind:string};
export type Run = {schema:string;configuration:Config;stations:Station[];dependencies:Edge[];guardian:RecordValue;receipt:RecordValue};
export const CAP=4_000_000;
export const isObject=(p:unknown):p is RecordValue=>typeof p==='object'&&p!==null&&!Array.isArray(p);
const contains=<T extends string>(range:readonly T[], val:unknown):val is T=>typeof val==='string'&&(range as readonly string[]).includes(val);
const label=(v:unknown):v is string=>typeof v==='string'&&v.trim().length>0&&v.length<=200;
const uint=(val:unknown,min:number,max:number):val is number=>typeof val==='number'&&Number.isSafeInteger(val)&&val>=min&&val<=max;
export function config(value:unknown):Config {
 if(!isObject(value)||!contains(PROFILES,value.profile)||!contains(FAULTS,value.fault)||
 !uint(value.seed,0,4_294_967_295)||!uint(value.ticks,8,128)||typeof value.severity!=='number'||
 !Number.isFinite(value.severity)||value.severity<0||value.severity>1) {
  throw Error('Use a listed scenario, seed 0 to 4,294,967,295, 8 to 128 ticks, and severity 0 to 1.');
 }
 return {profile:value.profile,seed:value.seed,ticks:value.ticks,severity:value.severity,fault:value.fault};
}
export function parseRun(value:unknown):Run {
 if(!isObject(value)||value.schema!=='phihabitat.result.v1'||!Array.isArray(value.stations)||
 value.stations.length!==9||!Array.isArray(value.dependencies)||value.dependencies.length>256||
 !isObject(value.guardian)||value.guardian.authority!=='none'||value.guardian.real_control_allowed!==false||!isObject(value.receipt)) throw Error('Incompatible nine-station run received.');
 const specification=config(value.configuration);
 const ids=new Set<string>();
 const stations=value.stations.map((s:unknown)=>{
  if(!isObject(s)||!label(s.id)||ids.has(s.id)||!label(s.title)||!isObject(s.series)||
  !isObject(s.metrics)||!Array.isArray(s.accounting)||s.accounting.length>96||
  !(typeof s.limitations==='string'||Array.isArray(s.limitations)&&s.limitations.every(label))) {
   throw Error('Incompatible or duplicate station received.');
  }
  ids.add(s.id);
  const pairs=Object.entries(s.series);
  if(pairs.length>96||!pairs.length||!pairs.every(([key,arr])=>label(key)&&Array.isArray(arr)&&
      arr.length===specification.ticks&&arr.every(n=>typeof n==='number'&&Number.isFinite(n)))) {
   throw Error('Incompatible numeric series received.');
  }
  return {id:s.id,title:s.title,series:s.series as Record<string,number[]>,metrics:s.metrics,
    accounting:s.accounting,limitations:s.limitations};
 });
 const deps=value.dependencies.map((item:unknown)=>{
  if(!isObject(item)||!label(item.from)||!label(item.to)||!label(item.kind)) throw Error('Invalid dependency edge received.');
  return {from:item.from,to:item.to,kind:item.kind};
 });
 return {schema:value.schema,configuration:specification,stations,dependencies:deps,guardian:value.guardian,receipt:value.receipt};
}
export function rows(data:unknown,field:string,limit=150):unknown[] {
 return isObject(data)&&Array.isArray(data[field])?data[field].slice(0,limit):[];
}
export function paths(current:number[],baseline?:number[]) {
 const scale=Math.max(1,...current.map(Math.abs),...(baseline??[]).map(Math.abs));
 const normalize=(a:number[])=>a.map(x=>x/scale);
 const a=normalize(current),b=baseline&&normalize(baseline);
 const low=Math.min(...a,...(b??[])),high=Math.max(...a,...(b??[]));
 const path=(list:number[])=>list.map((x,i)=>[34+640*i/Math.max(1,list.length-1),
  161-130*(high===low?0.5:(x-low)/(high-low))].map(n=>n.toFixed(2)).join(',')).join(' ');
 return {current:path(a),baseline:b&&path(b),low:low*scale,high:high*scale};
}
export function equalBytes(a:Uint8Array,b:Uint8Array):boolean {
 return a.length===b.length&&a.every((x,i)=>x===b[i]);
}
export function pretty(v:unknown):string {
 if(v===null||v===undefined) return 'Not supplied';
 if(typeof v==='number') return Number.isInteger(v)?String(v):Number(v.toPrecision(7)).toString();
 if(typeof v==='string'||typeof v==='boolean') return String(v);
 return JSON.stringify(v,null,2);
}
