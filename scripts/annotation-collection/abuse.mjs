/** Bounded admission counters. No raw IP address is persisted. */
export const ABUSE_LIMITS={requestsMinute:120,requestsHour:1000,newHour:30,newDay:100,responseMinute:40,responseHour:240,maxRevisions:256};
const hex=buffer=>Array.from(new Uint8Array(buffer),b=>b.toString(16).padStart(2,'0')).join('');
export async function hmac(secret,value){const key=await crypto.subtle.importKey('raw',new TextEncoder().encode(secret),{name:'HMAC',hash:'SHA-256'},false,['sign']);return hex(await crypto.subtle.sign('HMAC',key,new TextEncoder().encode(value)));}
export function networkPrefix(request){
 const ip=request.headers.get('cf-connecting-ip')?.trim().toLowerCase();
 // Cross-zone Workers have a shared connecting address; treat this as a shared bucket.
 if(!ip || ip==='2a06:98c0:3600::103')return 'shared';
 if(/^\d{1,3}(\.\d{1,3}){3}$/.test(ip)&&ip.split('.').every(x=>Number(x)<=255))return ip;
 if(/^[a-f0-9:]+$/.test(ip)&&ip.includes(':')){
  const parts=ip.split('::');if(parts.length>2)return 'shared';
  const left=parts[0]?parts[0].split(':'):[],right=parts[1]?parts[1].split(':'):[];
  const groups=parts.length===2?[...left,...Array(Math.max(0,8-left.length-right.length)).fill('0'),...right]:left;
  if(groups.length===8&&groups.every(x=>x.length<=4))return groups.slice(0,4).map(x=>Number.parseInt(x||'0',16).toString(16)).join(':')+'::/64';
 }
 return 'shared';
}
export async function consumeQuota(DB,key,seconds,limit,now=Date.now()){
 const bucket=Math.floor(now/(seconds*1000)),expires=(bucket+1)*seconds*1000;
 const row=await DB.prepare('INSERT INTO annotation_rate_limits (bucket_key, bucket, hits, expires_at) VALUES (?, ?, 1, ?) ON CONFLICT(bucket_key, bucket) DO UPDATE SET hits=annotation_rate_limits.hits+1 WHERE annotation_rate_limits.hits < ? RETURNING hits').bind(key,bucket,expires,limit).first();
 return {allowed:Boolean(row),retryAfter:Math.max(1,Math.ceil((expires-now)/1000))};
}
export async function networkQuotas(request,env,now=Date.now()){
 if(typeof env.COLLECTION_ABUSE_SECRET!=='string'||env.COLLECTION_ABUSE_SECRET.length<32) return {unavailable:true};
 const day=Math.floor(now/86400000),key=await hmac(env.COLLECTION_ABUSE_SECRET,`network:${day}:${networkPrefix(request)}`);
 for(const [seconds,limit] of [[60,ABUSE_LIMITS.requestsMinute],[3600,ABUSE_LIMITS.requestsHour]]){
  const result=await consumeQuota(env.DB,`${key}:requests:${seconds}`,seconds,limit,now);if(!result.allowed)return result;
 }
 // Only bounded, expired rate-counter cleanup; never touches answers or their history.
 await env.DB.prepare('DELETE FROM annotation_rate_limits WHERE rowid IN (SELECT rowid FROM annotation_rate_limits WHERE expires_at < ? LIMIT 100)').bind(now-86400000).run();
 return {allowed:true,key};
}
export async function writeQuotas(env,networkKey,responseId,isNew,now=Date.now()){
 for(const [key,seconds,limit] of [[`response:${responseId}`,60,ABUSE_LIMITS.responseMinute],[`response:${responseId}`,3600,ABUSE_LIMITS.responseHour],...(isNew?[[`${networkKey}:new`,3600,ABUSE_LIMITS.newHour],[`${networkKey}:new`,86400,ABUSE_LIMITS.newDay]]:[])]){
  const result=await consumeQuota(env.DB,`${key}:${seconds}`,seconds,limit,now);if(!result.allowed)return result;
 }
 return {allowed:true};
}
export async function patternHash(review,packet){
 if(review.items.length!==packet.cases.length)return null;
 const canonical=packet.cases.map(input=>{const item=review.items.find(x=>x.caseId===input.caseId);return item?{caseId:item.caseId,decision:item.decision,spans:item.spans.map(s=>({start:s.start,end:s.end,quote:s.quote})).sort((a,b)=>a.start-b.start||a.end-b.end)}:null;});
 if(canonical.some(x=>!x))return null;
 const data=new TextEncoder().encode(JSON.stringify({sourceSha256:packet.sourceSha256,items:canonical}));
 return hex(await crypto.subtle.digest('SHA-256',data));
}
const COOKIE_NAME='__Host-mental-review';
const browserUuid=value=>typeof value==='string'&&/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/i.test(value);
const constantEqual=(a,b)=>{if(a.length!==b.length)return false;let diff=0;for(let i=0;i<a.length;i++)diff|=a.charCodeAt(i)^b.charCodeAt(i);return diff===0;};
export async function browserIdentity(request,secret,sourceSha256,now=Date.now()){
 const raw=request.headers.get('cookie')?.split(';').map(x=>x.trim()).find(x=>x.startsWith(COOKIE_NAME+'='))?.slice(COOKIE_NAME.length+1);
 if(!raw || raw.length>160)return null;
 const [id,issued,signature,...rest]=raw.split('.'),time=Number(issued);
 if(rest.length||!browserUuid(id)||!/^\d+$/.test(issued)||!Number.isSafeInteger(time)||time>now+60000||now-time>30*86400000||!/^[a-f0-9]{64}$/.test(signature??''))return null;
 const expected=await hmac(secret,`cookie:${sourceSha256}:${id}:${issued}`);
 return constantEqual(expected,signature)?{id,issuedAt:time}:null;
}
export async function browserCookie(secret,sourceSha256,now=Date.now()){
 const id=crypto.randomUUID(),signature=await hmac(secret,`cookie:${sourceSha256}:${id}:${now}`);
 return `${COOKIE_NAME}=${id}.${now}.${signature}; Path=/; Max-Age=2592000; Secure; HttpOnly; SameSite=Lax`;
}
export async function bindBrowser(DB,secret,sourceSha256,browserId,responseId,now=Date.now()){
 const key=await hmac(secret,`binding:${sourceSha256}:${browserId}`);
 await DB.prepare('INSERT OR IGNORE INTO annotation_browser_responses (browser_hash, response_id, created_at) VALUES (?, ?, ?)').bind(key,responseId,new Date(now).toISOString()).run();
 const row=await DB.prepare('SELECT response_id FROM annotation_browser_responses WHERE browser_hash = ?').bind(key).first();
 return row?.response_id===responseId;
}
