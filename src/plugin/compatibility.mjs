// Capability checks run before opening storage or registering routes.
export function checkHost(ctx){
  const missing=[];
  if(typeof ctx?.effect!=='function')missing.push('Cordis.effect');
  if(typeof ctx?.webServer?.register!=='function')missing.push('webServer.register');
  if(!Number.isInteger(ctx?.webServer?.port)||ctx.webServer.port<1||ctx.webServer.port>65535)missing.push('webServer.port');
  if(missing.length)throw Error('HOST_API_UNSUPPORTED: 当前 DSH 缺少插件必需接口：'+missing.join(', ')+'。请更新插件并附上 DSH 版本；此错误不是 Word 文件解析错误。');
}
