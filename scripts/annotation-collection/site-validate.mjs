import {readFile} from 'node:fs/promises';
const text=await readFile(new URL('../dist/server/index.js',import.meta.url),'utf8');
for(const secret of ['local@example.test','site-owner','127.0.0.1:4178'])if(text.includes(secret))throw Error('Preview identity leaked');
if(/^import /m.test(text))throw Error('Worker must be self-contained');
const worker=await import(new URL('../dist/server/index.js',import.meta.url));
const admin=await worker.default.fetch(new Request('https://example.test/api/admin/responses'),{COLLECTION_OWNER_EMAIL:'owner@example.test'});
if(admin.status!==403)throw Error('Anonymous admin exposed');
const page=await worker.default.fetch(new Request('https://example.test/'),{});
if(page.status!==200 || !(await page.text()).includes('回答を自動送信'))throw Error('Answer page missing');
console.log('Artifact self-contained; anonymous admin denied; answer page ready.');

const video=await worker.default.fetch(new Request('https://example.test/media/operation-guide.mp4',{headers:{range:'bytes=0-31'}}),{});
if(video.status!==206||video.headers.get('content-type')!=='video/mp4'||(await video.arrayBuffer()).byteLength!==32)throw Error('Operation guide range response missing');
const head=await worker.default.fetch(new Request('https://example.test/media/operation-guide.mp4',{method:'HEAD'}),{});
if(head.status!==200||Number(head.headers.get('content-length'))<1000)throw Error('Operation guide missing');
console.log('Public video and byte ranges ready.');

const trial=await worker.default.fetch(new Request('https://example.test/trial/seedlings'),{});
const trialHtml=await trial.text();
if(trial.status!==200||!trialHtml.includes('どこで育てた苗ですか')||!trialHtml.includes('/trial/seedlings/api/responses')||!trialHtml.includes('全${packet.cases.length}問'))throw Error('Isolated location trial missing');
const trialPost=await worker.default.fetch(new Request('https://example.test/trial/seedlings',{method:'POST'}),{});
if(trialPost.status!==404)throw Error('Trial accepted writes');
const trialAdmin=await worker.default.fetch(new Request('https://example.test/trial/seedlings/api/admin/responses'),{});
if(trialAdmin.status!==403)throw Error('Location trial admin exposed');
console.log('Separately collected two-question location trial ready.');

const mainQuestion=await worker.default.fetch(new Request('https://example.test/?mode=check'),{});
const mainQuestionHtml=await mainQuestion.text();
if(!mainQuestionHtml.includes('後ろの「苗」（黄色）は、どこで育てた苗ですか？')||!mainQuestionHtml.includes('r1-question-v2'))throw Error('Main seedling question missing');
console.log('Main questionnaire uses the clarified second-seedling question.');

for(const path of ['/?mode=check','/trial/seedlings?mode=check']){
 const html=await (await worker.default.fetch(new Request('https://example.test'+path),{})).text();
 if(!html.includes('<p id="full-sentence"></p><h2 id="question-label" class="context-heading">問題</h2><h1 id="question"></h1></article>')||(html.match(/id="question"/g)||[]).length!==1||!html.includes('text-decoration-color:#d93025'))throw Error('Question card layout missing');
}
console.log('Question below source in the same card, with label and red underline.');
