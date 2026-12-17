import fs from 'node:fs';
import {createExperimentalPatterns} from '/Users/kei/projects/mental-auto/dist/experimental-patterns.js';
process.env.MENTAL_AUTO_PYTHON='/private/tmp/mental-auto-eval-20261130/bin/python';
const root='/private/tmp/mental-auto-followup-20261130';
const make=(id,a,b,summaries)=>({id,logs:[{date:'2026-07-01',content:a},{date:'2026-07-02',content:b}],expected:summaries.map(summary=>({summary,evidenceDates:['2026-07-01','2026-07-02']}))});
const baseSuite=[
make('V1','台所の流しを拭いた。','キッチンのシンクを拭いた。',['台所の流しを拭く']),
make('V2','玄関の窓を拭いた。','昨日と同じ窓を拭いた。',['玄関の窓を拭く']),
make('V3','玄関の窓を拭いた。寝室の窓を拭いた。','昨日と同じ窓を拭いた。',[]),
make('V4','鏡を拭き、床を掃く予定だった。','鏡を拭き、床を掃く予定だった。',[]),
make('V5','机は拭かなかった。棚は片付けた。','机を拭いた。棚を片付けた。',['棚を片付ける']),
make('V6','玄関の鏡を拭いた。寝室の鏡を拭いた。','鏡を拭いた。',[])
] ;const suite=[...baseSuite,...JSON.parse(fs.readFileSync(root+'/controls.json'))];fs.writeFileSync(root+'/fixed-cases.json',JSON.stringify(suite,null,2));
const rows=[],calls=[];const canonical=x=>JSON.stringify([...x].sort((a,b)=>a.summary.localeCompare(b.summary)));
for(const c of suite)for(let trial=1;trial<=3;trial++){const extractions=[];let d=0;const extractor=await createExperimentalPatterns(async request=>{if(request.format.properties.actions)request.messages[0].content+=fs.readFileSync(root+'/scope.txt','utf8');const response=await fetch('http://127.0.0.1:11434/api/chat',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(request),signal:AbortSignal.timeout(300000)});const raw=await response.json();calls.push({id:c.id,trial,request,response:raw});fs.writeFileSync(root+'/fixed-calls.json',JSON.stringify(calls,null,2));if(!response.ok)throw Error('HTTP '+response.status);if(request.format.properties.actions)extractions.push({date:c.logs[d++].date,...JSON.parse(raw.message.content)});return raw.message.content;});let row={id:c.id,trial};try{row.patterns=await extractor(c.logs,'qwen3.5:9b');row.pass=canonical(row.patterns)===canonical(c.expected);}catch(e){row.error=String(e);row.pass=false;}row.extractions=extractions;rows.push(row);fs.writeFileSync(root+'/fixed-results.json',JSON.stringify(rows,null,2));console.log(JSON.stringify(row));}
