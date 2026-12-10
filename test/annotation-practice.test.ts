import { readFile } from 'node:fs/promises';
import { randomUUID } from 'node:crypto';
import { createContext, runInContext } from 'node:vm';
import { expect, it, vi } from 'vitest';
// @ts-expect-error buildless HTML generator
import { buildCollectionHtml } from '../scripts/annotation-collection/build.mjs';

it('runs practice feedback without changing or sending real answers, then resumes real collection', async () => {
  const text = await readFile('docs/evidence/review-completion-2026-11-29/human-inputs.json', 'utf8');
  const html = await buildCollectionHtml(text);
  class Element {
    children: Element[] = []; textContent = ''; value = ''; checked = false; hidden = false; disabled = false;
    id = ''; dataset = {}; style = {}; onclick?: () => unknown;
    append(...nodes: Element[]) { this.children.push(...nodes); }
    replaceChildren() { this.children = []; }
    setAttribute() {} after(...nodes: Element[]) { for (const node of nodes) if (node.id) els.set(node.id, node); } closest() { return new Element(); }
    click() { return this.disabled ? undefined : this.onclick?.(); }
  }
  const els = new Map([...html.matchAll(/\bid="([^"]+)"/g)].map(m => [m[1], new Element()]));
  const el = (id: string) => els.get(id)!;
  el('packet').textContent = html.match(/<script id="packet" type="application\/json">([\s\S]*?)<\/script>/)![1];
  const disk = new Map<string, string>(), requests: string[] = [];
  // A skip flag saved by older versions must not bypass the initial practice.
  const sha = JSON.parse(el('packet').textContent).sourceSha256;
  disk.set('mental-auto:annotation-collection:v1:' + sha + ':practice-seen', '1');
  const context = createContext({
    document: { getElementById: el, createElement: () => new Element(), createTextNode: (textContent: string) => Object.assign(new Element(), { textContent }) },
    localStorage: { getItem: (key: string) => disk.get(key) ?? null, setItem: (key: string, value: string) => disk.set(key, value) },
    window: { scrollTo() {}, addEventListener() {} }, navigator: {}, crypto: { randomUUID },
    structuredClone, Intl, setTimeout: () => 0, clearTimeout() {},
    fetch: async (url: string, options: { body: string }) => {
      requests.push(url);
      if (url === '/api/participation') return new Response('{}');
      const body = JSON.parse(options.body);
      return new Response(JSON.stringify({ operationId: body.operationId, revision: body.baseRevision + 1 }));
    },
  });
  runInContext(html.match(/<script type="module">([\s\S]*?)<\/script>/)![1], context);
  const realState = () => JSON.parse(runInContext('JSON.stringify(state)', context));
  const original = realState();
  expect(el('answer-app').hidden).toBe(true);
  expect(el('example-view').hidden).toBe(false);
  expect(el('practice-exercise').hidden).toBe(true);
  el('example-skip').click();
  expect(el('answer-app').hidden).toBe(false);
  expect(realState().index).toBe(0);
  expect(realState()).toEqual(original); expect(requests).toEqual([]);
  // Exercise the other route from the same introductory example.
  runInContext('showExample()', context);
  expect(el('example-view').hidden).toBe(false);
  el('example-start').click();
  expect(el('example-view').hidden).toBe(true);
  expect(el('practice-exercise').hidden).toBe(false);
  expect(els.has('practice-skip')).toBe(true);
  el('practice-next').click();
  expect(el('practice-progress').textContent).toBe('練習 1 / 1');
  expect(runInContext('practiceExamples.length', context)).toBe(1);
  el('practice-skip').click();
  expect(el('answer-app').hidden).toBe(false);
  expect(realState()).toEqual(original); expect(requests).toEqual([]);
  el('practice-open').click();
  expect(el('practice-question').textContent).toBe('「パン」を説明している部分を選んでください。');
  el('practice-none').click();
  expect(el('practice-check').disabled).toBe(false);
  el('practice-check').click();
  expect(el('practice-feedback').textContent).toContain('答え方を確認しましょう');
  el('practice-reset').click();
  // An incomplete selection gets an explanation, not a real annotation.
  el('practice-sentence').children[0].click(); el('practice-check').click();
  expect(el('practice-feedback').textContent).toContain('答え方を確認しましょう');
  el('practice-reset').click();
  el('practice-sentence').children[0].click();
  el('practice-sentence').children.at(-3)!.click();
  expect(el('practice-selection').textContent).toBe('昨日焼いた');
  el('practice-check').click();
  expect(el('practice-feedback').textContent).toContain('その答えで大丈夫');
  expect(el('practice-next').textContent).toBe('本番の第1問へ');
  expect(realState()).toEqual(original); expect(requests).toEqual([]);
  el('practice-next').click();
  expect(el('answer-app').hidden).toBe(false);
  expect(realState().index).toBe(0);
  expect(realState().completed.some(Boolean)).toBe(false);
  const target = JSON.parse(text).cases[0].target.coreQuote;
  expect(el('question').textContent).toBe(`「${target}」を説明している部分を選んでください。`);
  el('sentence').children[0].click(); el('next').click();
  await vi.waitFor(() => expect(requests).toContain('/api/responses'));
  const answered = realState();
  expect(answered.completed.filter(Boolean)).toHaveLength(1);
  el('practice-open').click();
  el('practice-skip').click();
  expect(realState()).toEqual(answered);
  // Resuming saved real answers bypasses the introductory practice.
  runInContext(html.match(/<script type="module">([\s\S]*?)<\/script>/)![1], createContext({ ...context }));
  expect(el('answer-app').hidden).toBe(false);
  // The inspection link always starts at the example, leaves saved progress/outbox untouched,
  // and never submits even after answering a real question or reopening the link.
  const saved = [...disk.entries()], sent = requests.length;
  const openInspection = () => {
    const fresh = createContext({ ...context, location: { search: '?start=1' } });
    runInContext(html.match(/<script type="module">([\s\S]*?)<\/script>/)![1], fresh);
    return fresh;
  };
  let inspection = openInspection();
  expect(el('example-view').hidden).toBe(false);
  expect(el('answer-app').hidden).toBe(true);
  el('example-skip').click();
  el('sentence').children[0].click(); el('next').click();
  expect(JSON.parse(runInContext('JSON.stringify(state)', inspection)).index).toBe(1);
  expect(requests).toHaveLength(sent); expect([...disk.entries()]).toEqual(saved);
  inspection = openInspection();
  expect(el('example-view').hidden).toBe(false);
  el('example-skip').click();
  const freshState = JSON.parse(runInContext('JSON.stringify(state)', inspection));
  expect(freshState.index).toBe(0); expect(freshState.completed.some(Boolean)).toBe(false);
  expect(requests).toHaveLength(sent); expect([...disk.entries()]).toEqual(saved);
  // The inspection link also has just one practice, followed directly by question one.
  runInContext('showExample()', inspection); el('example-start').click();
  expect(runInContext('practiceExamples.length', inspection)).toBe(1);
  expect(el('practice-progress').textContent).toBe('練習 1 / 1');
  el('practice-none').click(); el('practice-check').click();
  expect(el('practice-next').hidden).toBe(false);
  el('practice-next').click();
  expect(el('answer-app').hidden).toBe(false);
  expect(JSON.parse(runInContext('JSON.stringify(state)', inspection)).index).toBe(0);
  expect(requests).toHaveLength(sent); expect([...disk.entries()]).toEqual(saved);
  // The explicit check mode is the same isolated non-submitting path.
  const checked = createContext({ ...context, location: { search: '?mode=check' } });
  runInContext(html.match(/<script type="module">([\s\S]*?)<\/script>/)![1], checked);
  expect(el('active-mode').textContent).toContain('保存・集計されません');
  el('example-skip').click();el('sentence').children[0].click();el('next').click();
  expect(requests).toHaveLength(sent);expect([...disk.entries()]).toEqual(saved);
  // New respondents use a separate state and outbox, resume on reload, and do not
  // send the original browser's pending/accepted response as their own.
  const respondent = randomUUID(), search = '?respondent='+respondent;
  const newPerson = createContext({ ...context, location: { search } });
  runInContext(html.match(/<script type="module">([\s\S]*?)<\/script>/)![1], newPerson);
  expect(el('active-mode').textContent).toContain('自動保存されます');
  expect(JSON.parse(runInContext('JSON.stringify(state)',newPerson)).completed.some(Boolean)).toBe(false);
  expect(requests).toHaveLength(sent);
  el('example-skip').click();el('sentence').children[0].click();el('next').click();
  await vi.waitFor(()=>expect(requests.length).toBeGreaterThan(sent));
  const savedNew=JSON.parse(runInContext('JSON.stringify(state)',newPerson));
  for(const [key,value] of saved)expect(disk.get(key)).toBe(value);
  const resumed = createContext({ ...context, location: { search } });
  runInContext(html.match(/<script type="module">([\s\S]*?)<\/script>/)![1], resumed);
  expect(JSON.parse(runInContext('JSON.stringify(state)',resumed))).toEqual(savedNew);
  const other = createContext({ ...context, location: { search:'?respondent='+randomUUID() } });
  runInContext(html.match(/<script type="module">([\s\S]*?)<\/script>/)![1], other);
  expect(JSON.parse(runInContext('JSON.stringify(state)',other)).completed.some(Boolean)).toBe(false);
  const navigations:string[]=[],startRequests:string[]=[];
  const anonymous=createContext({...context,location:{search:'?mode=check',assign:(url:string)=>navigations.push(url)},fetch:async(url:string)=>{startRequests.push(url);return new Response('{}');}});
  runInContext(html.match(/<script type="module">([\s\S]*?)<\/script>/)![1],anonymous);
  await el('new-respondent-mode').click();
  expect(startRequests).toEqual(['/api/new-respondent']);expect(navigations).toHaveLength(1);
  expect(navigations[0]).toMatch(/^\/\?respondent=[a-f0-9-]{36}$/);expect(html).not.toContain('mode-login');

});
