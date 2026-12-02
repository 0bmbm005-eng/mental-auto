// The check mode never initializes a collector. New respondents have distinct durable keys.
$('active-mode').textContent=restartFromBeginning?'動作確認モード：回答は保存・集計されません':respondentSession?'新規回答者モード：この回答を自動保存します':'通常回答：保存した続きから再開します';
$('check-mode').onclick=()=>globalThis.location.assign('/?mode=check');
$('new-respondent-mode').onclick=async()=>{
 const button=$('new-respondent-mode');button.disabled=true;$('mode-notice').textContent='新しい回答者の準備中…';
 try{
  const result=await fetch('/api/admin/new-respondent',{method:'POST',headers:{'content-type':'application/json'},body:'{}'});
  if(result.status===403||result.status===401){$('mode-login').hidden=false;throw Error('新規回答者を始めるには、この端末の所有者がログインしてください。');}
  if(!result.ok)throw Error('新しい回答者を準備できませんでした。前の回答は保持されています。');
  globalThis.location.assign('/?respondent='+crypto.randomUUID());
 }catch(error){$('mode-notice').textContent=error.message;button.disabled=false;}
};
