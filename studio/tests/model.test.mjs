import assert from 'node:assert/strict';
import {test} from 'node:test';
import {config,parseRun,paths,equalBytes,rows} from '../src/model.ts';
import {decode,request} from '../src/api.ts';

const valid={profile:'lunar',seed:42,ticks:8,severity:0.25,fault:'crop'};
function fixture(){
 const stations=Array.from({length:9},(_,i)=>({id:'s'+i,title:'Station '+i,series:{pressure:[1,2,3,4,5,6,7,8]},metrics:{mean:4.5},accounting:[{residual:0}],limitations:['Synthetic values only']}));
 return {schema:'phihabitat.result.v1',configuration:valid,stations,dependencies:[{from:'s0',to:'s2',kind:'fixture transfer'}],guardian:{status:'synthetic fixture only',authority:'none',real_control_allowed:false},receipt:{sha256:'fixture'}};
}
test('configured request contains only the five allowed fields',()=>{
 assert.deepEqual(config({...valid,other:'not sent'}),valid);
 for(const data of [{seed:-1},{seed:2**32},{ticks:7},{ticks:129},{severity:NaN},{severity:-0.1},{severity:1.01},{fault:'other'},{profile:'other'}])assert.throws(()=>config({...valid,...data}));
});
test('validate 9 stations, unique identities, numeric values, limitations, and ticks',()=>{
 assert.equal(parseRun(fixture()).stations.length,9);
 for(const malformed of [
  x=>x.stations.pop(),x=>x.stations[1].id='s0',x=>x.stations[1].series.pressure.push(9),x=>x.stations[4].series.pressure[0]=Infinity,
  x=>x.stations[0].limitations=[null],x=>x.stations[2].accounting='corrupt',x=>x.guardian=null,x=>x.guardian.real_control_allowed=true,x=>x.guardian.authority='forged',x=>x.schema='phihabitat.result.v2',x=>x.dependencies[0].kind=null
 ]){const example=fixture();malformed(example);assert.throws(()=>parseRun(example))}
});
test('constant and extreme values produce finite SVG coordinates; comparison shares domain',()=>{
 for(const sample of [[3,3],[1e308,-1e308],[0,0,0]])assert.doesNotMatch(paths(sample,sample).current,/NaN|Infinity/);
 const result=paths([0,10],[5,8]);assert.equal(result.low,0);assert.equal(result.high,10);
 assert.equal(result.current,'34.00,161.00 674.00,31.00');assert.equal(result.baseline,'34.00,96.00 674.00,57.00');
});
test('UTF-8 decoding fails closed; export keeps all original bytes, including whitespace and newlines',()=>{
 const bytes=new TextEncoder().encode('  {"a":1}\r\n');assert.deepEqual(decode(bytes),{a:1});
 assert.equal(equalBytes(bytes,bytes.slice()),true);
 assert.equal(equalBytes(bytes,new TextEncoder().encode(JSON.stringify(decode(bytes)))),false);
 assert.throws(()=>decode(Uint8Array.of(0xff)));assert.throws(()=>decode(new Uint8Array(4_000_001)));
 assert.deepEqual(rows({history:[1,2]},'history',1),[1]);assert.deepEqual(rows(null,'history'),[]);
});
test('client request uses same-origin fixed path, no credentials, preserves exact bytes, sanitizes errors',async t=>{
 const body='   '+JSON.stringify(fixture())+'\n';
 const calls=[];t.mock.method(globalThis,'fetch',async(url,args)=>{calls.push([url,args]);return new Response(body,{headers:{'content-type':'application/json; charset=utf-8'}})});
 const reply=await request('/api/run',valid);
 assert.equal(calls[0][0],'/api/run');assert.equal(calls[0][1].method,'POST');assert.equal(calls[0][1].credentials,'omit');
 assert.deepEqual(JSON.parse(calls[0][1].body),valid);assert.equal(new TextDecoder().decode(reply.bytes),body);
 globalThis.fetch.mock.mockImplementation(async()=>new Response('{"code":"<unsafe>"}',{status:400,headers:{'content-type':'application/json'}}));
 await assert.rejects(request('/api/run',valid),{message:'Local runner refused the request: HTTP 400.'});
});
