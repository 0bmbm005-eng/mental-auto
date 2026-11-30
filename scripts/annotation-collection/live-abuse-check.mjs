import {readFile,writeFile} from 'node:fs/promises';
import {randomUUID} from 'node:crypto';
const origin='https://mental-auto-tap-review-20261129.resilientcurry2.chatgpt.site';
const packet=JSON.parse(await readFile('sites/annotation-tap/collection/packet.json','utf8'));
const first=packet.cases[0],data={id:randomUUID(),operationId:randomUUID(),baseRevision:0,review:{schemaVersion:1,sourceSha256:packet.sourceSha256,annotator:{id:'unsaved-security-check',kind:'human',method:'assisted-review',independenceDeclared:false},items:[{caseId:first.caseId,decision:'unresolved',spans:[],note:'回答者が「わからない」を選択（理由未記入）'}]},completedCaseIds:[first.caseId]};
const headers={origin,'content-type':'application/json'},results=[];
async function call(name,path,options,expected){const r=await fetch(origin+path,{...options,signal:AbortSignal.timeout(15000)});const row={name,status:r.status,expected,pass:r.status===expected};results.push(row);console.log(name+': '+r.status+' '+(row.pass?'PASS':'FAIL'));return r;}
await call('anonymous-page','/',{},200);
const ready=await call('anonymous-cookie','/api/participation',{method:'POST',headers,body:'{}'},200);
const cookie=ready.headers.getSetCookie().find(x=>x.startsWith('__Host-mental-review='));
results.at(-1).secureCookie=Boolean(cookie&&cookie.includes('HttpOnly')&&cookie.includes('Secure')&&cookie.includes('SameSite=Lax'));
if(!results.at(-1).secureCookie)results.at(-1).pass=false;
const authorization='Bearer '+randomUUID()+randomUUID();
await call('unsigned-write-rejected','/api/responses',{method:'PUT',headers:{...headers,authorization},body:JSON.stringify(data)},428);
await call('forged-cookie-rejected','/api/responses',{method:'PUT',headers:{...headers,authorization,cookie:'__Host-mental-review='+randomUUID()+'.'+Date.now()+'.'+'0'.repeat(64)},body:JSON.stringify(data)},428);
await call('anonymous-admin-rejected','/api/admin/responses',{},403);
const report={testedAt:new Date().toISOString(),results,passed:results.filter(x=>x.pass).length,total:results.length,validTestAnswersInserted:0,note:'No signed-cookie answer write was attempted; only rate counters and an anonymous cookie were created. Cookie value, generated token and network identifier are not recorded.'};
await writeFile('docs/evidence/annotation-abuse-2026-11-29/live-check.json',JSON.stringify(report,null,2)+'\n');
if(report.passed!==report.total)process.exitCode=1;
