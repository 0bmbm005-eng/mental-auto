import {readFile} from 'node:fs/promises';
import {createHash,randomUUID} from 'node:crypto';
import {runInNewContext} from 'node:vm';
import {expect,it} from 'vitest';
import {validateAnnotationReview} from '../src/annotation-review.js';
// @ts-expect-error buildless Worker module
import {createHandler} from '../scripts/annotation-collection/server.mjs';
// @ts-expect-error D1 preview adapter
import {localDatabase} from '../scripts/annotation-collection/local-db.mjs';
// @ts-expect-error durable browser outbox
import {createCollector} from '../scripts/annotation-collection/sync.mjs';
// @ts-expect-error buildless source
import {createState,commitAnswer} from '../scripts/annotation-tap/state.mjs';
// @ts-expect-error HTML generator
import {buildCollectionHtml} from '../scripts/annotation-collection/build.mjs';
const text=await readFile('docs/evidence/review-completion-2026-11-29/human-inputs.json','utf8');
const packet={...JSON.parse(text),sourceSha256:createHash('sha256').update(text).digest('hex')};
const handler=createHandler({protect:false,packet,html:'answer page',adminHtml:'owner page'});
function snapshot(){const state=createState(packet,'tester');commitAnswer(packet,state,'unresolved');return {review:{...state.review,items:[state.review.items[0]]},completedCaseIds:[packet.cases[0].caseId]};}
function request(body:unknown,token:string,extra:Record<string,string>={}){return new Request('https://example.test/api/responses',{method:'PUT',headers:{origin:'https://example.test','content-type':'application/json',authorization:'Bearer '+token,...extra},body:JSON.stringify(body)});}
function session(){return {...snapshot(),id:randomUUID(),operationId:randomUUID(),baseRevision:0};}
it('persists uniform answers, replays retries once, retains revisions and denies other respondents',async()=>{
 const DB=localDatabase(),env={DB,COLLECTION_OWNER_EMAIL:'owner@example.test'},token=randomUUID()+randomUUID(),body=session();
 try{
  expect((await handler(request(body,token),env)).status).toBe(200);
  expect(await (await handler(request(body,token),env)).json()).toMatchObject({revision:1});
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_revisions').get().n).toBe(1);
  expect((await handler(request({...body,operationId:randomUUID(),baseRevision:1},randomUUID()+randomUUID()),env)).status).toBe(403);
  expect((await handler(request({...body,operationId:randomUUID()},token),env)).status).toBe(409);
  const changed={...body,baseRevision:1,operationId:randomUUID(),review:{...body.review,annotator:{...body.review.annotator,id:'changed'}}};
  expect((await handler(request(changed,token),env)).status).toBe(200);
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_revisions').get().n).toBe(2);
  const ownerHeaders={'oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'site-owner'};
  const exported=await (await handler(new Request('https://example.test/api/admin/responses',{headers:ownerHeaders}),env)).json();
  expect(exported.responses).toHaveLength(1);expect(JSON.stringify(exported)).not.toContain(token);expect(JSON.stringify(exported)).not.toContain('token_hash');
  expect(validateAnnotationReview(text,exported.responses[0].review)).toMatchObject({independenceDeclared:false,independenceVerified:false});
  expect(exported.responses[0].completedCaseIds).toEqual(body.completedCaseIds);
 }finally{DB.close();}
});
it('rejects anonymous and non-owner admin reads, cross-site writes, malformed ranges, oversized bodies and wrong input versions',async()=>{
 const DB=localDatabase(),env={DB,COLLECTION_OWNER_EMAIL:'owner@example.test'},token=randomUUID()+randomUUID();
 try{
  for(const path of ['/api/admin/responses','/api/admin/summary']){
   expect((await handler(new Request('https://example.test'+path),env)).status).toBe(403);
   expect((await handler(new Request('https://example.test'+path,{headers:{'oai-authenticated-user-email':'other@example.test','oai-authenticated-user-id':'other'}}),env)).status).toBe(403);
  }
  expect((await handler(new Request('https://example.test/admin'),env)).status).toBe(401);
  expect((await handler(request(session(),token,{origin:'https://evil.test'}),env)).status).toBe(403);
  const bad=session();bad.review.sourceSha256='other';expect((await handler(request(bad,token),env)).status).toBe(400);
  const range=session();range.review.items[0]={caseId:packet.cases[0].caseId,decision:'annotated',spans:[{quote:'not in source',start:0,end:2}],note:''};expect((await handler(request(range,token),env)).status).toBe(400);
  expect((await handler(request({...session(),padding:'a'.repeat(140000)},token),env)).status).toBe(413);
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_responses').get().n).toBe(0);
 }finally{DB.close();}
});
it('keeps concurrent stale writes from overwriting newer answers',async()=>{
 const DB=localDatabase(),env={DB},token=randomUUID()+randomUUID(),body=session();
 try{const responses=await Promise.all([handler(request(body,token),env),handler(request({...body,operationId:randomUUID()},token),env)]);expect(responses.map(r=>r.status).sort()).toEqual([200,409]);expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_revisions').get().n).toBe(1);}finally{DB.close();}
});
it('excludes an explicitly marked review from evaluation totals without deleting its answers or history',async()=>{
 const DB=localDatabase(),token=randomUUID()+randomUUID(),body=session();
 const env={DB,COLLECTION_OWNER_EMAIL:'owner@example.test',COLLECTION_EVALUATION_EXCLUSIONS:JSON.stringify([{responseId:body.id,reason:'所有者による回答参照付き確認操作'}])};
 const headers={'oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'owner'};
 try{
  expect((await handler(request(body,token),env)).status).toBe(200);
  const counts=await(await handler(new Request('https://example.test/api/admin/summary',{headers}),env)).json();
  expect(counts).toMatchObject({responses:1,answers:1,excludedResponses:1,evaluation:{responses:0,answers:0,finished:0}});
  const rows=await(await handler(new Request('https://example.test/api/admin/responses',{headers}),env)).json();
  expect(rows.responses[0].evaluation).toMatchObject({excluded:true});expect(rows.responses[0].review).toEqual(body.review);
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_revisions').get().n).toBe(1);
  const broken={...env,COLLECTION_EVALUATION_EXCLUSIONS:'not-json'};
  expect((await handler(new Request('https://example.test/api/admin/summary',{headers}),broken)).status).toBe(503);
 }finally{DB.close();}
});
it('allows only same-origin owner requests to start a new respondent cookie',async()=>{
 const DB=localDatabase(),env={DB,COLLECTION_OWNER_EMAIL:'owner@example.test',COLLECTION_ABUSE_SECRET:'test-secret-at-least-thirty-two-characters'};
 const headers={origin:'https://example.test','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'owner'};
 const start=(extra={})=>new Request('https://example.test/api/admin/new-respondent',{method:'POST',headers:{...headers,...extra}});
 try{
  expect((await handler(start({'oai-authenticated-user-id':''}),env)).status).toBe(403);
  expect((await handler(start({origin:'https://other.test'}),env)).status).toBe(403);
  const a=await handler(start(),env),b=await handler(start(),env);
  expect(a.status).toBe(200);expect(a.headers.get('set-cookie')).toContain('HttpOnly');
  expect(a.headers.get('set-cookie')).not.toBe(b.headers.get('set-cookie'));
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_responses').get().n).toBe(0);
 }finally{DB.close();}
});
it('exports every page without leaking capabilities or truncating at 100 respondents',async()=>{
 const DB=localDatabase(),env={DB,COLLECTION_OWNER_EMAIL:'owner@example.test'},headers={'oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'owner'};
 try{
  for(let i=0;i<105;i++)DB.sqlite.prepare('INSERT INTO annotation_responses (id, token_hash, revision, operation_id, source_sha256, review_json, completed_json, answered_count, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)').run(String(i).padStart(36,'0'),'hidden',1,randomUUID(),packet.sourceSha256,JSON.stringify(snapshot().review),JSON.stringify(snapshot().completedCaseIds),1,'2026-11-29T00:00:00.000Z','2026-11-29T00:00:00.000Z');
  const first=await (await handler(new Request('https://example.test/api/admin/responses',{headers}),env)).json();
  expect(first.responses).toHaveLength(100);
  const next=await (await handler(new Request('https://example.test/api/admin/responses?until='+first.until+'&after='+first.next,{headers}),env)).json();
  expect(next.responses).toHaveLength(5);expect(next.next).toBe(null);
 }finally{DB.close();}
});
it('keeps a durable retry after a lost acknowledgment and sends newer edits in order',async()=>{
 let disk:any=null,desired:any=snapshot(),lost=true,revision=0;const operations:string[]=[],states:string[]=[];
 const send=async(body:any)=>{operations.push(body.operationId);if(lost){lost=false;throw Error('offline');}revision=body.baseRevision+1;return new Response(JSON.stringify({operationId:body.operationId,revision}));};
 const options={read:()=>disk,write:(value:any)=>{disk=structuredClone(value);},send,status:(s:string)=>states.push(s),uuid:randomUUID};
 const first=createCollector(options);await first.flush(()=>desired);expect(disk.pending).toBeTruthy();
 desired={...desired,review:{...desired.review,annotator:{...desired.review.annotator,id:'edit'}}};
 const resumed=createCollector(options);await resumed.flush(()=>desired);
 expect(operations[0]).toBe(operations[1]);expect(operations[2]).not.toBe(operations[1]);expect(disk.pending).toBe(null);expect(disk.revision).toBe(2);expect(states.at(-1)).toBe('サーバーに保存済み');
});
it('never claims saved after storage or conflict failures and retains pending payloads',async()=>{
 let disk:any=null;const statuses:string[]=[];let requests=0;
 const collector=createCollector({read:()=>null,write:(x:any)=>{disk=structuredClone(x);},send:async()=>{requests++;return new Response('{}',{status:409});},status:(s:string)=>statuses.push(s),uuid:randomUUID});
 await collector.flush(snapshot);await collector.flush(snapshot);expect(requests).toBe(1);expect(disk.pending).toBeTruthy();expect(collector.blocked()).toBe(true);expect(statuses).not.toContain('サーバーに保存済み');
 const broken=createCollector({read:()=>null,write:()=>{throw Error('disk full');},send:async()=>{throw Error('should not send');},status:(s:string)=>statuses.push(s),uuid:randomUUID});
 await broken.flush(snapshot);expect(statuses.at(-1)).toBe('disk full');
});
it('generates mobile answering page with an explicit auto-submit notice and no expected answers',async()=>{
 const html=await buildCollectionHtml(text);expect(html).toContain('回答を自動送信');expect(html).toContain("connect-src 'self'");expect(html).toContain("fetch('/api/responses'");expect(html).not.toContain('回答は自動送信されません');
 expect(html).toContain('id="full-sentence"');expect(html).toContain('>回答欄</h2>');
 expect(html.indexOf('id="full-sentence"')).toBeLessThan(html.indexOf('id="sentence"'));
 expect(html).toContain("tapUnit(input, draft, unit)");
 const data=JSON.parse(html.match(/<script id="packet" type="application\/json">([\s\S]*?)<\/script>/)![1]);expect(data.cases).toEqual(packet.cases);expect(data).not.toHaveProperty('answers');
});
it('shows every complete source with the correct target, without changing answers or tap controls',async()=>{
 const code=await readFile('scripts/annotation-collection/context.mjs','utf8');
 class Node {
  textContent='';children:Node[]=[];
  append(...nodes:Node[]){this.children.push(...nodes);}
  replaceChildren(){this.children=[];}
 }
 const context=new Node(),state={index:0},before=JSON.stringify(packet);let renders=0;
 const sandbox:any={packet,state,$:(id:string)=>{expect(id).toBe('full-sentence');return context;},render:()=>{renders++;},document:{createElement:(tag:string)=>{expect(tag).toBe('mark');return new Node();},createTextNode:(value:string)=>Object.assign(new Node(),{textContent:value})}};
 runInNewContext(code,sandbox);
 for(let i=0;i<packet.cases.length;i++){
  state.index=i;sandbox.render();
  expect(context.children.map(n=>n.textContent).join('')).toBe(packet.cases[i].source);
  expect(context.children[1].textContent).toBe(packet.cases[i].target.coreQuote);
 }
 state.index=packet.cases.length;sandbox.render();expect(context.children).toEqual([]);
 expect(renders).toBe(packet.cases.length+2);expect(state).toEqual({index:packet.cases.length});expect(JSON.stringify(packet)).toBe(before);
});
