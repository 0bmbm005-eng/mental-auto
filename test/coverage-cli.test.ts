import { expect, it } from 'vitest';
import { mkdtemp, readFile, writeFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { buildAdviceInput } from '../src/index.js';

it('returns CLI exit 2 when a saved confirmation catches a partially omitted sentence after initially covered', async () => {
  const root = new URL('../docs/evidence/semantic-followup-2026-11-29/', import.meta.url);
  const cases = JSON.parse(await readFile(new URL('confirmation-cases.json', root), 'utf8')).cases;
  const c = cases.find((item: { id: string }) => item.id === 'omitted-clause-u1');
  const primary = JSON.parse(await readFile(new URL('omitted-clause.result.json', root), 'utf8'));
  const confirmation = JSON.parse(await readFile(new URL('confirmation-omitted-clause-u1.result.json', root), 'utf8'));
  const dir = await mkdtemp(join(tmpdir(), 'mental-coverage-cli-'));
  try {
    const inputPath = join(dir, 'input.json'), outputPath = join(dir, 'output.json'), fixturePath = join(dir, 'transport.mjs');
    await writeFile(inputPath, JSON.stringify(buildAdviceInput([{ date: c.item.date, content: c.item.units.map((u: { quote: string }) => u.quote).join('') }])));
    await writeFile(outputPath, JSON.stringify({ schemaVersion: 1, recordedStatements: c.item.claims.map((claim: { text: string }) => ({ date: c.item.date, statement: claim.text })), selfEvaluations: [], repeatedPatterns: [], ruminationNotice: '', nextAction: '' }));
    await writeFile(fixturePath, `import assert from 'node:assert/strict';
const expected=${JSON.stringify({ primaryRequest: c.item.request, primaryResponse: primary.response, confirmationRequest: c.request, confirmationResponse: confirmation.response })};
let calls=0;
globalThis.fetch=async(url,options)=>{
  assert.equal(String(url),'http://127.0.0.1:11434/api/chat');
  const request=JSON.parse(options.body),data=JSON.parse(request.messages[1].content);let content;
  if(request.format.properties.auditId)content=JSON.stringify({auditId:data.auditId,verdict:'supported',evidenceIds:[data.units[0].id]});
  else if(request.format.properties.coveredIds){assert.deepEqual(request,expected.primaryRequest);content=expected.primaryResponse;}
  else{assert.deepEqual(request,expected.confirmationRequest);content=expected.confirmationResponse;}
  calls++;return new Response(JSON.stringify({done:true,done_reason:'stop',message:{content}}));
};
process.on('exit',()=>assert.equal(calls,4));
`);
    const result = spawnSync(process.execPath, ['--import', fixturePath, 'scripts/audit-advice.mjs', inputPath, outputPath, '--run', '--coverage'], { cwd: process.cwd(), encoding: 'utf8' });
    expect(result.stderr).toBe(''); expect(result.status).toBe(2);
    const report = JSON.parse(result.stdout);
    expect(report.groups[0].verdict).toBe('supported');
    expect(report.semanticCoverage.results[0]).toMatchObject({ status: 'reviewed', covered: [], omitted: [{ id: 'u1', quote: '窓を開け、床も拭いた。' }], initialReview: { covered: [{ id: 'u1' }] } });
  } finally { await rm(dir, { recursive: true, force: true }); }
});
