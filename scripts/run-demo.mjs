import {mkdir,writeFile,symlink,lstat} from 'node:fs/promises';
import {resolve,dirname,join} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {spawn} from 'node:child_process';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const home=join(root,'tmp','dsh-demo-home');
const profile=join(home,'profiles','demo');
await mkdir(profile,{recursive:true});
await mkdir(join(profile,'node_modules'),{recursive:true});
const link=join(profile,'node_modules','dsh-word-cherry-pick-demo');
try{await lstat(link);}catch{await symlink(root,link,'junction');}
await writeFile(join(profile,'package.json'),JSON.stringify({name:'word-demo-profile',private:true,dependencies:{},dsh:{profile:{bundles:['@deepseek-ai/dsh-base','@deepseek-ai/dsh-web-app']}}},null,2));
const patch=join(home,'demo.patch.yml');
await writeFile(patch,`- insert:\n    - id: word-cherry-pick-demo\n      name: dsh-word-cherry-pick-demo\n`);
const cli=process.env.DSH_CLI || join(process.env.USERPROFILE,'.dsh','profiles','node_modules','@deepseek-ai','dsh','lib','bin.js');
const child=spawn(process.execPath,[cli,'--profile','demo','--patch',patch,'--port','3091'],{stdio:'inherit',windowsHide:true,env:{...process.env,DSH_HOME:home,WORD_CHERRY_PICK_HOME:process.env.WORD_CHERRY_PICK_HOME||join(root,'tmp','word-app'),WORD_CHERRY_PICK_SEED_EXAMPLE:'1'}});
child.on('error',e=>{console.error(e.message);process.exitCode=1;});
child.on('exit',code=>{process.exitCode=code??1;});
process.on('SIGINT',()=>child.kill('SIGINT'));
