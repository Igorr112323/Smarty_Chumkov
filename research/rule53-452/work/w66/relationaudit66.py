"""No re-selection. Validate both interpretations of the compact method plus frozen relation rule."""
from control66 import *
pin(R/'execution66.py','0fe3adf6b998620417da5851c17d2a6f1d0ba89df80228576c15c407239788b3')
import execution66 as exe
m=exe.m;st=exe.study
BASEC='f98a8e96e90da2dd6d87f37b70b45af05315767f26b44dcff55d7e5ac5146433'
ZONE=R/'relation'
TECH='95d196c2c9a706aed887ac1306997928eb021ed5e6d6814638b95729ecd72b40'
VPL='1ac6264fa6acc3f86da294c8086ff7a2171bcbb20a437aca3a936e7ee3dacd67'
EPL='7926445970ce0f2af73bcae4fbef2f2960d83b5f350e10bd40441e63a271ec94'
LOCKS={'relation/plan.md':'c8bcf9507bbfc0c26c4ff5521c932e86164bb04453e281c680f05a3c51060637','relation/transfer/plan.md':VPL,
       'relation/relation66b.py':'8b4727f1a46f564051452d3cb86dc49bac6a27a479cd65fb9a3c0109c2daf116','execution/plan.md':EPL,
       'execution/try1/complete.json':TECH,'shipment/plan.md':'e9bc3c7ea51e04fc48946010d8ddff5c4d73e9b4ab4dbe1c3bf1133aec2e83fc',
       'execution/processor66.py':exe.BINARY,'make66.py':'ae2f7ff978e4cc026ec0caefde6dd6d3af5c51cc47cabe54bbcd5d850a837dd8',
       'native/technical.json':'e75f274a4c8ec021cfda72e7f3ee8f807ccc7012444c2141ed86f1d11f7cceea',
       'learn/technical-r01.json':'ce8af610f5964b27d33f0e612ee3dc5dbcc3ea0ab06ad93df754e8ec45ded01e',
       'relation/s02/3.10.11.json':'8fa68e114df594e2ef297462b18adf8a7b66759de07d01e476bfafd0cf8cdd11',
       'relation/s02/3.12.14.json':'a380841ce14577279ba5ccfd8658eedfc0a97dd2b14e37837d8952092f45bfb1',
       'relation/transfer/checks1/3.10.11.json':'da85f998ffc040b550ba1e75926dfb7d3d17ecb9bc21e7f46a6b0f3ba220bd7f',
       'relation/transfer/checks1/3.12.14.json':'ddd22c841a87cc32ecbea339848c01de1fed0b995592bf486ee7e480b9218958'}
MODES=('fixed','nested')
def basis_delta():
    for k,sig in LOCKS.items():pin(R/k,sig)
    return dict(locks=LOCKS,core=st.setup(),processor=sha(Path(__file__)),role='verified on open train',reference=BASEC,origin=BASESHA,
        algorithm='one mandatory final relation pass, no reselection',protocol_version='1.0.0',schemes=st.SC)
def register():
    assert not (st.L/'decision.json').exists() and not (st.L/'begin.json').exists()
    print('Frozen addition before C',seal(ZONE/'registered.json',dict(utc=now(),binding=basis_delta())))
def confirm(lock):
    got=read(ZONE/'registered.json',lock)
    assert encode(got['binding'])==encode(basis_delta())
def accept_pick(lock,decision,sets,sig):
    confirm(lock)
    assert re.fullmatch('w[0-9]+',sets)
    dec=st.locked(decision)
    assert dec['reference']==BASEC
    proof=read(R/'shipment/folds'/sets/'proof.json',sig)
    assert proof['program']==LOCKS['make66.py'] and proof['decision']==decision
    weights=st.load(dec)
    for s in st.SC:
        for k in range(5):
            for mode in MODES:
                label=st.safe_idx(s,k)
                j,payload=exe.make.choose_payload(dec,weights,s,k,mode)
                tag=label+'-'+mode
                pth=R/'shipment/folds'/sets/tag
                item=proof['releases'][tag]
                rec=read(pth/'receipt.json',item['receipt'])
                assert rec['code']==proof['program'] and rec['fold']==label==item['label']
                assert rec['recipe']==dict(mode=mode,test=False,full=False,fold=label,decision=decision,
                                            weights=dec['weights'][label],index=j)
                assert rec['model']==item['weights']==H(encode(payload)+b'\n')
                pin(pth/'expanded/spanver/learn66.json',rec['model'])
                assert rec['zip']==item['zip']and rec['bytes']==item['bytes']
                pin(pth/exe.make.ARCHIVE,item['zip'])
    assert len(proof['releases'])==20
    return dec,proof,weights
def freeze(lock,decision,sets,sig):
    assert not(st.L/'start-T.json').exists()and not(st.rb.REF/'T/input.json').exists()
    dec,proof,weights=accept_pick(lock,decision,sets,sig)
    rec=dict(utc=now(),registered=lock,decision=decision,sets=sets,proof=sig,global_choice=dec['fixed']['portable'],
            choices={s:dec['nested'][s]['portable']for s in st.SC},no_T=True)
    print('All compact releases sealed before T',seal(ZONE/'freeze.json',rec))
def prepare(key,part,control):
    doc=read(ZONE/'freeze.json',key)
    choice,proof,weights=accept_pick(doc['registered'],doc['decision'],doc['sets'],doc['proof'])
    assert doc['no_T']and doc['global_choice']==choice['fixed']['portable']
    assert part in ('C','T')
    if part=='C':
        assert control==BASEC
    else:
        assert read(st.rb.REF/'T/complete.json',control)['setup']['freeze']==doc['decision']
    r,g,folds,groups,pairs,registry=st.start(choice['begin'])
    return doc,choice,proof,weights,g,folds,groups,pairs
def signature(values,ids):
    return H(encode([m.minimal(values[i])for i in ids]))
def take(folds,s,k,part):return init.role(folds[s],k)[1+int(part=='T')]
def evaluate_mode(g,folds,s,part,config,pairs,heads,known):
    stats=[collections.Counter()for _ in range(5)]
    before=[];after=[]
    keys=('inputs','defer','resolved','empty','evidence','changed_coordinates','changed_any','new','retired')
    for i,r in enumerate(g):
        k=st.idx(folds[s][i],part)
        pick=config[k]
        assert pick in st.POOLS['portable']
        entry=st.MENU[pick];w=heads[st.safe_idx(s,k)]
        raw=st.records(pairs,known,i)
        output=st.piece(pairs[i],raw,st.is_literal(r),entry,w)
        st.portable_check(r,raw,entry,w,output)
        found=exe.relation.resolve(r['model_output'],r['document_text'])
        post=output if found is None else m.stable(found,r['model_output'])
        stats[k].update(dict(inputs=1,defer=int(found is None),resolved=int(found is not None),empty=int(found==[]),
            evidence=int(bool(found)),changed_coordinates=int(m.independent.tos(post)!=m.independent.tos(output)),
            changed_any=int(post!=output),new=int(bool(post)and not output),retired=int(bool(output)and not post)))
        before.append(output);after.append(post)
    assert len(before)==len(after)==551
    count=sum(stats,collections.Counter())
    counts=[{j:int(t[j])for j in keys}for t in [*stats,count]]
    assert all(t['defer']+t['resolved']==t['inputs']and t['resolved']==t['evidence']+t['empty']for t in counts)
    return before,after,counts
def run(key,part,control,primary):
    assert part in ('C','T')
    out=ZONE/'counts'/part
    if part=='C':
        assert not(st.L/'start-T.json').exists()and primary=='C'
    else:
        assert read(st.L/'complete.json',primary)['freeze']==read(ZONE/'freeze.json',key)['decision']
        assert read(ZONE/'counts/C/complete.json')['freeze']==key
    doc,dec,proof,weights,g,folds,groups,pairs=prepare(key,part,control)
    if not (out/'start.json').exists():
        seal(out/'start.json',dict(utc=now(),freeze=key,part=part,control=control,primary=primary))
    opened=read(out/'start.json')
    assert opened['freeze']==key and opened['part']==part and opened['control']==control and opened['primary']==primary
    summary={};ci={}
    for s in st.SC:
        if part=='C':prior=read(st.L/'C.json',dec['C'])[s]['reports']
        else:prior=read(st.L/(s+'-T.json'),read(st.L/'complete.json',primary)['reports'][s])['reports']
        known=st.rb.restore(part,'C'if part=='C'else doc['decision'],control,g,folds,s)
        variants={'rule53':known[st.CODE[1]],'rule53-vessel-2':known[st.CODE[2]]}
        positions=st.cases(dec,s)
        changes={}
        for mode in MODES:
            src=mode+'-portable';tag=mode+'-statement'
            variants[src],variants[tag],changes[mode]=evaluate_mode(g,folds,s,part,positions[src],pairs,weights,known)
        reports={};ids={};matrices={}
        for name,vals in variants.items():
            measured=m.block(g,vals,folds,s,part)
            if name in prior:assert measured==prior[name],(s,part,name)
            reports[name]=measured
            ids[name]=[signature(vals,take(folds,s,k,part))for k in range(5)]
            if part=='T':
                mat=m.independent.matrix(g,vals)
                assert m.digest(mat)==measured['observations']
                matrices[name]=[list(map(int,t))for t in mat]
        summary[s]=st.ensure(out/(s+'.json'),dict(reports=reports,verified_rows=ids,changes=changes))
        print('Verified relation layer',s,part,summary[s],flush=True)
        if part=='T':
            for base in ('rule53','rule53-vessel-2','fixed-portable','nested-portable'):
                name=s+'-'+base
                data=st.intervals(matrices,groups,base)
                assert data['totals']=={n:d['total']for n,d in reports.items()}
                ci[name]=st.ensure(out/'uncertainty'/(name+'.json'),data)
                print('Confidence',name,ci[name],now(),flush=True)
    info=dict(utc=now(),freeze=key,source=sha(Path(__file__)),scheme=summary,intervals=ci,control=control,primary=primary,
            opening=sha(out/'start.json'),part=part,pairs=len(g),groups=len(groups),protocol_version='1.0.0')
    print('Statement evaluation',part,seal(out/'complete.json',info))
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    {'register':register,'freeze':freeze,'score':run}[cmd](*args)
