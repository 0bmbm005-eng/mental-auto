// The note is form provenance, never a respondent's free-written explanation.
export const seedlingQuestionNote='[フォーム自動記録: r1-question-v2／後ろの苗・育てた場所の手がかり]';
export function applySeedlingQuestion(html){
 if(html.includes('const seedlingQuestionNote='))return html;
 const code=`
const seedlingQuestionNote=${JSON.stringify(seedlingQuestionNote)};
const renderBeforeSeedlingQuestion=render;
render=function(){
 renderBeforeSeedlingQuestion();
 if(packet.cases[state.index]?.caseId==='r1'){
  $('question').textContent='後ろの「苗」（黄色）は、どこで育てた苗ですか？';
  $('tap-help').textContent='後ろの黄色い「苗」について、育てた場所の手がかりになる部分を選んでください。最初と最後の言葉を順にタップします。';
 }
};
const commitBeforeSeedlingQuestion=commitAnswer;
commitAnswer=function(packet,state,special=null){
 const index=state.index;
 const result=commitBeforeSeedlingQuestion(packet,state,special);
 if(packet.cases[index]?.caseId==='r1'){
  const item=state.review.items[index];
  item.note=[item.note,seedlingQuestionNote].filter(Boolean).join('\\n');
 }
 return result;
};
render();
`;
 const anchor='</script></body>';
 if(!html.includes(anchor))throw Error('Seedling question script anchor missing');
 return html.replace(anchor,code+anchor);
}
