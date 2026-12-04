import {fileURLToPath} from 'node:url';
import {resolve,join} from 'node:path';

// The verified Cordis Loader root URL is the active Profile configuration directory.
// User data must never live inside the installed package or pnpm store.
export function dataDirectory(profileUrl,override=process.env.WORD_CHERRY_PICK_HOME){
  if(override)return resolve(override);
  if(typeof profileUrl!=='string'||!profileUrl.startsWith('file:'))throw Error('DATA_DIRECTORY: 无法确定Profile目录');
  return join(fileURLToPath(profileUrl),'data','docx-cherry-pick');
}
