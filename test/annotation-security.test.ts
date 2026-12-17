import {readFile} from 'node:fs/promises';
import {createHash,randomUUID} from 'node:crypto';
import vm from 'node:vm';
import {expect,it} from 'vitest';
// @ts-expect-error buildless Worker source
import {createHandler} from '../scripts/annotation-collection/server.mjs';
// @ts-expect-error isolated D1 adapter
import {localDatabase} from '../scripts/annotation-collection/local-db.mjs';
// @ts-expect-error browser state source
import {createState,commitAnswer} from '../scripts/annotation-tap/state.mjs';
const text=await readFile('docs/evidence/review-completion-2026-11-29/human-inputs.json','utf8');
const packet={...JSON.parse(text),sourceSha256:createHash('sha256').update(text).digest('hex')};
const handler=createHandler({protect:false,packet,html:'answers',adminHtml:'owner'});
function submission(){const s=createState(packet,'tester');commitAnswer(packet,s,'unresolved');return {id:randomUUID(),operationId:randomUUID(),baseRevision:0,review:{...s.review,items:[s.review.items[0]]},completedCaseIds:[s.review.items[0].caseId]};}
function request(body:unknown,token:string,headers:Record<string,string>={}){return new Request('https://example.test/api/responses',{method:'PUT',headers:{origin:'https://example.test','content-type':'application/json',authorization:'Bearer '+token,...headers},body:JSON.stringify(body)});}
it('rejects invalid JSON value types and malformed media types as client errors with zero writes',async()=>{
 const DB=localDatabase(),token=randomUUID()+randomUUID();
 try{for(const body of [null,[],true,7,'text'])expect((await handler(request(body,token),{DB})).status).toBe(400);
 expect((await handler(request(submission(),token,{'content-type':'application/json-evil'}),{DB})).status).toBe(415);
 expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_responses').get().n).toBe(0);
 }finally{DB.close();}
});
it('requires the Bearer scheme and canonical UUIDs before accepting any record',async()=>{
 const DB=localDatabase(),token=randomUUID()+randomUUID();try{
  expect((await handler(request(submission(),token,{authorization:token}),{DB})).status).toBe(400);
  expect((await handler(request({...submission(),id:'-'.repeat(36)},token),{DB})).status).toBe(400);
  expect((await handler(request(submission(),token,{'content-type':'Application/JSON; charset=utf-8'}),{DB})).status).toBe(200);
 }finally{DB.close();}
});
it('SQL injection stays literal and cross-session replacement fails without changing data or history',async()=>{
 const DB=localDatabase(),token=randomUUID()+randomUUID(),body=submission(),payload="'; DROP TABLE annotation_responses; --";
 body.review.annotator.id=payload;
 try{
  expect((await handler(request(body,token),{DB})).status).toBe(200);
  const before=DB.sqlite.prepare('SELECT review_json FROM annotation_responses WHERE id=?').get(body.id).review_json;
  const stolen={...body,operationId:randomUUID(),baseRevision:1,review:{...body.review,annotator:{...body.review.annotator,id:'attacker'}}};
  expect((await handler(request(stolen,randomUUID()+randomUUID()),{DB})).status).toBe(403);
  expect(DB.sqlite.prepare('SELECT review_json FROM annotation_responses WHERE id=?').get(body.id).review_json).toBe(before);
  expect(JSON.parse(before).annotator.id).toBe(payload);
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_revisions').get().n).toBe(1);
 }finally{DB.close();}
});
it('model labels, forged input hashes, fabricated quotations and extra review fields cannot become human responses',async()=>{
 const DB=localDatabase(),token=randomUUID()+randomUUID();try{
  const variants=[
   (b:any)=>{b.review.annotator.kind='model';},
   (b:any)=>{b.review.sourceSha256='0'.repeat(64);},
   (b:any)=>{b.review.admin=true;},
   (b:any)=>{b.review.items[0]={caseId:packet.cases[0].caseId,decision:'annotated',spans:[{quote:'<script>attack()</script>',start:0,end:2}],note:''};},
   (b:any)=>{b.completedCaseIds.push(b.completedCaseIds[0]);},
  ];for(const change of variants){const body=submission();change(body);expect((await handler(request(body,token),{DB})).status).toBe(400);}
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_responses').get().n).toBe(0);
 }finally{DB.close();}
});
it('stored nickname script and HTML payloads render only as text in the real admin script',async()=>{
 const html=await readFile('scripts/annotation-collection/admin.html','utf8'),code=html.match(/<script>([\s\S]*?)<\/script>/)![1];
 const payload='<img src=x onerror="globalThis.stolen=true"><script>attack()</script>';
 class Element{children:any[]=[];textContent='';disabled=false;onclick:any;append(x:any){this.children.push(x);}replaceChildren(){this.children=[];}set innerHTML(_:string){throw Error('HTML sink reached');}}
 const elements=new Map(['counts','status','rows','refresh','download','start-respondent','start-status'].map(id=>[id,new Element()]));
 const context=vm.createContext({document:{getElementById:(id:string)=>elements.get(id),createElement:()=>new Element()},fetch:async(path:string)=>({ok:true,json:async()=>path.includes('summary')?{responses:1,answers:1,finished:0}:{responses:[{review:{annotator:{id:payload}},completedCaseIds:['case'],updatedAt:'2026-11-29',responseId:randomUUID()}],next:null}}),setTimeout:()=>0});
 vm.runInContext(code,context);await vm.runInContext('refresh()',context);
 expect(elements.get('rows')!.children[0].textContent).toContain(payload);expect(context).not.toHaveProperty('stolen');
});
it('owner protection fails closed when configuration or verified user id is missing',async()=>{
 for(const env of [{}, {COLLECTION_OWNER_EMAIL:'owner@example.test'}]){
  const r=await handler(new Request('https://example.test/api/admin/responses',{headers:{'oai-authenticated-user-email':'owner@example.test'}}),env);expect(r.status).toBe(403);
 }
});
it('documents the anonymous-data-poisoning boundary without sending synthetic answers to production',async()=>{
 const DB=localDatabase();try{for(let i=0;i<3;i++)expect((await handler(request(submission(),randomUUID()+randomUUID()),{DB})).status).toBe(200);
 expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_responses').get().n).toBe(3);
 }finally{DB.close();}
});
