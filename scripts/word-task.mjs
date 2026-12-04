import {readFile} from 'node:fs/promises';
import {wordTask} from '../src/engine/bridge.mjs';
try{
  if(!process.argv[2])throw Error('Usage: node scripts/word-task.mjs request.json');
  const request=JSON.parse((await readFile(process.argv[2],'utf8')).replace(/^\uFEFF/,''));
  console.log(JSON.stringify(await wordTask(request),null,2));
}catch(error){console.error(error.message);process.exitCode=1;}
