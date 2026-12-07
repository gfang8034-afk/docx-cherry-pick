// Check task control through the running isolated DSH host, using a Word comparison for the preview.
import assert from 'node:assert/strict';
import {mkdir,writeFile} from 'node:fs/promises';
const origin='http://127.0.0.1:3091';
const html=await (await fetch(origin)).text();
const config=JSON.parse(html.match(/window\.__WORD_CHERRY_PICK__=([^;]+);/)[1]);
const headers={'X-Word-Token':config.token};
async function api(path,body){
  const response=await fetch(origin+config.base+path,{headers:{...headers,'Content-Type':'application/json'},...(body?{method:'POST',body:JSON.stringify(body)}:{})});
  const result=await response.json();assert.equal(response.status,200,result.error);return result;
}
const state=await api('state');
const history=state.history.find(h=>state.diffs.some(d=>d.id===h.diff));
assert.ok(history,'Run the fictional Word example first');
const preview=await api('analyze',{diffId:history.diff,targetId:history.target});
assert.equal((await api('tasks/'+preview.planId)).status,'ready');
assert.equal((await api('cancel',{planId:preview.planId})).status,'cancelled');
assert.equal((await api('tasks/'+preview.planId)).status,'cancelled');
assert.ok((await api('tasks')).some(p=>p.id===preview.planId&&p.status==='cancelled'));
assert.equal((await fetch(origin+config.base+'tasks')).status,403);
const result={host:origin,planId:preview.planId,status:'cancelled',queryPassed:true,tokenRequired:true};
await mkdir('tmp/plugin-smoke',{recursive:true});await writeFile('tmp/plugin-smoke/task-api.json',JSON.stringify(result,null,2));
console.log(JSON.stringify(result,null,2));
