import {createServer} from 'node:http';
import {fileURLToPath} from 'node:url';
import {localDatabase} from './scripts/local-db.mjs';
import {readFile,mkdir} from 'node:fs/promises';
import worker from './dist/server/index.js';
await mkdir(new URL('.local/',import.meta.url),{recursive:true});
const DB=localDatabase(new URL('.local/responses.sqlite',import.meta.url),fileURLToPath(new URL('drizzle/0000_initial.sql',import.meta.url)));
const server=createServer(async(req,res)=>{try{
 const body=[];for await(const chunk of req)body.push(chunk);
 // Local preview only: simulate the hosting identity on /admin. Never ship this adapter to Worker.
 const path=new URL(req.url,'http://127.0.0.1:4178').pathname,headers=new Headers(req.headers);
 headers.set('cf-connecting-ip','127.0.0.1');
 headers.delete('oai-authenticated-user-id');headers.delete('oai-authenticated-user-email');
 if(path==='/admin'||path.startsWith('/api/admin/')){headers.set('oai-authenticated-user-id','local-owner');headers.set('oai-authenticated-user-email','local@example.test');}
 const request=new Request('http://127.0.0.1:4178'+req.url,{method:req.method,headers,...(body.length?{body:Buffer.concat(body),duplex:'half'}:{})});
 const response=await worker.fetch(request,{DB,COLLECTION_OWNER_EMAIL:'local@example.test',COLLECTION_ABUSE_SECRET:'preview-only-abuse-key-with-at-least-32-bytes'});
 res.writeHead(response.status,Object.fromEntries(response.headers));res.end(Buffer.from(await response.arrayBuffer()));
}catch(e){res.writeHead(500);res.end('Preview unavailable');console.error(e.message);}});
server.listen(4178,'127.0.0.1',()=>console.log('Local: http://127.0.0.1:4178 (preview identity only; local data)'));
