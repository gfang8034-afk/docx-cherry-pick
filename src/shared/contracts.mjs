// Runtime boundary checks shared by application services and engine callers.
export const WORKSPACE_SCHEMA=1;
export const ANALYSIS_STATUSES=Object.freeze(['可应用','已包含','冲突','无法定位','不支持']);
export function fingerprint(value){return typeof value==='string'&&/^sha256:[a-f0-9]{64}$/.test(value);}
function ensure(test,message){if(!test)throw Error('CONTRACT: '+message);}
export function applyRequest(value){
  ensure(value&&['diffId','targetId','planId'].every(k=>typeof value[k]==='string'&&value[k].length>0),'缺少修改集、目标或预演计划ID');
  ensure(fingerprint(value.targetSha256),'目标指纹格式错误');
  ensure(Array.isArray(value.adopt)&&value.adopt.length>0&&value.adopt.every(id=>typeof id==='string'&&id.length>0)&&new Set(value.adopt).size===value.adopt.length,'请选择不重复的改动ID');
  return value;
}
export function analysisResult(value){
  ensure(value&&fingerprint(value.target_sha256)&&Array.isArray(value.items)&&Array.isArray(value.unsupported_blocks)&&typeof value.coverage==='string','分析响应不完整');
  ensure(value.items.every(c=>typeof c.id==='string'&&typeof c.before==='string'&&typeof c.after==='string'&&ANALYSIS_STATUSES.includes(c.status)),'改动条目格式错误');
  ensure(new Set(value.items.map(c=>c.id)).size===value.items.length,'分析响应有重复改动ID');
  return value;
}
export function verifiedResult(value,adopt){
  ensure(value?.status==='verified_partial_scope'&&typeof value.output==='string'&&fingerprint(value.output_sha256),'引擎未返回可发布的已验证结果');
  analysisResult({...value,target_sha256:value.target_sha256});
  ensure(Array.isArray(value.adopt)&&value.adopt.length===adopt.length&&new Set(value.adopt).size===adopt.length&&adopt.every(id=>value.adopt.includes(id)),'引擎返回的选择与执行请求不一致');
  ensure(adopt.every(id=>value.items.some(c=>c.id===id&&c.status==='可应用')),'引擎结果缺少所选改动或状态不符');
  return value;
}
