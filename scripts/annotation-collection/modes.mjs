// Display existing safe start/resume paths in language intended for respondents.
const hasEntryProgress=()=>state.completed.some(Boolean)||state.drafts.some(draft=>draft.range||draft.alternatives.length);
function renderEntry(){
 const count=state.completed.filter(Boolean).length,progress=hasEntryProgress(),complete=count===packet.cases.length;
 const first=$('new-respondent-mode'),resume=$('resume-response');
 first.hidden=!restartFromBeginning&&(progress||Boolean(respondentSession));
 resume.hidden=restartFromBeginning||!first.hidden;
 first.textContent=restartFromBeginning?'本番の回答を始める（保存されます）':'初めて回答する方はこちら';
 $('entry-title').textContent=restartFromBeginning?'動作確認用の画面です':complete?'回答は完了しています':progress?'回答の続きがあります':respondentSession?'回答の準備ができました':'回答を始める方へ';
 $('active-mode').textContent=restartFromBeginning?'ここで答えても、回答は保存・集計されません。':complete?'ご協力ありがとうございました。自分の回答を確認・修正できます。':progress?`${count} / ${packet.cases.length}問を記録しています。続きから再開できます。`:respondentSession?'この回答は自動保存されます。下の動画と例題から進んでください。':'初めての方は、下の青いボタンからお進みください。';
 $('entry-help').textContent=restartFromBeginning?'実際に回答する方は、青いボタンから本番用の回答を始めてください。':progress?'続きの場合は、別の回答を作らず、そのまま再開してください。':`ログインは不要です。例題と練習のあと、全${packet.cases.length}問に回答します。途中でも同じブラウザで再開できます。`;
 resume.textContent=complete?'自分の回答を見直す':progress?'回答の続きを開く':'例題・練習へ進む';
 $('check-mode').textContent=restartFromBeginning?'動作確認を最初から':'動作確認をする（回答は保存されません）';
}
const renderBeforeEntry=render;
render=function(){renderBeforeEntry();renderEntry();};
renderEntry();
$('resume-response').onclick=()=>{
 if(hasEntryProgress()){
  leavePractice();
  if(state.completed.every(Boolean))$('review-again').onclick();
  $('answer-app').scrollIntoView?.({block:'start',behavior:'smooth'});
 }else{
  showExample();
  const guide=$('operation-guide-details');
  (guide?.closest('aside')??$('practice-view')).scrollIntoView?.({block:'start',behavior:'smooth'});
 }
};
$('check-mode').onclick=()=>globalThis.location.assign('/?mode=check');
async function startRespondent(){
 const buttons=[$('new-respondent-mode'),$('switch-respondent')];buttons.forEach(button=>button.disabled=true);
 $('mode-notice').textContent='回答を始める準備をしています…';
 try{
  const result=await fetch('/api/new-respondent',{method:'POST',headers:{'content-type':'application/json'},body:'{}'});
  if(result.status===429)throw Error('新しい回答の開始が集中しています。少し待ってからお試しください。');
  if(!result.ok)throw Error('回答を準備できませんでした。今ある回答は残っています。');
  globalThis.location.assign('/?respondent='+crypto.randomUUID());
 }catch(error){$('mode-notice').textContent=error.message;buttons.forEach(button=>button.disabled=false);}
}
$('new-respondent-mode').onclick=startRespondent;
$('switch-respondent').onclick=startRespondent;
