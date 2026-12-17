import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {buildAdviceInput} from '../../../dist/index.js';
import {prepareCoverageReview,reviewCoverage} from '../../../dist/coverage-review.js';
import {postReview} from '../../../dist/semantic-review.js';
const root=new URL('.',import.meta.url),hash=x=>createHash('sha256').update(x).digest('hex'),save=(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n',{flag:'wx'});
if(process.argv[2]==='--prepare'){
 const cases=[['heading','# 今日は朝食を取れなかった'],['negation','戸締まりは確認しなかった。'],['frequency','毎週二度、図書館へ通った。']].map(([id,content])=>({id,input:buildAdviceInput([{date:'2026-11-29',content}]),output:JSON.stringify({schemaVersion:1,recordedStatements:[],selfEvaluations:[],repeatedPatterns:[],ruminationNotice:'',nextAction:''}),expected:'omitted'}));
 await save('noncontent-cases.json',{annotation:'Controlled faulty initial nonContent partition; three fresh author cases, not independent gold or primary-partition accuracy.',cases});await save('noncontent-freeze.json',{cases:hash(await readFile(new URL('noncontent-cases.json',root)))});
}else{
 const bytes=await readFile(new URL('noncontent-cases.json',root));assert.equal(hash(bytes),JSON.parse(await readFile(new URL('noncontent-freeze.json',root))).cases);
 for(const c of JSON.parse(bytes).cases){const calls=[],item=prepareCoverageReview(c.input,c.output)[0];await save('noncontent-'+c.id+'.attempt.json',{startedUTC:new Date().toISOString()});const result=await reviewCoverage(c.input,c.output,true,async request=>{let response,origin;if(request.format.properties.coveredIds){origin='injected-fault';response=JSON.stringify({coverageId:item.coverageId,coveredIds:[],omittedIds:[],uncertainIds:[],nonContentIds:item.units.map(u=>u.id)});}else{origin='live';response=await postReview(request);}calls.push({request,response,origin});return response;});await save('noncontent-'+c.id+'.result.json',{result,calls,exact:result.results[0].omitted.length===item.units.length});console.log(c.id,result.results[0].omitted.length===item.units.length);}
}
