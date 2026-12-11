"""Authored-only regressions for the ordinary final V6 annotation core."""
import copy
import json
from pathlib import Path
import pytest
from tools import final_campaign_v6 as f
from tools import auto_v6_evidence as j
from tools.protocol_common import sha256, write_json


@pytest.fixture
def authored(tmp_path, monkeypatch):
    items = []
    for i in range(250):
        row = {'annotation_id': 'AUTHORED-' + str(i), 'document_text': f'Цех {i} выпустил 12 деталей. Ёж 🦔 рядом.',
               'model_output': f'Цех {i} выпустил 19 деталей. Ёж 🦔 рядом.', 'question_text': ''}
        row['input_sha256'] = f.h.input_sha(row); items.append(row)
    payload = {'schema': 'v6-ai250-blind-inputs-v1', 'cohort_sha256': f.digest(sorted(
        [{'annotation_id': r['annotation_id'], 'input_sha256': r['input_sha256']} for r in items], key=lambda r:r['annotation_id'])),
        'guide_sha256': 'd'*64, 'items': sorted(items, key=lambda r:r['annotation_id'])}
    raw = j.canonical(payload)
    monkeypatch.setattr(f, 'COHORT', payload['cohort_sha256']); monkeypatch.setattr(f, 'GUIDE', 'd'*64)
    monkeypatch.setattr(f, 'INPUT_SHA', j.sha(raw)); monkeypatch.setattr(f, 'INPUT_BYTES', len(raw))
    path = tmp_path / f.BLIND; path.parent.mkdir(parents=True); path.write_bytes(raw)
    return tmp_path, {r['annotation_id']:r for r in items}, raw


def rows(items, slot, clean=False):
    result = []
    for key in f.ordered_ids(items, slot):
        item=items[key]; answer=item['model_output']; span=answer.split('. ')[0]+'.'
        result.append({'annotation_id':key,'input_sha256':item['input_sha256'],'status':'complete',
            'spans':[] if clean else [{'start':0,'end':len(span)-1,'text':span,'type':'number'}],
            'rationale':'Искусственная проверка: документ утверждает 12, ответ 19; остальная клауза верна.',
            'evidence':[{'start':0,'end':len(item['document_text'].split('. ')[0]),'text':item['document_text'].split('. ')[0]+'.'}]})
    return result


def write_pass(root, items, slot, clean=False):
    p=root/f.pass_path(slot);f.h.write_jsonl(p,rows(items,slot,clean));return p


def test_original_whole_packet_not_just_counts_is_required(authored):
    root,items,raw=authored
    assert f.blind_bytes(raw)['items']
    with pytest.raises(ValueError,match='STOP'):f.blind_bytes(raw+b'\n')
    with pytest.raises(ValueError,match='STOP'):f.blind_bytes(raw.replace('19'.encode(),b'18',1))


@pytest.mark.parametrize('mode',['extra','input','cohort','guide','duplicate'])
def test_blind_fields_and_identity_fail_even_when_whole_hash_is_forged(authored,monkeypatch,mode):
    root,items,raw=authored;p=j.strict_json(raw)
    if mode=='extra':p['items'][0]['risk']=.5
    elif mode=='input':p['items'][0]['document_text']+=' changed'
    elif mode=='cohort':p['cohort_sha256']='0'*64
    elif mode=='guide':p['guide_sha256']='0'*64
    else:p['items'][1]=p['items'][0]
    raw=j.canonical(p);monkeypatch.setattr(f,'INPUT_SHA',j.sha(raw));monkeypatch.setattr(f,'INPUT_BYTES',len(raw))
    with pytest.raises(ValueError):f.blind_bytes(raw)


def test_order_is_fixed_and_different_per_strategy(authored):
    root,items,raw=authored;a=f.ordered_ids(items,'A');b=f.ordered_ids(items,'B')
    assert a!=b and set(a)==set(b)==set(items)
    f.validate_pass(rows(items,'A')[:3],items,'A')
    with pytest.raises(ValueError,match='order'):f.validate_pass(list(reversed(rows(items,'A'))),items,'A')
    with pytest.raises(ValueError):f.ordered_ids(items,'human-C')


@pytest.mark.parametrize('mode',['pending','uncertain','missing','changed_SHA','wrong_slice','overlap','bad_evidence','short_reason'])
def test_unfinished_or_fabricated_complete_annotation_is_rejected(authored,mode):
    root,items,raw=authored;r=rows(items,'A')
    if mode in {'pending','uncertain'}:r[0].update(status=mode,spans=None)
    elif mode=='missing':r.pop()
    elif mode=='changed_SHA':r[0]['input_sha256']='0'*64
    elif mode=='wrong_slice':r[0]['spans'][0]['end']+=1
    elif mode=='overlap':r[0]['spans']*=2
    elif mode=='bad_evidence':r[0]['evidence'][0]['text']='not in document'
    else:r[0]['rationale']='too short'
    with pytest.raises(ValueError):f.validate_pass(r,items,'A',complete=True)


def test_unicode_code_points_and_complete_clauses_are_not_byte_offsets(authored):
    root,items,raw=authored;r=rows(items,'A');key=r[0]['annotation_id'];answer=items[key]['model_output']
    start=answer.index('Ёж');r[0]['spans']=[{'start':start,'end':len(answer)-1,'text':answer[start:],'type':'unsupported_addition'}]
    assert f.validate_pass(r,items,'A',complete=True)[key]['spans'][0]['text']=='Ёж 🦔 рядом.'
    r[0]['spans'][0]['start']=len(answer[:start].encode())
    with pytest.raises(ValueError):f.validate_pass(r,items,'A',complete=True)


def test_A_then_B_chronology_and_no_resealing(authored):
    root,items,raw=authored;write_pass(root,items,'A')
    a=f.seal_pass(root,'A',sealing_run=1)
    assert a['method']=='ai_assisted' and a['complete_pairs']==250 and not a['human_independence_or_human_kappa_claimed']
    write_json(root/f.seal_path('A'),a)
    with pytest.raises(ValueError,match='already sealed'):f.seal_pass(root,'A')
    write_pass(root,items,'B');b=f.seal_pass(root,'B',sealing_run=2)
    assert b['same_AI_memory_may_correlate_strategies'] and b['pass_sha256']!=a['pass_sha256']
    write_json(root/f.seal_path('B'),b)
    with pytest.raises(ValueError):f.seal_pass(root,'B')


def test_A_refuses_if_B_already_exists(authored):
    root,items,raw=authored;write_pass(root,items,'A');write_pass(root,items,'B')
    with pytest.raises(ValueError,match='before B'):f.seal_pass(root,'A')


def test_B_refuses_modified_A_after_seal(authored):
    root,items,raw=authored;write_pass(root,items,'A');write_json(root/f.seal_path('A'),f.seal_pass(root,'A'))
    write_pass(root,items,'B');write_pass(root,items,'A',clean=True)
    with pytest.raises(ValueError,match='A seal'):f.seal_pass(root,'B')


def sealed_pair(root,items):
    write_pass(root,items,'A');write_json(root/f.seal_path('A'),f.seal_pass(root,'A'))
    write_pass(root,items,'B',clean=True);write_json(root/f.seal_path('B'),f.seal_pass(root,'B'))
    a={r['annotation_id']:r for r in rows(items,'A')}
    decisions={'schema':'v6-ai-silver-arbitration-v1','before_A_sha256':sha256(root/f.pass_path('A')),
        'before_B_sha256':sha256(root/f.pass_path('B')),'decisions':[{'annotation_id':k,'spans':a[k]['spans'],
        'reason_code':'source_contradiction','explanation':'Проверка исходного документа подтверждает число 12, не 19; выбирается полная ложная клауза.',
        'evidence':a[k]['evidence']} for k in sorted(items)]}
    write_json(root/'data/v6_ai250/arbitration.json',decisions);return decisions


def test_every_difference_arbitrated_without_overwriting_gold_or_passes(authored):
    root,items,raw=authored;sealed_pair(root,items)
    before=[sha256(root/f.pass_path(s)) for s in ('A','B')]
    final,diffs,passes=f.adjudicate(root)
    assert len(final)==len(diffs)==250 and all(r['spans'] for r in final)
    assert [sha256(root/f.pass_path(s)) for s in ('A','B')]==before
    assert not (root/'approved-train.jsonl').exists()


@pytest.mark.parametrize('mode',['missing','duplicate','forged_A','empty_reason','unknown'])
def test_arbitration_cannot_drop_disagreements_or_forge_history(authored,mode):
    root,items,raw=authored;d=sealed_pair(root,items)
    if mode=='missing':d['decisions'].pop()
    elif mode=='duplicate':d['decisions'][1]=copy.deepcopy(d['decisions'][0])
    elif mode=='forged_A':d['before_A_sha256']='0'*64
    elif mode=='empty_reason':d['decisions'][0]['explanation']=''
    else:d['decisions'][0]['annotation_id']='unknown'
    write_json(root/'data/v6_ai250/arbitration.json',d)
    with pytest.raises(ValueError):f.adjudicate(root)


def test_raw_transport_is_ordinary_and_numeric_stages_are_deferred():
    source=Path(f.__file__).read_text()
    assert 'transport.encrypt(' not in source and 'transport.decrypt(' not in source
    assert f.NUMERICAL=={'numerical-fixtures','silver-preflight','silver','stack','freeze','val'}
    assert f.INPUT_BYTES==1716125 and len(f.INPUT_SHA)==64


def test_workflow_keeps_corpus_manual_and_legacy_skip_on_export():
    import yaml
    raw=(f.ROOT/'.github/workflows/v6-final-campaign.yml').read_text();w=yaml.safe_load(raw)
    assert w['jobs']['sequential']['if'].startswith("github.event_name == 'workflow_dispatch'")
    assert '[skip ci]' in Path(f.__file__).read_text()
    assert 'git\', \'push\', \'origin\', evidence.BRANCH' in Path(f.__file__).read_text()
    assert 'held' not in w[True]['workflow_dispatch']['inputs']['stage']['options']
