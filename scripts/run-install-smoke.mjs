// Real DSH installation lifecycle. Never links the source checkout or edits user Profiles.
import assert from 'node:assert/strict';
import {spawn,execFile} from 'node:child_process';
import {promisify} from 'node:util';
import {mkdir,mkdtemp,readFile,writeFile,realpath,access} from 'node:fs/promises';
import {join,resolve,dirname} from 'node:path';
import {createServer} from 'node:net';
import {createHash} from 'node:crypto';
import {setTimeout as delay} from 'node:timers/promises';

const exec=promisify(execFile),root=resolve(import.meta.dirname,'..');
const cli=process.env.DSH_CLI||join(process.env.USERPROFILE,'.dsh/profiles/node_modules/@deepseek-ai/dsh/lib/bin.js');
const npmCli=process.env.NPM_CLI||join(dirname(process.execPath),'node_modules/npm/bin/npm-cli.js');
const parent=join(root,'tmp/install-smoke');await mkdir(parent,{recursive:true});
const run=await mkdtemp(join(parent,'run-')),home=join(run,'home'),profile=join(home,'profiles/web');
const manifest=JSON.parse(await readFile(join(root,'package.json'),'utf8')),name=manifest.name;
const source=process.env.WORD_INSTALL_SPEC; // Optional immutable Git spec for a second acceptance run.
const env={...process.env,DSH_HOME:home,DSH_TELEMETRY_DISABLED:'1',NO_UPDATE_NOTIFIER:'1'};
delete env.WORD_CHERRY_PICK_HOME;delete env.WORD_CHERRY_PICK_SEED_EXAMPLE;
if(process.env.DSH_INSTALL_PROXY){env.HTTP_PROXY=env.HTTPS_PROXY=process.env.DSH_INSTALL_PROXY;env.GIT_CONFIG_COUNT='1';env.GIT_CONFIG_KEY_0='http.proxy';env.GIT_CONFIG_VALUE_0=process.env.DSH_INSTALL_PROXY;}
const evidence={dshVersion:JSON.parse(await readFile(join(dirname(cli),'../package.json'),'utf8')).version,source:source||'local tarball',checks:{}};
const log=[];
async function command(args){
  log.push(args);
  try{return await exec(process.execPath,[cli,...args],{cwd:root,env,windowsHide:true,timeout:180000,maxBuffer:8*1024*1024});}
  finally{await writeFile(join(run,'commands.json'),JSON.stringify(log,null,2));}
}
async function profileManifest(){return JSON.parse(await readFile(join(profile,'package.json'),'utf8'));}
async function freePort(){const server=createServer();await new Promise(r=>server.listen(0,'127.0.0.1',r));const port=server.address().port;await new Promise(r=>server.close(r));return port;}
let host;
async function start(extra={},expectPlugin=true){
  const port=await freePort(),origin='http://127.0.0.1:'+port;
  host=spawn(process.execPath,[cli,'--profile','web','--port',String(port),...(!evidence.dshVersion.startsWith('0.1.')?['--no-open']:[])],{cwd:root,env:{...env,...extra},windowsHide:true,stdio:['ignore','pipe','pipe']});
  let logs='';host.stdout.on('data',c=>logs+=c);host.stderr.on('data',c=>logs+=c);
  host.finished=new Promise(resolve=>host.once('close',resolve));
  host.logs=()=>logs;
  for(let i=0;i<240;i++){
    if(host.exitCode!==null)throw Error('DSH exited before ready: '+logs);
    try{
      const launch=logs.match(/dsh web: (http[^\s]+)/)?.[1];
      let headers={};
      if(launch){
        const bootstrap=await fetch(launch,{redirect:'manual',signal:AbortSignal.timeout(1000)});
        const cookies=bootstrap.headers.getSetCookie().map(v=>v.split(';')[0]);
        if(cookies.length)headers.Cookie=cookies.join('; ');
      }
      const response=await fetch(origin,{headers,signal:AbortSignal.timeout(1000)}),html=await response.text();
      if(response.ok){const match=html.match(/window\.__WORD_CHERRY_PICK__=([^;]+);/);if(expectPlugin?match:logs.includes('dsh web:'))return {origin,headers,clientUrl:(()=>{const m=html.match(/(?:globalThis|window)\["__DSH_BOOT__"\]\s*=\s*(\{.*?\})\s*;?\s*<\/script>/s);return m?JSON.parse(m[1]).entries?.find(e=>e.id===name)?.url:undefined;})(),config:match?JSON.parse(match[1]):null};}

    }catch{}
    await delay(250);
  }
  throw Error('DSH did not become ready: '+logs.replace(/\?token=[^\s]+/g,'?token=[redacted]'));
}
async function stop(){if(!host)return;const owned=host;host=null;owned.kill();await owned.finished;await writeFile(join(run,'host-'+Date.now()+'.log'),owned.logs());}
async function api(session,path,body){
  assert.ok(session.config,'Plugin boot parameters missing');
  const response=await fetch(session.origin+session.config.base+path,{headers:{...session.headers,'X-Word-Token':session.config.token,'Content-Type':'application/json'},...(body?{method:'POST',body:JSON.stringify(body)}:{})});
  if(path.startsWith('download/')){assert.equal(response.status,200);return Buffer.from(await response.arrayBuffer());}
  const value=await response.json();assert.equal(response.status,200,value.error);return value;
}
try{
  const packed=JSON.parse((await exec(process.execPath,[npmCli,'pack','--json','--pack-destination',run],{cwd:root,env,windowsHide:true})).stdout)[0];
  const spec=source||join(run,packed.filename);
  await command(['plugin','--profile','web','add',spec]);
  assert.ok((await profileManifest()).dsh.profile.bundles.includes(name));evidence.checks.addedBundle=true;
  const installed=await realpath(join(profile,'node_modules',name));assert.notEqual(installed,root);evidence.checks.installedCopy=true;
  const dump=await command(['--profile','web','--dump-config']);assert.ok(dump.stdout.includes('# == '+name));evidence.checks.configLayer=true;
  // No Python and no seeding: installing the UI must not require engine startup.
  let session=await start({WORD_PYTHON:join(run,'missing-python.exe')});
  assert.equal((await api(session,'state')).versions.length,0);evidence.checks.startsWithoutPython=true;await stop();
  session=await start({WORD_CHERRY_PICK_SEED_EXAMPLE:'1'});
  const clientResponse=await fetch(new URL(session.clientUrl||'/plugins/'+name+'/client.js',session.origin+'/'),{headers:session.headers});assert.equal(clientResponse.status,200);
  const servedClient=await clientResponse.text(),installedClient=(await readFile(join(installed,'src/ui/client.js'),'utf8')).trimEnd();
  assert.ok(servedClient.startsWith(installedClient),'Installed client payload differs');
  assert.match(servedClient.slice(installedClient.length),/^(?:\s|;|\/\/[^\r\n]*(?:\r?\n|$))*$/,'Unexpected host trailer');
  evidence.checks.installedClientServed=true;
  let state=await api(session,'state');assert.equal(state.versions.length,3);assert.equal(state.diffs.length,1);
  const target=state.versions.find(v=>v.fileName.startsWith('H_'));
  const analysis=await api(session,'analyze',{diffId:state.diffs[0].id,targetId:target.id});
  const adopt=analysis.items.filter(c=>c.status==='可应用'&&(c.before.includes('副本三份')||c.before.includes('记录间隔可设为10秒'))).map(c=>c.id);assert.equal(adopt.length,2);
  const result=await api(session,'apply',{diffId:state.diffs[0].id,targetId:target.id,planId:analysis.planId,targetSha256:analysis.target_sha256,adopt});
  const bytes=await api(session,'download/'+result.id),sha='sha256:'+createHash('sha256').update(bytes).digest('hex');
  state=await api(session,'state');assert.equal(state.versions.find(v=>v.id===result.result).sha256,sha);
  // Word rewrites package metadata on save. Check the downloaded content independently.
  assert.equal(result.acceptedRevisions,4);
  assert.equal(result.rejectedRevisions,analysis.revision_count-4);
  assert.ok(!('proof' in analysis));
  const download=join(run,'download.docx');await writeFile(download,bytes);
  await exec(process.env.WORD_PYTHON||'python',['-X','utf8','scripts/check_skill_result.py',download],{cwd:root,windowsHide:true});
  evidence.checks.wordApplyAndDownload=true;evidence.outputSha256=sha;await stop();
  const data=join(profile,'data/docx-cherry-pick'),store=join(data,'store.json');await access(store);
  try{await access(join(installed,'tmp/word-app/store.json'));throw Error('Data leaked into installed package');}catch(error){if(error.code!=='ENOENT')throw error;}
  evidence.checks.profileData=true;
  await command(['plugin','--profile','web','remove',name]);assert.ok(!(await profileManifest()).dsh.profile.bundles.includes(name));
  session=await start({},false);assert.equal(session.config,null);await stop();await access(store);evidence.checks.removedAndDataRetained=true;
  await command(['plugin','--profile','web','add',spec]);session=await start();
  state=await api(session,'state');assert.equal(state.history.length,1);assert.equal(state.history[0].id,result.id);
  assert.equal(createHash('sha256').update(await api(session,'download/'+result.id)).digest('hex'),sha.slice(7));
  evidence.checks.reinstallRestoresHistory=true;await stop();
  await command(['plugin','--profile','web','remove',name]);evidence.checks.finalRemoval=true;
  evidence.profile=profile;evidence.data=data;evidence.status='passed';
  await writeFile(join(run,'result.json'),JSON.stringify(evidence,null,2));await writeFile(join(parent,'latest.json'),JSON.stringify({run,...evidence},null,2));
  console.log(JSON.stringify(evidence,null,2));
}catch(error){evidence.status='failed';evidence.error=error.message;await writeFile(join(run,'result.json'),JSON.stringify(evidence,null,2));throw error;}
finally{await stop();}
