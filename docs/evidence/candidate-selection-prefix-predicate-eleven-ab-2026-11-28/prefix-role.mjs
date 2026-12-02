import {selectPrefixRole as original} from './original-prefix-role.mjs';
export function selectPrefixRole(input,value,chain,evidence=false){
 if(!evidence)return original(input,value,chain);
 if(!value||typeof value!=='object'||Array.isArray(value)||Object.keys(value).length!==2||!Array.isArray(value.prefixRoles))throw Error('Invalid evidence roles');
 for(const r of value.prefixRoles){if(!r||Object.keys(r).length!==3||typeof r.predicateQuote!=='string'||!r.predicateQuote.trim()||Array.from(r.predicateQuote).length>32||!input.quote.includes(r.predicateQuote))throw Error('Predicate not in source');}
 const projected={mentionId:value.mentionId,prefixRoles:value.prefixRoles.map(r=>({pairIndex:r.pairIndex,role:r.role}))};const result=original(input,projected,chain);return {...result,predicateEvidence:value.prefixRoles};
}
