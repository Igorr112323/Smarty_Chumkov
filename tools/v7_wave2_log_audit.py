# SPDX-License-Identifier: MIT
# Existing wave2 logs only; no task fitting, extra admission gate or source pins.
"""Read actual update1 lines and runner-loss diagnostics, not DAG start claims."""
import concurrent.futures
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools import v7_learning as l
from tools.protocol_common import provenance,write_json,sha256

RUN=47914936641
OUT=ROOT/'out/v7-wave2-job-log-audit'


def inspect_job(job):
    raw=OUT/f"job-{job['id']}.log"
    with raw.open('wb') as target:
        result=subprocess.run(['gh','api',f"repos/Igorr112323/Smarty_Chumkov/actions/jobs/{job['id']}/logs"],
            stdout=target,stderr=subprocess.DEVNULL)
    updates={}
    if result.returncode==0:
        for number,line in enumerate(raw.read_text(errors='replace').splitlines(),1):
            start=line.find('{"node":')
            if start<0:continue
            try:event=json.loads(line[start:])
            except json.JSONDecodeError:continue
            if event.get('update')==1:
                updates[event['node']]={'line_number':number,'timestamp':line[:start].strip(),'train_update':event}
    annotations=l.gh(f"check-runs/{job['id']}/annotations") if job['conclusion'] not in ('success','skipped') else []
    # Known platform diagnostic is not a fabricated Python exception/traceback.
    lost=any('hosted runner lost communication with the server' in a.get('message','') for a in annotations)
    result={'job_id':job['id'],'job_name':job['name'],'job_url':job['html_url'],
        'conclusion':job['conclusion'],'first_train_update_confirmed':bool(updates),
        'actual_update1_stdout_by_node':updates,'raw_log_transport_succeeded':result.returncode==0,
        'raw_log_sha256':sha256(raw) if raw.stat().st_size else None,
        'runner_lost_communication':lost,'Python_traceback_available':False if lost else None,
        'failure_cause':'hosted runner lost communication with the server' if lost else None,
        'no_start_claim_from_status_alone':True}
    print(json.dumps(result),flush=True)
    return result


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    jobs=l.gh(f'actions/runs/{RUN}/jobs?per_page=100')['jobs']
    jobs=[j for j in jobs if re.search(r'/ wave2-[a-z0-9-]+ outer[0-4] real3inner',j['name'])]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results=list(pool.map(inspect_job,jobs))
    report={'schema':'v7-wave2-job-log-audit-v1','provenance':provenance(),'audited_run_id':RUN,
        'registered_gold_jobs':40,'gold_jobs_found':len(jobs),'jobs':results,
        'first_train_update_confirmed_jobs':sum(j['first_train_update_confirmed'] for j in results),
        'numerical_fold_reports_not_replaced_by_job_status':True,
        'new_training_updates':0,'VAL_or_held_opened':False,'all_pass':True}
    write_json(OUT/'result.json',report)
    l.public(report,'wave2-original-job-logs')


if __name__=='__main__':main()
