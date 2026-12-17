export function selectPrefixRole(input,value,chain){
 if(!value||Object.keys(value).length!==2||value.mentionId!==input.selectionTargetId||!Array.isArray(value.prefixRoles)||value.prefixRoles.length!==chain.length-1)throw Error('Invalid prefix roles');
 const map=new Map();for(const r of value.prefixRoles){if(!r||Object.keys(r).length!==2||!Number.isInteger(r.pairIndex)||r.pairIndex<1||r.pairIndex>=chain.length||map.has(r.pairIndex)||!['modifier','main','connector'].includes(r.role))throw Error('Invalid/duplicate role index');map.set(r.pairIndex,r.role);}
 let index=chain.length-1;for(let i=0;i<chain.length-1;i++){if(map.get(i+1)==='modifier'){index=i;break;}}
 return {selection:{mentionId:input.selectionTargetId,selectedQuote:chain[index]},chosenChainIndex:index,prefixRoles:value.prefixRoles};
}
