// Exercises the application architecture directly, without the UI or DSH host.
import {mkdir,mkdtemp,readFile,readdir,writeFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {Workspace,hashBytes} from '../src/storage/workspace.mjs';
import {WordService} from '../src/core/service.mjs';
import {wordTask} from '../src/engine/bridge.mjs';

const parent=resolve('tmp/plugin-smoke');await mkdir(parent,{recursive:true});
const root=await mkdtemp(join(parent,'run-'));
const service=new WordService(new Workspace(root),{worker:wordTask});await service.init();
const folder=resolve('examples/equipment-procurement-v2'),names=await readdir(folder),versions={};
for(const key of ['A','B','H']){
  const name=names.find(n=>n.startsWith(key+'_')&&n.endsWith('.docx'));
  versions[key]=await service.importBytes(name,await readFile(join(folder,name)));
}
const diff=await service.createDiff(versions.A.id,versions.B.id);
const analysis=await service.analyze(diff.id,versions.H.id);
const adopt=analysis.items.filter(c=>c.status==='可应用'&&(c.before.includes('副本三份')||c.before.includes('记录间隔可设为10秒'))).map(c=>c.id);
if(adopt.length!==2)throw Error('Expected two supported changes');
const request={diffId:diff.id,targetId:versions.H.id,planId:analysis.planId,targetSha256:analysis.target_sha256,adopt};
const result=await service.apply(request);
if(service.repository.plan(analysis.planId).status!=='completed')throw Error('Plan was not completed');
let refused=false;try{await service.apply(request);}catch(e){if(!e.message.includes('PLAN_STATE'))throw e;refused=true;}
if(!refused)throw Error('Completed plan was accepted twice');
const reopened=new WordService(new Workspace(root),{worker:wordTask});await reopened.init();
if(reopened.state.history[0].planId!==analysis.planId)throw Error('Plan/result link lost');
const bytes=await reopened.readVersion(result.result);
let matchesPrevious=null;
try{const reference=JSON.parse(await readFile(resolve('tmp/word-smoke/bridge-result.json'),'utf8'));matchesPrevious=hashBytes(bytes)===reference.output_sha256;}
catch(e){if(e.code!=='ENOENT')throw e;}
const evidence={workspace:root,output:reopened.path(result.result),planId:analysis.planId,status:reopened.repository.plan(analysis.planId).status,selected:adopt.length,replay_refused:refused,matches_previously_rendered:matchesPrevious,sha256:hashBytes(bytes)};
await writeFile(join(parent,'latest.json'),JSON.stringify(evidence,null,2));console.log(JSON.stringify(evidence,null,2));
