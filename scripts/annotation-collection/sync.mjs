/** Durable single-flight outbox. A lost HTTP response replays the same operation. */
export function createCollector({read,write,send,status,uuid,changed=()=>{},retry=()=>{}}) {
 let data=read() || {id:uuid(),token:uuid()+uuid(),revision:0,pending:null,acked:null}, busy=false, stopped=false;
 const persist=()=>write(data);
 async function flush(snapshot) {
  if(busy || stopped)return;
  busy=true;
  try{
   let desired=snapshot();
   while(data.pending || (desired && JSON.stringify(desired)!==data.acked)) {
    if(!data.pending){data.pending={...desired,id:data.id,baseRevision:data.revision,operationId:uuid()};}
    persist();
    status('送信中…');
    const response=await send(data.pending,data.token);
    if(!response.ok){if(response.status===429){const seconds=Number(response.headers.get('retry-after'));retry(Number.isFinite(seconds)&&seconds>0?Math.ceil(seconds):60);throw Error('送信が集中しています。待ってから自動で再送します。回答は端末に残っています。');}if(response.status===428)throw Error('回答の準備ができません。Cookieを有効にして、この画面を開き直してください。回答は端末に残っています。');if(response.status===409){stopped=true;const data=await response.json().catch(()=>null);throw Error(data?.error||'別の画面で更新されています。ここでの回答は端末に残っています。');}if(response.status===403){const data=await response.json().catch(()=>null);if(data?.code==='revision-limit'){stopped=true;throw Error(data.error);}}throw Error('通信できません。回答は端末に保存され、再送できます。');}
    const ack=await response.json();
    if(ack.operationId!==data.pending.operationId || ack.revision!==data.pending.baseRevision+1)throw Error('保存結果を確認できません。再送してください。');
    data.revision=ack.revision;
    const {id,baseRevision,operationId,...saved}=data.pending;data.acked=JSON.stringify(saved);data.pending=null;persist();
    desired=snapshot();
   }
   status(data.acked?'サーバーに保存済み':'「次へ」で回答を自動送信');changed();
  }catch(error){status(error.message);}
  finally{busy=false;}
 }
 return {flush,hasStarted:()=>Boolean(data.acked||data.pending),blocked:()=>stopped};
}
