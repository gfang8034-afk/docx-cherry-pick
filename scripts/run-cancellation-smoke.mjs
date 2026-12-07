// Real Word cancellation on fictional documents; leaves existing Word processes alone.
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {execFileSync} from 'node:child_process';
import {setTimeout as delay} from 'node:timers/promises';
import {Workspace} from '../src/storage/workspace.mjs';
import {WordService} from '../src/core/service.mjs';
import {wordTask} from '../src/engine/bridge.mjs';

const reference=JSON.parse(await readFile(resolve('tmp/plugin-smoke/latest.json'),'utf8'));
let owned;
const service=new WordService(new Workspace(reference.workspace),{worker:(request,options={})=>wordTask(request,{...options,onProgress:event=>{
  options.onProgress?.(event);
  if(request.op==='apply'&&event.phase==='word_owned'){
    owned=event.pid;
    // Separate control path, as used by the HTTP cancellation endpoint.
    void service.cancel(planId);
  }
}})});
await service.init();
const completed=service.repository.plan(reference.planId);
const preview=await service.analyze(completed.diffId,completed.targetId),planId=preview.planId;
const before=service.state.history.length;
const targetHash=service.version(completed.targetId).sha256;
await assert.rejects(service.apply({diffId:completed.diffId,targetId:completed.targetId,planId,targetSha256:preview.target_sha256,adopt:completed.adopt}),e=>e.code==='CANCELLED');
assert.ok(owned,'Word ownership was not reached');
assert.equal(service.taskStatus(planId).status,'cancelled');
assert.equal(service.state.history.length,before);
assert.equal(await service.repository.fileHash(service.path(completed.targetId)),targetHash);
let gone=false;
for(let i=0;i<30;i++){
  const pids=JSON.parse(execFileSync(process.env.WORD_PYTHON||'python',['-c','import json,win32process; print(json.dumps(win32process.EnumProcesses()))'],{encoding:'utf8',windowsHide:true}));
  if(!pids.includes(owned)){gone=true;break;}await delay(100);
}
assert.ok(gone,'Owned Word process did not exit');
const result={planId,status:service.taskStatus(planId).status,cleanup:service.taskStatus(planId).cleanup,ownedWordExited:gone,noHistoryPublished:true,inputUnchanged:true};
await writeFile(join(resolve('tmp/plugin-smoke'),'cancellation.json'),JSON.stringify(result,null,2));
await service.close();console.log(JSON.stringify(result,null,2));
