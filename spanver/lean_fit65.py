"""Optional fit and experimental helper functions from share_calibration."""
def fit(observations):
    if len(observations) < 3:
        raise ValueError('share calibration requires observed mixtures')
    xs, ys = zip(*observations)
    mx, my = sum(xs)/len(xs), sum(ys)/len(ys)
    variance = sum((x-mx)**2 for x in xs)
    if variance <= 0:
        raise ValueError('source-mixture signal is not identifiable')
    slope = sum((x-mx)*(y-my) for x,y in observations)/variance
    if slope <= 0:
        raise ValueError('mixture signal must correlate positively with response-source share')
    return {'method':'bounded-affine-least-squares-v1','slope':slope,'intercept':my-slope*mx,'observations':len(xs)}
def model_signal(lexical_raw, token_rows):
    # A document-grounding signal, never the mean hallucination-head risk.
    # Overlap dominates to keep source signal interpretable; cosine contributes
    # frozen contextual evidence. These fixed coefficients are declared before
    # mixture generation, not fitted against the validation mixtures.
    cosine_deficit = sum((1.-r['values'][2])/2 for r in token_rows)/max(1,len(token_rows))
    return .8*lexical_raw + .2*cosine_deficit
