import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdir,mkdtemp,readdir} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {wordTask} from '../src/engine/bridge.mjs';
import {spawn,execFileSync} from 'node:child_process';
import {pathToFileURL} from 'node:url';
import {setTimeout as delay} from 'node:timers/promises';

const parent=resolve('tmp/bridge-tests');await mkdir(parent,{recursive:true});
const workerScript=resolve('tests/fixtures/controlled_worker.py');
async function run(mode,options={}){
  const workspace=await mkdtemp(join(parent,'case-'));
  try{return await wordTask({mode,workspace},{workerScript,timeoutMs:5000,graceMs:150,...options});}
  finally{assert.deepEqual(await readdir(workspace),[],'control files must be removed');}
}
test('bridge reads progress and final response separately',async()=>{
  const phases=[];assert.deepEqual(await run('ok',{onProgress:e=>phases.push(e.phase)}),{fixture:true});
  assert.deepEqual(phases,['fixture_ready']);
});
test('timeout stops an uncooperative worker within a bounded interval',async()=>{
  const started=Date.now();
  await assert.rejects(run('hang',{timeoutMs:100}),e=>e.code==='TIMEOUT'&&e.cleanup==='no_word_started');
  assert.ok(Date.now()-started<5000);
});
test('cancel rejects a late successful response',async()=>{
  const controller=new AbortController();
  await assert.rejects(run('late',{signal:controller.signal,onProgress:()=>controller.abort()}),e=>e.code==='CANCELLED');
});
test('an aborted request cannot start a worker',async()=>{
  const controller=new AbortController();controller.abort();
  await assert.rejects(run('ok',{signal:controller.signal}),e=>e.code==='CANCELLED');
});
test('invalid trailing protocol output is rejected',async()=>{
  await assert.rejects(run('bad'),e=>e.code==='PROTOCOL_ERROR');
});

async function assertExited(pids){
  for(let i=0;i<20;i++){
    const live=JSON.parse(execFileSync(process.env.WORD_PYTHON||'python',['-c','import json,win32process; print(json.dumps(win32process.EnumProcesses()))'],{encoding:'utf8',windowsHide:true}));
    if(pids.every(pid=>!live.includes(pid)))return;
    await delay(100);
  }
  assert.fail('owned fixture processes survived cleanup: '+pids.join(','));
}
test('forced worker termination closes its owned Windows Job', {skip:process.platform!=='win32'},async()=>{
  const controller=new AbortController();let owned;
  await assert.rejects(run('jobhang',{signal:controller.signal,onProgress:e=>{if(e.phase==='word_owned'){owned=e;controller.abort();}}}),e=>e.code==='CANCELLED'&&e.cleanup==='owned_job_closed');
  assert.ok(owned);await assertExited([owned.pid,owned.worker_pid]);
});
test('worker parent guard releases an owned Job after host process death',{skip:process.platform!=='win32'},async()=>{
  const workspace=await mkdtemp(join(parent,'parent-death-'));
  const source=`import {wordTask} from ${JSON.stringify(pathToFileURL(resolve('src/engine/bridge.mjs')).href)}; await wordTask(${JSON.stringify({mode:'jobhang',workspace})},{workerScript:${JSON.stringify(workerScript)},timeoutMs:10000,onProgress:e=>console.log(JSON.stringify(e))});`;
  const host=spawn(process.execPath,['--input-type=module','-e',source],{windowsHide:true,stdio:['ignore','pipe','pipe']});
  const closed=new Promise(resolve=>host.once('close',resolve));
  let owned;
  try{
    owned=await new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>reject(Error('fixture host did not become ready')),7000);let buffer='';
      host.stdout.on('data',chunk=>{buffer+=chunk;let i;while((i=buffer.indexOf('\n'))>=0){const e=JSON.parse(buffer.slice(0,i));buffer=buffer.slice(i+1);if(e.phase==='word_owned'){clearTimeout(timer);resolve(e);}}});
      host.once('close',code=>{clearTimeout(timer);reject(Error('fixture host exited early: '+code));});
    });
  }finally{host.kill();await closed;}
  await assertExited([owned.pid,owned.worker_pid]);
});

test('missing runtime dependencies have actionable import diagnostics',async()=>{
  await assert.rejects(run('missing_dependency'),e=>e.code==='DEPENDENCY_MISSING'&&e.message.includes('lxml'));
  await assert.rejects(run('ok',{python:join(parent,'missing-python.exe')}),e=>e.code==='ENGINE_START'&&e.message.includes('WORD_PYTHON'));
});
