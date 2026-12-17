import { appendFile, mkdtemp, rename, rm, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { afterEach, expect, it } from 'vitest';
import { createEvaluationTraffic, parseOllamaTraffic, parseProxyTraffic, verifiedCloudForwarding } from '../src/ollama-evaluation-log.js';
const roots: string[] = [];
const log = (time: string, path = '/api/chat') => `[GIN] 2026/11/30 - ${time} | 200 | 2.15s | 127.0.0.1 | POST "${path}"\n`;
async function setup(text = log('12:00:00')) {
  const root = await mkdtemp(join(tmpdir(), 'traffic-test-')); roots.push(root);
  const path = join(root, 'server.log'); await writeFile(path, text);
  return { path, monitor: createEvaluationTraffic(path, () => Date.parse('2026-11-30T12:10:00+09:00')) };
}
afterEach(async () => { await Promise.all(roots.splice(0).map(root => rm(root, { recursive: true, force: true }))); });
it('parses JST API events and refuses unrecognized formats', () => {
  expect(parseOllamaTraffic(log('12:00:00', '/api/codex/v1/responses'))[0]).toMatchObject({ path: '/api/codex/v1/responses', method: 'POST', status: 200, time: Date.parse('2026-11-30T12:00:00+09:00') });
  expect(() => parseOllamaTraffic('[GIN] broken')).toThrow();
});
it('blocks recent foreign traffic and requires a readable complete API history', async () => {
  const { path, monitor } = await setup(log('12:09:59', '/api/codex/v1/responses'));
  expect(await monitor.preflight()).toContain('last 5 minutes');
  expect(await createEvaluationTraffic(path + '-missing').preflight()).toContain('ENOENT');
  await writeFile(path, 'starting\n'); expect(await createEvaluationTraffic(path).preflight()).toContain('No API history');
  await writeFile(path, log('12:00:00').trimEnd()); expect(await createEvaluationTraffic(path).preflight()).toContain('Incomplete');
});
it('accepts one expected chat, detects other routes and extra same-route calls', async () => {
  const { path, monitor } = await setup(); expect(await monitor.preflight()).toBeNull();
  expect(await monitor.check(0)).toBeNull();
  await appendFile(path, log('12:10:01')); expect(await monitor.check(1)).toBeNull();
  await appendFile(path, log('12:10:02', '/api/codex/v1/responses')); expect(await monitor.check(1)).not.toBeNull();
  await appendFile(path, log('12:10:03') + log('12:10:04')); expect(await monitor.check(1)).not.toBeNull();
});
it('fails closed when logs rotate or truncate and before preflight', async () => {
  const { path, monitor } = await setup(); expect(await monitor.check(0)).not.toBeNull();
  expect(await monitor.preflight()).toBeNull();
  await rename(path, path + '.old'); await writeFile(path, log('12:00:00'));
  expect(await monitor.check(0)).toContain('rotated');
  const second = createEvaluationTraffic(path, () => Date.parse('2026-11-30T12:10:00+09:00'));
  expect(await second.preflight()).toBeNull(); await writeFile(path, ''); expect(await second.check(0)).toContain('truncated');
});
const cloud = (time: string, route = 'chatgpt', duration = '2.15s') => `2026-11-30T${time}+09:00 route=${route} model="gpt-6.1-sol" method=POST path=/v1/responses status=200 duration=${duration} result=canceled\n`;
it('separates uniquely correlated ChatGPT forwarding from one native evaluation request', async () => {
  const { path } = await setup(log('12:00:00') + log('12:09:59', '/api/codex/v1/responses'));
  const proxy = path + '.proxy'; await writeFile(proxy, cloud('12:09:59'));
  const monitor = createEvaluationTraffic(path, () => Date.parse('2026-11-30T12:10:00+09:00'), proxy);
  expect(await monitor.preflight()).toBeNull();
  expect(monitor.audit[0]).toMatchObject({ recent: [], forwarded: [{ proxy: { route: 'chatgpt' } }] });
  await appendFile(path, log('12:10:01', '/api/codex/v1/responses') + log('12:10:02'));
  await appendFile(proxy, cloud('12:10:01'));
  expect(await monitor.check(1)).toBeNull();
  await appendFile(path, log('12:10:03') + log('12:10:04'));
  expect(await monitor.check(1)).not.toBeNull();
});
it('does not exempt Ollama routes, unmatched durations, ambiguous matches or missing proxy logs', async () => {
  for (const lines of [cloud('12:09:59', 'ollama'), cloud('12:09:59', 'chatgpt', '3s'), cloud('12:09:59') + cloud('12:09:59')]) {
    const { path } = await setup(log('12:09:59', '/api/codex/v1/responses'));
    const proxy = path + '.proxy'; await writeFile(proxy, lines);
    expect(await createEvaluationTraffic(path, () => Date.parse('2026-11-30T12:10:00+09:00'), proxy).preflight()).not.toBeNull();
  }
  const { path } = await setup();
  expect(await createEvaluationTraffic(path, undefined, path + '.missing').preflight()).toContain('ENOENT');
});
it('keeps proxy log rotation a stop condition', async () => {
  const { path } = await setup(); const proxy = path + '.proxy'; await writeFile(proxy, cloud('12:00:00'));
  const monitor = createEvaluationTraffic(path, () => Date.parse('2026-11-30T12:10:00+09:00'), proxy);
  expect(await monitor.preflight()).toBeNull();
  await rename(proxy, proxy + '.old'); await writeFile(proxy, '');
  expect(await monitor.check(0)).toContain('rotated');
});
it('parses duration units and refuses unverified forwarding metadata', () => {
  expect(parseProxyTraffic(cloud('12:00:00', 'chatgpt', '1m2.5s'))[0].durationMs).toBe(62500);
  const server = parseOllamaTraffic(log('12:00:00', '/api/codex/v1/responses'))[0];
  const proxy = parseProxyTraffic(cloud('12:00:00'))[0];
  expect(verifiedCloudForwarding({ server, proxy })).toBe(true);
  expect(verifiedCloudForwarding({ server: { ...server, durationMs: 80000 }, proxy: { ...proxy, durationMs: 84357 } })).toBe(true);
  expect(verifiedCloudForwarding({ server, proxy: { ...proxy, route: 'ollama' } })).toBe(false);
  expect(() => parseProxyTraffic('broken')).toThrow();
});
