import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdir,mkdtemp,readFile,readdir,writeFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {Workspace} from '../src/storage/workspace.mjs';
import {WordService} from '../src/core/service.mjs';
import {wordTask} from '../src/engine/bridge.mjs';
import {spawn} from 'node:child_process';
import {once} from 'node:events';

const parent=resolve('tmp/workspace-tests');await mkdir(parent,{recursive:true});
const fixtureRoot=resolve('examples/equipment-procurement-v2');
const names=await readdir(fixtureRoot);
const fixture=k=>readFile(join(fixtureRoot,names.find(n=>n.startsWith(k+'_')&&n.endsWith('.docx'))));
const serviceAt=root=>new WordService(new Workspace(root),{worker:wordTask});
async function fresh(){const w=serviceAt(await mkdtemp(join(parent,'case-')));await w.init();return w;}

test('Windows index replacement survives a short reader lock without deleting the old index',{skip:process.platform!=='win32'},async()=>{
  const w=await fresh();
  const script="import sys,time,win32file,win32con; h=win32file.CreateFile(sys.argv[1],win32con.GENERIC_READ,win32con.FILE_SHARE_READ,None,win32con.OPEN_EXISTING,0,None); print('locked',flush=True); time.sleep(.25); h.Close()";
  const child=spawn(process.env.WORD_PYTHON||'python',['-c',script,join(w.root,'store.json')],{windowsHide:true,stdio:['ignore','pipe','pipe']});
  const finished=once(child,'close');
  try{
    assert.ok(await Promise.race([once(child.stdout,'data').then(()=>true),finished.then(()=>false)]),'Python file-lock fixture did not start');
    await w.repository.update(s=>{s.lockTest='saved';});
    const reopened=serviceAt(w.root);await reopened.init();
    assert.equal(reopened.state.lockTest,'saved');
    assert.ok(!(await readdir(w.root)).some(n=>n.endsWith('.next')));
  }finally{await finished;}
});

test('failed import records its stage without keeping a successful version or private filename',async()=>{
  const w=await fresh();
  w.worker=async()=>{throw Object.assign(Error('missing parser'),{code:'DEPENDENCY_MISSING'});};
  let failure;
  try{await w.importBytes('private-name.docx',await fixture('H'));}catch(e){failure=e;}
  assert.equal(failure.code,'DEPENDENCY_MISSING');assert.equal(failure.stage,'inspect_docx');
  assert.ok(failure.requestId);
  assert.equal(w.state.versions.length,0);
  assert.equal((await readdir(join(w.root,'versions'))).length,0);
  const reopened=serviceAt(w.root);await reopened.init();
  const event=reopened.state.imports[0];
  assert.equal(event.id,failure.requestId);assert.equal(event.status,'failed');
  assert.equal(event.cleanup,'removed');assert.ok(!JSON.stringify(event).includes('private-name'));
});

test('cleanup failure cannot replace the original import error',async()=>{
  const w=await fresh();w.worker=async()=>{throw Object.assign(Error('original parser failure'),{code:'PARSER_FAILED'});};
  w.repository.discardStaged=async()=>{throw Error('cleanup failure');};
  await assert.rejects(w.importBytes('test.docx',await fixture('H')),e=>e.message==='original parser failure'&&e.code==='PARSER_FAILED');
  assert.equal(w.state.imports[0].cleanup,'not_confirmed');
  assert.equal(w.state.versions.length,0);
});

test('imported snapshots and saved Diff survive reopening; original paths not required',async()=>{
  const w=await fresh();
  const a=await w.importBytes('原稿.docx',await fixture('A'));
  const b=await w.importBytes('改稿.docx',await fixture('B'));
  const h=await w.importBytes('目标.docx',await fixture('H'));
  const d=await w.createDiff(a.id,b.id);
  const reopened=serviceAt(w.root);await reopened.init();
  const plan=await reopened.analyze(d.id,h.id);
  assert.ok(plan.items.some(c=>c.before.includes('副本三份')&&c.status==='可应用'));
  assert.equal(reopened.snapshot().diffs.length,1);
  assert.ok(!('workerPath' in reopened.snapshot().diffs[0]));
});
test('invalid imports create no versions or successful history',async()=>{
  const w=await fresh();
  await assert.rejects(w.importBytes('bad.txt',Buffer.from('bad')),/DOCX/);
  await assert.rejects(w.importBytes('bad.docx',Buffer.from('bad')));
  assert.equal(w.state.versions.length,0);assert.equal(w.state.history.length,0);
});
test('modified managed snapshot is rejected before engine work',async()=>{
  const w=await fresh();const v=await w.importBytes('目标.docx',await fixture('H'));
  await writeFile(w.path(v.id),Buffer.from('changed'));
  await assert.rejects(w.readVersion(v.id),/快照已变化/);
});
test('workspace serialization rejects concurrent mutation and releases after failure',async()=>{
  const w=await fresh();let release;const wait=new Promise(resolve=>release=resolve);
  const first=w.repository.exclusive(()=>wait);
  await assert.rejects(w.rename('unused','name'),/BUSY/);release();await first;
  await assert.rejects(w.repository.exclusive(async()=>{throw Error('failure');}),/failure/);
  assert.equal(await w.repository.exclusive(async()=>42),42);
});
