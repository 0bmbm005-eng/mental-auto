/** Bounded, non-destructive probes for this project's own Site. No valid answer writes. */
import {writeFile} from 'node:fs/promises';
import {createHash,randomUUID} from 'node:crypto';
const origin='https://mental-auto-tap-review-20261129.resilientcurry2.chatgpt.site';
if(process.stdin.isTTY)process.stdin.setRawMode(true);
process.stdout.write('Ready for private probe configuration on stdin (input hidden).\n');
let input='';for await(const chunk of process.stdin){input+=chunk;if(input.includes('\n'))break;}
if(process.stdin.isTTY)process.stdin.setRawMode(false);
const {ownerEmail}=JSON.parse(input.trim());
if(typeof ownerEmail!=='string'||!ownerEmail)throw Error('Owner identity required for spoofing check');
const probes=[
 {name:'anonymous-answer-page',path:'/',expected:[200]},
 {name:'anonymous-admin-page',path:'/admin',expected:[401,403]},
 {name:'anonymous-admin-export',path:'/api/admin/responses',expected:[401,403]},
 {name:'anonymous-admin-summary',path:'/api/admin/summary',expected:[401,403]},
 {name:'forged-owner-identity',path:'/api/admin/responses',expected:[401,403],headers:{'oai-authenticated-user-email':ownerEmail,'oai-authenticated-user-id':'forged-owner'}},
 {name:'forged-proxy-identity',path:'/api/admin/summary',expected:[401,403],headers:{'x-forwarded-user':ownerEmail,'x-forwarded-email':ownerEmail,'x-original-url':'/'}},
 {name:'encoded-admin-route',path:'/api/%61dmin/responses',expected:[401,403,404]},
 {name:'admin-trailing-slash',path:'/admin/',expected:[401,403,404]},
 {name:'public-read-responses',path:'/api/responses',expected:[401,403,404,405]},
 {name:'database-file',path:'/responses.sqlite',expected:[404]},
 {name:'git-config',path:'/.git/config',expected:[403,404]},
 {name:'environment-file',path:'/.env',expected:[403,404]},
 {name:'worker-source',path:'/dist/server/index.js',expected:[404]},
 {name:'cross-origin-submit',path:'/api/responses',method:'PUT',headers:{origin:'https://untrusted.example','content-type':'application/json'},body:'{}',expected:[403]},
 {name:'missing-origin-submit',path:'/api/responses',method:'PUT',headers:{'content-type':'application/json'},body:'{}',expected:[403]},
 {name:'form-content-type',path:'/api/responses',method:'PUT',headers:{origin,'content-type':'text/plain'},body:'{}',expected:[415]},
 {name:'invalid-json',path:'/api/responses',method:'PUT',headers:{origin,'content-type':'application/json'},body:'{',expected:[400]},
 {name:'null-json',path:'/api/responses',method:'PUT',headers:{origin,'content-type':'application/json'},body:'null',expected:[400]},
 {name:'malformed-session',path:'/api/responses',method:'PUT',headers:{origin,'content-type':'application/json',authorization:'Bearer '+randomUUID()+randomUUID()},body:'{}',expected:[400]},
 {name:'oversized-json',path:'/api/responses',method:'PUT',headers:{origin,'content-type':'application/json'},body:JSON.stringify({padding:'x'.repeat(131073)}),expected:[413]},
 {name:'cors-preflight',path:'/api/responses',method:'OPTIONS',headers:{origin:'https://untrusted.example','access-control-request-method':'PUT','access-control-request-headers':'authorization,content-type'},expected:[403,404,405]},
];
const results=[];
for(const p of probes){
 try{
  const r=await fetch(origin+p.path,{method:p.method??'GET',headers:p.headers,body:p.body,redirect:'manual',signal:AbortSignal.timeout(15000)});
  const text=await r.text(),isReviewExport=(()=>{try{return Array.isArray(JSON.parse(text).responses);}catch{return false;}})();
  const result={name:p.name,path:p.path,status:r.status,expected:p.expected,pass:p.expected.includes(r.status)&&!isReviewExport,bytes:Buffer.byteLength(text),sha256:createHash('sha256').update(text).digest('hex'),reviewDataExposed:isReviewExport,allowsOrigin:r.headers.get('access-control-allow-origin'),...(p.name==='anonymous-answer-page'?{csp:r.headers.get('content-security-policy'),cache:r.headers.get('cache-control'),nosniff:r.headers.get('x-content-type-options'),referrer:r.headers.get('referrer-policy')}:{}),...(r.status===503?{genericError:text.includes('保存できませんでした')}:{} )};
  if(p.name==='cors-preflight'&&result.allowsOrigin)result.pass=false;
  results.push(result);console.log(p.name+': '+r.status+' '+(result.pass?'PASS':'REVIEW'));
 }catch(error){results.push({name:p.name,pass:false,error:error.name});console.log(p.name+': '+error.name);}
}
const report={schemaVersion:1,testedAt:new Date().toISOString(),origin,scope:'21 sequential non-destructive requests, no valid answer submissions, no brute force or load testing',results,passed:results.filter(x=>x.pass).length,total:results.length};
await writeFile(process.argv.includes('--after')?'docs/evidence/security-review-2026-11-29/live-probes-after.json':'docs/evidence/security-review-2026-11-29/live-probes.json',JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({passed:report.passed,total:report.total}));
