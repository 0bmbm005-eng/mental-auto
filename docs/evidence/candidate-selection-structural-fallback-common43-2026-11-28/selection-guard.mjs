export function selectRankedForTarget(input,value) {
 if(!value || typeof value!=='object' || Array.isArray(value) || Object.keys(value).length!==2 || value.mentionId!==input.selectionTargetId || !Array.isArray(value.rankedQuotes) || value.rankedQuotes.length!==input.candidateQuotes.length || new Set(value.rankedQuotes).size!==input.candidateQuotes.length || !value.rankedQuotes.every(q=>input.candidateQuotes.includes(q)))throw Error('Invalid complete ranking');
 const target=input.nounMentions.find(m=>m.mentionId===input.selectionTargetId),chars=Array.from(input.quote),rejected=[];
 for(let i=0;i<value.rankedQuotes.length;i++){
  const quote=value.rankedQuotes[i],needle=Array.from(quote),starts=[];
  for(let j=0;j<=chars.length-needle.length;j++)if(chars.slice(j,j+needle.length).join('')===quote)starts.push(j);
  if(starts.length!==1)throw Error('Nonunique candidate');
  const start=starts[0],end=start+needle.length;
  if(end===target.start)return {selection:{mentionId:input.selectionTargetId,selectedQuote:quote},outputRank:i+1,start,end,rejected};
  rejected.push({quote,start,end,reason:'candidate end differs from target noun start'});
 }
 throw Error('No target-adjacent candidate in complete ranking');
}
