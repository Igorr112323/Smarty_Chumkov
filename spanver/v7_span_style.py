# SPDX-License-Identifier: MIT
# Original aggregate span-style statistics; LICENSE-V7. No IO or fitting.
"""Exact aggregate length histograms and type-7 quantiles, not row identities.

Callers decide the permitted population: own-A for generator targets, C for
policy selection, excluded T for after-the-fact diagnosis ONLY. Word-touch and
contract-token coverage are deliberately different axes (subword cuts matter).
"""
from collections import Counter
import math
import re

BINS = (("1",1,1),("2",2,2),("3-5",3,5),("6-10",6,10),("11-20",11,20),
        ("21-40",21,40),("41-80",41,80),("81-160",81,160),("161+",161,None))
QUANTILES = {"p10":.10,"p25":.25,"p50":.50,"p75":.75,"p90":.90,"p95":.95,"p99":.99}


def length_bin(n):
    if type(n) is not int or n<0:raise ValueError("nonnegative integer span length required")
    if n==0:return "0"
    return next(name for name,a,b in BINS if n>=a and (b is None or n<=b))


def from_histogram(histogram):
    exact={int(k):v for k,v in histogram.items()}
    if len(exact)!=len(histogram) or any(n<0 or type(v) is not int or v<0 for n,v in exact.items()):
        raise ValueError("finite nonnegative integer length frequencies required")
    exact={n:v for n,v in sorted(exact.items()) if v};total=sum(exact.values())
    def at(index):
        for n,count in exact.items():
            if index<count:return n
            index-=count
        raise ValueError("quantile rank outside histogram")
    def quantile(p):
        if not total:return None
        x=(total-1)*p;i=math.floor(x);fraction=x-i
        return float(at(i)*(1-fraction)+at(min(i+1,total-1))*fraction)
    binned=Counter({"0":0,**{name:0 for name,_,_ in BINS}})
    for n,count in exact.items():binned[length_bin(n)]+=count
    return {"count":total,"exact_length_histogram":{str(n):v for n,v in exact.items()},"bins":dict(binned),
        "quantiles":{name:quantile(p) for name,p in QUANTILES.items()},
        "min":min(exact) if total else None,"max":max(exact) if total else None,
        "mean":sum(n*v for n,v in exact.items())/total if total else None,
        "one_two_word_count":sum(exact.get(n,0) for n in (1,2)),
        "one_two_word_fraction":sum(exact.get(n,0) for n in (1,2))/total if total else None,
        "ten_plus_word_count":sum(v for n,v in exact.items() if n>=10),
        "ten_plus_word_fraction":sum(v for n,v in exact.items() if n>=10)/total if total else None,
        "quantile_definition":"linear type7 on exact integer length frequencies"}


def length_statistics(lengths):
    if any(type(n) is not int or n<0 for n in lengths):raise ValueError("integer length observations only")
    return from_histogram(Counter(lengths))


def combine_statistics(statistics):
    total=Counter()
    for value in statistics:total.update({int(k):v for k,v in value["exact_length_histogram"].items()})
    return from_histogram(total)


def compare_statistics(observed, reference):
    """Diagnostic ONLY, never a T-derived decoder/generator fit or threshold."""
    left,right=observed["count"],reference["count"]
    keys=set(observed["bins"])|set(reference["bins"])
    return {"observed_count":left,"reference_count":right,
        "histogram_total_variation":sum(abs(observed["bins"].get(k,0)/left-reference["bins"].get(k,0)/right)
                                         for k in keys)/2 if left and right else None,
        "quantile_delta_words":{k:observed["quantiles"][k]-reference["quantiles"][k] if left and right else None for k in QUANTILES},
        "one_two_word_fraction_delta":observed["one_two_word_fraction"]-reference["one_two_word_fraction"] if left and right else None,
        "comparison_does_not_choose_policy":True}


def span_statistics(rows, predictions=None):
    """Aggregate all/TP/FP without publishing source rows or matched identities."""
    from spanver.evaluate import match_spans,token_positions,covered_tokens
    lengths={group:{axis:[] for axis in ("word_tokens_touched","contract_covered_tokens","unicode_characters")}
             for group in ("all","TP","FP")}
    for row in rows:
        answer=row["model_output"];gold=row["spans"]
        predicted=gold if predictions is None else predictions[row["pair_id"]]
        words=token_positions(answer);previous=0
        for i,span in enumerate(predicted):
            a,b=span["start"],span["end"]
            if type(a) is not int or type(b) is not int or not 0<=a<=b<len(answer) or span["text"]!=answer[a:b+1]:
                raise ValueError("unchanged inclusive Unicode prediction/gold coordinates required")
            matched=i+1 if predictions is None else match_spans(predicted[:i+1],gold)[0]
            group="TP" if matched>previous else "FP";previous=matched
            values={"word_tokens_touched":sum(x<=b and y>=a for x,y in words),
                    "contract_covered_tokens":len(covered_tokens(answer,[(a,b)])),"unicode_characters":b-a+1}
            for axis,n in values.items():
                lengths["all"][axis].append(n);lengths[group][axis].append(n)
    return {group:{axis:length_statistics(values) for axis,values in axes.items()} for group,axes in lengths.items()}


def combine_span_statistics(statistics):
    return {group:{axis:combine_statistics([s[group][axis] for s in statistics]) for axis in
            ("word_tokens_touched","contract_covered_tokens","unicode_characters")} for group in ("all","TP","FP")}
