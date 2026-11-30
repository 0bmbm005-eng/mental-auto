"""Pure runtime bridge. No filesystem/network/expected-label access or semantic gate."""
import json,copy
SPAN='quote先頭を0とするUnicodeコードポイント単位、startを含みendを含まない'
def strict(text):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    def bad(x):raise ValueError('non JSON constant')
    return json.loads(text,object_pairs_hook=pairs,parse_constant=bad)
def validate_inventory(input_data):
    if type(input_data)!=dict or type(input_data.get('quote'))!=str or type(input_data.get('candidates'))!=list:raise ValueError('invalid source inventory')
    text=input_data['quote'];known={};seen_spans=set()
    for row in input_data['candidates']:
        if type(row)!=dict or type(row.get('id'))!=str or not row['id'] or row['id'] in known:raise ValueError('invalid/duplicate inventory ID')
        a,b=row.get('start'),row.get('end');surface=row.get('surface')
        if type(a)!=int or type(b)!=int or not 0<=a<b<=len(text) or type(surface)!=str or not surface or text[a:b]!=surface:raise ValueError('invalid candidate span/surface')
        if (a,b) in seen_spans:raise ValueError('duplicate inventory occurrence')
        seen_spans.add((a,b));known[row['id']]=row
    return known

def bridge(input_data,stage1_content,template,*,stage1_normal_completion):
    try:
        known=validate_inventory(input_data)
        if stage1_normal_completion is not True:raise ValueError('stage1 abnormal completion')
        parsed=strict(stage1_content)
        if type(parsed)!=dict or set(parsed)!={'selectedIds'} or type(parsed['selectedIds'])!=list:raise ValueError('stage1 structure')
        ids=parsed['selectedIds']
        if any(type(x)!=str or not x for x in ids):raise ValueError('stage1 ID type/minLength')
        if len(ids)!=len(set(ids)):raise ValueError('duplicate selected ID')
        if any(x not in known for x in ids):raise ValueError('unknown selected ID')
        if not ids:return {'status':'skipped_empty_selection','request':None,'transfer':[]}
        selected=set(ids)
        # Preserve every selected occurrence. No term-level uniqueness step.
        rows=[r for r in input_data['candidates'] if r['id'] in selected]
        nouns=[{'mentionId':r['id'],'coreQuote':r['surface'],'start':r['start'],'end':r['end']} for r in rows]
        second={'sourceId':input_data['sourceId'],'quote':input_data['quote'],'nounMentions':nouns,'spanConvention':SPAN}
        request=copy.deepcopy(template);request['messages'][1]['content']=json.dumps(second,ensure_ascii=False)
        transfer=[{'candidateId':r['id'],'mentionId':r['id'],'coreQuote':r['surface'],'start':r['start'],'end':r['end']} for r in rows]
        return {'status':'ready','request':request,'input':second,'transfer':transfer}
    except (ValueError,TypeError,KeyError) as ex:return {'status':'blocked_runtime_violation','request':None,'transfer':None,'errors':[str(ex)]}

def audit_transfer(input_data,stage1_content,template,actual_stage2_input):
    expected_runtime=bridge(input_data,stage1_content,template,stage1_normal_completion=True)
    if expected_runtime['status']!='ready':return False
    # This reference comes from the actual selected IDs, never correct-answer labels.
    return json.dumps(actual_stage2_input,sort_keys=True)==json.dumps(expected_runtime['input'],sort_keys=True)
