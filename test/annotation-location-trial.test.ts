import {readFile} from 'node:fs/promises';
import {createHash,randomUUID} from 'node:crypto';
import {expect,it} from 'vitest';
// @ts-expect-error buildless module
import {buildLocationTrial,locationTrialPacket,locationTrialBase} from '../scripts/annotation-collection/location-trial.mjs';
// @ts-expect-error Worker router
import {createLocationTrialHandler} from '../scripts/annotation-collection/location-routing.mjs';
// @ts-expect-error Worker handler
import {createHandler} from '../scripts/annotation-collection/server.mjs';
// @ts-expect-error local D1 adapter
import {localDatabase} from '../scripts/annotation-collection/local-db.mjs';
// @ts-expect-error browser state
import {createState,commitAnswer} from '../scripts/annotation-tap/state.mjs';

it('persists and exports the two location questions separately, resumes updates and keeps respondents apart',async()=>{
 const trial=await buildLocationTrial(),handler=createLocationTrialHandler(trial),DB=localDatabase();
 const env={DB,COLLECTION_OWNER_EMAIL:'owner@example.test',COLLECTION_ABUSE_SECRET:'location-trial-secret-at-least-32-characters'};
 const owner={'oai-authenticated-user-id':'owner','oai-authenticated-user-email':'owner@example.test'};
 const req=(path:string,method='GET',body?:unknown,extra={})=>new Request('https://example.test'+locationTrialBase+path,{method,headers:{origin:'https://example.test','content-type':'application/json',...extra},...(body?{body:JSON.stringify(body)}:{})});
 const makeBody=()=>{const state=createState(locationTrialPacket,'location-tester');for(const [i,quote] of ['庭で育てた','温室で育てた'].entries()){state.drafts[i].range={quote,start:i===0?0:10,end:i===0?5:16};commitAnswer(locationTrialPacket,state);}return {id:randomUUID(),operationId:randomUUID(),baseRevision:0,review:state.review,completedCaseIds:state.review.items.map((item:any)=>item.caseId)};};
 try{
  const response=await handler(req(''),env);expect(response.status).toBe(200);const html=await response.text();
  expect(html).toContain('どこで育てた苗ですか');expect(html).toContain('/trial/seedlings/api/responses');expect(html).not.toContain("fetch('/api/");expect(html).not.toContain('const restartFromBeginning = true;');
  expect(html).toContain('全${packet.cases.length}問');expect(html).toContain("'/trial/seedlings?respondent='");
  const start=await handler(req('/api/new-respondent','POST',{}),env);expect(start.status).toBe(200);const cookie=start.headers.get('set-cookie')!.split(';')[0];
  const token=randomUUID()+randomUUID(),body=makeBody(),headers={cookie,authorization:'Bearer '+token};
  expect((await handler(req('/api/responses','PUT',body,headers),env)).status).toBe(200);
  expect((await handler(req('/api/responses','PUT',body,headers),env)).status).toBe(200);
  const edited={...body,operationId:randomUUID(),baseRevision:1};expect((await handler(req('/api/responses','PUT',edited,headers),env)).status).toBe(200);
  const other=makeBody();expect((await handler(req('/api/responses','PUT',other,{cookie,authorization:'Bearer '+randomUUID()+randomUUID()}),env)).status).toBe(409);
  const next=await handler(req('/api/new-respondent','POST',{}),env),nextCookie=next.headers.get('set-cookie')!.split(';')[0];
  expect((await handler(req('/api/responses','PUT',other,{cookie:nextCookie,authorization:'Bearer '+randomUUID()+randomUUID()}),env)).status).toBe(200);
  expect((await handler(req('/api/admin/responses'),env)).status).toBe(403);
  const exported=await (await handler(req('/api/admin/responses','GET',undefined,owner),env)).json();expect(exported.sourceSha256).toBe(locationTrialPacket.sourceSha256);expect(exported.responses).toHaveLength(2);expect(exported.responses.every((row:any)=>row.completedCaseIds.length===2)).toBe(true);
  const text=await readFile('docs/evidence/review-completion-2026-11-29/human-inputs.json','utf8'),packet={...JSON.parse(text),sourceSha256:createHash('sha256').update(text).digest('hex')};
  const original=createHandler({packet,html:'original',adminHtml:'admin',protect:false});
  const oldExport=await (await original(new Request('https://example.test/api/admin/responses',{headers:owner}),env)).json();expect(oldExport.responses).toEqual([]);
  // Even a known valid token cannot overwrite an existing row through another packet.
  const oldState=createState(packet,'original-tester');commitAnswer(packet,oldState,'unresolved');
  const wrong={...body,baseRevision:2,operationId:randomUUID(),review:{...oldState.review,items:[oldState.review.items[0]]},completedCaseIds:[packet.cases[0].caseId]};
  expect((await original(new Request('https://example.test/api/responses',{method:'PUT',headers:{origin:'https://example.test','content-type':'application/json',authorization:'Bearer '+token},body:JSON.stringify(wrong)}),env)).status).toBe(403);
  expect(DB.sqlite.prepare('SELECT source_sha256 FROM annotation_responses WHERE id=?').get(body.id).source_sha256).toBe(locationTrialPacket.sourceSha256);
  expect(DB.sqlite.prepare('SELECT count(*) AS n FROM annotation_revisions').get().n).toBe(3);
 }finally{DB.close();}
});

it('runs both questions through the browser collector and restores saved progress using only the trial endpoints',async()=>{
 const {createContext,runInContext}=await import('node:vm');
 const {html}=await buildLocationTrial();
 class Element{
  children:Element[]=[];textContent='';hidden=false;disabled=false;value='';checked=false;id='';dataset={};style={};className='';onclick?:()=>unknown;
  append(...nodes:Element[]){this.children.push(...nodes);}replaceChildren(){this.children=[];}setAttribute(){}closest(){return new Element();}
  after(...nodes:Element[]){for(const node of nodes)if(node.id)els.set(node.id,node);}click(){if(!this.disabled)return this.onclick?.();}
 }
 const els=new Map([...html.matchAll(/\bid="([^"]+)"/g)].map((m:any)=>[m[1],new Element()]));const el=(id:string)=>els.get(id)!;
 el('packet').textContent=html.match(/<script id="packet" type="application\/json">([\s\S]*?)<\/script>/)![1];
 const disk=new Map(),sent:{url:string,body:any}[]=[];
 const globals={document:{getElementById:el,createElement:()=>new Element(),createTextNode:(textContent:string)=>Object.assign(new Element(),{textContent})},localStorage:{getItem:(key:string)=>disk.get(key)??null,setItem:(key:string,value:string)=>disk.set(key,value)},window:{scrollTo(){},addEventListener(){}},location:{search:'?respondent='+randomUUID()},navigator:{},crypto:{randomUUID},structuredClone,Intl,setTimeout:()=>0,clearTimeout(){},fetch:async(url:string,options:{body:string})=>{const body=JSON.parse(options.body);sent.push({url,body});return new Response(JSON.stringify(url.endsWith('/participation')?{}:{operationId:body.operationId,revision:body.baseRevision+1}));}};
 const script=html.match(/<script type="module">([\s\S]*?)<\/script>/)![1];
 const ctx=createContext(globals);runInContext(script,ctx);el('example-skip').click();
 expect(el('entry-help').textContent).toContain('全2問');expect(el('question').textContent).toContain('前の');
 el('sentence').children[0].click();el('sentence').children[3].click();el('next').click();await new Promise(resolve=>setTimeout(resolve,0));
 expect(el('question').textContent).toContain('後ろの');
 const restored=createContext({...globals});runInContext(script,restored);expect(runInContext('state.index',restored)).toBe(1);
 el('sentence').children[9].click();el('sentence').children[12].click();el('next').click();await new Promise(resolve=>setTimeout(resolve,0));
 expect(el('finish-count').textContent).toContain('2問');
 const writes=sent.filter(x=>x.url.endsWith('/responses'));expect(writes.at(-1)!.body.completedCaseIds).toHaveLength(2);
 expect(writes.at(-1)!.body.review.items.map((item:any)=>item.spans[0].quote)).toEqual(['庭で育てた','温室で育てた']);
 expect(sent.every(x=>x.url.startsWith('/trial/seedlings/api/'))).toBe(true);
 expect([...disk.keys()].every(key=>key.includes(locationTrialPacket.sourceSha256))).toBe(true);
});
