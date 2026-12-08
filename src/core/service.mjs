import {basename} from 'node:path';
import {randomUUID} from 'node:crypto';
import {applyRequest,analysisResult,verifiedResult,fingerprint} from '../shared/contracts.mjs';

// Application policy. The plugin wires a repository and an engine implementation.
export class WordService {
  constructor(repository,{worker}){if(typeof worker!=='function')throw Error('An engine adapter is required');this.repository=repository;this.worker=worker;this.active=new Map();this.closed=false;}
  get root(){return this.repository.root;}
  get state(){return this.repository.state;}
  async init(){await this.repository.init();}
  snapshot(){return this.repository.snapshot();}
  version(id){return this.repository.version(id);}
  path(id){return this.repository.path(id);}
  readVersion(id){return this.repository.readVersion(id);}
  #run(action){if(this.closed)return Promise.reject(Error('SERVICE_CLOSED: 插件已关闭'));return this.repository.exclusive(action);}
  rename(...args){return this.#run(()=>this.#renameVersion(...args));}
  importBytes(...args){return this.#run(()=>this.#importVersion(...args));}
  createDiff(...args){return this.#run(()=>this.#generateDiff(...args));}
  analyze(...args){return this.#run(()=>this.#preparePlan(...args));}
  apply(request){return this.#run(async()=>{
    applyRequest(request);
    let settle;const done=new Promise(resolve=>settle=resolve);
    const entry={controller:new AbortController(),phase:'preparing',done};this.active.set(request.planId,entry);
    try{return await this.#executePlan(request,entry);}
    catch(e){
      const p=this.state.plans.find(p=>p.id===request.planId);
      if(p&&(entry.accepted||p.status==='cancelling')){
        const status=e.code==='TIMEOUT'?'timed_out':entry.controller.signal.aborted||e.code==='CANCELLED'?'cancelled':'failed';
        await this.repository.putPlan({...p,status,error:e.message,cleanup:e.cleanup||'not_confirmed',finished:new Date().toISOString()});
      }
      throw e;
    }finally{this.active.delete(request.planId);settle();}
  });}
  taskStatus(id){
    const p=this.repository.plan(id),active=this.active.get(id);
    return {id:p.id,status:p.status,phase:active?.phase||p.phase||p.status,started:p.started,finished:p.finished,error:p.error,cleanup:p.cleanup,result:p.result,history:p.history};
  }
  tasks(){return this.state.plans.map(p=>this.taskStatus(p.id));}
  async cancel(id){
    const p=this.repository.plan(id),entry=this.active.get(id);
    if(p.status==='completed')throw Error('PLAN_STATE: 结果已完成，不能取消');
    if(entry?.phase==='publishing')throw Error('PLAN_FINALIZING: 正在发布已验证结果，请等待完成');
    if(entry){entry.controller.abort();await this.repository.putPlan({...p,status:'cancelling',cancelRequested:new Date().toISOString()});}
    else await this.repository.putPlan({...p,status:'cancelled',finished:new Date().toISOString(),cleanup:'no_active_worker'});
    return this.taskStatus(id);
  }
  async close(){this.closed=true;const entries=[...this.active.values()];for(const entry of entries)if(entry.phase!=='publishing')entry.controller.abort();await Promise.allSettled(entries.map(e=>e.done));}
  async #renameVersion(id,name){
    if(typeof name!=='string'||!name.trim())throw Error('名称不能为空');
    this.version(id);await this.repository.update(s=>{s.versions.find(v=>v.id===id).name=name.trim().slice(0,200);});
    return this.version(id);
  }
  async #importVersion(fileName,bytes,name=fileName){
    const requestId=randomUUID();let stage='validate_input',staged;
    const report=async(status,extra={})=>{
      try{return await this.repository.recordImport({id:requestId,status,stage,time:new Date().toISOString(),...extra});}
      catch{return false;}
    };
    await report('running');
    try{
      if(typeof fileName!=='string'||!fileName.toLowerCase().endsWith('.docx')||bytes.length>25*1024*1024||!bytes.length)
        throw Object.assign(Error('请选择非空、25MB以内的DOCX文件'),{code:'IMPORT_INPUT'});
      stage='save_snapshot';staged=await this.repository.stageVersion(bytes);await report('running',{versionId:staged.id});
      stage='inspect_docx';await report('running',{versionId:staged.id});
      const info=await this.worker({op:'inspect',target:staged.path});
      if(!fingerprint(info.sha256))throw Error('CONTRACT: 引擎未返回有效文件指纹');
      stage='commit_version';
      const version={id:staged.id,name:String(name).slice(0,200),fileName:basename(fileName),note:'本机不可变快照',sha256:info.sha256,parent:null,created:new Date().toISOString(),bytes:bytes.length,importRequestId:requestId};
      await this.repository.commitVersion(version);
      await report('completed',{versionId:version.id});return version;
    }catch(e){
      let cleanup='not_staged';
      if(staged){try{await this.repository.discardStaged(staged.id);cleanup='removed';}catch{cleanup='not_confirmed';}}
      if(stage==='inspect_docx'&&/File is not a zip file|There is no item named/.test(e.message)){e.message='文件无法作为完整 DOCX 读取，可能是旧版格式、加密或损坏。请保留原文件，用 Word 另存一份未加密的 .docx 副本。';e.code='IMPORT_DOCX_FORMAT';}
      if(stage==='inspect_docx'&&/EXISTING_REVISIONS/.test(e.message)){e.message='文件含已有修订，当前导入校验暂不接收。请保留原件，另存操作副本并先整理其中修订。';e.code='EXISTING_REVISIONS';}
      e.stage=stage;e.requestId=requestId;
      const code=e.code||'IMPORT_FAILED';
      await report('failed',{code,cleanup,versionId:staged?.id});throw e;
    }
  }

  async #generateDiff(from,to){
    if(from===to)throw Error('请选择不同版本');
    await this.readVersion(from);await this.readVersion(to);
    const r=await this.worker({op:'diff',base:this.path(from),revised:this.path(to),workspace:this.repository.tasks});
    if(typeof r.diff!=='string'||!Array.isArray(r.changes)||!Array.isArray(r.unsupported_blocks))throw Error('CONTRACT: Diff响应不完整');
    const d={id:randomUUID(),name:this.version(from).name+' → '+this.version(to).name,from,to,changeCount:r.changes.length,unsupportedCount:r.unsupported_blocks.length,created:new Date().toISOString(),workerPath:r.diff,sha256:await this.repository.fileHash(r.diff)};
    await this.repository.addDiff(d);return d;
  }
  async #preparePlan(diffId,targetId){
    const d=await this.repository.checkedDiff(diffId);await this.readVersion(targetId);
    const result=analysisResult(await this.worker({op:'analyze',diff:d.workerPath,target:this.path(targetId)}));
    if(result.target_sha256!==this.version(targetId).sha256)throw Error('STALE_TARGET: 目标版本变化，请重新导入');
    const plan={id:randomUUID(),diffId,targetId,diffSha256:d.sha256,targetSha256:result.target_sha256,status:'ready',created:new Date().toISOString(),analysis:result};
    await this.repository.putPlan(plan);const {proof,...visible}=result;return {...visible,planId:plan.id};
  }
  async #executePlan(request,entry){
    const {diffId,targetId,planId,adopt,targetSha256}=applyRequest(request);
    const d=await this.repository.checkedDiff(diffId),target=this.version(targetId),plan=this.repository.plan(planId);
    if(plan.diffId!==diffId||plan.targetId!==targetId||plan.targetSha256!==targetSha256||plan.diffSha256!==d.sha256)throw Error('STALE_PLAN: 预演与当前修改集/目标不一致');
    if(!['ready','failed','interrupted','cancelled','timed_out'].includes(plan.status))throw Error('PLAN_STATE: 该计划已执行或正在执行，请重新预演');
    if(adopt.some(id=>!plan.analysis.items.some(c=>c.id===id&&c.status==='可应用')))throw Error('INVALID_SELECTION: 选择不在可应用计划内');
    entry.accepted=true;
    const checkStopped=()=>{if(entry.controller.signal.aborted)throw Object.assign(Error('CANCELLED: 任务已取消'),{code:'CANCELLED'});};
    checkStopped();await this.readVersion(targetId);checkStopped();
    const running={...plan,status:'running',adopt:[...adopt],started:new Date().toISOString(),finished:undefined,error:undefined,cleanup:undefined,cancelRequested:undefined};await this.repository.putPlan(running);
    try{
      const response=await this.worker({op:'apply',diff:d.workerPath,target:this.path(targetId),adopt,workspace:this.repository.tasks,target_sha256:targetSha256,proof:plan.analysis.proof},{signal:entry.controller.signal,onProgress:event=>{entry.phase=event.phase;}});
      checkStopped();
      const r=verifiedResult(response,adopt);
      if(r.target_sha256!==targetSha256)throw Error('CONTRACT: 结果目标与执行计划不一致');
      const id=randomUUID(),fileName=target.fileName.replace(/\.docx$/i,'')+'_Cherry-pick.docx';
      const version={id,name:target.name+' · Cherry-pick结果',fileName,sha256:r.output_sha256,note:'真实Word验证 · 部分范围',parent:targetId};
      const record={id:randomUUID(),planId,diff:d.id,diffName:d.name,target:targetId,targetName:target.name,result:id,resultName:version.name,fileName,items:r.items.filter(c=>adopt.includes(c.id)).map(c=>c.location||c.before.slice(0,50)),outcomes:r.items.map(c=>({id:c.id,section:c.location||'段落 '+(c.base_index+1),target:c.target_text,result:adopt.includes(c.id)?(c.result_text??c.after):c.target_text,explanation:adopt.includes(c.id)?'已应用并验证':c.status==='可应用'?'未选择，保留目标':c.status==='已包含'?'已包含，无需重复应用':c.status+'，未应用'})),unsupportedBlocks:r.unsupported_blocks,coverage:r.coverage,time:new Date().toISOString(),status:'verified_partial_scope',wordVersion:r.word_version,acceptedRevisions:r.accepted_revision_count,rejectedRevisions:r.rejected_revision_count,adopt};
      entry.phase='publishing';
      await this.repository.publish(version,record,r.output,running);return record;
    }catch(e){throw e;}
  }
}
