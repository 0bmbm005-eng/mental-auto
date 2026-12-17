export function selectPairwiseForTarget(input,value){
 const pairs=input.candidatePairs;
 if(!value||typeof value!=='object'||Array.isArray(value)||Object.keys(value).length!==2||value.mentionId!==input.selectionTargetId||!value.pairwiseWinners||typeof value.pairwiseWinners!=='object'||Array.isArray(value.pairwiseWinners)||Object.keys(value.pairwiseWinners).length!==pairs.length)throw Error('Invalid pairwise response');
 const wins=new Map(input.candidateQuotes.map(q=>[q,0]));
 for(const pair of pairs){const q=value.pairwiseWinners[pair.pairId];if(q!==pair.leftQuote&&q!==pair.rightQuote)throw Error('Missing or invalid pair winner');wins.set(q,wins.get(q)+1);}
 const target=input.nounMentions.find(m=>m.mentionId===input.selectionTargetId),chars=Array.from(input.quote),scores=[];
 for(const [quote,count] of wins){const needle=Array.from(quote),starts=[];for(let j=0;j<=chars.length-needle.length;j++)if(chars.slice(j,j+needle.length).join('')===quote)starts.push(j);if(starts.length!==1)throw Error('Nonunique candidate');const start=starts[0],end=start+needle.length;scores.push({quote,wins:count,start,end,eligible:end===target.start});}
 const eligible=scores.filter(x=>x.eligible),maximum=eligible.length?Math.max(...eligible.map(x=>x.wins)):null,top=eligible.filter(x=>x.wins===maximum);
 return {selection:top.length===1?{mentionId:input.selectionTargetId,selectedQuote:top[0].quote}:null,scores,maximumWins:maximum,uniqueWinner:top.length===1};
}
