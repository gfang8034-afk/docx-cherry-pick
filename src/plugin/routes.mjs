import {readFile} from 'node:fs/promises';
import {randomBytes} from 'node:crypto';

const PREFIX='/word-cherry-pick/';
export function installRoutes(server,workspace){
  const token=randomBytes(32).toString('hex');
  const json=(res,status,value)=>{res.writeHead(status,{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'});res.end(JSON.stringify(value));};
  const disposer=server.register({kind:'prefix',path:PREFIX.slice(0,-1),handler:async(req,res)=>{
    const peer=req.socket.remoteAddress;
    const authority=req.headers.host;
    const expected=new Set(['127.0.0.1:'+server.port,'localhost:'+server.port]);
    // Desktop's dsh-app protocol forwards backend routes, but serves its own
    // static index. A same-origin, custom-header handshake avoids HTML injection.
    const local=['127.0.0.1','::1','::ffff:127.0.0.1'].includes(peer)&&expected.has(authority)&&
      (!req.headers.origin||req.headers.origin==='http://'+authority)&&req.headers['sec-fetch-site']!=='cross-site';
    if(!local)return json(res,403,{error:'Local access denied'});
    const route=new URL(req.url,'http://localhost').pathname.slice(PREFIX.length);
    if(route==='assets/cherry-mascot.png'&&req.method==='GET'){
      const bytes=await readFile(new URL('../ui/assets/cherry-mascot.png',import.meta.url));
      res.writeHead(200,{'Content-Type':'image/png','Cache-Control':'no-cache','X-Content-Type-Options':'nosniff'});return res.end(bytes);
    }
    if(route==='bootstrap'&&req.method==='GET'){
      if(req.headers['x-word-bootstrap']!=='1')return json(res,403,{error:'Local access denied'});
      return json(res,200,{base:PREFIX,token});
    }
    if(req.headers['x-word-token']!==token)return json(res,403,{error:'Local access denied'});
    try{
      if(req.method==='GET'&&route==='state')return json(res,200,workspace.snapshot());
      if(req.method==='GET'&&route==='tasks')return json(res,200,workspace.tasks());
      if(req.method==='GET'&&route.startsWith('tasks/'))return json(res,200,workspace.taskStatus(decodeURIComponent(route.slice(6))));
      if(req.method==='GET'&&route.startsWith('download/')){
        const id=route.slice('download/'.length),record=workspace.state.history.find(r=>r.id===id);
        if(!record||record.status!=='verified_partial_scope')return json(res,404,{error:'结果不存在或尚未验证'});
        const bytes=await workspace.readVersion(record.result);
        res.writeHead(200,{'Content-Type':'application/vnd.openxmlformats-officedocument.wordprocessingml.document','Content-Disposition':"attachment; filename*=UTF-8''"+encodeURIComponent(record.fileName),'Content-Length':bytes.length,'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'});return res.end(bytes);
      }
      if(req.method!=='POST')return json(res,405,{error:'Method not allowed'});
      let length=0,chunks=[];
      for await(const chunk of req){length+=chunk.length;if(length>35*1024*1024)throw Error('文件超过大小限制');chunks.push(chunk);}
      const body=JSON.parse(Buffer.concat(chunks).toString('utf8'));
      const result=await (async()=>{
        if(route==='import')return workspace.importBytes(body.fileName,Buffer.from(body.base64||'','base64'));
        if(route==='diff')return workspace.createDiff(body.from,body.to);
        if(route==='analyze')return workspace.analyze(body.diffId,body.targetId);
        if(route==='apply')return workspace.apply(body);
        if(route==='cancel')return workspace.cancel(body.planId);
        if(route==='rename')return workspace.rename(body.id,body.name);
        throw Error('Unknown operation');
      })();
      json(res,200,result);
    }catch(e){json(res,400,{error:e.message,code:e.code||'REQUEST_FAILED',stage:e.stage,requestId:e.requestId});}
  }});
  const untap=server.tapIndex?.(html=>html.replace('</head>','<script>window.__WORD_CHERRY_PICK__='+JSON.stringify({base:PREFIX,token})+';</script></head>'));
  return ()=>{untap?.();disposer();};
}
