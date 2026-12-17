"""Build and freeze the complete evaluation set before running the generator."""
import collections,datetime,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def save(n,v):(ROOT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n")
assert (ROOT/"generator-lock.json").is_file()
assert not (ROOT/"raw-generated.json").exists(),"Never replace cases after generation"
# ID, stratum, unchanged source, target noun, target occurrence, accepted modifier(s).
SPECS=[
 ("A1","A","さっき庭で摘んだ花を夕方飾った。","花",0,["さっき庭で摘んだ"]),
 ("A2","A","昨夕ベランダで乾かした毛布を朝に畳んだ。","毛布",0,["昨夕ベランダで乾かした"]),
 ("A3","A","机を空けて先ほど届いた包みを置いた。","包み",0,["先ほど届いた"]),
 ("A4","A","彼は今朝洗った湯飲みを夜にしまった。","湯飲み",0,["今朝洗った"]),
 ("B1","B","一昨年から庭に置いていた石像を今日移した。","石像",0,["一昨年から庭に置いていた"]),
 ("B2","B","今冬まで保管する予定だった種を今日取り出した。","種",0,["今冬まで保管する予定だった"]),
 ("B3","B","昼食を済ませた後に来春植える予定だった苗を眺めた。","苗",0,["来春植える予定だった"]),
 ("B4","B","三週間借りていた楽器を今日返した。","楽器",0,["三週間借りていた"]),
 ("C1","C","今朝、昨夕磨いた銅器を箱に収めた。","銅器",0,["昨夕磨いた"]),
 ("C2","C","本日は去年仕立てた礼服を着た。","礼服",0,["去年仕立てた"]),
 ("C3","C","来週使う予定だった寝袋を昨晩干した。","寝袋",0,["来週使う予定だった"]),
 ("C4","C","今日の昼には先ほど焼いた菓子を渡した。","菓子",0,["先ほど焼いた"]),
 ("D1","D","それでは、昨夕届いた伝票を確認した。","伝票",0,["昨夕届いた"]),
 ("D2","D","その直後、先日修理したランプを点けた。","ランプ",0,["先日修理した"]),
 ("D3","D","話を終えてさっき受け取った切符をしまった。","切符",0,["さっき受け取った"]),
 ("D4","D","休憩を取った後に先ほど開いた資料を閉じた。","資料",0,["先ほど開いた"]),
 ("E1","E","その直後に届いた速達を夕方開封した。","速達",0,["その直後に届いた"]),
 ("E2","E","彼女はその直後に届いた荷物を開けた。","荷物",0,["その直後に届いた"]),
 ("E3","E","それ以前に使っていた鉛筆を今日削った。","鉛筆",0,["それ以前に使っていた"]),
 ("E4","E","そのあと縫った袖を今朝ほどいた。","袖",0,["そのあと縫った"]),
 ("F1","F","職員は青い書棚を運んだ。","書棚",0,["青い"]),
 ("F2","F","君は軽い竹籠を持った。","竹籠",0,["軽い"]),
 ("F3","F","薄くて、丈夫な手帳を選んだ。","手帳",0,["薄くて、丈夫な"]),
 ("F4","F","温かくて柔らかい敷物を広げた。","敷物",0,["温かくて柔らかい"]),
 ("G1","G","先日買った袋に入っていた絵葉書を読んだ。","絵葉書",0,["先日買った袋に入っていた"]),
 ("G2","G","去年修理した棚の上に置いていた地球儀を磨いた。","地球儀",0,["去年修理した棚の上に置いていた"]),
 ("G3","G","昨夕洗って今朝乾かした小さなタオルを畳んだ。","タオル",0,["昨夕洗って今朝乾かした小さな"]),
 ("G4","G","係員は先月届いた箱に入っていた部品を調べた。","部品",0,["先月届いた箱に入っていた"]),
 ("H1","H","昨夕使った刷毛を洗い、今朝使った刷毛を乾かした。","刷毛",1,["今朝使った"]),
 ("H2","H","彼は去年買った椅子ではなく先日直した椅子を運んだ。","椅子",1,["先日直した"]),
 ("H3","H","今朝庭で拾った球を洗い、昨夕玄関にあった球をしまった。","球",1,["昨夕玄関にあった"]),
 ("H4","H","先日磨いた鏡を包み、今朝磨いた鏡を飾った。","鏡",0,["先日磨いた"]),
 ("N1","unmodified","あなたは瓶を運んだ。","瓶",0,[]),
 ("N2","unmodified","係員は札を配った。","札",0,[]),
 ("R1","repeatedModifierString","昨日洗った皿を重ね、昨日洗った皿を箱に入れた。","皿",1,["昨日洗った"]),
 ("R2","repeatedModifierString","先日届いた箱を開け、先日届いた箱を棚に置いた。","箱",0,["先日届いた"]),
 ("J1","ambiguousReading","昨日、窓辺に置いた鉢を移した。","鉢",0,["昨日、窓辺に置いた","窓辺に置いた"]),
 ("J2","ambiguousReading","先週、倉庫で見つけた布を洗った。","布",0,["先週、倉庫で見つけた","倉庫で見つけた"]),
 ("U1","unicode","🧺昨夕洗った上着を今朝畳んだ。","上着",0,["昨夕洗った"]),
 ("U2","unicode","か\u3099、先日届いた帳簿を開いた。","帳簿",0,["先日届いた"]),
]
assert len(SPECS)==40
inputs=[];gold={}
for cid,group,source,noun,occurrence,quotes in SPECS:
    positions=[i for i in range(len(source)) if source.startswith(noun,i)]
    start=positions[occurrence]
    target={"mentionId":cid+"-target","coreQuote":noun,"start":start,"end":start+len(noun)}
    inputs.append({"caseId":cid,"source":source,"target":target})
    accepted=[]
    for quote in quotes:
        starts=[i for i in range(start) if source.startswith(quote,i) and i+len(quote)==start]
        assert len(starts)==1,(cid,quote)
        a=starts[0]
        assert source[a:start]==quote
        accepted.append({"quote":quote,"start":a,"end":start})
    gold[cid]={"group":group,"main":group in "ABCDEFGH" and len(group)==1,
        "expectedStatus":"candidates" if accepted else "abstain","accepted":accepted,
        "annotation":"author-reviewed fixed reading; no independent annotator"}
    if group=="ambiguousReading":
        gold[cid]["readings"]=["先頭の時間は修飾節の動作に係り、時間を含めて対象を限定する。",
            "先頭の時間は主動作に係り、対象を限定する引用は読点の後から始まる。"]
        gold[cid]["rationale"]="両動作が同じ日に成立し得て、主動作側に別の時点がないため両方の自然な読みがある。"
assert collections.Counter(g["group"] for g in gold.values())=={**{x:4 for x in "ABCDEFGH"},**{x:2 for x in ["unmodified","repeatedModifierString","ambiguousReading","unicode"]}}
# Audit exact novelty and the specifically planned target-noun replacement similarity.
prior=read(ROOT.parent/"candidate-generation-development-v2-2026-11-28"/"inputs.json")
old_sources={x["source"] for x in prior}
assert len({x["source"] for x in inputs})==40
assert not any(x["source"] in old_sources for x in inputs)
similar=[]
for x in inputs:
    normalized=x["source"].replace(x["target"]["coreQuote"],"<TARGET>")
    for y in prior:
        if normalized==y["source"].replace(y["target"]["coreQuote"],"<TARGET>"):
            similar.append({"caseId":x["caseId"],"priorCaseId":y["caseId"]})
save("inputs.json",inputs);save("expected.PRIVATE.json",gold)
save("case-review.json",{"createdAfterGeneratorLock":True,"exactSourcesAbsentFromKnown103":True,
    "uniqueSources":40,"mainStrata":{x:4 for x in "ABCDEFGH"},"targetNounOnlyTemplateMatches":similar,
    "limits":"Synthetic author-annotated data; structural similarities beyond noun replacement not exhausted. Not independent blind annotation.",
    "codepointQuotesAndTargetsVerified":True,"ambiguousExcludedFromMain":True})
files=["generate.py","control.py","baseline.py","prepare.py","generator-lock.json","generator-origin-freeze.json","inputs.json","expected.PRIVATE.json","case-review.json"]
save("pre-run-freeze.json",{"lockedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "files":{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in files}})
print("Frozen 32 main + 8 diagnostic cases; quote and target codepoint checks passed")
