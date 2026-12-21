// Optional real-browser smoke test. Prebuild studio/dist. Point PLAYWRIGHT_MODULE
// at an existing Playwright package; this test never installs dependencies or browsers.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';
const {chromium}=await import(process.env.PLAYWRIGHT_MODULE??'playwright');
const profiles=['terrestrial','remote','underwater','orbital','lunar','interplanetary'];
const stations=Array.from({length:9},(_,i)=>({id:'s'+i,title:'Fixture station '+(i+1)}));
const json=(r,x)=>{r.writeHead(200,{'content-type':'application/json'});r.end(x)};
let requests=0,lastWire,lastInput;
const server=createServer(async(req,res)=>{
 try{
  if(req.url==='/api/models')return json(res,JSON.stringify({profiles,stations,contracts:[{scope:'Synthetic fixture model'}]}));
  if(req.url==='/api/history')return json(res,JSON.stringify({history:requests?[{test_requests:requests}]:[]}));
  if(req.url==='/api/run'){
   const parts=[];for await(const part of req)parts.push(part);
   lastInput=JSON.parse(Buffer.concat(parts));requests++;
   const labels=['thermal','power'];
   lastWire=Buffer.from('  '+JSON.stringify({
    schema:'phihabitat.result.v1',configuration:lastInput,
    stations:stations.map(s=>({...s,series:Object.fromEntries(labels.map((key,i)=>[key,Array.from({length:lastInput.ticks},(_,j)=>j+i+lastInput.seed)])),
     metrics:{mock:100},accounting:[{mock_residual:0}],limitations:['Synthetic browser fixture; no model ran.']})),
    dependencies:[{from:'s0',to:'s1',kind:'synthetic flow'}],guardian:{decision:'fixture only',authority:'none',real_control_allowed:false},receipt:{method:'browser fixture'}
   })+'\n');
   return json(res,lastWire);
  }
  const route=req.url==='/'?'index.html':req.url?.slice(1);
  if(!route||!(/^(index\.html|assets\/[A-Za-z0-9_.-]+)$/.test(route))){res.writeHead(404);return res.end()}
  const bytes=await readFile(new URL('../dist/'+route,import.meta.url));
  res.writeHead(200,{'content-type':route.endsWith('.html')?'text/html':route.endsWith('.js')?'text/javascript':'text/css'});
  res.end(bytes);
 }catch(err){res.writeHead(500);res.end(String(err))}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const url='http://127.0.0.1:'+server.address().port;
let browser;
try{
 browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_EXECUTABLE?{executablePath:process.env.CHROMIUM_EXECUTABLE}:{}),args:['--no-sandbox']});
 const page=await browser.newPage({viewport:{width:390,height:844},acceptDownloads:true});
 const errors=[];page.on('pageerror',err=>errors.push(String(err)));
 const traffic=[];page.on('request',req=>traffic.push(req.url()));
 await page.goto(url);
 await page.getByText('Synthetic fixture model').waitFor();
 await page.getByLabel('Scenario',{exact:true}).selectOption('lunar');
 await page.getByLabel('Seed',{exact:true}).fill('7');
 await page.getByLabel('Ticks',{exact:true}).fill('8');
 await page.getByLabel('Fault',{exact:true}).selectOption('blackout');
 await page.getByLabel('Severity',{exact:true}).fill('0.5');
 await page.getByRole('button',{name:'Run simulation'}).click();
 await page.getByRole('tab',{name:'Fixture station 1',exact:true}).waitFor();
 assert.equal(await page.getByRole('tab').count(),9);
 assert.deepEqual(lastInput,{profile:'lunar',seed:7,ticks:8,severity:0.5,fault:'blackout'});
 await page.getByRole('tab',{name:'Fixture station 1',exact:true}).focus();
 await page.keyboard.press('ArrowRight');
 assert.equal(await page.getByRole('tab',{selected:true}).innerText(),'Fixture station 2');
 await page.keyboard.press('End');
 assert.equal(await page.getByRole('tab',{selected:true}).innerText(),'Fixture station 9');
 await page.getByRole('button',{name:'Pin current run for comparison'}).click();
 await page.getByLabel('Seed',{exact:true}).fill('8');
 await page.getByRole('button',{name:'Run simulation'}).click();
 await page.getByText('Dashed: pinned',{exact:false}).waitFor();
 await page.getByText('synthetic flow',{exact:true}).waitFor();
 assert.equal(await page.locator('body').evaluate(el=>el.scrollWidth<=window.innerWidth),true);
 const downloadReady=page.waitForEvent('download');
 await page.getByRole('button',{name:'Export exact result bytes'}).click();
 const download=await downloadReady, chunks=[];
 for await(const chunk of await download.createReadStream())chunks.push(chunk);
 assert.deepEqual(Buffer.concat(chunks),lastWire);
 await page.getByLabel('Preview local replay file').setInputFiles({name:'fixture.json',mimeType:'application/json',buffer:lastWire});
 await page.getByText('Replay inputs loaded locally.',{exact:false}).waitFor();
 assert.equal(requests,2);
 await page.getByRole('button',{name:'Run simulation'}).click();
 await page.getByText('Replay returned identical bytes.',{exact:false}).waitFor();
 assert.equal(requests,3);
 assert.deepEqual(errors,[]);
 assert.ok(traffic.every(x=>new URL(x).origin===url));
 console.log('PASS: real Chromium, synthetic loopback API; mobile width, 9 tabs, keyboard, controls, comparison, exact export, explicit import/replay, zero off-origin requests.');
}finally{
 await browser?.close();await new Promise(r=>server.close(r));
}
