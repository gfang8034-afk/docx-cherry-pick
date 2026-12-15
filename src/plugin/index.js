import {Workspace} from '../storage/workspace.mjs';
import {WordService} from '../core/service.mjs';
import {wordTask} from '../engine/bridge.mjs';
import {installRoutes} from './routes.mjs';
import {seedExamples} from './seed-example.mjs';
import {dataDirectory} from './data-directory.mjs';

import {checkHost} from './compatibility.mjs';

export const name = 'word-cherry-pick';
export const inject = ['webServer','loader'];
export async function apply(ctx){
  checkHost(ctx);
  const repository=new Workspace(dataDirectory(ctx.loader?.ctx?.baseUrl));
  const workspace=new WordService(repository,{worker:wordTask});
  await workspace.init();
  if(process.env.WORD_CHERRY_PICK_SEED_EXAMPLE==='1')await seedExamples(workspace);
  ctx.effect(()=>()=>workspace.close());
  ctx.effect(()=>installRoutes(ctx.webServer,workspace));
}
