import { readFile } from 'node:fs/promises';
import { selectCandidates, type SelectionRequest } from '../src/candidate-selection.js';

const [mode = 'preview', count = '1', endpoint = 'http://127.0.0.1:11435/api/chat'] = process.argv.slice(2);
if (!['preview', 'run'].includes(mode) || !['1', '2'].includes(count) || process.argv.length > 5)
  throw new Error('Usage: npx tsx scripts/candidate-selection.ts preview|run 1|2 [endpoint]');
const fixtures = new URL('../test/fixtures/candidate-selection/', import.meta.url);
const requests: Record<string, SelectionRequest> = JSON.parse(await readFile(new URL('requests.json', fixtures), 'utf8'));
if (mode === 'preview') console.log(JSON.stringify(Object.values(requests), null, 2));
else {
  const url = new URL(endpoint);
  if (!['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname) || url.protocol !== 'http:' || url.username || url.password)
    throw new Error('Expected a local HTTP Ollama endpoint');
  const start = performance.now();
  const results = await selectCandidates(Object.values(requests), Number(count) as 1 | 2, async request => {
    const response = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request), signal: AbortSignal.timeout(120_000) });
    if (!response.ok) throw new Error(`Ollama HTTP ${response.status}`);
    const raw = await response.json() as { done?: boolean; done_reason?: string; message?: { content?: string } };
    if (raw.done !== true || raw.done_reason !== 'stop' || typeof raw.message?.content !== 'string')
      throw new Error('Incomplete Ollama response');
    return raw.message.content;
  });
  const elapsedSeconds = (performance.now() - start) / 1000;
  // Gold is loaded only after inference and is never sent to Ollama.
  const gold = JSON.parse(await readFile(new URL('expected.json', fixtures), 'utf8'));
  const bySource = Object.fromEntries(Object.entries(requests).map(([id, request]) => [JSON.parse(request.messages.find(m => m.role === 'user')!.content).sourceId, gold[id]]));
  const scored = results.map(result => ({ ...result, pass: result.ok &&
    result.selection.selectedQuote === bySource[result.caseId].expectedQuote &&
    result.selection.start === bySource[result.caseId].expectedSpan[0] &&
    result.selection.end === bySource[result.caseId].expectedSpan[1] }));
  console.log(JSON.stringify({ elapsedSeconds, results: scored }, null, 2));
  if (scored.some(result => !result.pass)) process.exitCode = 1;
}
