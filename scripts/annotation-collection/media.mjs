/** Serves only the public operation guide; never reads respondent data. */
export function operationGuideResponse(request, bytes, etag) {
 const headers={'content-type':'video/mp4','accept-ranges':'bytes','cache-control':'public, max-age=3600','x-content-type-options':'nosniff',etag};
 if(!['GET','HEAD'].includes(request.method))return new Response(null,{status:405,headers:{...headers,allow:'GET, HEAD'}});
 if(request.headers.get('if-none-match')===etag)return new Response(null,{status:304,headers});
 let start=0,end=bytes.length-1,status=200;
 const range=request.method==='GET'&&(!request.headers.has('if-range')||request.headers.get('if-range')===etag)?request.headers.get('range'):null;
 if(range){
  const match=/^bytes=(\d*)-(\d*)$/.exec(range);
  const invalid=()=>new Response(null,{status:416,headers:{...headers,'content-range':`bytes */${bytes.length}`}});
  if(!match||!match[1]&&!match[2])return invalid();
  if(!match[1]){const suffix=Number(match[2]);if(!Number.isSafeInteger(suffix)||suffix<1)return invalid();start=Math.max(0,bytes.length-suffix);}
  else{start=Number(match[1]);if(match[2])end=Math.min(end,Number(match[2]));}
  if(!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||start>end||start>=bytes.length)return invalid();
  status=206;headers['content-range']=`bytes ${start}-${end}/${bytes.length}`;
 }
 headers['content-length']=String(end-start+1);
 return new Response(request.method==='HEAD'?null:bytes.subarray(start,end+1),{status,headers});
}
