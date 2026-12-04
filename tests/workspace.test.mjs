import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdir,mkdtemp,readFile,readdir,writeFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {Workspace} from '../src/storage/workspace.mjs';
import {WordService} from '../src/core/service.mjs';
import {wordTask} from '../src/engine/bridge.mjs';

const parent=resolve('tmp/workspace-tests');await mkdir(parent,{recursive:true});
const fixtureRoot=resolve('examples/equipment-procurement-v2');
const names=await readdir(fixtureRoot);
const fixture=k=>readFile(join(fixtureRoot,names.find(n=>n.startsWith(k+'_')&&n.endsWith('.docx'))));
const serviceAt=root=>new WordService(new Workspace(root),{worker:wordTask});
async function fresh(){const w=serviceAt(await mkdtemp(join(parent,'case-')));await w.init();return w;}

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
