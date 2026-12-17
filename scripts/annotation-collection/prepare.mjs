import {readFile,writeFile,mkdir,cp} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {buildCollectionHtml} from './build.mjs';
const site=new URL('../../sites/annotation-tap/',import.meta.url);
const text=await readFile(new URL('../../docs/evidence/review-completion-2026-11-29/human-inputs.json',import.meta.url),'utf8');
const input=JSON.parse(text),packet={sourceSha256:createHash('sha256').update(text).digest('hex'),cases:input.cases.map(({caseId,source,target})=>({caseId,source,target}))};
await mkdir(new URL('collection/annotation-tap/',site),{recursive:true});
await cp(new URL('../annotation-tap/state.mjs',import.meta.url),new URL('collection/annotation-tap/state.mjs',site));
await mkdir(new URL('collection/annotation-collection/',site),{recursive:true});
await cp(new URL('./abuse.mjs',import.meta.url),new URL('collection/annotation-collection/abuse.mjs',site));
await cp(new URL('./server.mjs',import.meta.url),new URL('collection/annotation-collection/server.mjs',site));
await writeFile(new URL('collection/page.html',site),await buildCollectionHtml(text));
await cp(new URL('./admin.html',import.meta.url),new URL('collection/admin.html',site));
await writeFile(new URL('collection/packet.json',site),JSON.stringify(packet,null,2)+'\n');

for (const [from,to] of [['site-build.mjs','scripts/build.mjs'],['local-db.mjs','scripts/local-db.mjs'],['site-validate.mjs','scripts/validate.mjs'],['site-preview.mjs','serve.mjs'],['site-package.json','package.json'],['drizzle.config.ts','drizzle.config.ts']]) await cp(new URL(from,import.meta.url),new URL(to,site));
for (const dir of ['drizzle','db']) await cp(new URL(dir+'/',import.meta.url),new URL(dir+'/',site),{recursive:true});

await cp(new URL('./media.mjs',import.meta.url),new URL('collection/annotation-collection/media.mjs',site));
await cp(new URL('./assets/',import.meta.url),new URL('collection/assets/',site),{recursive:true});

const {buildLocationTrial}=await import('./location-trial.mjs');
const trial=await buildLocationTrial();
await writeFile(new URL('collection/location-trial.json',site),JSON.stringify(trial)+'\n');
await cp(new URL('./location-routing.mjs',import.meta.url),new URL('collection/annotation-collection/location-routing.mjs',site));
