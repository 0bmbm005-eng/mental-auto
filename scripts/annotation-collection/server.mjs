import { validateReview } from '../annotation-tap/state.mjs';
import { ABUSE_LIMITS, consumeQuota, networkQuotas, writeQuotas, browserIdentity, browserCookie, bindBrowser, patternHash } from './abuse.mjs';
const uuid = value => typeof value === 'string' && /^[a-f0-9]{8}-[a-f0-9]{4}-[1-5][a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/i.test(value);
const json = (data, status = 200) => new Response(JSON.stringify(data), { status, headers: { 'content-type':'application/json; charset=utf-8', 'cache-control':'no-store', 'x-content-type-options':'nosniff' } });
const hash = async value => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(value))), b=>b.toString(16).padStart(2,'0')).join('');
const publicRow = row => ({ responseId:row.id, revision:row.revision, createdAt:row.created_at, updatedAt:row.updated_at, completedCaseIds:JSON.parse(row.completed_json), review:JSON.parse(row.review_json), independenceVerified:false, quality:{samePatternOtherResponses:Math.max(0,(row.pattern_matches??1)-1),meaningVerified:false} });
function evaluationExclusions(env){
 const list=JSON.parse(env.COLLECTION_EVALUATION_EXCLUSIONS||'[]');
 if(!Array.isArray(list)||list.length>100||list.some(x=>!x||!uuid(x.responseId)||typeof x.reason!=='string'||!x.reason.trim()||x.reason.length>500)||new Set(list.map(x=>x.responseId)).size!==list.length)throw Error('Invalid exclusions');
 return list;
}
export function createHandler({packet, html, adminHtml, protect=true}) {
 return async function fetch(request, env) {
  try {
   const url = new URL(request.url), path = url.pathname;
   const owner = Boolean(env.COLLECTION_OWNER_EMAIL && request.headers.get('oai-authenticated-user-id') && request.headers.get('oai-authenticated-user-email')?.toLowerCase() === env.COLLECTION_OWNER_EMAIL.toLowerCase());
   if (path === '/admin' || path.startsWith('/api/admin/')) {
    if (!owner) {
     if (path === '/admin' && !request.headers.get('oai-authenticated-user-id')) return new Response('<!doctype html><meta charset="utf-8"><p>管理画面は所有者専用です。</p><a target="_top" href="/signin-with-chatgpt?return_to=%2Fadmin">ChatGPTでログイン</a>',{status:401,headers:{'content-type':'text/html; charset=utf-8','cache-control':'no-store'}});
     return json({error:'管理者だけが利用できます。'},403);
    }
    if (request.method !== 'GET') return json({error:'Method not allowed'},405);
    if (path === '/admin') return page(adminHtml);
    if (!env.DB) return json({error:'収集用データベースの準備中です。'},503);
    if (path === '/api/admin/responses') {
     // A cursor includes a fixed upper boundary: export cannot grow forever while new people answer.
     const until=url.searchParams.get('until') || new Date().toISOString(), after=url.searchParams.get('after') || '';
     if (!/^\d{4}-\d\d-\d\dT[\d:.]+Z$/.test(until) || after.length>40) return json({error:'Invalid cursor'},400);
     const {results}=await env.DB.prepare('SELECT r.id, r.revision, r.created_at, r.updated_at, r.completed_json, r.review_json, CASE WHEN r.pattern_hash IS NULL THEN 1 ELSE (SELECT count(*) FROM annotation_responses other WHERE other.pattern_hash = r.pattern_hash) END AS pattern_matches FROM annotation_responses r WHERE r.source_sha256 = ? AND r.created_at <= ? AND r.id > ? ORDER BY r.id LIMIT 101').bind(packet.sourceSha256,until,after).all();
     const more=results.length>100, rows=results.slice(0,100);
     const exclusions=evaluationExclusions(env);
     return json({schemaVersion:1,sourceSha256:packet.sourceSha256,until,responses:rows.map(row=>({...publicRow(row),evaluation:{excluded:exclusions.some(x=>x.responseId===row.id),reason:exclusions.find(x=>x.responseId===row.id)?.reason??null}})),next:more?rows.at(-1).id:null});
    }
    if (path === '/api/admin/summary') {
     const result=await env.DB.prepare('SELECT count(*) AS responses, coalesce(sum(answered_count),0) AS answers, coalesce(sum(CASE WHEN answered_count = ? THEN 1 ELSE 0 END),0) AS finished FROM annotation_responses WHERE source_sha256 = ?').bind(packet.cases.length,packet.sourceSha256).first();
     const exclusions=evaluationExclusions(env),ids=exclusions.map(x=>x.responseId);
     const eligible=ids.length?await env.DB.prepare('SELECT count(*) AS responses, coalesce(sum(answered_count),0) AS answers, coalesce(sum(CASE WHEN answered_count = ? THEN 1 ELSE 0 END),0) AS finished FROM annotation_responses WHERE source_sha256 = ? AND id NOT IN ('+ids.map(()=>'?').join(',')+')').bind(packet.cases.length,packet.sourceSha256,...ids).first():result;
     return json({...result,evaluation:eligible,excludedResponses:result.responses-eligible.responses});
    }
    return json({error:'Not found'},404);
   }
   if ((path==='/' || path==='/index.html') && request.method==='GET') return page(html);
   const newRespondent=path==='/api/new-respondent'&&request.method==='POST';
   const participation=path==='/api/participation'&&request.method==='POST';
   if (!participation && !newRespondent && (path!=='/api/responses' || request.method!=='PUT')) return json({error:'Not found'},404);
   if (request.headers.get('origin')!==url.origin || request.headers.get('sec-fetch-site')==='cross-site') return json({error:'別のサイトからの送信はできません。'},403);
   if (request.headers.get('content-type')?.split(';',1)[0].trim().toLowerCase()!=='application/json') return json({error:'JSON required'},415);
   if (!env.DB) return json({error:'収集用データベースの準備中です。'},503);
   const network=protect?await networkQuotas(request,env):{allowed:true,key:'test'};
   if(network.unavailable)return json({error:'投稿保護の準備中です。回答は端末に残ります。'},503);
   if(!network.allowed)return limited(network.retryAfter);
   if(newRespondent){
    if(typeof env.COLLECTION_ABUSE_SECRET!=='string'||env.COLLECTION_ABUSE_SECRET.length<32)return json({error:'開始の準備ができません。'},503);
    for(const [seconds,limit] of [[3600,ABUSE_LIMITS.newHour],[86400,ABUSE_LIMITS.newDay]]){
     const quota=await consumeQuota(env.DB,`${network.key}:starts:${seconds}`,seconds,limit);if(!quota.allowed)return limited(quota.retryAfter,'新しい回答の開始が集中しています。少し待ってからお試しください。');
    }
    const response=json({ready:true});response.headers.set('set-cookie',await browserCookie(env.COLLECTION_ABUSE_SECRET,packet.sourceSha256));return response;
   }
   if(participation){
    const current=await browserIdentity(request,env.COLLECTION_ABUSE_SECRET,packet.sourceSha256);
    const response=json({ready:true});if(!current)response.headers.set('set-cookie',await browserCookie(env.COLLECTION_ABUSE_SECRET,packet.sourceSha256));return response;
   }
   if (Number(request.headers.get('content-length'))>131072) return json({error:'Too large'},413);
   const reader=request.body?.getReader(); if(!reader) return json({error:'Body required'},400);
   const chunks=[];let size=0;
   while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>131072){await reader.cancel();return json({error:'Too large'},413);}chunks.push(value);}
   const bytes=new Uint8Array(size);let offset=0;for(const c of chunks){bytes.set(c,offset);offset+=c.length;}
   let body;try{body=JSON.parse(new TextDecoder().decode(bytes));}catch{return json({error:'Invalid JSON'},400);}
   if (!body || typeof body!=='object' || Array.isArray(body)) return json({error:'JSON object required'},400);
   const {id,operationId,baseRevision,review,completedCaseIds}=body;
   const token=request.headers.get('authorization')?.match(/^Bearer ([a-f0-9-]{72})$/i)?.[1];
   if (!uuid(id) || !uuid(operationId) || !token || !uuid(token.slice(0,36)) || !uuid(token.slice(36)) || !Number.isSafeInteger(baseRevision) || baseRevision<0 || baseRevision===Number.MAX_SAFE_INTEGER) return json({error:'Invalid session'},400);
   try {
    validateReview(packet,review);
    if(review.annotator.kind!=='human' || review.annotator.id.length>100 || !['blind-review','assisted-review'].includes(review.annotator.method) || !Array.isArray(completedCaseIds) || !completedCaseIds.length || new Set(completedCaseIds).size!==completedCaseIds.length || completedCaseIds.length!==review.items.length || completedCaseIds.some(id=>!review.items.some(item=>item.caseId===id))) throw Error('回答済みの問題とデータが一致しません。');
   }catch(error){return json({error:error.message},400);}
   const digest=await hash(token), existing=await env.DB.prepare('SELECT token_hash, revision, operation_id, source_sha256 FROM annotation_responses WHERE id = ?').bind(id).first();
   if(existing && (existing.token_hash!==digest || existing.source_sha256!==packet.sourceSha256)) return json({error:'この回答は更新できません。'},403);
   if(existing?.operation_id===operationId) return json({revision:existing.revision,operationId});
   if((existing?.revision??0)!==baseRevision) return json({error:'別の画面で回答が更新されています。この画面の回答は端末に残っています。',conflict:true},409);
   if(protect){
    const browser=await browserIdentity(request,env.COLLECTION_ABUSE_SECRET,packet.sourceSha256);
    if(!browser)return json({error:'回答の準備をやり直してください。回答は端末に残っています。'},428);
    if(baseRevision>=ABUSE_LIMITS.maxRevisions)return json({error:'この回答の更新上限に達しました。回答は端末に残っています。管理者に確認してください。',code:'revision-limit'},403);
    const quota=await writeQuotas(env,network.key,id,!existing);if(!quota.allowed)return limited(quota.retryAfter);
    if(!existing&&!await bindBrowser(env.DB,env.COLLECTION_ABUSE_SECRET,packet.sourceSha256,browser.id,id))return json({error:'このブラウザの回答はすでに登録されています。同じ回答の続きから再開してください。'},409);
   }
   const fingerprint=await patternHash(review,packet);
   const now=new Date().toISOString(), revision=baseRevision+1, reviewJson=JSON.stringify(review), completedJson=JSON.stringify(completedCaseIds);
   // Each D1 batch is a transaction. CAS prevents stale tabs from replacing newer answers;
   // the revision table preserves every accepted snapshot without exposing capability hashes.
   await env.DB.batch([
    env.DB.prepare('INSERT INTO annotation_responses (id, token_hash, revision, operation_id, source_sha256, review_json, completed_json, answered_count, created_at, updated_at, pattern_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET revision=excluded.revision, operation_id=excluded.operation_id, review_json=excluded.review_json, completed_json=excluded.completed_json, answered_count=excluded.answered_count, updated_at=excluded.updated_at, pattern_hash=excluded.pattern_hash WHERE annotation_responses.token_hash=excluded.token_hash AND annotation_responses.revision = ?').bind(id,digest,revision,operationId,packet.sourceSha256,reviewJson,completedJson,completedCaseIds.length,now,now,fingerprint,baseRevision),
    env.DB.prepare('INSERT OR IGNORE INTO annotation_revisions (response_id, revision, review_json, completed_json, saved_at) SELECT id, revision, review_json, completed_json, updated_at FROM annotation_responses WHERE id = ? AND operation_id = ?').bind(id,operationId)
   ]);
   const saved=await env.DB.prepare('SELECT revision, operation_id FROM annotation_responses WHERE id = ?').bind(id).first();
   if(saved?.operation_id!==operationId) return json({error:'別の画面で回答が更新されました。回答は端末に残っています。',conflict:true},409);
   return json({revision:saved.revision,operationId});
  }catch{ return json({error:'保存できませんでした。端末の回答を保持して再送できます。'},503); }
 };
}
function page(html){return new Response(html,{headers:{'content-type':'text/html; charset=utf-8','cache-control':'no-store','x-content-type-options':'nosniff','referrer-policy':'no-referrer','content-security-policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'none'; media-src 'self'; frame-ancestors 'self' https://chatgpt.com"}});}

function limited(seconds,message='送信が集中しています。少し待ってから自動で再送します。回答は端末に残っています。'){const response=json({error:message,retryAfter:seconds},429);response.headers.set('retry-after',String(seconds));return response;}
