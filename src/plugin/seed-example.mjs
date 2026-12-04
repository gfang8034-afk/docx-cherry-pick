import {readFile,readdir} from 'node:fs/promises';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';

// Optional host bootstrap; the core knows nothing about bundled demonstration data.
export async function seedExamples(service){
  if(service.state.versions.length||service.state.diffs.length)return;
  const examples=fileURLToPath(new URL('../../examples/equipment-procurement-v2/',import.meta.url));
  const names=await readdir(examples),roles=[['A','采购原稿'],['B','技术部门修订'],['H','项目执行版本']];
  for(const [key,name] of roles){const file=names.find(n=>n.startsWith(key+'_')&&n.endsWith('.docx'));await service.importBytes(file,await readFile(join(examples,file)),name);}
  await service.createDiff(service.state.versions[0].id,service.state.versions[1].id);
}
