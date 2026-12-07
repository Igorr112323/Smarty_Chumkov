# SPDX-License-Identifier: MIT
# Original A-local synthetic target-style adapter; LICENSE-V7. No IO.
"""Longer grounded/false assertion paragraphs, style learned from FIT A only.

Never copies gold text, never fits global551/C/T span statistics. Original
fact-world claims and opposite-label same-answer counterfactuals are retained.
Only explicitly false/unmentioned assertion blocks are labelled. Length and
boundary donors enter source_pair_ids, so they are not hidden supervision.
This is restricted constructed truth, not human semantic validation.
"""
from collections import Counter
import copy
import re
from spanver import v7_synthetic as s
from spanver.v7_inputs import digest, isolate_fit

VERSION = "v7-A-only-assertion-style-v1"
MAX_STYLE_WORDS = 96


def style_profile(fit_rows):
    from spanver.evaluate import token_positions
    if not fit_rows or len({r["pair_id"] for r in fit_rows}) != len(fit_rows) or any(r.get("split") != "train" for r in fit_rows):
        raise ValueError("unique nonempty fit-A TRAIN only style population required")
    examples = []
    for row in fit_rows:
        answer = row["model_output"]; words = token_positions(answer)
        for span in row["spans"]:
            a, b = span["start"], span["end"]
            if span.get("text") != answer[a:b + 1]: raise ValueError("unchanged gold style coordinates required")
            n = sum(x <= b and y >= a for x,y in words)
            examples.append({"donor": row["pair_id"], "type": span["type"], "words": n,
                "answer_words": len(words), "at_answer_start": not answer[:a].strip(),
                "at_answer_end": not answer[b + 1:].strip()})
    if not examples: raise ValueError("positive FIT-A examples required for style fit")
    return {"examples": examples, "fit_ids": sorted(r["pair_id"] for r in fit_rows),
            "fit_ids_sha256": digest(sorted(r["pair_id"] for r in fit_rows)),
            "style_sha256": digest(examples), "C_T_labels_or_text_used": False}


def _pick(profile, key, kind):
    own = [x for x in profile["examples"] if x["type"] == kind]
    population = own or profile["examples"]
    chosen = population[int(digest([VERSION, key, profile["style_sha256"]]),16) % len(population)]
    return chosen, not bool(own)


def _statement(world, field, value, form):
    left, middle, right = s._assertion_parts(world, field, value, form)
    return left + middle + right


def adapt_replay(base_rows, fit_rows, *, admitted_gold, excluded_ids):
    """One replacement view per original replay row; same120presentation budget.

    The paragraph repeats separately asserted SAME false fact in varied forms,
    not gold text or arbitrary unsupported-labelled padding. Supported carrier
    assertions remain outside the error span. Tags retain the constructed
    fact's true error kind; only boundary/length donor fallback crosses types.
    """
    profile = style_profile(fit_rows); rows, selected, fallback, clipped = [], set(), 0, 0
    for row in base_rows:
        if row.get("split") != "train" or row["provenance"]["generator"] != s.VERSION:
            raise ValueError("original admitted TRAIN fact-world replay only")
        p = row["provenance"]; world = s.make_world(p["seed"],p["world_index"]); arm=p["arm"]
        changes = p["mutations"]; out=s.AppendText(); claims=[]; donors=[]; blocks=[]
        # Arm/field, never supported/unsupported role, controls donor/rendering:
        # the paired answers remain byte-identical across opposite contexts.
        for index,(field,value) in enumerate(changes.items()):
            kind=s.claim_kind(field,arm); donor,used_fallback=_pick(profile,[world["group_id"],arm,field],kind)
            donors.append(donor["donor"]); selected.add(donor["donor"]); fallback+=used_fallback
            target=max(1,min(MAX_STYLE_WORDS,donor["words"]));clipped+=donor["words"]>MAX_STYLE_WORDS
            if index:out.add("\n\n")
            neutral=[f for f in s.FIELDS if f not in changes and world["records"][world["focus"]][f] is not None]
            # Bounded supported surroundings approximate donor boundary pattern,
            # never its literal words. No neutral words are falsely labelled.
            if not donor["at_answer_start"] and neutral:
                f=neutral[0];out.add(_statement(world,f,world["records"][world["focus"]][f],0)+"\n")
            start=out.length;forms=[]
            if target<=2:
                _,literal,_=s._assertion_parts(world,field,value,1)
                # Complete assertion remains visible; minimal error supervision
                # covers only its false value, as in the original renderer.
                out.add(literal,kind=kind,claim_id=f"style-{index}")
                _,_,tail=s._assertion_parts(world,field,value,1);out.add(tail)
                end=start+len(literal)-1;forms=[1]
            else:
                parts=[];n=0;repetition=0
                while n<target and repetition<12:
                    form=(world["answer_style"]+index+repetition)%6
                    text=_statement(world,field,value,form);parts.append(text);forms.append(form)
                    n+=len(re.findall(r"\S+",text));repetition+=1
                text=" ".join(parts)
                out.add(text,kind=kind,claim_id=f"style-{index}");end=out.length-1
            claims.append({"field":field,"value":value,"subject":world["focus"],"forms":forms,
                           "start":start,"end":end,"kind":kind})
            blocks.append({"target_words_bounded":target,"actual_words":len(re.findall(r"\S+",out.text[start:end+1])),
                           "kind":kind,"donor_at_answer_start":donor["at_answer_start"],"donor_at_answer_end":donor["at_answer_end"]})
            if not donor["at_answer_end"] and len(neutral)>1:
                f=neutral[1];out.add("\n"+_statement(world,f,world["records"][world["focus"]][f],2))
        if not claims:raise ValueError("at least one explicit constructed error claim required")
        bad=p["variant"]=="unsupported"
        for claim in claims:
            status=s.support_status(p["context_facts"],claim["subject"],claim["field"],claim["value"])
            if (status=="supported")==bad:raise ValueError("style target contradicts recomputed restricted-world truth")
        result=copy.deepcopy(row)
        result.update({"schema":"v7-A-only-assertion-style-pair-v1","pair_id":row["pair_id"]+"-style-"+profile["style_sha256"][:16],
            "model_output":out.text,"spans":out.spans if bad else [],"clean":not bad,
            "source_pair_ids":sorted({row["pair_id"],*donors})})
        result["provenance"]={**result["provenance"],"generator":VERSION,"original_generator":s.VERSION,
            "style_fit_ids_sha256":profile["fit_ids_sha256"],"style_sha256":profile["style_sha256"],
            "style_claims":claims,"answer_claims":claims,"style_blocks":blocks,"gold_text_copied":False,
            "coverage_omissions_not_hallucination_spans":[f for f in s.FIELDS if f not in changes],
            "omission_operation":"assertion_block_with_false_permission" if arm=="omission" else None,
            "style_fitted_after_own_inner_exclusions":True,"semantic_labels_manually_verified":False}
        rows.append(result)
    # Source/donor closure includes original world rows AND A style ancestors.
    admitted=admitted_gold+base_rows+rows
    kept,audit=isolate_fit(admitted,[r["pair_id"] for r in rows],excluded_ids)
    if len(kept)!=len(rows):raise ValueError("style/donor lineage touched excluded C/T/inner targets")
    contrast={}
    for row in rows:
        key=(row["source_group"],row["provenance"]["arm"])
        old=contrast.setdefault(key,row["model_output"])
        if old!=row["model_output"]:raise ValueError("opposite-label answers changed across contexts")
    return rows,{"generator":VERSION,"style_fit_A_pairs":len(fit_rows),"style_positive_examples":len(profile["examples"]),
        "style_fit_ids_sha256":profile["fit_ids_sha256"],"style_sha256":profile["style_sha256"],
        "style_donor_count":len(selected),"type_conditioned_donor_fallbacks":fallback,
        "own_A_gold_type_counts":dict(sorted(Counter(x["type"] for x in profile["examples"]).items())),
        "constructed_replay_type_counts":dict(sorted(Counter(x["type"] for r in rows for x in r["spans"]).items())),
        "type_frequencies_exactly_matched_to_gold_claimed":False,
        "donor_lengths_above_explicit96word_cap":clipped,"replay_rows_replaced_not_added":len(rows),
        "output_span_word_lengths":dict(sorted(Counter(str(len(re.findall(r"\S+",x["text"]))) for r in rows for x in r["spans"]).items())),
        "gold_text_copied":False,"C_T_used_for_style_fit":False,"source_lineage_isolation":audit,
        "same_answer_opposite_context_contrasts_checked":True,"human_semantic_review_completed":False}
