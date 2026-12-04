import {fileURLToPath} from 'node:url';
import {Workspace} from '../storage/workspace.mjs';
import {WordService} from '../core/service.mjs';
import {wordTask} from '../engine/bridge.mjs';
import {installRoutes} from './routes.mjs';
import {seedExamples} from './seed-example.mjs';

export const name = 'word-cherry-pick-demo';
export const inject = ['webServer'];
export async function apply(ctx){
  const repository=new Workspace(process.env.WORD_CHERRY_PICK_HOME||fileURLToPath(new URL('../../tmp/word-app/',import.meta.url)));
  const workspace=new WordService(repository,{worker:wordTask});
  await workspace.init();await seedExamples(workspace);
  ctx.effect(()=>()=>workspace.close());
  ctx.effect(()=>installRoutes(ctx.webServer,workspace));
}
