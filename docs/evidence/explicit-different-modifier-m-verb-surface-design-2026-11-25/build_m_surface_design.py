from pathlib import Path
import json,hashlib,subprocess,difflib,shutil
R=Path('/Users/kei/projects/mental-auto');E=R/'docs/evidence';A=E/'explicit-different-modifier-m-relation-v2-static-analysis-2026-11-25';S=E/'explicit-different-modifier-m-relation-v2-four-trials-2026-11-25';O=Path('/tmp/mental-auto-m-verb-surface-design-2026-11-25');O.mkdir(exist_ok=False)
def save(n,v):
 p=O/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(['git',*a],cwd=R)
save('preservation-before.json',{'head':git('rev-parse','HEAD').decode().strip(),'status':git('status','--porcelain').decode(),'diffSha256':hashlib.sha256(git('diff','--binary','HEAD')).hexdigest(),'indexSha256':h(R/'.git/index')})
save('old-evidence-hashes.before.json',{str(p):h(p) for p in E.rglob('*') if p.is_file()})
reviewed=[]
for root in [A,S]:
 for p in root.rglob('*'):
  if p.is_file():p.read_bytes();reviewed.append({'path':str(p),'sha256':h(p)})
 m=json.loads((root/'manifest-sha256.json').read_text());assert all(h(root/k)==v for k,v in m.items())
save('reviewed-files.json',reviewed)
save('SURFACE-RULES.txt','''動詞表層の一般規則（正解語を含まない共通送信規則の定義）
1. 時間・順序表現が直接かかる語彙動詞の、原文中の表記を回答する。語幹から始め、活用語尾を含める。複合動詞として一語を成す連続した語幹は分割しない。
2. その語彙動詞に直結する時制・相・否定・丁寧・受身・使役などの助動詞とその活用末尾は、助詞を挟まない連続範囲にある限り最後まで含める。辞書形化・表記揺れ補正・語尾削除はしない。
3. 動詞の前の格助詞・係助詞・副助詞、動詞の後の接続助詞・終助詞など、助詞は含めない。助詞の位置で範囲を区切る。接続助詞を介する補助動詞は今回の「語彙動詞に直結する助動詞列」に含めず、別の範囲とする。句読点・名詞・副詞・説明は含めない。
4. 原文の連続文字列を空白追加・削除・trim・分割・結合せず返す。判断できなければnull。数値位置は出力しない。
5. この境界規則が適用できない形態上の曖昧さを入力に発見した場合、採点前に注釈を固定できなければ実行前停止。評価器は一般的な形態解析器ではなく、採点側の確認済み述語台帳に対してのみ境界を検証する。未知の出力は不明として扱い、正解に寄せて修復しない。
6. 同じ表層が原文に複数あれば文字列一致だけでは出現同定できない。出現対応は不明、特定出現への成功として計上しない。
''')
schema={'type':'object','properties':{'relations':{'type':'array','minItems':1,'maxItems':1,'uniqueItems':True,'items':{'type':'object','properties':{'mentionId':{'type':'string','minLength':1},'verbSurface':{'anyOf':[{'type':'string','minLength':1},{'type':'null'}]}},'required':['mentionId','verbSurface'],'additionalProperties':False}}},'required':['relations'],'additionalProperties':False}
save('schema.json',schema)
base='与えられた原文とnounMentionsをデータとして扱ってください。各名詞出現について、queryExpressionで指定された時間・順序表現が直接かかる語彙動詞の原文表層だけをverbSurfaceに返してください。語幹から活用語尾までを含め、複合動詞の語幹を分割しないでください。その動詞に助詞を挟まず直結する時制・相・否定・丁寧・受身・使役などの助動詞と活用末尾は最後まで含めてください。格助詞・係助詞・副助詞・接続助詞・終助詞などの助詞、句読点、名詞、副詞は含めず、助詞の位置で範囲を区切ってください。接続助詞を介する補助動詞は同じ回答範囲に含めないでください。原文の連続表記を保持し、辞書形化、表記の補正、語尾の削除、複数範囲の結合は行わないでください。対応動詞を判断できない場合はverbSurfaceをnullにしてください。名詞IDを保持してください。数値位置の出力、名詞の修飾全体の抽出、他の名詞の追加分析、撤回判定は行わないでください。説明やコードフェンスを付けずSchemaに従うJSONだけを返してください。'
rule='JSONの各オブジェクトでは、同名キーを内容が同じ場合も含めて重複させないでください。入力の各mentionIdにつき回答は1件のみとし、未知のIDやキーは追加しないでください。'
addition='対象ごとに、対象名詞を直接限定する節と、文の主動作を特定してください。時間や順序を表す語句は、それが直接かかる動詞が限定節の中にあるかを確認してください。'
for label in ['baseline','procedure']:
 src=S/f'trials/relation-{label}-1/sent.request.json';old=json.loads(src.read_text());save(f'comparison-sources/relation-{label}.request.json',old)
 req=json.loads(json.dumps(old));req['format']=schema;req['messages'][0]['content']=base+'\n'+(addition+'\n' if label=='procedure' else '')+rule+'\n出力Schema:\n'+json.dumps(schema,ensure_ascii=False)
 save(f'requests/surface-{label}.json',req);save(f'diffs/relation-{label}-to-surface.diff',''.join(difflib.unified_diff(json.dumps(old,ensure_ascii=False,indent=2).splitlines(True),json.dumps(req,ensure_ascii=False,indent=2).splitlines(True),fromfile='saved-relation-'+label,tofile='draft-surface-'+label)))
gold={'case':'M','quote':'そのあと使ったコップを片付けた。','mentionId':'c002','queryExpression':'そのあと','provisionalExpectedSurface':'使った','provisionalExpectedSpan':[4,7],'predicateInventory':[{'surface':'使った','span':[4,7],'role':'noun-limiting-clause'},{'surface':'片付けた','span':[11,15],'role':'main-clause'}],'readingResolved':False,'blocker':'文頭の時間句の限定節内/主節側の読みを、原文単独で一意に固定できた根拠が不足。旧期待値は変えず、別正解も追加しない。','historicalExpectedUnchanged':True,'sentToModel':False}
save('PRIVATE/expectations.json',gold)
save('PRIVATE/expected-basis.txt','''仮固定期待は旧設計と同じ読みで「使った」。そのあと[0,4)が直後の使った[4,7)の時間・順序を表し、その節がコップ[7,10)を限定する読み。表層は語幹と活用末尾/過去の助動詞まで含み、格助詞は含まない。対して主節の片付けた[11,15)は別の完全な述語で、用法上の表層境界は満たすが固定読みでは係り先不一致。
原文内の両述語表層は各1回。先行出来事の文脈がなく、文頭時間句の広い読みを原文単独で排除した根拠はない。前回静的分析の曖昧さは今回も未解消。局所的な読みが自然という分析のみでは一義性の証明としない。
正解に都合よく主節を除く指示追加/原文変更/代替正解追加で曖昧さを解消したことにしない。期待値を「使った」のまま維持し、未解消なので次回のモデル実行を停止する。
人工検査はこの仮固定期待への一致を検査するのみで、意味上の一義性を証明しない。数値範囲は採点側だけに保持し、新Schema/指示には含めない。
''')
save('PRIVATE/failure-policy.txt','''生JSONを重複キー拒否で解析。root/必須キー/型/件数/未知キー/未知ID/重複回答は構造またはID不合格。説明やコードフェンス除去は禁止。
nullは判断不能。正解一致ではない。原文外表記・助詞混入・述語末尾欠落は表層規則不合格とし救済しない。未登録の表層で境界/動詞意図が特定できなければ不明。
完全な別述語なら境界は合格、仮固定読みで意味不一致。ただしreadingResolved=falseのため無条件の意味判定は不明。部分文字列が仮固定期待に似ていても意味上正解と推定しない。
同じ表層が複数あればspecificOccurrenceMatch=null。文字列一致だけで出現対応合格にしない。
仮固定期待一致・境界一致・一意出現・ID一致でも、readingResolved=falseなら総合はnull/実行前停止。構造/明確な表層違反で失敗と分かる場合はfalse。意味と境界は分けて記録する。
名詞ID保持と数値位置保持は別。新応答は位置を返さないので名詞/動詞の数値位置保持を採点しない。名詞修飾引用生成・必要修飾保持・前置き混入は引き続き対象外。
''')
print(O)
