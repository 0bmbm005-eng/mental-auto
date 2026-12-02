import { readFile, writeFile } from 'node:fs/promises';
import { formatHelp } from '../dist/index.js';
const path = new URL('../docs/help.txt', import.meta.url);
if (process.argv[2] === '--write') await writeFile(path, formatHelp());
else if (await readFile(path, 'utf8') !== formatHelp()) throw new Error('Help snapshot is stale: build, then node scripts/check-help.mjs --write');
const readme = await readFile(new URL('../README.md', import.meta.url), 'utf8');
const options = new Set([...formatHelp().matchAll(/^\s+(--[\w-]+)/gm)].map(m => m[1]));
for (const option of options) if (!readme.includes(option)) throw new Error('README is missing ' + option);
console.log('Help snapshot and README option coverage match');
