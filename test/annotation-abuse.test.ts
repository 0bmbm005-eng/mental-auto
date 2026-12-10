import {readFile} from 'node:fs/promises';
import {createHash,randomUUID} from 'node:crypto';
import {expect,it} from 'vitest';
// @ts-expect-error buildless Worker source
import {createHandler} from '../scripts/annotation-collection/server.mjs';
// @ts-expect-error isolated SQLite adapter
import {localDatabase} from '../scripts/annotation-collection/local-db.mjs';
// @ts-expect-error browser state
import {createState,commitAnswer} from '../scripts/annotation-tap/state.mjs';
// @ts-expect-error anti-abuse policy
import {ABUSE_LIMITS,consumeQuota,networkPrefix,networkQuotas,browserCookie,browserIdentity,patternHash} from '../scripts/annotation-collection/abuse.mjs';
// @ts-expect-error durable browser outbox
import {createCollector} from '../scripts/annotation-collection/sync.mjs';
const text=await readFile('docs/evidence/review-completion-2026-11-29/human-inputs.json','utf8');
const packet={...JSON.parse(text),sourceSha256:createHash('sha256').update(text).digest('hex')};
const handler=createHandler({packet,html:'answers',adminHtml:'admin'});
const secret='unit-test-anti-abuse-secret-not-production-key';
const env=(DB:any)=>({DB,COLLECTION_ABUSE_SECRET:secret,COLLECTION_OWNER_EMAIL:'owner@example.test'});
const snapshot=(all=false)=>{const s=createState(packet,'tester');do{commitAnswer(packet,s,'unresolved');}while(all&&s.index<packet.cases.length);return {review:{...s.review,items:s.review.items.filter((_:any,i:number)=>s.completed[i])},completedCaseIds:packet.cases.slice(0,all?packet.cases.length:1).map((x:any)=>x.caseId)};};
const body=()=>({...snapshot(),id:randomUUID(),operationId:randomUUID(),baseRevision:0});
async function cookie(){return (await browserCookie(secret,packet.sourceSha256)).split(';')[0];}
function req(data:any,token:string,browser:string,ip='192.0.2.1'){return new Request('https://example.test/api/responses',{method:'PUT',headers:{origin:'https://example.test','content-type':'application/json',authorization:'Bearer '+token,cookie:browser,'cf-connecting-ip':ip},body:JSON.stringify(data)});}
it('fails closed without the abuse secret and requires a server-signed anonymous browser cookie',async()=>{
 const DB=localDatabase(),data=body(),token=randomUUID()+randomUUID();try{
  expect((await handler(req(data,token,''),{DB})).status).toBe(503);
  expect((await handler(req(data,token,''),env(DB))).status).toBe(428);
  const forged='__Host-mental-review='+randomUUID()+'.'+Date.now()+'.'+'0'.repeat(64);
  expect((await handler(req(data,token,forged),env(DB))).status).toBe(428);
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_responses').get().n).toBe(0);
 }finally{DB.close();}
});
it('issues an HttpOnly Secure SameSite cookie with no name, email or login requirement',async()=>{
 const DB=localDatabase();try{
  const r=await handler(new Request('https://example.test/api/participation',{method:'POST',headers:{origin:'https://example.test','content-type':'application/json','cf-connecting-ip':'192.0.2.1'},body:'{}'}),env(DB));
  expect(r.status).toBe(200);const c=r.headers.get('set-cookie')!;expect(c).toContain('HttpOnly');expect(c).toContain('Secure');expect(c).toContain('SameSite=Lax');
  expect(await r.json()).toEqual({ready:true});
  expect((await browserIdentity(new Request('https://example.test/',{headers:{cookie:c.split(';')[0]}}),secret,packet.sourceSha256))).toHaveProperty('id');
 }finally{DB.close();}
});
it('allows 16 ordinary answers, a lost-ack retry and corrections, but rejects another response ID in the same browser',async()=>{
 const DB=localDatabase(),e=env(DB),c=await cookie(),token=randomUUID()+randomUUID(),data=body();try{
  for(let i=0;i<16;i++){data.operationId=randomUUID();data.baseRevision=i;const r=await handler(req(data,token,c),e);expect(r.status).toBe(200);expect((await r.json()).revision).toBe(i+1);}
  expect((await handler(req(data,token,c),e)).status).toBe(200);
  expect((await handler(req(body(),randomUUID()+randomUUID(),c),e)).status).toBe(409);
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_responses').get().n).toBe(1);
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_revisions').get().n).toBe(16);
 }finally{DB.close();}
});
it('enforces response burst limits atomically and still acknowledges an already accepted operation',async()=>{
 const DB=localDatabase(),e=env(DB),c=await cookie(),token=randomUUID()+randomUUID(),data=body();try{
  for(let i=0;i<ABUSE_LIMITS.responseMinute;i++){data.operationId=randomUUID();data.baseRevision=i;expect((await handler(req(data,token,c),e)).status).toBe(200);}
  expect((await handler(req(data,token,c),e)).status).toBe(200);
  const r=await handler(req({...data,operationId:randomUUID(),baseRevision:ABUSE_LIMITS.responseMinute},token,c),e);expect(r.status).toBe(429);expect(Number(r.headers.get('retry-after'))).toBeGreaterThan(0);
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_revisions').get().n).toBe(ABUSE_LIMITS.responseMinute);
 }finally{DB.close();}
});
it('keeps two respondents separate after anonymous rotation and permits a token-authorized earlier response to resume',async()=>{
 const DB=localDatabase(),e=env(DB),firstCookie=await cookie(),first=body(),firstToken=randomUUID()+randomUUID();try{
  expect((await handler(req(first,firstToken,firstCookie),e)).status).toBe(200);
  const rotation=await handler(new Request('https://example.test/api/new-respondent',{method:'POST',headers:{origin:'https://example.test','content-type':'application/json'}}),e);
  expect(rotation.status).toBe(200);const secondCookie=rotation.headers.get('set-cookie')!.split(';')[0];
  const second=body(),secondToken=randomUUID()+randomUUID();expect((await handler(req(second,secondToken,secondCookie),e)).status).toBe(200);
  const update={...first,baseRevision:1,operationId:randomUUID()};
  expect((await handler(req(update,secondToken,secondCookie),e)).status).toBe(403);
  expect((await handler(req(update,firstToken,secondCookie),e)).status).toBe(200);
  expect((await handler(req(body(),randomUUID()+randomUUID(),secondCookie),e)).status).toBe(409);
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_responses').get().n).toBe(2);
  expect(DB.sqlite.prepare('SELECT revision FROM annotation_responses WHERE id = ?').get(second.id).revision).toBe(1);
 }finally{DB.close();}
});
it('limits new IDs even when browser cookies and tokens are replaced for every request',async()=>{
 const DB=localDatabase(),e=env(DB);try{
  for(let i=0;i<ABUSE_LIMITS.newHour;i++)expect((await handler(req(body(),randomUUID()+randomUUID(),await cookie()),e)).status).toBe(200);
  expect((await handler(req(body(),randomUUID()+randomUUID(),await cookie()),e)).status).toBe(429);
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_responses').get().n).toBe(ABUSE_LIMITS.newHour);
  expect((await handler(req(body(),randomUUID()+randomUUID(),await cookie(),'192.0.2.2'),e)).status).toBe(200);
 }finally{DB.close();}
});
it('concurrent quota checks cannot exceed the cap and the next time window reopens',async()=>{
 const DB=localDatabase();try{
  const results=await Promise.all(Array.from({length:12},()=>consumeQuota(DB,'test-key',60,3,1000)));
  expect(results.filter((x:any)=>x.allowed)).toHaveLength(3);
  expect((await consumeQuota(DB,'test-key',60,3,61000)).allowed).toBe(true);
 }finally{DB.close();}
});
it('stores daily keyed network digests, normalizes IPv6 /64, ignores forwarded-for and cleans only expired counters',async()=>{
 const DB=localDatabase(),e=env(DB),time=1800000000000;
 const request=new Request('https://example.test/',{headers:{'cf-connecting-ip':'2001:0db8:0001:0002::12','x-forwarded-for':'fake-client'}});try{
  expect(networkPrefix(request)).toBe('2001:db8:1:2::/64');
  expect(networkPrefix(new Request('https://example.test/',{headers:{'x-forwarded-for':'192.0.2.1'}}))).toBe('shared');
  const first=await networkQuotas(request,e,time);const next=await networkQuotas(request,e,time+86400000);expect(first.key).not.toBe(next.key);
  const rows=JSON.stringify(DB.sqlite.prepare('SELECT * FROM annotation_rate_limits').all());expect(rows).not.toContain('2001:');expect(rows).not.toContain(secret);expect(rows).not.toContain('fake-client');
  await networkQuotas(request,e,time+3*86400000);expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_rate_limits WHERE expires_at < ?').get(time+2*86400000).n).toBe(0);
 }finally{DB.close();}
});
it('detects identical full answer patterns without treating agreement as a false answer or exposing browser/network keys',async()=>{
 const DB=localDatabase(),e=env(DB),base=snapshot(true);try{
  for(let i=0;i<2;i++){const data={...body(),...base,review:{...base.review,annotator:{...base.review.annotator,id:'person-'+i}}};expect((await handler(req(data,randomUUID()+randomUUID(),await cookie()),e)).status).toBe(200);}
  const r=await handler(new Request('https://example.test/api/admin/responses',{headers:{'oai-authenticated-user-id':'owner','oai-authenticated-user-email':'owner@example.test'}}),e);const exported=await r.json();
  expect(exported.responses).toHaveLength(2);expect(exported.responses.every((x:any)=>x.quality.samePatternOtherResponses===1)).toBe(true);expect(exported.responses.every((x:any)=>x.quality.meaningVerified===false)).toBe(true);
  expect(JSON.stringify(exported)).not.toContain('browser_hash');expect(JSON.stringify(exported)).not.toContain('bucket_key');
  expect(await patternHash(snapshot().review,packet)).toBe(null);
 }finally{DB.close();}
});
it('retains the exact pending operation when rate limited and schedules a retry without claiming saved',async()=>{
 let disk:any=null,retry=0;const statuses:string[]=[];let limited=true;
 const collector=createCollector({read:()=>null,write:(x:any)=>{disk=structuredClone(x);},uuid:randomUUID,status:(s:string)=>statuses.push(s),retry:(seconds:number)=>{retry=seconds;},send:async(b:any)=>limited?new Response('{}',{status:429,headers:{'retry-after':'12'}}):new Response(JSON.stringify({operationId:b.operationId,revision:b.baseRevision+1}))});
 await collector.flush(snapshot);const operation=disk.pending.operationId;expect(retry).toBe(12);expect(statuses).not.toContain('サーバーに保存済み');
 limited=false;await collector.flush(snapshot);expect(disk.pending).toBe(null);expect(disk.revision).toBe(1);expect(operation).toBeTruthy();expect(statuses.at(-1)).toBe('サーバーに保存済み');
});
it('rejects expired and cross-dataset cookies and caps total stored revisions without promising temporary recovery',async()=>{
 const DB=localDatabase(),e=env(DB),c=await cookie(),token=randomUUID()+randomUUID(),data=body();try{
  const old=(await browserCookie(secret,packet.sourceSha256,Date.now()-31*86400000)).split(';')[0];expect((await handler(req(data,token,old),e)).status).toBe(428);
  expect(await browserIdentity(new Request('https://example.test/',{headers:{cookie:c}}),secret,'different-source')).toBe(null);
  expect((await handler(req(data,token,c),e)).status).toBe(200);
  DB.sqlite.prepare('UPDATE annotation_responses SET revision=? WHERE id=?').run(ABUSE_LIMITS.maxRevisions,data.id);
  const r=await handler(req({...data,baseRevision:ABUSE_LIMITS.maxRevisions,operationId:randomUUID()},token,c),e);expect(r.status).toBe(403);expect((await r.json()).code).toBe('revision-limit');
 }finally{DB.close();}
});

it('limits anonymous respondent starts without affecting stored responses or exposing admin access',async()=>{
 const DB=localDatabase(),e=env(DB);try{
  const start=(origin='https://example.test')=>new Request('https://example.test/api/new-respondent',{method:'POST',headers:{origin,'content-type':'application/json','cf-connecting-ip':'192.0.2.77'}});
  expect((await handler(start('https://other.test'),e)).status).toBe(403);
  for(let i=0;i<ABUSE_LIMITS.newHour;i++)expect((await handler(start(),e)).status).toBe(200);
  const limited=await handler(start(),e);expect(limited.status).toBe(429);expect(limited.headers.has('set-cookie')).toBe(false);
  expect((await handler(new Request('https://example.test/api/admin/responses'),e)).status).toBe(403);
  expect((await handler(new Request('https://example.test/admin'),e)).status).toBe(401);
  expect((await handler(new Request('https://example.test/api/admin/responses',{headers:{'oai-authenticated-user-id':'someone-else','oai-authenticated-user-email':'other@example.test'}}),e)).status).toBe(403);
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_responses').get().n).toBe(0);
 }finally{DB.close();}
});
