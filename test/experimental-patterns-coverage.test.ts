import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { expect, it } from "vitest";

// Saved model extractions exercise the real matcher, not model generation quality.
const cases = JSON.parse(readFileSync(new URL("./fixtures/experimental-pattern-coverage.json", import.meta.url), "utf8"));

it.each(cases)("retains every extracted pair and its own evidence days: $case", row => {
  const output = execFileSync("python3", ["-B", "-c", `
import importlib.util,json,sys
spec=importlib.util.spec_from_file_location('patterns','src/experimental_patterns.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
exec(open('test/fixtures/experimental-tokenizer.py').read())
print(json.dumps(m.repeated_patterns(json.load(sys.stdin),Tokenizer(),True)['patterns']))
`], { input: JSON.stringify(row.days), encoding: "utf8" });
  const sort = (patterns: { summary: string }[]) => [...patterns].sort((a, b) => a.summary.localeCompare(b.summary));
  expect(sort(JSON.parse(output))).toEqual(sort(row.expected));
});
