import test from 'node:test';
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {resolve,join} from 'node:path';
import {dataDirectory} from '../src/plugin/data-directory.mjs';

test('data belongs to the active Profile and separates profiles',()=>{
  const first=resolve('tmp/profiles/first'),second=resolve('tmp/profiles/second');
  assert.equal(dataDirectory(pathToFileURL(first+'/').href,''),join(first,'data','docx-cherry-pick'));
  assert.notEqual(dataDirectory(pathToFileURL(first+'/').href,''),dataDirectory(pathToFileURL(second+'/').href,''));
  assert.throws(()=>dataDirectory('https://example.test/',''),/DATA_DIRECTORY/);
  assert.equal(dataDirectory(undefined,'tmp/explicit-data'),resolve('tmp/explicit-data'));
});


test('host incompatibility is diagnosed before storage access',async()=>{
  const {checkHost}=await import('../src/plugin/compatibility.mjs');
  assert.throws(()=>checkHost({}),/HOST_API_UNSUPPORTED.*webServer.register/);
  assert.doesNotThrow(()=>checkHost({effect(){},webServer:{register(){},port:12345}}));
  assert.throws(()=>checkHost({effect(){},webServer:{register(){},port:0}}),/webServer.port/);
});
