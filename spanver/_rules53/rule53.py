from . import rule48  # noqa: E402

MERGE_G = 1

MERGE_B = None

def merge_adjacent(spans, G=MERGE_G, B=MERGE_B):
    """M-adjacent(G, B): merge adjacent predicted spans of one answer (plan release52 §1)."""
    if len(spans) < 2:
        return [dict(s) for s in spans]
    ordered = sorted((dict(x) for x in spans), key=lambda x: (int(x["start"]), int(x["end"])))
    out = [ordered[0]]
    added = 0
    for cur in ordered[1:]:
        prev = out[-1]
        gap = int(cur["start"]) - int(prev["end"]) - 1
        do = (G is not None and gap <= G) or (B is not None and added + max(0, gap) <= B)
        if do:
            added += max(0, gap)
            merged = dict(prev)
            merged["start"] = int(prev["start"])
            merged["end"] = max(int(prev["end"]), int(cur["end"]))
            best = prev
            if float(cur.get("risk", 0.0)) > float(prev.get("risk", 0.0)):
                best = cur
            merged["risk"] = best.get("risk", merged.get("risk"))
            merged["type"] = best.get("type", merged.get("type"))
            merged["confidence"] = best.get("confidence", merged.get("confidence"))
            out[-1] = merged
        else:
            out.append(cur)
    return out

def transform(spans, answer, document, merge_g=MERGE_G, merge_b=MERGE_B):
    """Full champion pipeline (tools.rule48.transform) + merge post-processing M-adjacent."""
    return merge_adjacent(rule48.transform(spans, answer, document), merge_g, merge_b)

