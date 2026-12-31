"""Byte-identical XZ computation with a training-only view of the inner XP exclusions."""
import hashlib,math
from fit_xz import fb,disjoint,digest,xm_loss,jbytes,rt,expectation,fit_E,heads
from xggcore import xgg64 as gg
def fit_backbone(tag,idx,part,g,weights,ids,keys,prep,stories,codes,extended,aux):
    aux.cached.clear()
    # A memo is local to exactly one training set and one pass.
    cache={}
    def language(rows):
        key=tuple(rows)
        if key not in cache:
            cache[key]=fb.baseline(rows,g,prep)
        return cache[key]
    def parent(rows):
        history=[];records=[];order=[]
        for k in sorted({part[i] for i in rows}):
            inside=[i for i in rows if part[i]!=k]
            omitted=[i for i in rows if part[i]==k]
            disjoint(inside,omitted,ids,keys)
            base,proof=language(inside)
            out=fb.row_targets(g,omitted,weights,part,prep,base)
            assert len(out)==len(omitted)
            history.append(dict(part=k,n=len(inside),held=len(omitted),inside=digest(inside),
                         excluded=digest(omitted),overlap=0,independent=digest(out),base=proof))
            records.extend(out)
            order.extend(omitted)
        assert sorted(order)==sorted(rows)
        extra,training=xm_loss.corrections(records,rt.xm._logit)
        base,proof=language(rows)
        model=dict(base,**extra)
        report=dict(n=len(rows),indices=digest(rows),inner=history,details=training,sha=digest(model),
                    features=digest(records),base=proof)
        return model,records,[ids[i] for i in order],report
    def bytedigest(model):
        return hashlib.sha256(jbytes(model)+b'\n').hexdigest()
    xm_model,records,order,main=parent(idx)
    xm_prior=expectation(tag,'xm')
    assert main['features']==xm_prior['details']['independent_features']
    assert main['indices']==xm_prior['fit_rows'] and bytedigest(xm_model)==xm_prior['sha256']
    forest={};info={}
    for key in ('E','T','W'):
        forest[key],evidence=fb.gradient(records,order,key)
        info[key]=dict(digest=digest(evidence),trees=evidence['trees'])
    model=dict(xm_model,forest=forest)
    xp_prior=expectation(tag,'xp')
    assert xp_prior['fit_rows']==digest(idx) and xp_prior['details']['training_data']==main['features']
    assert bytedigest(model)==xp_prior['sha256']
    # XX is trained for localization only. Its model is never given to the switch trainer.
    locator,loc_proof=aux.train(idx,part)
    xx_state=dict(model,locator=locator)
    xx_prior=expectation(tag,'xx')
    assert bytedigest(xx_state)==xx_prior['sha256'] and digest(idx)==xx_prior['fit_rows']
    assert digest(loc_proof)==digest(xx_prior['details']['fit'])
    xw_prior=expectation(tag,'xw')['details']
    assert xw_prior['xp']==bytedigest(model) and xw_prior['xm']==bytedigest(xm_model)
    e,proof_e=fit_E(g,idx,stories,weights,ids)
    assert proof_e==xw_prior['laws']['tasks']['E'] and digest(e)==proof_e['hash']
    # Separate inner fits for each omitted document partition.
    independent=[];log=[];order=[]
    train_inputs={}
    for k in sorted({part[i] for i in idx}):
        inside=[i for i in idx if part[i]!=k]
        excluded=[i for i in idx if part[i]==k]
        disjoint(inside,excluded,ids,keys)
        fresh,earlier,identifiers,sub=parent(inside)
        width,tproof=fb.gradient(earlier,identifiers,'W')
        e_inner,evidence_inner=fit_E(g,inside,stories,weights,ids)
        ref=next(t for t in xw_prior['first_level'] if t['part']==k)
        assert ref['inside']==digest(inside) and ref['excluded']==digest(excluded)
        assert evidence_inner==ref['parent']['laws']['tasks']['E'] and digest(width)==ref['parent']['width']
        assert sub['sha']==ref['parent']['sha'] and sub['features']==ref['parent']['features']
        assert len(sub['inner'])==len(main['inner'])-1
        xp_only=dict(fresh,forest={'W':width},law=e_inner)
        # Freeze switch labels before XX is run on this set.
        rows=[heads.row_for(i,g,prep[i],stories[i],codes[i],xp_only,weights[i]) for i in excluded]
        core_hash=digest(rows)
        # The inner XP fit excludes this entire component partition. No XX labels or scores.
        for i in excluded:
            pair,ev=prep[i][0][0]
            sample=rt.xm.sample64(g[i]["model_output"],pair,ev,xp_only)
            x=gg.vector(sample[2],extended[i][2][0][1])
            gate=rt._r(sample,xp_only,12)
            assert gate==rt.xm.gate64(sample,xp_only)[12] and i not in train_inputs
            assert len(x)==32 and all(type(z)==int for z in x)
            train_inputs[i]=(gate,x)
        input_hash=digest([train_inputs[i] for i in excluded])
        sub_locator,sub_proof=aux.train(inside,part)
        assert sub_proof['ranks']['ids']==digest(inside)
        assert sub_proof['ranks']['intersection']==sub_proof['ranks']['v19_used']==0
        for group in sub_proof['inner']:
            assert group['rank']['intersection']==group['rank']['v19_used']==0
        for i in excluded:
            pair,events=prep[i][0][0]
            sample=rt.xm.sample64(g[i]['model_output'],pair,events,xp_only)
            _,_,off,on,_,_=rt.observed(sample,pair[0]['coords'],prep[i][1],xp_only)
            shifted=rt.localize(sample,extended[i][2][0],dict(locator=sub_locator),on)
            assert bool(shifted)==bool(on)
            assert bool(rt.xm.sem_apply(on,prep[i][1]))==bool(rt.xm.sem_apply(shifted,prep[i][1]))
        assert digest(rows)==core_hash
        assert digest([train_inputs[i] for i in excluded])==input_hash
        sub.update(width=digest(width),width_fit=digest(tproof),law=evidence_inner,auxiliary=sub_proof,
                   unchanged_labels=True,compared=len(excluded))
        independent.extend(rows);order.extend(excluded)
        log.append(dict(part=k,n=len(inside),held=len(excluded),inside=digest(inside),
                        excluded=digest(excluded),overlap=0,features=digest(rows),parent=sub))
    assert len(log)==(5 if tag=='full' else 3) and sorted(order)==sorted(idx)
    assert abs(math.fsum(v['weight'] for v in independent)-len({ids[i] for i in idx}))<1.e-8
    trained,details=heads.train(independent)
    output=dict(xx_state,xz=trained,law=e,schema='xz64.1')
    evidence=dict(parent=main,first_level=log,language_sets=len(cache),xz=details,forests=info,
                  xx=bytedigest(xx_state),localization=loc_proof,law=proof_e,
                  xm=bytedigest(xm_model),xp=bytedigest(model),full_digest=digest(output))
    assert sorted(train_inputs)==sorted(idx)
    return output,evidence,train_inputs
