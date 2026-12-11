# SPDX-License-Identifier: MIT
# Original V7 native-candidate meta head; LICENSE-V7. No corpus/network IO.
"""A-inner-OOF lexical risk + DL evidence, without token-max projection.

Candidates come from the original label-free product generator. IoU>=.5
labels are used ONLY for A-inner-OOF meta fitting; decoder selection is C-only
in the caller. A lexical+geometry head without ANY DL features is a separate
same-protocol ablation, NOT the historical multi-base stack_gbm winner.
"""
from itertools import product
import math
import re
from spanver.v7_inputs import digest
from spanver.v7_stacking import EPSILON

BASE_FEATURES = ("lexical_probability", "lexical_logit", "log_characters", "log_words",
                 "answer_length_fraction", "start_fraction", "end_fraction", "whole_answer")
DL_FEATURES = ("DL_mean", "DL_max", "DL_min", "DL_start", "DL_end", "DL_std",
               "DL_above_half_fraction", "DL_mean_minus_lexical")
PARAMETERS = {"max_iter": 120, "max_leaf_nodes": 7, "min_samples_leaf": 10,
              "l2_regularization": 1., "learning_rate": .05, "early_stopping": False,
              "random_state": 20261203}
SCHEMA = "v7-A-inner-OOF-native-GBM-meta-v1"
CONFIGS = tuple({"max_spans": maximum, "nms_iou": nms, "min_span_tokens": length}
                for maximum,nms,length in product((1, 3, None), (.1, .5), (1, 2)))


def candidate_features(row, encoder, native, *, include_DL=True):
    """All geometry/features are functions of unchanged INPUTS and base scores."""
    import numpy as np
    from spanver.claims import candidate_spans
    from spanver.v7_token_labels import probability_spans
    answer = row["model_output"]; expected = [[a,b] for a,b,_ in candidate_spans(answer)]
    if (native["coordinates"] != expected or len(native["probabilities"]) != len(expected)
            or not expected or not answer):
        raise ValueError("complete original label-free native candidate geometry required")
    probabilities = np.asarray(native["probabilities"], dtype=float)
    if not np.isfinite(probabilities).all() or ((probabilities<0)|(probabilities>1)).any():
        raise ValueError("finite native lexical probabilities in[0,1] required")
    if include_DL:
        n = len(encoder["offsets"])
        # Invoke the accepted complete original-offset/nonspace coverage checks.
        probability_spans(answer,encoder["offsets"],[1]*n,[1]*n,encoder["probabilities"],threshold=.5)
        characters = np.zeros(len(answer), dtype=float)
        for (a,b),p in zip(encoder["offsets"],encoder["probabilities"]):
            characters[a:b] = np.maximum(characters[a:b],p)
    vectors = []
    for (a,b),p in zip(expected,probabilities):
        length=b-a+1; fragment=answer[a:b+1]; words=list(re.finditer(r"\S+",fragment))
        clipped=float(np.clip(p,EPSILON,1-EPSILON))
        vector=[float(p),math.log(clipped)-math.log1p(-clipped),math.log1p(length),
                math.log1p(len(words)),length/len(answer),a/len(answer),(b+1)/len(answer),float(a==0 and b==len(answer)-1)]
        if include_DL:
            positions=np.asarray([i for i in range(a,b+1) if not answer[i].isspace()],dtype=int)
            if not len(positions):raise ValueError("substantive native candidate required")
            values=characters[positions];mean=float(values.mean())
            vector += [mean,float(values.max()),float(values.min()),float(values[0]),float(values[-1]),
                       float(values.std()),float((values>=.5).mean()),mean-float(p)]
        vectors.append(vector)
    return np.asarray(vectors,dtype=float)


def fit_meta(rows_A, inner_records, *, include_DL):
    """Fresh fixed GBM on complete excluded A emissions, never fit-A emissions."""
    import numpy as np
    from sklearn.ensemble import HistGradientBoostingClassifier
    from spanver.evaluate import iou
    from spanver.exact_forests import compile_forest
    from tools.train_detector_ranker import export
    if not rows_A or any(r.get("split")!="train" for r in rows_A):raise ValueError("nonempty TRAIN A only meta population")
    records={}
    for record in inner_records:
        expected=set(record["node"]["predict_ids"])
        if (set(record["native_lexical"]) != expected or set(record["scores"]["encoder"]) != expected
                or record["fit_gold_ids"] != {b:record["node"]["fit_gold_ids"] for b in ("encoder","lexical","idf")}
                or set(record["node"]["fit_gold_ids"]) & expected):
            raise ValueError("native lexical/encoder/IDF must share actually excluded inner targets")
        for pid in expected:
            if pid in records:raise ValueError("native A meta row emitted twice")
            records[pid]=record
    if set(records)!={r["pair_id"] for r in rows_A} or len(records)!=len(rows_A):
        raise ValueError("complete A-inner-OOF only; never pooled outer or C/T meta rows")
    xs,ys,ws,coordinates,offsets=[],[],[],[],[0]
    for row in rows_A:
        pid=row["pair_id"];record=records[pid];native=record["native_lexical"][pid]
        x=candidate_features(row,record["scores"]["encoder"][pid],native,include_DL=include_DL)
        y=np.asarray([int(max((iou(a,b,s["start"],s["end"]) for s in row["spans"]),default=0.)>=.5)
                      for a,b in native["coordinates"]],dtype=np.int32)
        w=np.where(y==1,4.,1.);w=w/w.sum()  # One unit per pair, not one per candidate.
        xs.append(x);ys.append(y);ws.append(w);coordinates.extend(native["coordinates"]);offsets.append(offsets[-1]+len(y))
    x,y,w=np.concatenate(xs),np.concatenate(ys),np.concatenate(ws)
    if set(np.unique(y))!={0,1}:raise ValueError("both A-local candidate classes required")
    model=HistGradientBoostingClassifier(**PARAMETERS).fit(x,y,sample_weight=w)
    forest=export(model);forest["n_features"]=x.shape[1];predict=compile_forest(forest)
    if np.max(np.abs(model.predict_proba(x)[:,1]-np.asarray([predict(v) for v in x])))>1e-10:
        raise ValueError("native meta portable forest differs from fitted GBM")
    head={"schema":SCHEMA,"features":list(BASE_FEATURES+(DL_FEATURES if include_DL else ())),
        "includes_DL":include_DL,"parameters":PARAMETERS,"forest":forest,
        "fit_A_pairs":len(rows_A),"fit_candidates":len(y),"positive_candidates":int(y.sum()),
        "pair_normalized_total_weight":float(w.sum()),"meta_fit_pair_order_sha256":digest([r["pair_id"] for r in rows_A]),
        "meta_fitted_on_A_inner_OOF_only":True,"C_or_T_used_for_meta_fit":False,
        "lexical_is_explicit_input":True,"historical_GBM_reproduced_or_replaced":False}
    return head,{"vectors":x,"labels":y,"weights":w,"pair_offsets":np.asarray(offsets,dtype=np.int64),
                 "coordinates":np.asarray(coordinates,dtype=np.int32)}


def apply_meta(rows, encoder, native, head):
    from spanver.exact_forests import compile_forest
    expected=list(BASE_FEATURES+(DL_FEATURES if head["includes_DL"] else ()))
    if head["schema"]!=SCHEMA or head["features"]!=expected or head["parameters"]!=PARAMETERS:
        raise ValueError("fixed explicit candidate GBM/meta feature schema required")
    if set(encoder)!=set(native) or set(encoder)!={r["pair_id"] for r in rows}:raise ValueError("matched complete C/T emissions")
    predict=compile_forest(head["forest"])
    return {r["pair_id"]:{"coordinates":native[r["pair_id"]]["coordinates"],"probabilities":[predict(x) for x in
            candidate_features(r,encoder[r["pair_id"]],native[r["pair_id"]],include_DL=head["includes_DL"])]} for r in rows}


def policy_candidates(thresholds,*,configs=None):
    return [{"threshold":t,"decoder":dict(config)} for config in (CONFIGS if configs is None else configs) for t in thresholds if t is not None]+[
        {"threshold":None,"decoder":dict(CONFIGS[0])}]


def decode_policy(answer, native, policy):
    """Original candidate boundaries, greedy probability NMS, no gold snapping."""
    from spanver.evaluate import iou
    threshold,config=policy["threshold"],policy["decoder"]
    extended=set(config)=={"max_spans","nms_iou","min_span_tokens","unit_decoder"}
    if extended:
        from spanver.v7_decoding import _config
        _config(config["unit_decoder"])
        if (config["max_spans"]!=3 or config["nms_iou"]!=.5 or config["min_span_tokens"]!=1
                or "merge_scope" not in config["unit_decoder"]):raise ValueError("fixed native unit-postprocessing candidate required")
    elif config not in CONFIGS:raise ValueError("fixed native NMS/minimum/count candidate required")
    if threshold is None:return []
    if type(threshold) not in (int,float) or not 0<=threshold<=1:raise ValueError("finite native threshold")
    if len(native["coordinates"])!=len(native["probabilities"]):raise ValueError("aligned native scores required")
    selected=[]
    for (a,b),p in sorted(zip(native["coordinates"],native["probabilities"]),key=lambda v:(-v[1],v[0][0],v[0][1])):
        if (type(a) is not int or type(b) is not int or not 0<=a<=b<len(answer)
                or not math.isfinite(p) or not 0<=p<=1):raise ValueError("finite original native score/coordinates")
        if p<threshold or len(re.findall(r"\S+",answer[a:b+1]))<config["min_span_tokens"]:continue
        if any(iou(a,b,s["start"],s["end"])>config["nms_iou"] for s in selected):continue
        selected.append({"start":a,"end":b,"text":answer[a:b+1],"type":"unsupported_addition","risk":p})
        if config["max_spans"] is not None and len(selected)>=config["max_spans"]:break
    if extended:
        from spanver.v7_decoding import postprocess_spans,word_offsets
        selected=postprocess_spans(answer,selected,config["unit_decoder"])
        words=word_offsets(answer)
        selected=[span for span in selected if sum(a<=span["end"] and b>span["start"] for a,b in words)
                  >=config["unit_decoder"]["min_span_tokens"]]
    return selected


def goldstyle_decoder_grid(rows_A):
    """Same A-derived unit/length candidates, after native probability NMS.

    The original12configs remain unchanged. New long-unit candidates use a
    fixed3-candidate/.5NMS gate; min length is deliberately AFTER merging.
    """
    from spanver.v7_decoding import goldstyle_decoder_grid as token_grid
    configs,audit=token_grid(rows_A)
    extra=[{"max_spans":3,"nms_iou":.5,"min_span_tokens":1,"unit_decoder":dict(config)} for config in configs
           if "merge_scope" in config and (config["merge_gap_tokens"]==8 or config["boundary_scope"]!="none")]
    return tuple(dict(c) for c in CONFIGS)+tuple(extra),{**audit,"geometry":"native-candidates plus input-only postprocessing",
        "original_native_NMS_grid_retained":True,"candidate_count":len(CONFIGS)+len(extra)}
