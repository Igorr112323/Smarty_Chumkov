# SPDX-License-Identifier: MIT
# Original own-A histogram-constrained synthetic adapter; LICENSE-V7. No IO.
"""Word substitutions AND long wholly/partly unsupported annotation units.

Targets are fitted anew on EVERY permitted own-A/inner-A, never global551/C/T.
A reserved short-control stratum is explicit, not disguised as gold matching.
The remaining span slots match integer own-A histogram quotas AND sampled donor
lengths exactly, with fail-closed acceptance. No donor clipping or gold copying.

Long blocks use multiple independent restricted-world assertions, including
supported clauses inside partly unsupported units. Composite units carry the
primary error kind; all atom kinds/support statuses are retained for audit.
This annotation-unit convention is NOT a claim that every labelled token is
independently false, nor independent human semantic validation.
"""
from collections import Counter
import copy
import math
import re
from spanver import v7_synthetic as s
from spanver.v7_inputs import digest,isolate_fit
from spanver.v7_span_style import BINS,length_bin,length_statistics,compare_statistics

VERSION="v7-A-only-histogram-assertion-style-v2"
MINIMAL_CONTROL_DENOMINATOR=20 # ~5% of positive span slots, inside SAME120 rows.
MAX_RENDER_WORDS=4096          # Fail, NEVER clip/redistribute a donor tail.
_FRAMES=("","Здесь ","В реестре ","В данном реестре ","Согласно приведённой выше записи, ",
         "Если обратиться к приведённой записи, ","Если обратиться к данной приведённой записи, ")


def _words(text):return len(re.findall(r"\S+",text))


def style_profile(fit_rows):
    from spanver.evaluate import token_positions
    if not fit_rows or len({r["pair_id"] for r in fit_rows})!=len(fit_rows) or any(r.get("split")!="train" for r in fit_rows):
        raise ValueError("unique nonempty fit-A TRAIN only style population required")
    examples=[]
    for row in sorted(fit_rows,key=lambda r:r["pair_id"]):
        answer=row["model_output"];words=token_positions(answer)
        for span in row["spans"]:
            a,b=span["start"],span["end"]
            if (type(a) is not int or type(b) is not int or not 0<=a<=b<len(answer)
                    or span.get("text")!=answer[a:b+1]):raise ValueError("unchanged gold style coordinates required")
            n=sum(x<=b and y>=a for x,y in words)
            if not 1<=n<=MAX_RENDER_WORDS:raise ValueError("own-A span outside explicit render resource guard; no hidden tail clipping")
            examples.append({"donor":row["pair_id"],"type":span["type"],"words":n,"answer_words":len(words),
                "at_answer_start":not answer[:a].strip(),"at_answer_end":not answer[b+1:].strip(),
                "sentence_endings":len(re.findall(r"[.!?…](?:\s|$)",answer[a:b+1]))})
    if not examples:raise ValueError("positive FIT-A examples required for style fit")
    return {"examples":examples,"fit_ids":sorted(r["pair_id"] for r in fit_rows),
        "fit_ids_sha256":digest(sorted(r["pair_id"] for r in fit_rows)),"style_sha256":digest(examples),
        "length_statistics":length_statistics([x["words"] for x in examples]),"C_T_labels_or_text_used":False}


def _slots(base_rows):
    by_key={}
    for row in base_rows:
        if row.get("split")!="train" or row["provenance"]["generator"]!=s.VERSION:
            raise ValueError("original admitted TRAIN fact-world replay only")
        s.validate_pair(row)
        p=row["provenance"];key=(row["source_group"],p["arm"])
        group=by_key.setdefault(key,{})
        if p["variant"] in group:raise ValueError("exactly one original variant per contrast required")
        group[p["variant"]]=row
    slots=[]
    for key,variants in sorted(by_key.items()):
        if set(variants)!=set(s.VARIANTS):raise ValueError("complete same-answer opposite-context contrasts required")
        a,b=(variants[v] for v in s.VARIANTS)
        if a["model_output"]!=b["model_output"] or a["provenance"]["mutations"]!=b["provenance"]["mutations"]:
            raise ValueError("unchanged original contrast answers/mutations required")
        p=a["provenance"]
        for field,value in p["mutations"].items():
            slots.append({"key":(*key,field),"kind":s.claim_kind(field,p["arm"]),"literal_words":_words(s.surface(field,value))})
    return sorted(slots,key=lambda x:(digest([VERSION,"slot",x["key"]]),x["key"]))


def histogram_plan(profile,slots):
    """Largest remainder quotas, then stratified own-A order-statistic donors.

    Controls are separate from the matched stratum. Acceptance is EXACT quotas
    and exact assigned donor lengths, not an always-passing donor length cap.
    """
    if len(slots)<4:raise ValueError("at least four positive slots for short + long style coverage required")
    controls=max(1,len(slots)//MINIMAL_CONTROL_DENOMINATOR);minimal=slots[:controls];remaining=list(slots[controls:])
    population=profile["examples"];N=len(remaining);freq=Counter(length_bin(x["words"]) for x in population)
    names=[name for name,_,_ in BINS];quotas={name:N*freq[name]//len(population) for name in names}
    extra=N-sum(quotas.values())
    order=sorted(names,key=lambda name:(-(N*freq[name]%len(population)),names.index(name)))
    for name in order[:extra]:quotas[name]+=1
    plan={x["key"]:{"stratum":"minimal_control","target_words":x["literal_words"],"donor":None,"kind":x["kind"]} for x in minimal}
    for name in names:
        count=quotas[name]
        donors=sorted((x for x in population if length_bin(x["words"])==name),key=lambda x:(x["words"],x["donor"],x["type"]))
        for j in range(count):
            donor=donors[min(len(donors)-1,math.floor((j+.5)*len(donors)/count))]
            eligible=[x for x in remaining if x["literal_words"]<=donor["words"]]
            if not eligible:raise ValueError("own-A length quota incompatible with remaining primary literals; no silent rebinning")
            chosen=min(eligible,key=lambda x:(x["kind"]!=donor["type"],digest(["donor-slot",x["key"],j,name])))
            remaining.remove(chosen)
            plan[chosen["key"]]={"stratum":"own_A_histogram_matched","target_words":donor["words"],"donor":donor,"kind":chosen["kind"]}
    if remaining or len(plan)!=len(slots):raise ValueError("every positive slot assigned exactly once")
    all_quotas=dict(quotas)
    for item in plan.values():
        if item["stratum"]=="minimal_control":all_quotas[length_bin(item["target_words"])]+=1
    return plan,{"matched_stratum_target_integer_quotas":quotas,"all_output_target_integer_quotas":all_quotas,
        "minimal_control_slots":controls,"matched_slots":N,
        "minimal_control_policy":"floor(span_slots/20), at least1 (~5%); explicit short-control +own-A mixture, NOT claimed exact pure gold distribution",
        "target_population":"ONLY this base own-A (inner-A for an inner base)",
        "acceptance_rule":"matched actual bins equal integer quotas AND every actual span word length equals assigned own-A donor length; minimal and wholly/partly unsupported10+word coverage required",
        "tail_clipping_allowed":False,"gold_style_histogram_fit_on_C_T_or_global551":False,
        "quantization_total_variation_upper_bound":sum(abs(quotas[name]/N-freq[name]/len(population)) for name in names)/2}


def _false_values(world,arm):
    other=world["records"][world["distractor"]]
    return {**{f:other[f] for f in s.FIELDS if f!="extra"},"extra":s.mutation(world,"invention")["extra"]}


def _atom_options(world,field,value):
    """Truth-preserving attribution frames; no invented padding assertions."""
    choices={}
    for form in range(6):
        left,literal,right=s._assertion_parts(world,field,value,form)
        for frame in _FRAMES:
            text=frame+left+literal+right;n=_words(text)
            # Keep the earliest deterministic form for a given word cost.
            choices.setdefault(n,{"fragment":text,"field":field,"value":value,"subject":world["focus"],
                "value_start":len(frame+left),"value_end":len(frame+left+literal)-1,"form":form})
    return choices


def _block(world,field,changes,neutral,target,mode,scope):
    false_fields=[field]+[f for f in changes if f!=field]
    required=[field]
    if mode=="partly_unsupported":required.append(neutral[0])
    elif target>=24:required.append(false_fields[1])
    pool=false_fields if mode=="wholly_unsupported" else [*false_fields,*neutral]
    values={**world["records"][world["focus"]],**changes}
    options={f:_atom_options(world,f,values[f]) for f in pool}
    sequence=list(required);chosen=None
    while sum(min(options[f]) for f in sequence)<=target:
        # DP across short, complete assertion templates. No arbitrary text cuts
        # or under-specified padding to force a long span into its target bin.
        states={0:[]}
        for f in sequence:
            next_states={}
            for used,path in states.items():
                for n,atom in options[f].items():
                    if used+n<=target:next_states.setdefault(used+n,path+[atom])
            states=next_states
        if target in states:chosen=states[target];break
        sequence.append(pool[(len(sequence)-len(required))%len(pool)])
    if chosen is None:raise ValueError("exact own-A long target cannot be rendered as complete assertions; no clipping")
    parts=[];atoms=[];cursor=0
    for i,atom in enumerate(chosen):
        if i:parts.append(" ");cursor+=1
        fragment=atom["fragment"]
        # Joining clauses changes ONLY the final statement punctuation; word
        # counts/value coordinates are unchanged. Multisentence keeps periods.
        if scope=="sentence" and i<len(chosen)-1:fragment=fragment[:-1]+";" if fragment.endswith(".") else fragment
        atoms.append({k:v for k,v in atom.items() if k!="fragment"}|{
            "start":cursor,"end":cursor+len(fragment)-1,
            "value_start":cursor+atom["value_start"],"value_end":cursor+atom["value_end"]})
        parts.append(fragment);cursor+=len(fragment)
    text="".join(parts)
    if _words(text)!=target:raise ValueError("rendered complete-assertion word accounting differs")
    return text,atoms


def _short(world,field,value,target):
    """A complete visible assertion; annotate a bounded window around its value."""
    left,literal,right=s._assertion_parts(world,field,value,0)
    # Sufficient true attribution words if a short donor requests6-10 words.
    while _words(left+literal+right)<target:left="В данной записи "+left
    text=left+literal+right;words=list(re.finditer(r"\S+",text));a=len(left);b=a+len(literal)-1
    first=next(i for i,m in enumerate(words) if m.end()>a);last=max(i for i,m in enumerate(words) if m.start()<=b)
    start=max(0,min(first-(target-(last-first+1))//2,len(words)-target));end=start+target-1
    if not start<=first<=last<=end:raise ValueError("complete false value must remain inside short target")
    atom={"subject":world["focus"],"field":field,"value":value,"start":0,"end":len(text)-1,
          "value_start":a,"value_end":b,"form":0}
    # For a one/two-word substitution use exact literal endpoints, not a period
    # attached to the word. Longer style windows keep original Unicode words.
    lo,hi=(a,b) if target==_words(literal) else (words[start].start(),words[end].end()-1)
    return text,[atom],lo,hi


def validate_style_pair(row):
    """Recompute every atom's relational support and the annotation-unit rule."""
    p=row["provenance"];world=s.make_world(p["seed"],p["world_index"]);context=copy.deepcopy(world["records"])
    bad=p["variant"]=="unsupported"
    if not bad:context[world["focus"]].update(p["mutations"])
    document,anchors=s.render_document(world,context)
    if context!=p["context_facts"] or document!=row["document_text"] or anchors!=p["document_value_anchors"]:
        raise ValueError("visible style grounding differs from recomputed restricted-world facts")
    answer=row["model_output"];expected=[];modes=Counter()
    for unit in p["style_units"]:
        a,b=unit["start"],unit["end"]
        if type(a) is not int or type(b) is not int or not 0<=a<=b<len(answer):raise ValueError("bounded original style unit coordinates required")
        if _words(answer[a:b+1])!=unit["target_words"]:raise ValueError("explicit target length acceptance failed")
        statuses=[]
        for atom in unit["atoms"]:
            va,vb=atom["value_start"],atom["value_end"]
            if (not 0<=atom["start"]<=va<=vb<=atom["end"]<len(answer)
                    or not a<=va<=vb<=b):raise ValueError("every audited assertion value must lie inside its annotation unit")
            if unit["scope"] in {"sentence","multi_sentence"} and not a<=atom["start"]<=atom["end"]<=b:
                raise ValueError("long units must contain COMPLETE audited assertions, not arbitrary word padding")
            if answer[va:vb+1]!=s.surface(atom["field"],atom["value"]):raise ValueError("exact visible style atom value required")
            statuses.append(s.support_status(context,atom["subject"],atom["field"],atom["value"]))
        if bad:
            if all(x=="supported" for x in statuses):raise ValueError("unsupported unit must contain an actually unsupported assertion")
            if unit["support_mode"]=="wholly_unsupported" and any(x=="supported" for x in statuses):
                raise ValueError("wholly unsupported units may not hide supported atoms")
            if unit["support_mode"]=="partly_unsupported" and not any(x=="supported" for x in statuses):
                raise ValueError("partly unsupported units must include a genuine supported assertion")
            expected.append({"start":a,"end":b,"text":answer[a:b+1],"type":unit["kind"],"claim_id":unit["claim_id"]})
        elif any(x!="supported" for x in statuses):raise ValueError("clean opposite context must support EVERY style assertion")
        modes[unit["support_mode"]]+=1
    for atom in p["supported_carriers"]:
        if s.support_status(context,atom["subject"],atom["field"],atom["value"])!="supported":
            raise ValueError("unlabelled style carrier must be independently supported")
    if row["spans"]!=expected or row["clean"] is not (not expected):raise ValueError("style labels differ from independent annotation-unit truth check")
    return dict(modes)


def adapt_replay(base_rows,fit_rows,*,admitted_gold,excluded_ids):
    fit_ids=[r["pair_id"] for r in fit_rows]
    allowed,fit_isolation=isolate_fit(admitted_gold,fit_ids,excluded_ids)
    if len(allowed)!=len(fit_rows):raise ValueError("style statistics touched excluded C/T/inner targets")
    profile=style_profile(fit_rows);slots=_slots(base_rows);plan,criteria=histogram_plan(profile,slots)
    # Label-independent allocation of long fully/partly unsupported units.
    eligible=sorted((key for key,item in plan.items() if item["stratum"]!="minimal_control" and item["target_words"]>=20),
                    key=lambda key:digest([VERSION,"support-mode",key]))
    partial=set(eligible[::2]);rows=[];selected=set();fallback=0;matched_lengths=[];control_lengths=[];coverage=Counter()
    for row in base_rows:
        p=row["provenance"];world=s.make_world(p["seed"],p["world_index"]);arm=p["arm"]
        original=p["mutations"];changes=dict(original)
        # Extra independent wrong facts, not one false value repeated forever.
        # This is an explicit rendering/semantic-unit augmentation, NOT a pure
        # causal length ablation. Context counterfactuals update ALL these facts.
        available=sorted(set(s.FIELDS)-set(changes),key=lambda f:digest(["extra-false",world["group_id"],arm,f]))
        for f in available[:min(2,max(1,4-len(changes)))]:changes[f]=_false_values(world,arm)[f]
        neutral=[f for f in s.FIELDS if f not in changes and world["records"][world["focus"]][f] is not None]
        if not neutral:raise ValueError("a supported field must remain for partial-unit controls")
        context=copy.deepcopy(world["records"])
        bad=p["variant"]=="unsupported"
        if not bad:context[world["focus"]].update(changes)
        document,anchors=s.render_document(world,context);out=s.AppendText();units=[];carriers=[];donors=[]
        for index,(field,value) in enumerate(original.items()):
            key=(world["group_id"],arm,field);item=plan[key];donor=item["donor"];target=item["target_words"];kind=item["kind"]
            if index:out.add("\n\n")
            if donor:
                donors.append(donor["donor"]);selected.add(donor["donor"]);fallback+=donor["type"]!=kind
            if donor and not donor["at_answer_start"]:
                f=neutral[0];out.add("".join(s._assertion_parts(world,f,world["records"][world["focus"]][f],0))+"\n")
                carriers.append({"subject":world["focus"],"field":f,"value":world["records"][world["focus"]][f]})
            mode="minimal_substitution" if item["stratum"]=="minimal_control" else "partly_unsupported" if key in partial else "wholly_unsupported"
            scope="value" if mode=="minimal_substitution" else "partial_clause" if target<=10 else "sentence" if target<=30 else "multi_sentence"
            if target<=10:
                text,atoms,lo,hi=_short(world,field,value,target)
            else:
                text,atoms=_block(world,field,changes,neutral,target,mode,scope);lo,hi=0,len(text)-1
            shift=out.length;out.add(text[:lo]);start,end=out.add(text[lo:hi+1],kind=kind,claim_id=f"style-{index}");out.add(text[hi+1:])
            atoms=[{**a,**{k:a[k]+shift for k in ("start","end","value_start","value_end")},
                    "kind":s.claim_kind(a["field"],arm)} for a in atoms]
            units.append({"start":start,"end":end,"claim_id":f"style-{index}","kind":kind,"primary_field":field,
                "stratum":item["stratum"],"target_words":target,"actual_words":_words(text[lo:hi+1]),
                "scope":scope,"support_mode":mode,"atoms":atoms})
            if bad:
                (control_lengths if item["stratum"]=="minimal_control" else matched_lengths).append(target)
                coverage[mode]+=1
                if target>=10:coverage[mode+"_10plus"]+=1
                coverage[scope]+=1
            if donor and not donor["at_answer_end"]:
                f=neutral[-1];out.add("\n"+"".join(s._assertion_parts(world,f,world["records"][world["focus"]][f],2)))
                carriers.append({"subject":world["focus"],"field":f,"value":world["records"][world["focus"]][f]})
        doc_id=world["group_id"]+"-style-"+digest(document)[:16]
        result=copy.deepcopy(row);result.update({"schema":"v7-A-only-histogram-style-pair-v2",
            "pair_id":row["pair_id"]+"-style-"+profile["style_sha256"][:16],"doc_id":doc_id,"doc_ids":[doc_id],
            "document_text":document,"model_output":out.text,"spans":out.spans if bad else [],"clean":not bad,
            # Histogram quotas depend on ALL own-A labels, not only the selected donor.
            "source_pair_ids":sorted({row["pair_id"],*fit_ids,*donors})})
        result["provenance"]={**p,"generator":VERSION,"original_generator":s.VERSION,"original_mutations":original,
            "mutations":changes,"context_facts":context,"document_value_anchors":anchors,
            "style_fit_ids_sha256":profile["fit_ids_sha256"],"style_sha256":profile["style_sha256"],
            "style_units":units,"supported_carriers":carriers,"answer_claims":[a for u in units for a in u["atoms"]],
            "gold_text_copied":False,"style_fitted_after_own_inner_exclusions":True,"semantic_labels_manually_verified":False,
            "annotation_unit_policy":"minimal false value OR primary-kind complete wholly/partly unsupported unit; supported atoms within partial units deliberately included",
            "omission_operation":"false_permission_assertion_unit" if arm=="omission" else None}
        validate_style_pair(result);rows.append(result)
    # Source/donor closure includes original worlds AND this fit's own A donors.
    kept,audit=isolate_fit(admitted_gold+base_rows+rows,[r["pair_id"] for r in rows],excluded_ids)
    if len(kept)!=len(rows):raise ValueError("style/donor lineage touched excluded C/T/inner targets")
    contrast={}
    for row in rows:
        key=(row["source_group"],row["provenance"]["arm"])
        old=contrast.setdefault(key,row["model_output"])
        if old!=row["model_output"]:raise ValueError("opposite-label answers changed across contexts")
    observed=length_statistics(matched_lengths);all_observed=length_statistics(matched_lengths+control_lengths)
    actual={name:observed["bins"][name] for name,_,_ in BINS}
    if (actual!=criteria["matched_stratum_target_integer_quotas"]
            or {name:all_observed["bins"][name] for name,_,_ in BINS}!=criteria["all_output_target_integer_quotas"] or len(control_lengths)!=criteria["minimal_control_slots"]
            or not coverage["wholly_unsupported_10plus"] or not coverage["partly_unsupported_10plus"]
            or not coverage["minimal_substitution"]):
        raise ValueError("explicit own-A histogram/short-and-long support-mode acceptance failed; no weak style corpus admitted")
    return rows,{"generator":VERSION,"style_fit_A_pairs":len(fit_rows),"style_positive_examples":len(profile["examples"]),
        "style_fit_ids_sha256":profile["fit_ids_sha256"],"style_sha256":profile["style_sha256"],"style_donor_count":len(selected),
        "type_conditioned_donor_fallbacks":fallback,"donor_fallback_count_includes_both_variants":True,"own_A_gold_type_counts":dict(sorted(Counter(x["type"] for x in profile["examples"]).items())),
        "constructed_replay_type_counts":dict(sorted(Counter(x["type"] for r in rows for x in r["spans"]).items())),
        "constructed_atom_kind_counts_negative_pairs":dict(sorted(Counter(a["kind"] for r in rows if r["spans"] for u in r["provenance"]["style_units"] for a in u["atoms"]).items())),
        "recomputed_atom_support_counts_negative_pairs":dict(sorted(Counter(s.support_status(r["provenance"]["context_facts"],a["subject"],a["field"],a["value"]) for r in rows if r["spans"] for u in r["provenance"]["style_units"] for a in u["atoms"]).items())),
        "type_frequencies_exactly_matched_to_gold_claimed":False,"composite_unit_type_policy":"primary error kind, all atom kinds audited",
        "length_acceptance_criteria":criteria,"length_acceptance_pass":True,"coverage_counts":dict(coverage),
        "own_A_gold_span_words":profile["length_statistics"],"matched_output_span_words":observed,
        "minimal_control_span_words":length_statistics(control_lengths),"all_output_span_words":all_observed,
        "matched_vs_own_A_style":compare_statistics(observed,profile["length_statistics"]),
        "explicit_mixture_vs_own_A_gold":compare_statistics(all_observed,profile["length_statistics"]),
        "minimal_control_included_in_gold_matching_claim":False,"donor_tail_clipped":False,
        "replay_rows_replaced_not_added":len(rows),"gold_text_copied":False,"C_T_used_for_style_fit":False,
        "source_lineage_isolation":audit,"statistical_fit_population_isolation":fit_isolation,
        "same_answer_opposite_context_contrasts_checked":True,
        "independent_atom_truth_validation_pass":True,"human_semantic_review_completed":False,
        "universal_semantic_zero_noise_proven":False,"length_only_causal_ablation_claimed":False}
