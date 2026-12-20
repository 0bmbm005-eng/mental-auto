import {it} from 'vitest';
import assert from 'node:assert/strict';
import {checkResult} from './traffic.mjs';
it('keeps unknown traffic and missing or extra chats blocking',()=>{
const get={method:'GET',path:'/api/codex/v1/responses',status:426};
const list={method:'GET',path:'/api/codex/v1/models?client_version=0.178.0',status:200};
const chat={method:'POST',path:'/api/chat',status:200};
const before=recent=>checkResult('Ollama API traffic observed within the last 5 minutes',{recent});
const after=events=>checkResult('Unexpected or unconfirmed Ollama API traffic',{events},1);
assert.equal(before([get,list]),null);
assert.equal(after([get,list,chat]),null);
for(const other of [chat,{...get,status:200},{...list,method:'POST'},{...list,path:'/api/version'},{...chat,status:500}]){
  assert.ok(before([get,other]));
  assert.ok(after([get,chat,other]));
}
assert.ok(after([list]));
assert.ok(checkResult('log error',{},0));
});
