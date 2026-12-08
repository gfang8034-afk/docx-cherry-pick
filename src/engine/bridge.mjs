import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {mkdir,mkdtemp,writeFile,unlink,rmdir} from 'node:fs/promises';
import {join,dirname,resolve} from 'node:path';
import {tmpdir} from 'node:os';

function taskError(code,message,extra={}){return Object.assign(new Error(code+': '+message),{code,...extra});}
// One supervised JSON-lines worker. Stop requests never accept a late successful response.
export async function wordTask(request,{python=process.env.WORD_PYTHON||'python',signal,onProgress,timeoutMs=Number(process.env.WORD_TASK_TIMEOUT_MS)||120000,graceMs=3000,workerScript=fileURLToPath(new URL('./word_worker.py',import.meta.url))}={}){
  if(signal?.aborted)throw taskError('CANCELLED','任务在启动前已取消');
  if(!Number.isFinite(timeoutMs)||timeoutMs<1||!Number.isFinite(graceMs)||graceMs<0)throw taskError('CONFIG','超时配置无效');
  const parent=resolve(request.workspace||dirname(request.target||request.base||join(tmpdir(),'request')));
  await mkdir(parent,{recursive:true});const controlDir=await mkdtemp(join(parent,'worker-control-')),cancelFile=join(controlDir,'cancel');
  let cancelWrite;
  try{return await new Promise((resolveTask,rejectTask)=>{
    const child=spawn(python,[workerScript],{windowsHide:true,stdio:['pipe','pipe','pipe'],env:{...process.env,PYTHONIOENCODING:'utf-8'}});
    let buffer='',errors='',response,spawnError,stopped,forceTimer,bytes=0,wordStarting=false,wordOwned=false,wordReleased=false;
    child.stdout.setEncoding('utf8');child.stderr.setEncoding('utf8');
    const stop=code=>{
      if(stopped)return;stopped=code;
      cancelWrite=writeFile(cancelFile,code).catch(()=>{});
      forceTimer=setTimeout(()=>child.kill(),graceMs);
    };
    const abort=()=>stop('CANCELLED');signal?.addEventListener('abort',abort,{once:true});
    const deadline=setTimeout(()=>stop('TIMEOUT'),timeoutMs);
    function line(text){
      if(!text.trim())return;
      let value;try{value=JSON.parse(text);}catch{stop('PROTOCOL_ERROR');return;}
      if(value.event==='progress'){
        if(value.phase==='word_starting')wordStarting=true;
        if(value.phase==='word_owned')wordOwned=true;
        if(value.phase==='word_released')wordReleased=true;
        try{onProgress?.(value);}catch{stop('PROGRESS_ERROR');}
      }else response=value;
    }
    child.stdout.on('data',chunk=>{bytes+=Buffer.byteLength(chunk);if(bytes>16*1024*1024){stop('OUTPUT_LIMIT');return;}buffer+=chunk;let i;while((i=buffer.indexOf('\n'))>=0){line(buffer.slice(0,i));buffer=buffer.slice(i+1);}});
    child.stderr.on('data',chunk=>errors=(errors+chunk).slice(-4000));
    child.on('error',error=>{spawnError=error;});child.stdin.on('error',()=>{});
    child.on('close',code=>{
      if(buffer)line(buffer);
      clearTimeout(deadline);clearTimeout(forceTimer);signal?.removeEventListener('abort',abort);
      const cleanup=wordReleased?'released':wordOwned?'owned_job_closed':wordStarting?'unconfirmed_startup':'no_word_started';
      if(stopped)return rejectTask(taskError(stopped,stopped==='TIMEOUT'?'本机处理超时，未发布结果':'任务已停止，未发布结果',{cleanup}));
      if(spawnError)return rejectTask(taskError('ENGINE_START','无法启动本机 Python，请检查 DSH 的 PATH 或 WORD_PYTHON 配置。',{cleanup}));
      const missing=errors.match(/No module named ['"]([^'"]+)/);
      if((code!==0||!response?.ok)&&missing)return rejectTask(taskError('DEPENDENCY_MISSING','DSH 使用的 Python 缺少依赖 '+missing[1]+'，请在该 Python 中安装插件依赖。',{cleanup}));
      if(code!==0||!response?.ok)return rejectTask(taskError(response?.code||'ENGINE_FAILED',response?.error||errors||'工作进程异常退出',{cleanup}));
      resolveTask(response.result);
    });
    child.stdin.end(JSON.stringify({...request,control:{cancelFile,parentPid:process.pid,progress:true}}));
    if(signal?.aborted)abort();
  });}finally{await cancelWrite;await unlink(cancelFile).catch(()=>{});await rmdir(controlDir).catch(()=>{});}
}
