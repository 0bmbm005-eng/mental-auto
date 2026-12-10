import {createHandler} from './server.mjs';
export function createLocationTrialHandler(options){
 const handler=createHandler(options),base='/trial/seedlings';
 return (request,env)=>{
  const url=new URL(request.url);
  if(url.pathname!==base&&!url.pathname.startsWith(base+'/'))return new Response(null,{status:404});
  url.pathname=url.pathname.slice(base.length)||'/';
  return handler(new Request(url,request),env);
 };
}
