import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFile} from 'node:fs/promises';

const source=await readFile('src/ui/client.js','utf8');
function setup(fetch,{bootstrapStatus=200}={}){
  const hooks=new Map();let active,index,module,Entry;
  const React={
    createElement(type,props,...children){
      if(props?.ref&&!props.ref.current)props.ref.current={value:'selected',scrollTop:99,click(){}};
      return {type,props:props||{},children:children.flat()};
    },
    useState(initial){const list=hooks.get(active),i=index++;if(!(i in list))list[i]=initial;return [list[i],v=>{list[i]=typeof v==='function'?v(list[i]):v;}];},
    useRef(){const list=hooks.get(active),i=index++;return list[i]??=( {current:null} );},
    useEffect(){},useMemo(fn){return fn();},Fragment:'fragment'
  };
  const window={__ModuleLoader__:{load(v){module=v.factory(()=>React);}}};
  const runtimeFetch=(path,options)=>path==='/word-cherry-pick/bootstrap'?Promise.resolve({ok:bootstrapStatus===200,status:bootstrapStatus,json:async()=>({base:'/word-cherry-pick/',token:'a'.repeat(64)})}):fetch(path,options);
  vm.runInNewContext(source,{window,fetch:runtimeFetch,Uint8Array,btoa:v=>Buffer.from(v,'binary').toString('base64')});
  module.apply({layout:{selectPanel(){}},slots:{inject(_name,fn){fn();},register(options,component){if(options.name==='main')Entry=component;}}});
  function render(component){active=component;index=0;if(!hooks.has(active))hooks.set(active,[]);return component({wide:true,close(){}});}
  function find(node,predicate){if(!node||typeof node!=='object')return; if(predicate(node))return node;for(const child of node.children||[]){const found=find(child,predicate);if(found)return found;}}
  const tree=render(Entry);
  const App=find(tree,n=>typeof n.type==='function').type;
  const draw=()=>render(App);
  const input=find(draw(),n=>n.type==='input'&&n.props.type==='file');
  const messages=()=>{const root=draw();const node=find(root,n=>n.props.className==='import-status');return node?.children.join('')||'';};
  function preview(plan){
    const list=hooks.get(App);
    list[0]={versions:[{id:'h',name:'目标.docx'},{id:'a',name:'原版.docx'},{id:'b',name:'修改版.docx'}],diffs:[{id:'d',from:'a',to:'b'}],history:[]};
    list[1]='preview';list[2]='d';list[3]='h';list[6]=plan;list[7]=Object.fromEntries(plan.items.filter(x=>x.status==='可应用').map(x=>[x.id,'adopt']));list[9]='';
    return draw();
  }
  return {input,messages,preview,draw,find};
}
const file=(name='demo.docx',arrayBuffer=async()=>new Uint8Array([1,2,3]).buffer)=>({name,size:3,arrayBuffer});
const event=(input,value)=>{const dom=input.props.ref.current;dom.files=value?[value]:[];return {currentTarget:dom};};

test('file read failure stays visible and does not send a request',async()=>{
  let calls=0;const ui=setup(async()=>{calls++;});
  await ui.input.props.onChange(event(ui.input,file('demo.docx',async()=>{throw Error('读取被拒绝');})));
  assert.match(ui.messages(),/导入失败.*读取被拒绝.*read_file/);assert.equal(calls,0);
});
test('file selector access errors are visible before upload starts',()=>{
  const ui=setup(async()=>{throw Error('must not upload');});
  ui.input.props.onChange({currentTarget:{get files(){throw Error('selector denied');}}});
  assert.match(ui.messages(),/selector denied.*select_file/);
});
test('backend import errors retain stage and correlation ID',async()=>{
  const ui=setup(async()=>({ok:false,status:400,json:async()=>({error:'Python 缺少 lxml',code:'DEPENDENCY_MISSING',stage:'inspect_docx',requestId:'attempt-test'})}));
  await ui.input.props.onChange(event(ui.input,file()));
  assert.match(ui.messages(),/DEPENDENCY_MISSING.*inspect_docx.*attempt-test/);
});
test('successful import is confirmed after the version list refreshes',async()=>{
  const version={id:'v',name:'demo',fileName:'demo.docx'};
  const ui=setup(async path=>({ok:true,status:200,json:async()=>path.endsWith('import')?version:{versions:[version],diffs:[],history:[]}}));
  await ui.input.props.onChange(event(ui.input,file()));
  assert.match(ui.messages(),/已导入 demo.docx/);
});
test('refresh failure does not claim that the committed file was lost',async()=>{
  const ui=setup(async path=>{
    if(path.endsWith('state'))throw Error('refresh unavailable');
    return {ok:true,status:200,json:async()=>({id:'v',importRequestId:'saved-attempt'})};
  });
  await ui.input.props.onChange(event(ui.input,file()));
  assert.match(ui.messages(),/文件已保存.*refresh.*saved-attempt/);
});
test('file selection is reset only after processing finishes',async()=>{
  let release;const pending=new Promise(resolve=>release=resolve);
  const ui=setup(async()=>({ok:false,status:400,json:async()=>({error:'test rejection'})}));
  const job=ui.input.props.onChange(event(ui.input,file('demo.docx',()=>pending)));
  assert.equal(ui.input.props.ref.current.value,'selected');assert.match(ui.messages(),/正在读取/);
  release(new Uint8Array([1]).buffer);await job;assert.equal(ui.input.props.ref.current.value,'');
});
test('unsupported files and cancellation produce explicit feedback',async()=>{
  let calls=0;const ui=setup(async()=>{calls++;});
  await ui.input.props.onChange(event(ui.input,file('old.doc')));
  assert.match(ui.messages(),/另存为 .docx/);assert.equal(calls,0);
  ui.input.props.onCancel();assert.match(ui.messages(),/已取消/);
});

test('desktop static page discovers its backend without an injected global',async()=>{
  let imports=0;const version={id:'v',name:'demo',fileName:'demo.docx'};
  const ui=setup(async(path,options)=>{assert.equal(options.headers['X-Word-Token'],'a'.repeat(64));if(path.endsWith('import'))imports++;return {ok:true,status:200,json:async()=>path.endsWith('import')?version:{versions:[version],diffs:[],history:[]}};});
  await ui.input.props.onChange(event(ui.input,file()));assert.equal(imports,1);assert.match(ui.messages(),/已导入/);
});
test('a missing backend is reported without telling the user to refresh forever',async()=>{
  const ui=setup(async()=>{throw Error('must not upload');},{bootstrapStatus:404});
  await ui.input.props.onChange(event(ui.input,file()));assert.match(ui.messages(),/HTTP 404.*CONNECTION_BOOTSTRAP/);
});

test('preview checkboxes update the selected count and exact apply payload without iframe scripts',async()=>{
  let applied;
  const ui=setup(async(path,options)=>{if(path.endsWith('apply'))applied=JSON.parse(options.body);return {ok:true,status:200,json:async()=>path.endsWith('state')?{versions:[],diffs:[],history:[]}:{id:'result'}};});
  const item=id=>({id,status:'可应用',before:'旧值',after:'新值',location:'第二章',chapter:'第二章',target_text:'旧值'});
  let tree=ui.preview({planId:'p',target_sha256:'hash',items:[item('one'),item('two'),{...item('conflict'),status:'冲突'}],unsupported_blocks:[]});
  const frame=ui.find(tree,n=>n.type==='iframe');
  assert.equal(frame.props.sandbox,'allow-same-origin');assert.doesNotMatch(frame.props.srcDoc,/<script>/);
  assert.equal((frame.props.srcDoc.match(/type="checkbox"/g)||[]).length,2);
  assert.match(frame.props.srcDoc,/原版.docx.*修改版.docx.*目标.docx/);
  const cards=[{dataset:{kind:'采用B'},style:{}},{dataset:{kind:'采用B'},style:{}}];
  const inputs=cards.map((card,i)=>({dataset:{id:i?'two':'one'},checked:true,closest:()=>card}));
  frame.props.ref.current.contentDocument={querySelectorAll(selector){return selector==='input[data-id]'?inputs:selector==='.ch'?cards:[];}};
  frame.props.onLoad();inputs[1].checked=false;inputs[1].onchange();
  tree=ui.draw();assert.ok(ui.find(tree,n=>n.type==='strong'&&n.children.join('').includes('已选 1 项')));
  const button=ui.find(tree,n=>n.type==='button'&&n.children.includes('确认并生成 Word'));
  await button.props.onClick();assert.deepEqual(applied.adopt,['one']);assert.equal(applied.targetId,'h');
});


test('native navigation registers a matching main panel and no footer launcher',()=>{
  let plugin;const entries=[];let selected='unchanged';
  const react={createElement:(type,props)=>({type,props})};
  vm.runInNewContext(source,{window:{__ModuleLoader__:{load(value){plugin=value.factory(()=>react);}}}});
  plugin.apply({layout:{selectPanel:id=>{selected=id;}},slots:{inject(_name,fn){fn();},register(options,component){entries.push({options,component});}}});
  assert.equal(entries.length,2);
  const page=entries.find(e=>e.options.name==='main');
  const navigation=entries.find(e=>e.options.name==='sidebar.panellist');
  assert.equal(page.options.key,navigation.options.id);
  assert.equal(navigation.options.label(),'Word Cherry-pick');
  const element=page.component();assert.equal(element.props.nativePanel,true);
  element.props.close();assert.equal(selected,null);
});
