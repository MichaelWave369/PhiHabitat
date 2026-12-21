import {CAP,isObject} from './model.ts';
type Endpoint='/api/run'|'/api/models'|'/api/history';
export function decode(body:Uint8Array):unknown {
 if(body.length>CAP) throw Error('Result exceeds the local display limit.');
 return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(body));
}
export async function request(path:Endpoint,input?:unknown):Promise<{value:unknown;bytes:Uint8Array<ArrayBuffer>}> {
 const r=await fetch(path,{method:input===undefined?'GET':'POST',credentials:'omit',redirect:'error',
   cache:'no-store', signal:AbortSignal.timeout(25_000),
   ...(input===undefined?{}:{headers:{'Content-Type':'application/json'},body:JSON.stringify(input)})});
 if(!r.headers.get('content-type')?.toLowerCase().includes('application/json')||!r.body) {
  throw Error('Local runner did not return JSON. Open the observatory from its Python server.');
 }
 const reader=r.body.getReader(), chunks:Uint8Array[]=[];
 let count=0;
 try {
  while(true) {
   const packet=await reader.read();
   if(packet.done) break;
   count+=packet.value.byteLength;
   if(count>CAP) throw Error('Result exceeds the local display limit.');
   chunks.push(packet.value);
  }
 } catch(e) {
  await reader.cancel().catch(()=>undefined);throw e;
 } finally {reader.releaseLock()}
 const bytes=new Uint8Array(count);
 let offset=0;
 for(const chunk of chunks) {bytes.set(chunk,offset);offset+=chunk.byteLength}
 const value=decode(bytes);
 if(!r.ok) {
  const code=isObject(value)&&typeof value.code==='string'&&/^[a-z0-9_-]{1,80}$/.test(value.code)?' ('+value.code+')':'';
  throw Error('Local runner refused the request: HTTP '+r.status+code+'.');
 }
 return {value,bytes};
}
