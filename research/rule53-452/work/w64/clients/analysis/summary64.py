"""Recount existing artifacts without any process execution or API calls."""
from pathlib import Path
import sys,re,os,io,csv,json
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from static64 import *
from verify64 import replay,VERSION_ORDER,FORMS
def freeze(event,args):
    if event.startswith('socket.') or event in ('os.system','os.spawn','subprocess.Popen'):
        raise PermissionError('local artifact audit only')
def mapping(text):
    marks=[];output=[]
    for m in re.finditer(r'\r\n|[\r\n]|[^\r\n]',text):
        marks.append((m.start(),m.end()-1))
        output.append('\n' if '\r' in m.group() else m.group())
    assert marks[0][0]==0 and marks[-1][1]==len(text)-1
    assert all(a[1]+1==b[0] for a,b in zip(marks,marks[1:]))
    return ''.join(output),marks
def main():
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    sys.addaudithook(freeze)
    selected=sys.argv[1]
    assert selected=='confirmation' or re.fullmatch('rehearsal[0-9]{2}',selected)
    area=checked(HERE/selected)
    diagnostics=HERE/'analysis'
    final=read(area/'complete.json')
    rebuilt,paper=replay(area)
    assert rebuilt==read(area/'recount.json') and HASH(paper)==sha(area/'records.csv')==final['table']
    source=read(area/'start.json')
    assert final['recount']==sha(area/'recount.json') and rebuilt['start']==sha(area/'start.json')
    rows={q['id']:q for q in read(area/'inputs/spec.json')['valid']}
    def texts(key):
        return [(area/'inputs'/rows[key][f]['path']).read_bytes().decode('utf-8-sig') for f in ('answer','document')]
    a,d=texts('unicode')
    b,doc=texts('linefeeds')
    normalized,marks=mapping(a)
    assert normalized==b and mapping(d)[0]==doc
    views={}
    index={}
    for version in VERSION_ORDER:
        folder=area/('direct-'+version.replace('.',''))
        if not (folder/'complete.json').is_file():continue
        direct=read(folder/'complete.json')
        descriptors={}
        for key,field in direct['rows'].items():
            if not field.get('schema'):continue
            descriptors[key]={k:field[k] for k in ('route','spans','tokens','stable','stream','exact','token_check','same_stream')}
        index[version]=dict(answers=descriptors,total=direct['tokens'],exact=direct['exact'],
             streams=direct['streams_equal'],exe=direct['exe'])
        if 'unicode' not in descriptors or 'linefeeds' not in descriptors:continue
        x=read(folder/'unicode.json')['output']
        y=read(folder/'linefeeds.json')['output']
        reconstructed=[];text_ok=True
        for s in y['spans']:
            l,r=marks[s['start']][0],marks[s['end']][1]
            reconstructed.append(dict(s,start=l,end=r))
            text_ok&=mapping(a[l:r+1])[0]==b[s['start']:s['end']+1]
        views[version]=dict(answer_lengths=[len(a),len(b)],doc_lengths=[len(d),len(doc)],
          original=[[s['start'],s['end']] for s in x['spans']],browser=[[s['start'],s['end']] for s in y['spans']],
          projected=[[s['start'],s['end']] for s in reconstructed],all_fields_match=reconstructed==x['spans'],
          literal_ranges_equal=x['spans']==y['spans'],quote_equal=text_ok,
          risk_equal=x['answer_risk']==y['answer_risk'],share_equal=x['ai_share']==y['ai_share'])
    results=[];lines=[]
    for key in rows:
        item=rows[key]
        r=dict(id=key,len_answer=item['answer']['len'],len_doc=item['document']['len'],answer_bytes=item['answer']['bytes'],
             document_bytes=item['document']['bytes'],ui_reference=item['ui_reference'],answers=0,token_streams=0,
             cli_file=0,cli_text=0,http=0,browser=0,exported=0,visible=0,narrow_overflow=0,wide_overflow=0)
        for v,arm in index.items():
            row=arm['answers'].get(key)
            if row:
                r['answers']+=int(row['exact'])
                r['token_streams']+=int(row['same_stream'])
                if v=='3.10.11':r.update(route=row['route'],tokens=row['tokens'],spans=row['spans'])
        lines.append(r)
    for mode in FORMS:
        arm={}
        for kind in ['cli','http']:
            folder=area/(kind+'-'+mode)
            status=folder/'complete.json'
            if status.exists():arm[kind]=read(status)
            if kind=='http' and (folder/'server.json').exists():arm['server']=read(folder/'server.json')
            for entry in lines:
                for prefix in (['file','text'] if kind=='cli' else ['post']):
                    path=folder/(prefix+'-'+entry['id']+'.json')
                    if path.exists() and read(path).get('exact'):entry['cli_'+prefix if kind=='cli' else 'http']+=1
        arms=[]
        for kind in ['standard','maxboth','maxbytes','maxrow']:
            folder=area/('web-'+mode+'-'+kind)
            if not (folder/'complete.json').is_file():continue
            info=read(folder/'complete.json')
            detail={k:info[k] for k in ('case','browser','playwright','node','ok','exported','negatives','overflow','max_overflow','max_outside','local_only','raw','cases_over_200','failed')}
            detail['limits']={k:info['worker'][k] for k in ('process_cap','group_cap','peak_process','peak_group')}
            arms.append(detail)
            for rec in info['records']:
                if not rec.get('ok'):continue
                old=next(item for item in lines if item['id']==rec['id'])
                old['browser']+=1
                old['visible']+=rec['visible']
                old['exported']+=rec['spans']
                old['narrow_overflow' if rec['key'].endswith('-390') else 'wide_overflow']+=int(rec['overflow']>0)
        arm.update(mode=mode,browser=arms)
        results.append(arm)
    keys=list(dict.fromkeys(k for q in lines for k in q))
    table=io.StringIO()
    w=csv.DictWriter(table,keys,lineterminator='\n')
    w.writeheader();w.writerows(lines)
    dest=ensure_dir(diagnostics/selected)
    ssha=put(dest/'cases.csv',table.getvalue().encode('utf-8-sig'))
    record=dict(protocol_version=PROTOCOL,model=rebuilt['model'],rehearsal=rebuilt['rehearsal'],
       proof=sha(area/'complete.json'),source=sha(Path(__file__)),plan=sha(diagnostics/'plan.md'),
       origin={k:source['identity'][k] for k in ('version','zip','exe','zip_bytes','exe_bytes','lock','manifest','ui')},
       totals=rebuilt['checks'],passed=rebuilt['passed'],total=rebuilt['total'],differences=rebuilt['different_streams'],
       mapping=views,interpreters=index,services=results,table=ssha,rows=lines)
    print('Written',emit(dest/'analysis.json',record),ssha)
    print('Passing',record['passed'],record['total'],'verified projections',sum(r['all_fields_match'] for r in views.values()))
    print('UI recovered',sum(q['browser'] for q in lines),'visible',sum(q['visible'] for q in lines),'exported',sum(q['exported'] for q in lines))
if __name__=='__main__':main()
