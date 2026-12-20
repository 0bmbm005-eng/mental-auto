/** Offline transport fixture for documentation execution, never a quality judge. */
function value(schema) {
  if ('const' in schema) return schema.const;
  if (schema.enum) return schema.enum[0];
  if (schema.type === 'array') return [];
  if (schema.type === 'object') return Object.fromEntries(Object.entries(schema.properties).map(([k,s])=>[k,value(s)]));
  if (schema.type === 'number' || schema.type === 'integer') return schema.minimum ?? 0;
  if (schema.type === 'boolean') return false;
  return '';
}
globalThis.fetch = async (url, options) => {
  if (String(url) === "http://127.0.0.1:11434/api/ps" && (options?.method ?? "GET") === "GET") {
    return Response.json({ models: [] });
  }
  if (!/^http:\/\/127\.0\.0\.1:1143[45]\/api\/chat$/.test(String(url))) throw new Error('Documentation fixture forbids network: '+url);
  const request=JSON.parse(options.body), schema=request.format;
  let content=value(schema);
  if(schema.properties?.selectedQuote&&schema.properties?.mentionId&&!schema.properties.caseId){const data=JSON.parse(request.messages.at(-1).content);content={mentionId:data.selectionTargetId,selectedQuote:data.candidateQuotes[0]};}
  if(schema.properties?.auditId) content={auditId:schema.properties.auditId.enum[0],verdict:'unsupported',evidenceIds:[]};
  if(schema.properties?.unitId&&schema.properties?.verdict) {const data=JSON.parse(request.messages.at(-1).content);content={coverageId:data.coverageId,unitId:data.unitId,verdict:'uncertain',missingQuotes:[]};}
  if(schema.properties?.disposition) content={requestId:schema.properties.requestId.enum[0],disposition:'uncertain',candidateIds:[]};
  if(schema.properties?.coveredIds) { const data=JSON.parse(request.messages.at(-1).content); content={coverageId:data.coverageId,coveredIds:[],omittedIds:[],uncertainIds:data.units.map(u=>u.id),nonContentIds:[]}; }
  return new Response(JSON.stringify({done:true,done_reason:'stop',message:{content:JSON.stringify(content)}}),{status:200});
};
