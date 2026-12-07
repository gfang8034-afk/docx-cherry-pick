import {mkdir,mkdtemp,readFile,writeFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
// Historical candidate engine only. Never send a schema-1 plan to the live plugin.
const exec=promisify(execFile),python=process.env.WORD_PYTHON||'python';
const parent=resolve('tmp/support-matrix');await mkdir(parent,{recursive:true});
const folder=await mkdtemp(join(parent,'run-'));
await exec(python,['-X','utf8','scripts/support_matrix.py','prepare',folder],{windowsHide:true});
await exec(python,['-X','utf8','tests/legacy_worker.py',folder],{windowsHide:true,timeout:120000});
const checked=await exec(python,['-X','utf8','scripts/support_matrix.py','report',folder],{windowsHide:true});
await writeFile(join(parent,'latest.json'),JSON.stringify({folder,matrix:join(folder,'matrix.json')},null,2));
console.log(checked.stdout.trim());
