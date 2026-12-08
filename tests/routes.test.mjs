import test from 'node:test';
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {installRoutes} from '../src/plugin/routes.mjs';

test('local route admission and verified-only downloads',async t=>{
  let route,transform;
  const server=createServer((req,res)=>{
    const path=new URL(req.url,'http://localhost').pathname;
    if(path!==route.path&&!path.startsWith(route.path+'/')){res.writeHead(404);res.end();return;}
    route.handler(req,res);
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  t.after(()=>new Promise(resolve=>{server.closeAllConnections();server.close(resolve);}));
  const host={port:server.address().port,register:r=>{route=r;return()=>{};},tapIndex:fn=>{transform=fn;return()=>{};}};
  const workspace={snapshot:()=>({versions:[],diffs:[],history:[]}),state:{history:[{id:'verified',status:'verified_partial_scope',fileName:'结果.docx',result:'version'},{id:'failed',status:'failed'}]},readVersion:async()=>Buffer.from('verified bytes'),exclusive:async fn=>fn()};
  const dispose=installRoutes(host,workspace);t.after(dispose);
  const config=JSON.parse(transform('<head></head>').match(/window\.__WORD_CHERRY_PICK__=([^;]+);/)[1]);
  const origin='http://127.0.0.1:'+host.port,headers={'X-Word-Token':config.token};
  assert.equal((await fetch(origin+config.base+'state')).status,403);
  assert.equal((await fetch(origin+config.base+'state',{headers:{...headers,Origin:'https://other.example'}})).status,403);
  assert.equal((await fetch(origin+config.base+'state',{headers})).status,200);
  workspace.importBytes=async()=>{throw Object.assign(Error('parser unavailable'),{code:'DEPENDENCY_MISSING',stage:'inspect_docx',requestId:'attempt'});};
  const failedImport=await fetch(origin+config.base+'import',{method:'POST',headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify({fileName:'test.docx',base64:'dGVzdA=='})});
  assert.equal(failedImport.status,400);
  assert.deepEqual(await failedImport.json(),{error:'parser unavailable',code:'DEPENDENCY_MISSING',stage:'inspect_docx',requestId:'attempt'});
  workspace.tasks=()=>[{id:'plan',status:'running'}];
  workspace.taskStatus=id=>({id,status:'running'});
  workspace.cancel=async id=>({id,status:'cancelling'});
  assert.deepEqual(await (await fetch(origin+config.base+'tasks',{headers})).json(),[{id:'plan',status:'running'}]);
  assert.deepEqual(await (await fetch(origin+config.base+'tasks/plan',{headers})).json(),{id:'plan',status:'running'});
  assert.equal((await fetch(origin+config.base+'cancel',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({planId:'plan'})})).status,403);
  assert.deepEqual(await (await fetch(origin+config.base+'cancel',{method:'POST',headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify({planId:'plan'})})).json(),{id:'plan',status:'cancelling'});
  assert.equal((await fetch(origin+config.base+'download/failed',{headers})).status,404);
  assert.equal((await fetch(origin+config.base+'download/not-present',{headers})).status,404);
  const downloaded=await fetch(origin+config.base+'download/verified',{headers});
  assert.equal(downloaded.status,200);assert.equal(await downloaded.text(),'verified bytes');
  assert.match(downloaded.headers.get('content-disposition'),/filename\*=UTF-8/);
  workspace.readVersion=async()=>{throw Error('版本快照已变化');};
  assert.equal((await fetch(origin+config.base+'download/verified',{headers})).status,400);
});
