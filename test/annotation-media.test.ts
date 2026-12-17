import {expect,it} from 'vitest';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
// @ts-expect-error browser/Worker module
import {operationGuideResponse} from '../scripts/annotation-collection/media.mjs';
it('serves seekable public video with correct ranges, HEAD, cache validation and invalid-range handling',async()=>{
 const bytes=Uint8Array.from({length:100},(_,i)=>i),etag='"guide-test"';
 const get=(headers={},method='GET')=>operationGuideResponse(new Request('https://example.test/media/operation-guide.mp4',{headers,method}),bytes,etag);
 const full=get();expect(full.status).toBe(200);expect(new Uint8Array(await full.arrayBuffer())).toEqual(bytes);
 const range=get({range:'bytes=10-19'});expect(range.status).toBe(206);expect(range.headers.get('content-range')).toBe('bytes 10-19/100');expect(new Uint8Array(await range.arrayBuffer())).toEqual(bytes.slice(10,20));
 expect(new Uint8Array(await get({range:'bytes=-5'}).arrayBuffer())).toEqual(bytes.slice(-5));
 expect(new Uint8Array(await get({range:'bytes=98-1000'}).arrayBuffer())).toEqual(bytes.slice(98));
 const head=get({},'HEAD');expect(head.headers.get('content-length')).toBe('100');expect(await head.text()).toBe('');
 expect(get({'if-none-match':etag}).status).toBe(304);expect(get({range:'bytes=1-2','if-range':'"older"'}).status).toBe(200);
 for(const range of ['bytes=100-','bytes=20-10','bytes=-0','bytes=','bytes=1-2,3-4','bytes=999999999999999999-']){const response=get({range});expect(response.status).toBe(416);expect(response.headers.get('content-range')).toBe('bytes */100');}
 expect(get({},'POST').status).toBe(405);
});
it('pins the approved MP4 and its unchanged media payload to the supplied source',async()=>{
 const bytes=await readFile('scripts/annotation-collection/assets/operation-guide.mp4');
 const metadata=JSON.parse(await readFile('scripts/annotation-collection/assets/operation-guide.json','utf8'));
 expect(createHash('sha256').update(bytes).digest('hex')).toBe(metadata.mp4Sha256);
 const payload=[];for(let offset=0;offset<bytes.length;){let size=bytes.readUInt32BE(offset),header=8;if(size===1){size=Number(bytes.readBigUInt64BE(offset+8));header=16;}if(size===0)size=bytes.length-offset;if(bytes.toString('ascii',offset+4,offset+8)==='mdat')payload.push(bytes.subarray(offset+header,offset+size));offset+=size;}
 expect(createHash('sha256').update(Buffer.concat(payload)).digest('hex')).toBe(metadata.mediaDataSha256);
 expect(metadata.durationSeconds).toBeCloseTo(25.233333,5);
 expect(metadata.sourceSha256).toBe('68f7359ea43aa8cda7321d43e797a8432d612165272b6b425ab32724fcb4501d');
});
