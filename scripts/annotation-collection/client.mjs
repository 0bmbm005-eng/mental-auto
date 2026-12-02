const collectionKey=storageKey+':outbox';
let confirmedThisVisit=false, participantReady=false, retryTimer=null;
function snapshot(){
 const items=state.review.items.filter((_,i)=>state.completed[i]);
 if(!items.length)return null;
 return {review:{...state.review,items:structuredClone(items)},completedCaseIds:items.map(item=>item.caseId)};
}
const collector=createCollector({
 read:()=>{try{return JSON.parse(localStorage.getItem(collectionKey));}catch{return null;}},
 write:data=>localStorage.setItem(collectionKey,JSON.stringify(data)),
 uuid:()=>crypto.randomUUID(),
 send:async(body,token)=>{
  if(!participantReady){const ready=await fetch('/api/participation',{method:'POST',headers:{'content-type':'application/json'},body:'{}'});if(!ready.ok)return ready;participantReady=true;}
  const result=await fetch('/api/responses',{method:'PUT',headers:{'content-type':'application/json','authorization':'Bearer '+token},body:JSON.stringify(body)});
  if(result.status===428){participantReady=false;const error=await result.clone().json();$('notice').textContent=error.error;}return result;
 },
 retry:seconds=>{clearTimeout(retryTimer);retryTimer=setTimeout(()=>void flush(),Math.max(1,Math.min(seconds,3600))*1000);},
 status:text=>{$('collection-status').textContent=text;},
});
const collectionStatus=document.createElement('span');collectionStatus.id='collection-status';collectionStatus.setAttribute('role','status');
collectionStatus.style.cssText='color:#244c83;font-weight:700;';
$('storage-status').after(collectionStatus);$('storage-status').hidden=true;
const retry=document.createElement('button');retry.type='button';retry.className='text-button';retry.textContent='保存状態を確認・再送';collectionStatus.after(retry);retry.hidden=true;
const flush=()=>{if(collector.hasStarted()||confirmedThisVisit)return collector.flush(snapshot);};
retry.onclick=flush;
for(const id of ['next','unsure','no-description']){
 const previous=$(id).onclick;$(id).onclick=()=>{previous();confirmedThisVisit=true;void flush();};
}
const blindChanged=$('blind').onchange;
$('blind').onchange=()=>{blindChanged();void flush();};
const nameChanged=$('reviewer').oninput;
$('reviewer').oninput=()=>{nameChanged();};
$('reviewer').onchange=()=>void flush();
// Keep manual backup optional; ordinary respondents need no files or naming step.
$('export-top').textContent='保存確認';$('export-top').onclick=flush;
$('export').hidden=true;$('copy').hidden=true;$('copy-top').hidden=true;$('load').closest('label').hidden=true;
$('new-review').hidden=true;
$('storage-status').textContent='端末にも途中保存';
collectionStatus.textContent='「次へ」で回答を自動送信します。';
window.addEventListener('online',()=>void flush());
if(collector.hasStarted())void flush();
