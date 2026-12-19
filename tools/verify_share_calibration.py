"""Verify committed CI-fitted source curves' identity and recorded errors.

No mixture refit, protected data, or unverifiable human/AI labels here. Full
mixture evaluation remains the separate CI calibration report.
"""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from spanver import share_calibration, model_features
from tools.protocol_common import provenance, sha256, write_json


def main(argv=None):
    p=argparse.ArgumentParser();p.add_argument('--report',required=True);p.add_argument('--config',default='spanver/share_calibration.json');p.add_argument('--out',default='out/share-verification.json')
    a=p.parse_args(argv);report=json.loads(Path(a.report).read_text());payload=json.loads(Path(a.config).read_text())
    backends=tuple(report.get('contract_backends',('lexical','model')))
    contract=payload.get('contract_backend')=='lexical'
    checks={'exact_config_from_ci':report['candidate_config']==payload,'config_sha':report['config_sha256']==sha256(a.config),
            'synthetic_scope_explicit':payload['ai_origin_ground_truth'] is False,
            'declared_backend_curves':set(payload['curves'])==set(backends),
            'feature_schema':payload.get('signal_schema')=='sentence-copy-novelty-v1' if contract else payload['feature_schema_version']==model_features.FEATURE_SCHEMA_VERSION}
    for backend in backends:
        result=report['backends'][backend]
        for field in ('validation','leave_one_mixture_out','leave_one_source_group_out'):
            rows=result[field]
            if field=='validation':
                checks[backend+'_runtime_curve']=all(share_calibration.predict(r['raw'],backend=backend,payload=payload['curves'][backend])==r['predicted']for r in rows)
            checks[backend+'_'+field]=bool(rows)and max(abs(r['predicted']-r['target'])for r in rows)<=.15
    output={'provenance':provenance(),'checks':checks,'all_pass':all(checks.values()),'calibration_report_source':report['provenance'],
            'scope':payload['scope']}
    write_json(a.out,output);print(json.dumps(output,indent=2));return int(not output['all_pass'])


if __name__=='__main__':raise SystemExit(main())
