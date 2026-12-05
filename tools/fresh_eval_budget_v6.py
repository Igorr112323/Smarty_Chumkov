"""Analytic planning arithmetic ONLY, not a corpus/F1/power experiment."""
import math


def estimate(n):
    if n not in (50,100,250): raise ValueError('registered planning sizes are50,100,250')
    passes = [2*n*4/60, 2*n*6/60]
    arbitration = [.20*n*6/60, .35*n*10/60]
    qc = [.10*passes[0], .15*passes[1]]
    total = [passes[0]+arbitration[0]+qc[0]+2, passes[1]+arbitration[1]+qc[1]+4]
    return {'pairs':n, 'reviewer_hours_two_passes':passes, 'arbiter_hours':arbitration,
        'QC_hours':qc, 'setup_and_seals_hours':[2,4], 'total_person_hours':total,
        'illustrative_independent_Bernoulli_p50_normal95_half_width':1.959963984540054*math.sqrt(.25/n),
        'illustrative_independent_Bernoulli_p20_normal95_half_width':1.959963984540054*math.sqrt(.2*.8/n),
        'is_F1_CI_width_or_power_promise':False, 'approval_or_data_collection_authorized':False}
