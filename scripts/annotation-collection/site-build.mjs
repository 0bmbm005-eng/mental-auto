import {readFile,writeFile,mkdir,cp} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const root=new URL('../',import.meta.url);
const locationTrial=JSON.parse(await readFile(new URL('collection/location-trial.json',root),'utf8'));
const locationRouting=(await readFile(new URL('collection/annotation-collection/location-routing.mjs',root),'utf8')).replace(/^import .*?;\n/gm,'').replace(/^export /gm,'');
const packet=JSON.parse(await readFile(new URL('collection/packet.json',root),'utf8'));
const html=await readFile(new URL('collection/page.html',root),'utf8'),adminHtml=await readFile(new URL('collection/admin.html',root),'utf8');
const state=(await readFile(new URL('collection/annotation-tap/state.mjs',root),'utf8')).replace(/^export /gm,'');
const abuse=(await readFile(new URL('collection/annotation-collection/abuse.mjs',root),'utf8')).replace(/^export /gm,'');
const media=(await readFile(new URL('collection/annotation-collection/media.mjs',root),'utf8')).replace(/^export /gm,'');
const guide=await readFile(new URL('collection/assets/operation-guide.mp4',root));
const guideMetadata=JSON.parse(await readFile(new URL('collection/assets/operation-guide.json',root),'utf8'));
if(createHash('sha256').update(guide).digest('hex')!==guideMetadata.mp4Sha256)throw Error('Operation guide hash mismatch');
const server=(await readFile(new URL('collection/annotation-collection/server.mjs',root),'utf8')).replace(/^import .*?;\n/gm,'').replace(/^export /gm,'');
await mkdir(new URL('dist/server/',root),{recursive:true});
await mkdir(new URL('dist/.openai/',root),{recursive:true});
const output=[state,abuse,server,media,locationRouting,
 'const fetch = createHandler('+JSON.stringify({packet,html,adminHtml})+');',
 'const guideBase64='+JSON.stringify(guide.toString('base64'))+';',
 'const guideEtag='+JSON.stringify('"'+guideMetadata.mp4Sha256+'"')+';',
 'const locationTrialFetch=createLocationTrialHandler('+JSON.stringify(locationTrial)+');',
 'let guideBytes;',
 `export default {fetch(request,env){
  if(new URL(request.url).pathname==='/trial/seedlings'||new URL(request.url).pathname.startsWith('/trial/seedlings/'))return locationTrialFetch(request,env);
  if(new URL(request.url).pathname==='/media/operation-guide.mp4'){
   guideBytes??=Uint8Array.from(atob(guideBase64),c=>c.charCodeAt(0));
   return operationGuideResponse(request,guideBytes,guideEtag);
  }
  return fetch(request,env);
 }};`].join('\n');
await writeFile(new URL('dist/server/index.js',root),output+'\n');
await cp(new URL('.openai/hosting.json',root),new URL('dist/.openai/hosting.json',root));
await cp(new URL('drizzle/',root),new URL('dist/.openai/drizzle/',root),{recursive:true});
const module=await import(new URL('dist/server/index.js',root));if(typeof module.default.fetch!=='function')throw Error('Worker entrypoint missing');
console.log('Self-contained Worker, operation guide and migrations built.');
