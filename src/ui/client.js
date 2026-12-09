window.__ModuleLoader__.load({
  id: 'dsh-word-cherry-pick-demo',
  factory(require) {
    const React = require('react');
    const h = React.createElement;
    const css = `
    .wcp-trigger{border:1px solid #cdd5e1;border-radius:9px;background:transparent;color:inherit;padding:8px;cursor:pointer}
    .wcp{position:fixed;inset:24px;z-index:9999;background:#f5f7fa;color:#172339;border:1px solid #d8e0e9;border-radius:16px;box-shadow:0 20px 100px #0005;display:flex;overflow:hidden;font:14px/1.6 system-ui,'Microsoft YaHei',sans-serif;text-align:left}
    .wcp *{box-sizing:border-box}.wcp aside{width:205px;background:#13243b;color:#d7e4f2;padding:28px 20px;flex-shrink:0}.wcp .brand{font-size:20px;font-weight:700;color:white;line-height:1.3;margin-bottom:8px}.wcp .tag{font-size:11px;letter-spacing:1px;opacity:.65;margin-bottom:35px}.wcp nav button{display:block;width:100%;text-align:left;border:0;background:none;color:#b9cada;padding:12px;border-radius:8px;margin:5px 0;cursor:pointer}.wcp nav button.active{background:#294564;color:white}.wcp main{padding:24px 30px;flex:1;overflow:auto;min-width:0}.wcp header{display:flex;justify-content:space-between;gap:20px;align-items:center;margin-bottom:18px}.wcp h1{font-size:24px;margin:0}.wcp h2{font-size:17px;margin:0 0 8px}.wcp p{margin:5px 0 16px;color:#5c6d83}.wcp button,.wcp select,.wcp input{font:inherit}.wcp button{cursor:pointer}.wcp .btn{background:#fff;border:1px solid #cdd7e3;border-radius:8px;padding:8px 14px;color:#23384e}.wcp .primary{background:#216958;border-color:#216958;color:white}.wcp button:disabled{opacity:.45;cursor:not-allowed}.wcp .notice{padding:10px 14px;background:#fff4d9;border:1px solid #eed99d;border-radius:8px;font-size:12px;margin-bottom:22px;color:#795f25}.wcp .card{border:1px solid #dce3eb;background:white;border-radius:12px;padding:20px;margin-bottom:14px}.wcp .row{display:flex;gap:12px;align-items:center;flex-wrap:wrap}.wcp .grow{flex:1}.wcp .muted{font-size:12px;color:#738298}.wcp select,.wcp input[type=text]{border:1px solid #cdd7e3;border-radius:7px;padding:8px;background:white;color:#172339;max-width:100%}.wcp label{display:flex;gap:8px;align-items:center}.wcp .grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}.wcp .pane{background:#f4f7fa;border-radius:8px;padding:12px;overflow-wrap:anywhere}.wcp .pill{display:inline-block;border-radius:20px;padding:2px 10px;background:#e6f2ed;color:#22624e;font-size:12px}.wcp .conflict{background:#fff0dc;color:#92581d}.wcp .summary{position:sticky;bottom:-24px;background:#f5f7fa;border-top:1px solid #dce3eb;padding:16px 0;margin-top:20px}.wcp .empty{padding:45px 20px;text-align:center;background:white;border:1px dashed #ccd5df;border-radius:12px}.wcp .toast{padding:10px;background:#e5f1ec;color:#216958;border-radius:8px;margin:12px 0}.wcp small{color:#738298}.wcp .danger{color:#a34141}.wcp .section{font-weight:600}.wcp .close{font-size:20px;padding:2px 12px}.wcp footer{font-size:11px;color:#8aa3bf;margin-top:40px}@media(max-width:850px){.wcp{inset:8px}.wcp aside{width:145px;padding:20px 10px}.wcp main{padding:18px}.wcp .grid{grid-template-columns:1fr}}
    `;
    const flowCss = "\n    .wcp.workbench aside{display:none}.wcp.workbench main{padding:24px 30px}.wcp .pick-intro{margin:28px 0}.wcp .pick-intro h2{font-size:25px}.wcp .setup{display:grid;grid-template-columns:1fr 1fr;gap:28px;border-top:1px solid #dce3eb;border-bottom:1px solid #dce3eb;padding:24px 0}.wcp .setup label{display:block;font-weight:600;margin-bottom:8px}.wcp .setup select{width:100%;margin-bottom:8px}.wcp .text-link{background:none;border:0;padding:8px 0;color:#216958;text-decoration:underline}.wcp .preview-entry{text-align:center;padding:42px 0}.wcp .preview-entry .primary{padding:12px 30px}.wcp .review-receipt{padding:28px 0}.wcp .review-receipt h2{margin-top:12px}.wcp .preview-context{border-left:3px solid #216958;padding:12px 16px;margin-bottom:20px;background:#edf4f0}.wcp .preview-table table{width:100%;border-collapse:collapse;table-layout:fixed;background:white}.wcp .preview-table th{text-align:left;background:#23384e;color:white;padding:10px 14px}.wcp .preview-table th:first-child{width:23%}.wcp .preview-table td{vertical-align:top;padding:16px 14px;border-bottom:1px solid #dce3eb;overflow-wrap:anywhere}.wcp .preview-table .sec{font-weight:600;background:#f0f4f8}.wcp .diff-before,.wcp .diff-after{padding:7px 10px;margin-top:8px;border-radius:3px}.wcp .diff-before{background:#fef2f2}.wcp .diff-after{background:#f0fdf4}.wcp del{background:#fecaca;color:#991b1b}.wcp ins{background:#bbf7d0;color:#166534;text-decoration:none}.wcp .target-line{margin-top:10px}.wcp .why{font-size:12px;color:#64748b;margin-top:4px}.wcp .result-line{color:#216958;margin-top:6px}.wcp button:focus-visible,.wcp select:focus-visible,.wcp input:focus-visible{outline:3px solid #88b5e4;outline-offset:2px}@media(max-width:800px){.wcp .setup{grid-template-columns:1fr;gap:18px}.wcp.workbench main{padding:18px}.wcp .preview-table th:first-child{width:27%}.wcp .preview-table td{padding:12px 8px}.wcp .pick-intro h2{font-size:22px}}\n";
    const friendlyCss = `
    .wcp{background:#fcfaf6;border-color:#e7e2d8;border-radius:24px;color:#303b38}.wcp main{background:radial-gradient(ellipse at top right,#eaf4ed55,transparent 55%)}.wcp .btn{border-radius:14px;padding:10px 18px;transition:transform .15s,box-shadow .15s}.wcp .btn:not(:disabled):hover{transform:translateY(-1px);box-shadow:0 4px 12px #254c3518}.wcp .primary{background:#346d59;border-color:#346d59}.wcp .card{border-color:#e7e5dd;border-radius:20px;box-shadow:0 3px 14px #35473605}.wcp .pick-intro{display:flex;align-items:center;gap:26px;padding:24px 28px;background:#eef5ed;border:1px solid #dde9dc;border-radius:24px}.wcp .pick-intro h2{font-size:27px;color:#294e3d}.wcp .pick-intro p{margin-bottom:0;max-width:570px}.wcp .eyebrow{font-size:11px;letter-spacing:2px;font-weight:700;color:#65806e;margin-bottom:8px}.wcp .setup{border:0;gap:18px;padding:0}.wcp .setup>div{background:#fff;border:1px solid #e5e5dc;border-radius:20px;padding:24px}.wcp .setup label{font-size:16px}.wcp select{border-radius:12px;padding:12px;border-color:#d9e1d9}.wcp .preview-entry{padding:28px 0}.wcp .preview-entry .primary{font-size:16px;min-width:220px}.wcp .preview-entry p{font-size:13px}.wcp .notice{background:#fff8e7;border-color:#eee3c5}.wcp .toast{display:flex;align-items:center;gap:16px;padding:14px 20px;background:#eef5ed;border:1px solid #dce9dd;border-radius:18px}.wcp .buddy{flex-shrink:0;width:112px;height:112px}.wcp .buddy.compact{width:60px;height:60px}.wcp .buddy svg{width:100%;height:100%;overflow:visible}.wcp .buddy.working svg{animation:wcp-bob 2s ease-in-out infinite}.wcp .result-greeting{display:flex;align-items:center;gap:20px;margin-bottom:16px}.wcp .local-note{font-size:12px;color:#6d7f70;margin-top:12px}.wcp .step-number{display:inline-grid;place-items:center;width:25px;height:25px;background:#eaf2e9;border-radius:8px;color:#467557;font-size:12px;margin-right:8px}.wcp .empty-friendly{display:flex;align-items:center;justify-content:center;gap:22px;text-align:left;background:#fffdf8}.wcp .empty-friendly p{margin:4px 0 12px}.wcp.preview-mode main{background:white}@keyframes wcp-bob{0%,100%{transform:translateY(0) rotate(-2deg)}50%{transform:translateY(-5px) rotate(2deg)}}@media(prefers-reduced-motion:reduce){.wcp .buddy.working svg{animation:none}.wcp .btn{transition:none}}@media(max-width:600px){.wcp .pick-intro{padding:18px;gap:14px}.wcp .pick-intro h2{font-size:21px}.wcp .buddy{width:76px;height:76px}.wcp .setup>div{padding:18px}.wcp .result-greeting{align-items:flex-start}}
    `;
    function Buddy({working=false,compact=false,done=false}={}){
      return h('div',{className:'buddy'+(working?' working':'')+(compact?' compact':''),'aria-hidden':true},
        h('svg',{viewBox:'0 0 120 120',fill:'none'},
          h('ellipse',{cx:60,cy:108,rx:35,ry:5,fill:'#dce6d8'}),
          h('path',{d:'M28 69C18 60 13 66 18 77L29 85M92 69C102 60 107 66 102 77L91 85',fill:'#a8cdb0',stroke:'#477458',strokeWidth:2.5}),
          h('rect',{x:27,y:25,width:66,height:76,rx:24,fill:'#bcd9ba',stroke:'#477458',strokeWidth:2.5}),
          h('path',{d:'M59 25C54 12 67 9 73 12C73 21 67 25 59 25',fill:'#77ac7d',stroke:'#477458',strokeWidth:2}),
          h('circle',{cx:45,cy:52,r:3,fill:'#354e3c'}),h('circle',{cx:75,cy:52,r:3,fill:'#354e3c'}),
          h('ellipse',{cx:38,cy:61,rx:6,ry:3,fill:'#e7ada1'}),h('ellipse',{cx:82,cy:61,rx:6,ry:3,fill:'#e7ada1'}),
          h('path',{d:'M55 60Q60 66 65 60',stroke:'#354e3c',strokeWidth:2,strokeLinecap:'round'}),
          h('rect',{x:39,y:72,width:43,height:30,rx:5,fill:'#fffcf0',stroke:'#728b70',strokeWidth:2}),
          h('path',{d:done?'M49 86L56 92L72 80':'M48 81H72M48 88H65M48 95H68',stroke:done?'#397452':'#b2bba6',strokeWidth:done?3:2,strokeLinecap:'round',strokeLinejoin:'round'})));
    }
    // BEGIN EMBEDDED PREVIEW TEMPLATE
    const previewTemplate = "<!doctype html><html lang=\"zh\"><head><meta charset=\"utf-8\"><title>@@TITLE@@</title>\r\n<style>\r\nbody{font-family:\"Microsoft YaHei\",sans-serif;margin:0;background:#f5f5f5}\r\n.head{position:sticky;top:0;background:#0f172a;color:#fff;padding:12px 16px;z-index:20}\r\n.head h1{font-size:15px;margin:0 0 6px} .head .s{font-size:12.5px;color:#cbd5e1;margin-bottom:6px}\r\ntable{border-collapse:collapse;width:100%;font-size:12.5px;background:#fff;table-layout:fixed}\r\nth{position:sticky;top:88px;background:#374151;color:#fff;padding:7px 8px;text-align:left;z-index:10}\r\ntd{padding:8px;vertical-align:top;border-bottom:1px solid #e5e7eb;word-break:break-word}\r\ntd.sec{width:15%;font-weight:600;color:#334155;font-size:12px} td.det{width:85%}\r\n.cnt{font-size:10px;color:#94a3b8;font-weight:400}\r\n.ch{margin:5px 0;padding:6px 8px;background:#fafafa;border-left:3px solid #e5e7eb;border-radius:3px}\r\n.tag{font-size:11px;font-weight:700;padding:1px 6px;border-radius:3px;margin-right:6px}\r\n.tag.改ref{background:#fee2e2;color:#b91c1c} .tag.采用B{background:#dcfce7;color:#15803d}\r\n.tag.保留H{background:#fef3c7;color:#b45309} .tag.忽略{background:#f1f5f9;color:#64748b}\r\n.pos-var{color:#4338ca;font-weight:600;font-size:11px} .pos-txt{color:#334155;font-size:11px} .pos-oth{color:#94a3b8;font-size:11px}\r\n.diff{margin-top:4px} .diff .a{background:#fef2f2;padding:3px 6px;border-radius:3px;line-height:1.6}\r\n.diff .b{background:#f0fdf4;padding:3px 6px;border-radius:3px;line-height:1.6}\r\n.why{font-size:11px;color:#94a3b8;margin-top:3px}\r\n.del{background:#fecaca;color:#991b1b;text-decoration:line-through} .ins{background:#bbf7d0;color:#166534}\r\n.cat{border:1px solid #334155;background:#1e293b;color:#cbd5e1;border-radius:14px;padding:3px 10px;margin:3px 5px 0 0;cursor:pointer;font-size:12px}\r\n.cat b{margin-left:4px;color:#fff} .cat.on{background:#2563eb;border-color:#2563eb;color:#fff}\r\n.choice{display:inline-flex;align-items:center;gap:6px;cursor:pointer;font-weight:600;color:#166534}.choice input{width:18px;height:18px;cursor:pointer}.target-current{margin-top:6px;padding:5px 6px;background:#eff6ff;color:#1e3a5f} small{color:#64748b}\r\n</style></head><body>\r\n<div class=\"head\"><h1>@@TITLE@@</h1>\r\n<div class=\"s\">@@SUBTITLE@@</div>\r\n<div class=\"s\">@@FILTERS@@</div></div>\r\n<table><tr><th style=\"width:20%\">章节</th><th>改动（红删绿增）＋ 位置 ＋ 理由</th></tr>@@ROWS@@</table>\r\n@@SCRIPT@@</body></html>";
    // END EMBEDDED PREVIEW TEMPLATE
    const frameCss = '.wcp.preview-mode main{padding:0;overflow:hidden;display:flex;flex-direction:column}.wcp.preview-mode main>header,.wcp.preview-mode main>.notice:not([role="alert"]){display:none}.wcp .html-preview{display:flex;flex-direction:column;flex:1;min-height:0}.wcp .html-preview iframe{flex:1;min-height:0;width:100%;border:0;background:#f5f5f5}.wcp .html-preview .report-footer{display:flex;gap:12px;align-items:center;padding:10px 16px;border-top:1px solid #dce3eb;background:white;font-size:12px}.wcp .html-preview .report-footer small{display:block}';
    const escapeHtml=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    function reportHtml(changes,decisions,context=""){
      const kind=c=>c.status==='已包含'?'保留H':['不支持','无法定位'].includes(c.status)?'未定位':decisions[c.id]==='adopt'?'采用B':c.status==='冲突'?'保留H':'忽略';
      const names={'采用B':'应用此修改','保留H':'保留目标内容','忽略':'跳过此修改','未定位':'暂不能应用'};
      function inline(a,b){
        let first=0,last=0;
        while(first<a.length&&first<b.length&&a[first]===b[first])first++;
        while(last<a.length-first&&last<b.length-first&&a[a.length-last-1]===b[b.length-last-1])last++;
        const mark=(text,cls)=>escapeHtml(text.slice(0,first))+'<span class="'+cls+'">'+escapeHtml(text.slice(first,text.length-last))+'</span>'+escapeHtml(text.slice(text.length-last));
        return [mark(a,'del'),mark(b,'ins')];
      }
      const groups=[];
      for(const c of changes){
        const sec=c.chapter||'改动明细';
        if(!groups.length||groups[groups.length-1].sec!==sec)groups.push({sec,items:[]});
        groups[groups.length-1].items.push(c);
      }
      const rows=groups.map(g=>'<tr><td class="sec">'+escapeHtml(g.sec)+'<div class="cnt">'+g.items.length+'处</div></td><td class="det">'+g.items.map(c=>{
        const k=kind(c),editable=c.status==='可应用',[a,b]=inline(c.before,c.after);
        const why=(c.reason||c.status)+(c.status==='可应用'&&c.result_text&&c.target_text!==c.before?'；保留目标独立加工，应用后：'+c.result_text:'')+(c.status==='冲突'?(c.target?'；目标当前：'+c.target:'')+'。本轮保留目标。':'');
        return '<div class="ch" data-kind="'+k+'">'+(editable?'<label class="choice"><input type="checkbox" data-id="'+escapeHtml(c.id)+'" '+(decisions[c.id]==='adopt'?'checked':'')+'> 应用此修改</label>':'<span class="tag '+k+'">'+names[k]+'</span>')+' <span class="pos-txt">来源：'+escapeHtml(c.section)+'</span><div class="why">目标：'+escapeHtml(c.target_location||'目标位置未确认')+'</div><div class="diff"><div class="a"><small>来源修改前</small><br>'+a+'</div><div class="b"><small>来源修改后</small><br>'+b+'</div></div><div class="target-current">目标当前：'+escapeHtml(c.target_text||c.target||'（空或未定位）')+'</div><div class="why">'+escapeHtml(why)+'</div></div>';
      }).join('')+'</td></tr>').join('');
      const filters=['全部','采用B','保留H','忽略','未定位'].map(k=>'<button class="cat" data-k="'+k+'">'+(names[k]||k)+' <b>'+ (k==='全部'?changes.length:changes.filter(c=>kind(c)===k).length)+'</b></button>').join('');
      const script='';
      const values={TITLE:'变化预演 · 位置优先（共 '+changes.length+' 处改动）',SUBTITLE:escapeHtml(context)+'<br>勾选要带入目标 Word 的修改。红绿展示来源修改前后；冲突和不支持项不能勾选。',FILTERS:filters,ROWS:rows,SCRIPT:script};
      return previewTemplate.replace(/@@([A-Z]+)@@/g,(_,key)=>values[key]);
    }
    function App({close}) {
      const [data,setData]=React.useState({versions:[],diffs:[],history:[]});
      const [page,setPage]=React.useState('workspace');
      const [active,setActive]=React.useState(''),[target,setTarget]=React.useState('');
      const [left,setLeft]=React.useState(''),[right,setRight]=React.useState('');
      const [plan,setPlan]=React.useState(null),[decisions,setDecisions]=React.useState({});
      const [resultId,setResultId]=React.useState(''),[busy,setBusy]=React.useState('正在载入本地文件…');
      const [error,setError]=React.useState('');
      const [importState,setImportState]=React.useState(null);
      const mainRef=React.useRef(null),previewRef=React.useRef(null),uploadRef=React.useRef(null),connectionRef=React.useRef(null);
      const currentDiff=data.diffs.find(d=>d.id===active)||data.diffs[0];
      const version=id=>data.versions.find(v=>v.id===id);
      const changes=plan?[...plan.items.map(c=>({...c,section:c.location||'段落 '+(c.base_index+1),target:c.target_text})),...plan.unsupported_blocks.map((c,i)=>({id:'unsupported-'+i,section:c.part|| (c.base_range[0]===c.base_range[1]?'来源新增（基准段落 '+c.base_range[0]+' 之后）':'基准段落 '+(c.base_range[0]+1)+'—'+c.base_range[1]),chapter:c.kind==='part'?'非正文部件（未支持）':c.kind==='markup'?'结构或格式变化（未支持）':'结构变化（未支持）',before:'',after:'',status:'不支持',reason:c.reason}))]:[];
      const selected=changes.filter(c=>decisions[c.id]==='adopt'&&c.status==='可应用');
      async function connection(){
        if(!connectionRef.current){
          connectionRef.current=(async()=>{
            const response=await fetch('/word-cherry-pick/bootstrap',{headers:{'X-Word-Bootstrap':'1'},cache:'no-store'});
            if(!response.ok)throw Object.assign(Error('插件后端连接失败（HTTP '+response.status+'），请检查当前 Profile 中的插件是否已启用。'),{code:'CONNECTION_BOOTSTRAP',stage:'connect_backend'});
            const config=await response.json();
            if(config.base!=='/word-cherry-pick/'||typeof config.token!=='string'||!/^[a-f0-9]{64}$/.test(config.token))
              throw Object.assign(Error('插件后端返回了无效连接参数。'),{code:'CONNECTION_CONFIG',stage:'connect_backend'});
            return config;
          })().catch(e=>{connectionRef.current=null;e.code??='CONNECTION_TRANSPORT';e.stage??='connect_backend';throw e;});
        }
        return connectionRef.current;
      }
      async function api(path,body){
        const config=await connection();
        const response=await fetch(config.base+path,{method:body?'POST':'GET',headers:{'X-Word-Token':config.token,...(body?{'Content-Type':'application/json'}:{})},body:body?JSON.stringify(body):undefined,cache:'no-store'});
        let result;try{result=await response.json();}catch{throw Error('本地接口返回了无法识别的响应（HTTP '+response.status+'），请检查插件是否已重新加载。');}
        if(!response.ok)throw Object.assign(Error(result.error||'本地处理失败'),{code:result.code,stage:result.stage,requestId:result.requestId});return result;
      }
      async function refresh(){const state=await api('state');setData(state);setLeft(x=>x||state.versions[0]?.id||'');setRight(x=>x||state.versions[1]?.id||'');return state;}
      async function run(label,action){setBusy(label);setError('');try{await action();}catch(e){setError(e?.message||String(e));if(mainRef.current)mainRef.current.scrollTop=0;}finally{setBusy('');}}
      React.useEffect(()=>{run('正在载入本地文件…',refresh);},[]);
      React.useEffect(()=>{if(mainRef.current)mainRef.current.scrollTop=0;},[page]);
      const previewDocument=React.useMemo(()=>page==='preview'?reportHtml(changes,decisions,(version(currentDiff?.from)?.name||'修改前')+' → '+(version(currentDiff?.to)?.name||'修改后')+'；接收修改：'+(version(target)?.name||'目标 Word')):'',[page,plan]);
      function bindPreview(){
        let doc;try{doc=previewRef.current?.contentDocument;if(!doc)throw Error('预演文档尚不可访问');}catch(e){setError('预演选择器连接失败：'+e.message);return;}
        let filter='全部';
        function renderSelection(){
          doc.querySelectorAll('.cat').forEach(b=>{const k=b.dataset.k;b.classList.toggle('on',k===filter);b.querySelector('b').textContent=k==='全部'?doc.querySelectorAll('.ch').length:Array.from(doc.querySelectorAll('.ch')).filter(ch=>ch.dataset.kind===k).length;});
          doc.querySelectorAll('.ch').forEach(ch=>{ch.style.display=filter==='全部'||ch.dataset.kind===filter?'':'none';});
          doc.querySelectorAll('table tr').forEach(row=>{const items=Array.from(row.querySelectorAll('.ch'));if(items.length)row.style.display=items.some(ch=>ch.style.display!=='none')?'':'none';});
        }
        doc.querySelectorAll('input[data-id]').forEach(input=>{input.onchange=()=>{
          const item=changes.find(c=>c.id===input.dataset.id);
          if(item?.status!=='可应用'){input.checked=decisions[input.dataset.id]==='adopt';return;}
          setDecisions(x=>({...x,[item.id]:input.checked?'adopt':'skip'}));
          input.closest('.ch').dataset.kind=input.checked?'采用B':'忽略';renderSelection();
        };});
        doc.querySelectorAll('.cat').forEach(button=>{button.onclick=()=>{filter=button.dataset.k;renderSelection();};});
        renderSelection();
      }
      const btn=(text,fn,primary=false,disabled=false)=>h('button',{className:'btn'+(primary?' primary':''),onClick:fn,disabled:!!busy||disabled},text);
      const resetPlan=()=>{setPlan(null);setDecisions({});setError('');};
      const go=p=>{if(busy)return;setPage(p);setError('');};
      const openPreview=()=>run('正在分析修改与目标 Word…',async()=>{
        const result=await api('analyze',{diffId:currentDiff.id,targetId:target});
        setPlan(result);setDecisions(Object.fromEntries(result.items.filter(c=>c.status==='可应用').map(c=>[c.id,'adopt'])));setPage('preview');
      });
      const apply=()=>run('正在调用本机 Word，生成并验证新文件…',async()=>{
        const result=await api('apply',{diffId:currentDiff.id,targetId:target,planId:plan.planId,adopt:selected.map(c=>c.id),targetSha256:plan.target_sha256});
        await refresh();setResultId(result.id);setPage('result');resetPlan();setTarget('');
      });
      const createDiff=()=>run('正在比较两个版本并保存 Diff…',async()=>{const d=await api('diff',{from:left,to:right});await refresh();setActive(d.id);resetPlan();setPage('workspace');});
      const chooseFile=()=>{
        setError('');setImportState({phase:'choosing',message:'请选择一份 .docx 文件，选择完成后将显示导入进度。'});
        if(mainRef.current)mainRef.current.scrollTop=0;
        try{if(!uploadRef.current)throw Error('文件选择器尚未就绪，请重新打开插件面板。');uploadRef.current.click();}
        catch(e){setImportState({phase:'error',message:e.message||'无法打开文件选择器'});}
      };
      const importFile=e=>{
        let input,file;
        try{input=e.currentTarget||e.target;file=input?.files?.[0];}
        catch(e){setImportState({phase:'error',message:'无法读取文件选择结果：'+(e.message||String(e))+'（select_file）'});return;}
        if(!file){setImportState({phase:'cancelled',message:'未选择文件，尚未导入。'});return;}
        setImportState({phase:'reading',message:'已选择 '+file.name+'，正在读取文件…'});
        if(mainRef.current)mainRef.current.scrollTop=0;
        return run('正在将 Word 导入本地版本库…',async()=>{
          let stage='read_file',savedVersion;
          try{
            if(!/\.docx$/i.test(file.name))throw Error('当前支持 .docx，请先将旧版 .doc 或其他格式另存为 .docx。');
            if(!file.size||file.size>25*1024*1024)throw Error('请选择非空、25MB以内的DOCX文件');
            const bytes=new Uint8Array(await file.arrayBuffer());let binary='';
            for(let i=0;i<bytes.length;i+=16384)binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
            stage='upload';setImportState({phase:'uploading',message:'正在保存并校验 '+file.name+'…'});
            const v=await api('import',{fileName:file.name,base64:btoa(binary)});savedVersion=v;
            stage='refresh';await refresh();resetPlan();
            if(page==='workspace')setTarget(v.id);else setRight(v.id);
            setImportState({phase:'success',message:'已导入 '+file.name+'，已保存为本机快照。'});
          }catch(e){
            const detail=[e.code,e.stage||stage,e.requestId||savedVersion?.importRequestId].filter(Boolean).join(' · ');
            const message=(savedVersion?'文件已保存，但列表刷新失败：':'导入失败：')+(e.message||String(e))+(detail?'（'+detail+'）':'');
            setImportState({phase:'error',message});throw Error(message);
          }finally{input.value='';}
        });
      };
      const download=r=>run('正在准备 Word 下载…',async()=>{
        const config=await connection();
        const response=await fetch(config.base+'download/'+encodeURIComponent(r.id),{headers:{'X-Word-Token':config.token},cache:'no-store'});
        if(!response.ok)throw Error((await response.json()).error||'下载失败');
        const url=URL.createObjectURL(await response.blob()),link=document.createElement('a');link.href=url;link.download=r.fileName;document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
      });
      const options=data.versions.map(v=>h('option',{key:v.id,value:v.id},v.name));
      let body;
      if(page==='workspace')body=h(React.Fragment,null,
        h('section',{className:'pick-intro'},h(Buddy),h('div',null,h('div',{className:'eyebrow'},'WORD CHERRY-PICK'),h('h2',null,'挑好修改，带到另一份 Word'),h('p',null,'选择一组修改，再选接收它们的文件。一起看过预演，再生成新版本。'),h('div',{className:'local-note'},'本机处理 · 原文件保留 · 无需模型 Key'))),
        h('div',{className:'setup'},
          h('div',null,h('label',{htmlFor:'wcp-source'},h('span',{className:'step-number'},'1'),'选择要带走的修改（Diff）'),h('select',{id:'wcp-source',disabled:!!busy,value:currentDiff?.id||'',onChange:e=>{setActive(e.target.value);resetPlan();}},!data.diffs.length?h('option',{value:''},'先比较两份 Word'):null,data.diffs.map(d=>h('option',{key:d.id,value:d.id},d.name))),h('div',{className:'muted'},currentDiff?'记录了哪些变化：'+version(currentDiff.from)?.name+' → '+version(currentDiff.to)?.name:'比较结果会保存，可反复使用。'),h('button',{className:'text-link',disabled:!!busy,onClick:()=>go('versions')},'还没有修改？比较两份 Word')),
          h('div',null,h('label',{htmlFor:'wcp-target'},h('span',{className:'step-number'},'2'),'选择接收修改的 Word'),h('div',{className:'muted',style:{marginBottom:8}},'这些修改，要带到哪份文件？'),h('select',{id:'wcp-target',disabled:!!busy,value:target,onChange:e=>{setTarget(e.target.value);resetPlan();}},h('option',{value:''},'选择一份要更新的 Word'),options),h('div',{className:'muted'},target?'文件：'+version(target)?.fileName+'；原版保留，另存新版本。':'请选择目标 Word，或导入本机文件。'),h('button',{className:'text-link',disabled:!!busy,onClick:chooseFile},'导入目标 Word'))),
        h('div',{className:'preview-entry'},h('p',null,!target?'请先选择目标 Word，再打开变化预演。':'具体改了什么、哪些要采用，都在变化预演里看。'),btn('打开变化预演',openPreview,true,!target||!currentDiff))
      );
      if(page==='preview')body=h('section',{className:'html-preview','aria-label':'变化预演报告'},
        h('iframe',{ref:previewRef,title:'原 HTML 变化预演',sandbox:'allow-same-origin',onLoad:bindPreview,srcDoc:previewDocument,style:busy?{pointerEvents:'none'}:undefined}),
        h('div',{className:'report-footer'},btn('返回',()=>setPage('workspace')),h('div',{className:'grow'},h('strong',null,'已选 '+selected.length+' 项 → '+version(target)?.name),h('small',null,busy||'勾选需要应用的修改。冲突与不支持项保留目标；确认后生成真实 Word。')),btn('确认并生成 Word',apply,true,!selected.length))
      );
      if(page==='result'){
        const r=data.history.find(r=>r.id===resultId);
        body=r?h('section',{className:'card'},h('div',{className:'result-greeting'},h(Buddy,{done:true}),h('div',null,h('div',{className:'eyebrow'},'READY TO DOWNLOAD'),h('h2',null,'新 Word 准备好了'),h('span',{className:'pill'},'已生成并通过当前范围验证'))),h('h2',{style:{marginTop:16}},r.resultName),h('p',null,'已应用 '+r.items.length+' 项修改；原 Word 保留。'),h('div',null,'目标：'+r.targetName),h('div',null,'修改集：'+r.diffName),h('ul',null,r.outcomes.map(c=>h('li',{key:c.id},c.section+'：'+c.explanation))),h('div',{className:'notice'},r.coverage+'。另有 '+r.unsupportedBlocks.length+' 组结构变化未应用；冲突和未选项保留目标内容。'),h('div',{className:'muted',style:{overflowWrap:'anywhere',marginBottom:12}},r.fileName),h('div',{className:'row'},btn('下载 Word（.docx）',()=>download(r),true),btn('继续 Cherry-pick',()=>go('workspace')))):h('div',{className:'empty'},'结果记录不存在。');
      }
      if(page==='versions')body=h(React.Fragment,null,
        h('div',{className:'row',style:{marginBottom:16}},h('p',{className:'grow'},'本机保存文档快照，比较两版生成可复用的修改集。'),btn('导入 Word',chooseFile)),
        !data.versions.length?h('div',{className:'empty empty-friendly'},h(Buddy),h('div',null,h('h2',null,'先带一份 Word 进来吧'),h('p',null,'导入修改前后两版，挑出你想带走的变化。'),btn('导入第一份 Word',chooseFile,true))):null,
        data.versions.map(v=>h('div',{className:'card',key:v.id},h('div',{className:'row'},h('div',{className:'grow'},h('h2',null,v.name),h('small',null,v.fileName+' · '+v.note)),btn('重命名',()=>{const name=window.prompt('版本名称',v.name);if(name?.trim())run('正在保存名称…',async()=>{await api('rename',{id:v.id,name});await refresh();});})),v.parent?h('div',{className:'muted'},'来源：'+version(v.parent)?.name):null)),
        h('section',{className:'card'},h('h2',null,'生成 Diff'),h('p',null,'比较修改前后的两个 Word，不需要选择目标。'),h('div',{className:'row'},h('label',null,'修改前',h('select',{'aria-label':'修改前 Word',disabled:!!busy,value:left,onChange:e=>setLeft(e.target.value)},options)),h('span',null,'→'),h('label',null,'修改后',h('select',{'aria-label':'修改后 Word',disabled:!!busy,value:right,onChange:e=>setRight(e.target.value)},options)),btn('生成并保存 Diff',createDiff,true,!left||!right||left===right)))
      );
      if(page==='diffs')body=h(React.Fragment,null,h('p',null,'选择已有修改集，再指定要接收修改的 Word。'),!data.diffs.length?h('div',{className:'empty'},btn('比较两个 Word，生成 Diff',()=>go('versions'),true)):data.diffs.map(d=>h('div',{className:'card',key:d.id},h('div',{className:'row'},h('div',{className:'grow'},h('h2',null,d.name),h('small',null,d.changeCount+' 项文字变化；'+d.unsupportedCount+' 组结构变化待处理')),btn('使用这些修改',()=>{setActive(d.id);resetPlan();setTarget('');go('workspace');},true)))));
      if(page==='history')body=h(React.Fragment,null,h('p',null,'查看每次迁移的目标、逐项结果，重新下载已验证的 Word。'),!data.history.length?h('div',{className:'empty'},'尚无应用记录'):data.history.map(r=>h('div',{className:'card',key:r.id},h('span',{className:'pill'},'已验证 · 部分范围'),h('h2',null,r.resultName),h('div',null,r.diffName+' → '+r.targetName),h('small',null,new Date(r.time).toLocaleString()),h('div',null,btn('查看与下载结果',()=>{setResultId(r.id);go('result');})))));
      return h('div',{className:'wcp'+(['workspace','preview','result'].includes(page)?' workbench':'')+(page==='preview'?' preview-mode':''),role:'dialog','aria-modal':true,'aria-label':'Word Cherry-pick 工作台'},h('style',null,css+flowCss+frameCss+friendlyCss),h('input',{ref:uploadRef,type:'file',accept:'.docx',style:{display:'none'},onChange:importFile,onCancel:()=>setImportState({phase:'cancelled',message:'已取消文件选择，尚未导入。'})}),
        h('aside',null,h('div',{className:'brand'},'Word',h('br'),'Cherry-pick'),h('div',{className:'tag'},'文档变更工作台'),h('nav',null,[['workspace','返回 Cherry-pick'],['versions','Word 版本库'],['diffs','Diff 库'],['history','应用历史']].map(([id,label])=>h('button',{key:id,disabled:!!busy,className:page===id?'active':'',onClick:()=>go(id)},label))),h('footer',null,'文件在本机处理',h('br'),'不上传云端或请求模型')),
        h('main',{ref:mainRef},h('header',null,h('div',null,h('h1',null,{workspace:'Word Cherry-pick',versions:'Word 版本库',diffs:'Diff 库',preview:'变化预演',result:'生成结果',history:'应用历史'}[page]),h('small',null,'挑选已有修改，带到另一份 Word。')),h('div',{className:'row'},page==='workspace'?btn('管理',()=>go('diffs')):btn('返回 Cherry-pick',()=>go('workspace')),btn('关闭',close))),
          h('div',{className:'notice'},'本机 Word 已接入 · 当前支持范围有限，不支持的变化会保留并说明。内置资料完全虚构。'),
          busy&&page!=='preview'?h('div',{className:'toast',role:'status'},h(Buddy,{working:true,compact:true}),h('div',null,h('strong',null,busy),h('div',{className:'muted'},'正在本机处理。关闭面板不会取消任务。'))):null,
          importState?h('div',{className:'import-status',role:importState.phase==='error'?'alert':'status','aria-live':importState.phase==='error'?'assertive':'polite',style:{position:'sticky',top:0,zIndex:30,padding:12,marginBottom:12,border:'1px solid',borderRadius:8,background:importState.phase==='error'?'#fff0ee':'#eef7f6',color:'#173b40'}},importState.message):null,
          error&&error!==importState?.message?h('div',{className:'notice',role:'alert',style:{display:'block'}},error):null,body))
    }

    function Entry({wide}) {
      const [open,setOpen]=React.useState(false);
      React.useEffect(()=>{if(!open)return;const onKey=e=>{if(e.key==='Escape')setOpen(false);};window.addEventListener('keydown',onKey);return()=>window.removeEventListener('keydown',onKey);},[open]);
      return h(React.Fragment,null,h('button',{className:'wcp-trigger',title:'Word Cherry-pick',onClick:()=>setOpen(true),style:{padding:8,borderRadius:8,cursor:'pointer'}},wide?'Word Cherry-pick':'W'),open?h(App,{close:()=>setOpen(false)}):null);
    }
    return {inject:['slots'],apply(ctx){ctx.slots.inject('sidebar.footer.action',()=>ctx.slots.register({name:'sidebar.footer.action',id:'word-cherry-pick-demo',order:20},Entry));}};
  }
});
