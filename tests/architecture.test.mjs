import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile,mkdir,mkdtemp} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {Workspace} from '../src/storage/workspace.mjs';
import {WordService} from '../src/core/service.mjs';

const parent=resolve('tmp/architecture-tests');await mkdir(parent,{recursive:true});
const sha='sha256:'+'a'.repeat(64);
async function setup(){
  const repository=new Workspace(await mkdtemp(join(parent,'case-')));await repository.init();
  const bytes=Buffer.from('fixture');const h=await repository.stageVersion(bytes);
  const target={id:h.id,name:'目标',fileName:'target.docx',sha256:await repository.fileHash(h.path)};await repository.commitVersion(target);
  const path=join(repository.tasks,'diff.json');const {writeFile}=await import('node:fs/promises');await writeFile(path,'{}');
  const diff={id:'diff',workerPath:path,sha256:await repository.fileHash(path)};await repository.addDiff(diff);
  const analysis={target_sha256:target.sha256,coverage:'test',unsupported_blocks:[],items:[{id:'one',before:'old',after:'new',status:'可应用'},{id:'conflict',before:'a',after:'b',status:'冲突'}]};
  let applied=0;
  const service=new WordService(repository,{worker:async request=>{if(request.op==='analyze')return analysis;applied++;throw Error('engine failure');}});
  const plan=await service.analyze(diff.id,target.id);
  const request={diffId:diff.id,targetId:target.id,planId:plan.planId,targetSha256:target.sha256,adopt:['one']};
  return {repository,service,request,analysis,applied:()=>applied};
}
test('storage and core have no host or concrete engine imports',async()=>{
  const store=await readFile('src/storage/workspace.mjs','utf8');
  const core=await readFile('src/core/service.mjs','utf8');
  assert.doesNotMatch(store,/from ['"].*(?:engine|plugin|ui)\//);
  assert.doesNotMatch(core,/from ['"].*(?:engine|plugin|ui)\//);
});
test('preview plan survives reopening and binds target, Diff and eligible IDs',async()=>{
  const {repository,service,request,applied}=await setup();
  const reopened=new Workspace(repository.root);await reopened.init();
  assert.equal(reopened.plan(request.planId).status,'ready');
  assert.ok(!('plans' in reopened.snapshot()));
  await assert.rejects(service.apply({...request,targetSha256:sha}),/STALE_PLAN/);
  await assert.rejects(service.apply({...request,planId:'absent'}),/PLAN_NOT_FOUND/);
  await assert.rejects(service.apply({...request,adopt:['conflict']}),/INVALID_SELECTION/);
  await assert.rejects(service.apply({...request,adopt:['one','one']}),/CONTRACT/);
  assert.equal(applied(),0);
});
test('failed execution is recorded and does not publish a successful result',async()=>{
  const {repository,service,request,applied}=await setup();
  await assert.rejects(service.apply(request),/engine failure/);
  assert.equal(repository.plan(request.planId).status,'failed');
  assert.equal(repository.state.history.length,0);assert.equal(applied(),1);
});
test('interrupted and completed plans cannot silently look ready',async()=>{
  const {repository,service,request,applied}=await setup();
  await repository.putPlan({...repository.plan(request.planId),status:'running'});
  const reopened=new Workspace(repository.root);await reopened.init();
  assert.equal(reopened.plan(request.planId).status,'interrupted');
  await repository.putPlan({...repository.plan(request.planId),status:'completed'});
  await assert.rejects(service.apply(request),/PLAN_STATE/);assert.equal(applied(),0);
});
test('unverified engine response is rejected before publication',async()=>{
  const {repository,service,request}=await setup();
  service.worker=async()=>({status:'failed',output:'not-verified'});
  await assert.rejects(service.apply(request),/CONTRACT/);
  assert.equal(repository.state.history.length,0);assert.equal(repository.plan(request.planId).status,'failed');
});

test('cancellation bypasses the execution lock and cannot publish late success',async()=>{
  const {repository,service,request}=await setup();
  let ready;const started=new Promise(resolve=>ready=resolve);
  service.worker=async(_request,{signal,onProgress})=>{
    onProgress({phase:'comparing'});ready();
    await new Promise(resolve=>signal.addEventListener('abort',resolve,{once:true}));
    return {status:'late success'};
  };
  const applied=service.apply(request);const rejected=assert.rejects(applied);
  await started;assert.equal(service.taskStatus(request.planId).phase,'comparing');
  assert.ok(!('analysis' in service.taskStatus(request.planId)));
  await service.cancel(request.planId);await rejected;
  assert.equal(repository.plan(request.planId).status,'cancelled');
  assert.equal(repository.state.history.length,0);assert.equal(repository.busy,false);
  const reopened=new Workspace(repository.root);await reopened.init();
  assert.equal(reopened.plan(request.planId).status,'cancelled');
});

test('timeout is persisted separately and cancelled plans can retry from snapshots',async()=>{
  const {repository,service,request}=await setup();
  await service.cancel(request.planId);
  assert.equal(service.taskStatus(request.planId).status,'cancelled');
  service.worker=async()=>{throw Object.assign(Error('timeout'),{code:'TIMEOUT',cleanup:'owned_job_closed'});};
  await assert.rejects(service.apply(request),/timeout/);
  assert.equal(service.taskStatus(request.planId).status,'timed_out');
  assert.equal(service.taskStatus(request.planId).cleanup,'owned_job_closed');
  assert.equal(repository.state.history.length,0);
});

test('closing the service cancels active execution and refuses new work',async()=>{
  const {repository,service,request}=await setup();
  let ready;const started=new Promise(resolve=>ready=resolve);
  service.worker=async(_request,{signal})=>{
    ready();await new Promise(resolve=>signal.addEventListener('abort',resolve,{once:true}));
    throw Object.assign(Error('cancelled'),{code:'CANCELLED'});
  };
  const rejected=assert.rejects(service.apply(request),/cancelled/);
  await started;await service.close();await rejected;
  assert.equal(repository.plan(request.planId).status,'cancelled');
  await assert.rejects(service.analyze('diff',request.targetId),/SERVICE_CLOSED/);
});

test('history records the full target result including independent additions',async()=>{
  const {repository,service,request,analysis}=await setup();
  const output=join(repository.tasks,'verified.docx');
  const {writeFile}=await import('node:fs/promises');
  await writeFile(output,Buffer.from('engine-result'));
  service.worker=async()=>({status:'verified_partial_scope',output,
    output_sha256:await repository.fileHash(output),target_sha256:analysis.target_sha256,
    word_version:'test',adopt:request.adopt,unsupported_blocks:[],coverage:'test',
    items:[{id:'one',before:'old',after:'new',target_text:'备注 old',result_text:'备注 new',status:'可应用'}]});
  const result=await service.apply(request);
  assert.equal(result.outcomes[0].target,'备注 old');
  assert.equal(result.outcomes[0].result,'备注 new');
  assert.equal(repository.state.history[0].outcomes[0].result,'备注 new');
});
