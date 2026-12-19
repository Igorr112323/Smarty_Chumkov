"""Aggregate measured CI-only head receipts; never models or task corpora."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools.protocol_common import provenance, write_json

EXPECTED={(g,i)for g in ('original','augmented','base177')for i in range(3)}|{('lexical',2),('adapter-original',0),('adapter-anchored',0)}


def summarize(directory):
    workers=[];found=set();seen={}
    for path in sorted(Path(directory).rglob('head-reassessment.json')):
        report=json.loads(path.read_text());identity=report['group'],report['grid_index']
        if identity in found:raise ValueError('duplicate head worker identity')
        found.add(identity)
        row={'group':identity[0],'grid_index':identity[1],'report_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
             'source':report['provenance'],'all_pass':report['all_pass']}
        if report['all_pass']:
            for key in ('learned_model_sha256','archive_source','selected','cells','eligible_runtime_family',
                        'actual_runtime_matches_selection','runtime_recheck_scope','independent_repeat_exact_match'):
                if key in report:row[key]=report[key]
            # Full search paths/curves stay in each SHA-bound worker receipt.
            row['cells']=[{k:v for k,v in c.items()if k!='selection'}for c in row['cells']]
            row['selected']={k:v for k,v in row['selected'].items()if k!='selection'}
            model=row['learned_model_sha256']
            if model in seen:row['same_learned_model_as']=seen[model]
            else:seen[model]=identity
        else:row['error']=report.get('error','worker incomplete')
        workers.append(row)
    return {'provenance':provenance(),'scope':'All recoverable rejected clean-lineage heads; best OBSERVED val F1 at tokenFPR<=.35; bounded, not global optimum',
            'workers':workers,'expected_workers':len(EXPECTED),'observed_workers':len(found),
            'missing_workers':[list(x)for x in sorted(EXPECTED-found)],
            'unique_learned_models_including_lexical_reference':len(seen),
            'excluded_models':[{'scope':'pre-clean archived v15-v29 heads/checkpoints',
                'reason':'not trained on approved data-v4.1.0; do not admit contaminated historical fits'},
                {'scope':'first and corrected augmented searches (47477213404/47477945796)',
                 'reason':'same training matrix/parameters/learned models; operating-point policies differ, model weights are re-evaluated once each'}],
            'inherited_floor_used':False,'dev_used_in_objective':False,'held_read':False,'blind_candidate_read':False,
            'all_pass':found==EXPECTED and all(w['all_pass']for w in workers)}


def markdown(report):
    lines=['# Free operating points: all clean-lineage model families','',
        '**Best observed val F1, NOT a global optimum or independent validation.** Old F1/dev floors are not search constraints.',
        '', '| Head | Model SHA prefix | Blend | Span TP/FP/FN/TN | F1 | Recall | TokenFPR | Dev old/multi | Runtime status |',
        '|---|---|---:|---|---:|---:|---:|---|---|']
    for row in report['workers']:
        label=f"{row['group']}/{row['grid_index']}"
        if not row['all_pass']:
            lines.append(f"| {label} | — | — | NOT REEVALUATED | — | — | — | — | {row['error']} |")
            continue
        cell=row['selected'];span=cell['val']['span_level'];dev=cell['dev']
        matrix='/'.join('null'if span[k]is None else str(span[k])for k in ('tp','fp','fn','tn'))
        status='actual val rechecked'if row.get('actual_runtime_matches_selection')else'not deployable; archived score recheck only'
        if row['group']=='lexical':status='lexical control'
        lines.append(f"| {label} | {row['learned_model_sha256'][:16]} | {cell['blend']} | {matrix} | {span['f1']:.9f} | {span['recall']:.9f} | {cell['val']['token_level']['fpr']:.9f} | {dev['old']['passed']}/28 + {dev['multi']['passed']}/20 | {status} |")
    lines+=['','All nonwinning blend cells, raw matrices, stability and penalty/Pareto curves are in head-reassessment-summary.json and per-worker receipts.',
            'Held and blind candidate controls were not opened. Missing/failed workers are NOT negative quality results.']
    return '\n'.join(lines)+'\n'


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',required=True);p.add_argument('--out',required=True);a=p.parse_args(argv)
    report=summarize(a.input);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    write_json(out/'head-reassessment-summary.json',report)
    (out/'head-reassessment.md').write_text(markdown(report))
    print(markdown(report),flush=True)
    return int(not report['all_pass'])


if __name__=='__main__':raise SystemExit(main())
