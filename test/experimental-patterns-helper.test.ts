import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { expect, it } from "vitest";

it('resolves only a unique immediately previous-day target and preserves valid corrected actions', () => {
  const result = execFileSync('python3', ['-B', '-c', `
import importlib.util,json
spec=importlib.util.spec_from_file_location('patterns','src/experimental_patterns.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
exec(open('test/fixtures/experimental-tokenizer.py').read())
def day(date,content,targets):return dict(date=date,content=content,actions=[dict(targetQuote=t,action='拭く') for t in targets])
a=day('2026-11-20','玄関の鏡を拭いた。',['玄関の鏡'])
b=day('2026-11-21','昨日と同じ鏡を拭いた。',['昨日と同じ鏡'])
c=day('2026-11-22','窓ではなく、訂正、玄関の鏡を拭いた。',['玄関の鏡'])
ambiguous=day('2026-11-20','玄関の鏡と居間の鏡を拭いた。',['玄関の鏡','居間の鏡'])
gap=day('2026-11-22','昨日と同じ鏡を拭いた。',['昨日と同じ鏡'])
print(json.dumps([m.repeated_patterns(ds,Tokenizer(),True) for ds in [[a,b,c],[ambiguous,b],[a,gap],[b,gap]]]))
`], { encoding: 'utf8' });
  const outputs = JSON.parse(result);
  expect(outputs[0].patterns).toEqual([{ summary: '玄関の鏡を拭く', evidenceDates: ['2026-11-20', '2026-11-21', '2026-11-22'] }]);
  for (const out of outputs.slice(1)) expect(out).toEqual({ patterns: [], candidates: [] });
});

it("restores locations before constructing semantic candidates and ignores invalid quotes", () => {
  const result = execFileSync("python3", ["-B", "-c", `
import importlib.util, json
spec = importlib.util.spec_from_file_location("patterns", "src/experimental_patterns.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
exec(open("test/fixtures/experimental-tokenizer.py").read())
days = [
    {"date": "2026-11-12", "content": "玄関の靴箱を拭いた。",
     "actions": [{"targetQuote": "玄関の靴箱", "action": "拭く"}]},
    {"date": "2026-11-13", "content": "勝手口の下駄箱を拭いた。",
     "actions": [{"targetQuote": "下駄箱", "action": "拭く"},
                 {"targetQuote": "存在しない机", "action": "拭く"}]}
]
print(json.dumps(module.repeated_patterns(days, Tokenizer(), True)))
`], { encoding: "utf8" });
  expect(JSON.parse(result)).toEqual({
    patterns: [],
    candidates: [{
      targets: ["玄関の靴箱", "勝手口の下駄箱"],
      summary: "玄関の靴箱を拭く", otherSummary: "勝手口の下駄箱を拭く",
      evidenceDates: ["2026-11-12", "2026-11-13"],
    }],
  });
});

it("keeps exact three-day evidence and creates only cross-day candidates", () => {
  const result = execFileSync("python3", ["-B", "-c", `
import importlib.util, json
spec = importlib.util.spec_from_file_location("patterns", "src/experimental_patterns.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
exec(open("test/fixtures/experimental-tokenizer.py").read())
targets = [["窓", "居間の机"], ["窓", "リビングの机"], ["窓", "寝室の机"]]
days = [
    {"date": f"2026-11-{12+i}", "content": "。".join(t + "を拭いた" for t in day),
     "actions": [{"targetQuote": t, "action": "拭く"} for t in day]}
    for i, day in enumerate(targets)
]
print(json.dumps(module.repeated_patterns(days, Tokenizer(), True)))
`], { encoding: "utf8" });
  const output = JSON.parse(result);
  expect(output.patterns).toEqual([{
    summary: "窓を拭く",
    evidenceDates: ["2026-11-12", "2026-11-13", "2026-11-14"],
  }]);
  expect(output.candidates).toHaveLength(6);
  expect(output.candidates.filter((pair: { summary: string }) => pair.summary !== "窓を拭く")).toEqual([
    { targets: ["居間の机", "リビングの机"], summary: "居間の机を拭く", otherSummary: "リビングの机を拭く",
      evidenceDates: ["2026-11-12", "2026-11-13"] },
    { targets: ["居間の机", "寝室の机"], summary: "居間の机を拭く", otherSummary: "寝室の机を拭く",
      evidenceDates: ["2026-11-12", "2026-11-14"] },
    { targets: ["リビングの机", "寝室の机"], summary: "リビングの机を拭く", otherSummary: "寝室の机を拭く",
      evidenceDates: ["2026-11-13", "2026-11-14"] },
  ]);
});

it("normalizes past verbs while preserving negation and compound expressions", () => {
  const result = execFileSync("python3", ["-B", "-c", `
import importlib.util, json
from types import SimpleNamespace
spec = importlib.util.spec_from_file_location("patterns", "src/experimental_patterns.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
def token(surface, pos, base):
    return SimpleNamespace(surface=surface, part_of_speech=pos, base_form=base)
class Tokenizer:
    def tokenize(self, value):
        return {
            "拭いた": [token("拭い", "動詞,自立", "拭く"), token("た", "助動詞,", "た")],
            "拭く": [token("拭く", "動詞,自立", "拭く")],
            "拭かない": [token("拭か", "動詞,自立", "拭く"), token("ない", "助動詞,", "ない")],
            "掃除した": [token("掃除", "名詞,サ変接続,", "掃除"), token("し", "動詞,自立", "する"), token("た", "助動詞,", "た")],
        }.get(value, [])
print(json.dumps([module.normalize_action(value, Tokenizer())
                  for value in ["拭いた", "拭く", "拭かない", "掃除した", "拭いていた"]]))
`], { encoding: "utf8" });
  expect(JSON.parse(result)).toEqual(["拭く", "拭く", "拭かない", "掃除する", "拭いていた"]);
});

it("classifies the eight fixed suffix pairs without making semantic decisions", () => {
  const result = execFileSync("python3", ["-B", "-c", `
import importlib.util, json
spec = importlib.util.spec_from_file_location("patterns", "src/experimental_patterns.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
pairs = [
    ["物置の収納ケース", "ケース"], ["ケース", "物置の収納ケース"],
    ["収納ケース", "ケース"], ["物置の収納ケース", "物置の収納ケース"],
    ["居間の机", "リビングの机"], ["玄関の靴箱", "勝手口の下駄箱"],
    ["棚", "棚の上"], ["玄関のごみ箱", "ごみ箱"],
]
print(json.dumps([module.lacks_target_information(*pair) for pair in pairs]))
`], { encoding: "utf8" });
  expect(JSON.parse(result)).toEqual([true, true, true, false, false, false, false, true]);
});

it("restores continuous noun phrases using a simple fixture tokenizer", () => {
  const result = execFileSync("python3", ["-B", "-c", `
import importlib.util, json
spec = importlib.util.spec_from_file_location("patterns", "src/experimental_patterns.py")
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
exec(open("test/fixtures/experimental-tokenizer.py").read())
cases = json.load(open("test/fixtures/expand-left-expectations.json"))
print(json.dumps([module.expand_left(c["target"], c["content"], Tokenizer()) for c in cases]))
`], { encoding: "utf8" });
  const cases = JSON.parse(readFileSync("test/fixtures/expand-left-expectations.json", "utf8"));
  expect(JSON.parse(result)).toEqual(cases.map((c: { expected: string }) => c.expected));
});

it("removes only a matching verb with a single te/de connective from a target quote", () => {
  const result = execFileSync("python3", ["-B", "-c", `
import importlib.util,json
from types import SimpleNamespace as T
spec=importlib.util.spec_from_file_location('patterns','src/experimental_patterns.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def token(s,p,b):return T(surface=s,part_of_speech=p,base_form=b)
class Tokenizer:
 def tokenize(self,s):
  end=s[4:]
  base='読む' if s[2:4]=='読ん' else '拭く'
  return [token(s[0],'名詞,一般,',s[0]),token('を','助詞,格助詞,','を'),token(s[2:4],'動詞,自立,',base)]+[token(end,'助詞,接続助詞,',end)]
t=Tokenizer()
print(json.dumps([m.correct_tail(s,a,t) for s,a in [('鏡を拭いて','拭く'),('本を読んで','読む'),('鏡を拭いて','磨く'),('鏡を拭いていた','拭く'),('鏡を拭いながら','拭く')]]))
`], { encoding: "utf8" });
  expect(JSON.parse(result)).toEqual(["鏡", "本", "鏡を拭いて", "鏡を拭いていた", "鏡を拭いながら"]);
});

it("formats compound actions consistently in exact patterns and semantic candidates", () => {
  const result = execFileSync("python3", ["-B", "-c", `
import importlib.util,json
from types import SimpleNamespace as T
spec=importlib.util.spec_from_file_location('patterns','src/experimental_patterns.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Tokenizer:
 def tokenize(self,s):
  if s=='水をやる':return [T(surface='水',part_of_speech='名詞,一般,',base_form='水'),T(surface='を',part_of_speech='助詞,格助詞,',base_form='を'),T(surface='やる',part_of_speech='動詞,自立,',base_form='やる')]
  return []
days=[dict(date=d,content=t+'に水をやった。',actions=[dict(targetQuote=t,action='水をやる')]) for d,t in [('2026-03-01','鉢'),('2026-03-02','鉢'),('2026-03-03','水槽')]]
print(json.dumps(m.repeated_patterns(days,Tokenizer(),True)))
`], { encoding: "utf8" });
  expect(JSON.parse(result)).toEqual({
    patterns: [{ summary: "鉢：水をやる", evidenceDates: ["2026-03-01", "2026-03-02"] }],
    candidates: [{ targets: ["鉢", "水槽"], summary: "鉢：水をやる", otherSummary: "水槽：水をやる", evidenceDates: ["2026-03-01", "2026-03-02", "2026-03-03"] }],
  });
});
