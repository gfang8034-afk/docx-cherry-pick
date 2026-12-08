import {mkdir,readFile,writeFile,rename,copyFile,unlink} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {randomUUID,createHash} from 'node:crypto';
import {WORKSPACE_SCHEMA} from '../shared/contracts.mjs';

export const hashBytes=bytes=>'sha256:'+createHash('sha256').update(bytes).digest('hex');
// Repository only: files, identity, integrity and atomic metadata. No Word or DSH calls.
export class Workspace {
  constructor(root){this.root=resolve(root);this.busy=false;this.writes=Promise.resolve();}
  get tasks(){return join(this.root,'tasks');}
  async init(){
    await mkdir(join(this.root,'versions'),{recursive:true});await mkdir(this.tasks,{recursive:true});
    try{this.state=JSON.parse(await readFile(join(this.root,'store.json'),'utf8'));}
    catch(e){if(e.code!=='ENOENT')throw e;this.state={schema:WORKSPACE_SCHEMA,versions:[],diffs:[],history:[],plans:[]};await this.save();}
    if(this.state.schema!==WORKSPACE_SCHEMA||!['versions','diffs','history'].every(k=>Array.isArray(this.state[k])))throw Error('Unsupported workspace schema');
    let migrated=!Array.isArray(this.state.plans);this.state.plans??=[];
    for(const plan of this.state.plans){if(['running','cancelling'].includes(plan.status)){plan.status='interrupted';plan.error='宿主中断，未作为完成结果发布';migrated=true;}}
    // Fingerprint legacy Diff metadata once; later modifications invalidate plans.
    for(const d of this.state.diffs){if(!d.sha256){d.sha256=await this.fileHash(d.workerPath);migrated=true;}}
    if(migrated)await this.save();
  }
  async save(){
    const p=join(this.root,'store.json'),next=p+'.'+randomUUID()+'.next';
    try{
      await writeFile(next,JSON.stringify(this.state,null,2),{flag:'wx'});
      for(let attempt=0;;attempt++){
        try{await rename(next,p);break;}
        catch(e){if(!['EPERM','EACCES','EBUSY'].includes(e.code)||attempt===7)throw e;await new Promise(r=>setTimeout(r,20*2**attempt));}
      }
    }finally{await unlink(next).catch(()=>{});}
  }
  update(change){const operation=this.writes.then(async()=>{const before=structuredClone(this.state);try{change(this.state);await this.save();}catch(e){this.state=before;throw e;}});this.writes=operation.catch(()=>{});return operation;}
  snapshot(){const {plans,...state}=structuredClone(this.state);state.diffs=state.diffs.map(({workerPath,...d})=>d);return state;}
  version(id){const v=this.state.versions.find(v=>v.id===id);if(!v)throw Error('目标或来源版本不存在');return v;}
  filePath(id){if(typeof id!=='string'||!/^[-a-f0-9]{36}$/.test(id))throw Error('版本ID格式错误');return join(this.root,'versions',id+'.docx');}
  path(id){return this.filePath(this.version(id).id);}
  async readVersion(id){const bytes=await readFile(this.path(id));if(hashBytes(bytes)!==this.version(id).sha256)throw Error('版本快照已变化，请重新导入');return bytes;}
  async fileHash(path){return hashBytes(await readFile(path));}
  diff(id){const d=this.state.diffs.find(d=>d.id===id);if(!d)throw Error('修改集不存在');return d;}
  async checkedDiff(id){const d=this.diff(id);if(await this.fileHash(d.workerPath)!==d.sha256)throw Error('STALE_DIFF: 修改集已变化，请重新生成');return d;}
  plan(id){const p=this.state.plans.find(p=>p.id===id);if(!p)throw Error('PLAN_NOT_FOUND: 请先打开变化预演');return p;}
  async putPlan(plan){await this.update(s=>{const index=s.plans.findIndex(p=>p.id===plan.id);if(index<0)s.plans.push(plan);else s.plans[index]=plan;});}
  async recordImport(event){await this.update(s=>{s.imports??=[];const i=s.imports.findIndex(x=>x.id===event.id);if(i<0)s.imports.unshift(event);else s.imports[i]=event;s.imports=s.imports.slice(0,50);});return true;}
  async stageVersion(bytes){const id=randomUUID(),path=this.filePath(id);await writeFile(path,bytes,{flag:'wx'});return {id,path};}
  async discardStaged(id){await unlink(this.filePath(id));}
  async commitVersion(version){if(await this.fileHash(this.filePath(version.id))!==version.sha256)throw Error('导入文件校验失败');await this.update(s=>s.versions.push(version));}
  async addDiff(d){await this.update(s=>s.diffs.unshift(d));}
  async publish(version,record,source,plan){
    await copyFile(source,this.filePath(version.id));
    if(await this.fileHash(this.filePath(version.id))!==version.sha256)throw Error('结果文件校验失败');
    await this.update(s=>{s.versions.push(version);s.history.unshift(record);const index=s.plans.findIndex(p=>p.id===plan.id);s.plans[index]={...plan,status:'completed',finished:new Date().toISOString(),result:version.id,history:record.id};});
  }
  async exclusive(fn){if(this.busy)throw Error('BUSY: 正在处理，请稍候');this.busy=true;try{return await fn();}finally{this.busy=false;}}
}
