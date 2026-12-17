import {readFile} from 'node:fs/promises';
import {expect,it} from 'vitest';
// @ts-expect-error buildless HTML generator
import {buildCollectionHtml} from '../scripts/annotation-collection/build.mjs';
it('shows the approved guide between modes and the example without autoplay',async()=>{
 const input=await readFile('docs/evidence/review-completion-2026-11-29/human-inputs.json','utf8');
 const ordinary=await buildCollectionHtml(input,{operationGuide:false});expect(ordinary).not.toContain('id="operation-guide-details"');expect(ordinary).not.toContain('/media/operation-guide.mp4');
 const sample=await buildCollectionHtml(input);
 expect(sample.indexOf('aria-label="回答の開始"')).toBeLessThan(sample.indexOf('id="operation-guide-details"'));
 expect(sample.indexOf('id="operation-guide-details"')).toBeLessThan(sample.indexOf('id="example-view"'));
 expect(sample).toContain('media-src \'self\'');expect(sample).toContain('約25秒・タップして開く');
 const video=sample.match(/<video\b[^>]+>/)![0];expect(video).toContain('controls');expect(video).toContain('playsinline');expect(video).toContain('preload="none"');expect(video).not.toContain('autoplay');
 expect(sample).not.toMatch(/<details id="operation-guide-details"[^>]*\sopen(?:[\s=>])/);
 expect(sample).toContain('あなたの回答一覧');expect(sample).toContain('ご協力ありがとうございました。');
});
