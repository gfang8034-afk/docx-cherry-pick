import {readFile,writeFile} from 'node:fs/promises';
const templatePath=new URL('../src/ui/preview-template.html',import.meta.url);
const clientPath=new URL('../src/ui/client.js',import.meta.url);
const template=await readFile(templatePath,'utf8');
const source=await readFile(clientPath,'utf8');
const begin='    // BEGIN EMBEDDED PREVIEW TEMPLATE';
const end='    // END EMBEDDED PREVIEW TEMPLATE';
const start=source.indexOf(begin),stop=source.indexOf(end,start);
if(start<0||stop<0)throw Error('Missing preview template markers');
const output=source.slice(0,start)+begin+'\n    const previewTemplate = '+JSON.stringify(template)+';\n'+source.slice(stop);
if(process.argv.includes('--check')){
  if(output!==source)throw Error('Preview template changed: run npm.cmd run build:ui');
  console.log('HTML template and embedded client match.');
}else{await writeFile(clientPath,output,'utf8');console.log('Embedded preview-template.html into DSH client.');}
