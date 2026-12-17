import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {buildCollectionHtml} from './build.mjs';

export const locationTrialBase='/trial/seedlings';
// A distinct task/version: never reuse the original modifier-annotation packet hash.
export const locationTrialText=JSON.stringify({task:'seedling-location-cues',version:1,cases:[5,16].map((start,i)=>({caseId:`seedling-location-v1-${i+1}`,source:'庭で育てた苗を並べ、温室で育てた苗を運んだ。',target:{coreQuote:'苗',start,end:start+1,mentionId:`seedling-location-v1-${i+1}:target`}}))});
export const locationTrialPacket={...JSON.parse(locationTrialText),sourceSha256:createHash('sha256').update(locationTrialText).digest('hex')};
export function scopeLocationTrial(html){
 return html.replaceAll("'/api/",`'${locationTrialBase}/api/`).replaceAll("'/?",`'${locationTrialBase}?`).replaceAll('return_to=%2Fadmin',`return_to=${encodeURIComponent(locationTrialBase+'/admin')}`);
}
export async function buildLocationTrial(){
 let html=await buildCollectionHtml(locationTrialText,{operationGuide:false});
 const original="$('question').textContent = `「${input.target.coreQuote}」を説明している部分を選んでください。`;";
 if(!html.includes(original))throw Error('Location trial question anchor missing');
 html=html.replace(original,"$('question').textContent = `この文の${state.index===0?'前の':'後ろの'}「苗」（黄色）は、どこで育てた苗ですか？`;");
 html=html.replaceAll('黄色い言葉を説明している部分を、文の中から選んでください。','黄色い苗をどこで育てたか、手がかりになる部分を文の中から選んでください。');
 html=html.replaceAll('「どんなもの・どのものか」が分かる部分です。','この2問は、育てた場所の手がかりを尋ねます。');
 html=html.replace('黄色い言葉が「どんなもの・どのものか」を説明している部分を選んでください。','黄色い苗をどこで育てたか、手がかりになる部分を選んでください。');
 html=html.replace('下の動画と例題から進んでください。','下の例題から進んでください。');
 html=html.replace('</script></body>',"\nconst locationRender=render; render=function(){locationRender();if(packet.cases[state.index])$('tap-help').textContent='どこで育てたか、手がかりになる部分の最初と最後をタップしてください。';};render();\n</script></body>");
 html=html.replace('<title>ことばの範囲チェック</title>','<title>苗の場所の手がかり・回答2問</title>');
 return {html:scopeLocationTrial(html),adminHtml:scopeLocationTrial(await readFile(new URL('./admin.html',import.meta.url),'utf8')),packet:locationTrialPacket};
}
