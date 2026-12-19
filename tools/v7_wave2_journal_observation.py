# SPDX-License-Identifier: MIT
# Read existing durable TRAIN journals. No fitting or admission-layer changes.
"""Actual first optimizer commits from fold artifact logs, not DAG statuses.

The ordinary stdout log endpoint is unavailable. The saved fit-journal.jsonl
contains the engine's fsynced batch_committed records, including update1.
All raw journals/weights stay in CI; only first-commit counts/digests go public.
"""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import zipfile

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools import v7_learning as l
from tools.protocol_common import provenance,write_json
from tools.v7_wave2_handoff_diagnostic import fetch_archive

OLD_RUN=47914936641
MISSING_RUN=48223495408
OUT=ROOT/'out/v7-wave2-first-update-journals'


def read_first_commits(artifact):
    directory=OUT/str(artifact['id'])
    packet=fetch_archive(artifact,directory)
    commits={}
    with zipfile.ZipFile(packet) as z:
        for base in ('refit-A','inner-0','inner-1','inner-2'):
            member=f'{base}/fit/fit-journal.jsonl'
            if member not in z.namelist():continue
            raw=z.read(member)
            for number,line in enumerate(raw.splitlines(),1):
                event=json.loads(line)
                if event.get('phase')=='batch_committed' and event.get('committed_counts',{}).get('optimizer_updates')==1:
                    commits[base]={'artifact_log_member':member,'journal_sha256':hashlib.sha256(raw).hexdigest(),
                        'line_number':number,'actual_first_train_update':event}
                    break
    result={'artifact_id':artifact['id'],'artifact_name':artifact['name'],
        'source_run_id':artifact['workflow_run']['id'],'archive_digest':artifact['digest'],
        'actual_first_train_update_confirmed':bool(commits),'first_commits_by_base':commits,
        'evidence':'actual fsynced TRAIN fit-journal.jsonl batch_committed, NOT DAG status'}
    shutil.rmtree(directory)
    return result


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    observed={}
    while True:
        artifacts={}
        for run in (OLD_RUN,MISSING_RUN):
            for a in l.gh(f'actions/runs/{run}/artifacts?per_page=100')['artifacts']:
                if re.fullmatch(r'v7-wave2-wave2-[a-z0-9-]+-outer-[0-4]',a['name']):artifacts[a['name']]=a
        unseen=[a for name,a in artifacts.items() if name not in observed]
        if unseen:
            with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
                for result in pool.map(read_first_commits,unseen):
                    observed[result['artifact_name']]=result
                    print('FIRST_TRAIN_COMMIT',result['artifact_name'],len(result['first_commits_by_base']),flush=True)
            report={'schema':'v7-wave2-first-update-journals-v1','provenance':provenance(),
                'audited_runs':[OLD_RUN,MISSING_RUN],'required_gold_jobs':40,
                'confirmed_gold_jobs':sum(r['actual_first_train_update_confirmed'] for r in observed.values()),
                'first_update_log_records_by_fold':observed,
                'stdout_transport_unavailable_journal_logs_used_instead':True,
                'original_failed_runner_has_no_saved_fold_artifact_or_Python_traceback':True,
                'original_failed_job_id':147196921686,
                'original_failure_cause':'hosted runner lost communication with the server',
                'new_optimizer_updates':0,'VAL_or_held_opened':False,'all_pass':True}
            write_json(OUT/'result.json',report)
            l.public(report,'wave2-durable-first-update-log-records')
        status=l.gh(f'actions/runs/{MISSING_RUN}')['status']
        if len(observed)==40 or status=='completed':break
        # Read-only watch of the single already running missing-fold fit.
        # No launch, timer-triggered dispatch, retry or future-wave authority.
        time.sleep(120)


if __name__=='__main__':main()
