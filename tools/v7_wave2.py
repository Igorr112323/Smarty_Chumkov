# SPDX-License-Identifier: MIT
# Original V7 measured wave2 execution; LICENSE-V7. All campaign IO is CI-only.
"""One shared full20k/2epoch fit -> eight parallel nested gold profile lanes.

No delayed launcher, automatic retry, VAL/held, legacy V6 task runner or product
promotion. Four hosted-CI sections retain ONE model/AdamW/scheduler/RNG/cursor
stream. All profiles use the exact resulting initializer, including focal.
Gold-style replay is fitted inside each base's own A, including inner-A.
"""
import argparse
import gc
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools import v7_learning as l
from tools.protocol_common import _append_access_record, provenance, require_acceptance, sha256, write_json
from tools.v7_learning_recipes import recipe_for, gold_phases
from tools.v7_wave2_recipes import SHARED, WAVE, PROFILES, CHUNK_UPDATES, CHUNKS, LEXICAL_WEIGHTS, ADDED_VALUE_F1_FLOOR
from spanver.v7_inputs import digest, isolate_fit, nested_graph, valid_sha

OUT = ROOT / "out/v7-wave2"
PLAN = "data/v7_learning_wave2_001_plan.json"
WORKFLOW = ".github/workflows/v7-pilot-log-diagnostic.yml"
BRANCH = "arena/a09b0669-smarty-chumkov"
REPOSITORY = "Igorr112323/Smarty_Chumkov"
MODEL_ARTIFACT = "v7-wave2-shared-pretrain"
WAVE1 = {"wave1-ce-w2-e3":47715996293,"wave1-ce-w2-e4":47715996347,
         "wave1-ce-w2-e5":47715996454,"wave1-ce-w4-e4":47715996786,
         "wave1-focal-w2-e4":47715996248,"wave1-focal-w4-e4":47715996519}


def finish_existing():
    return os.environ.get("SPANVER_V7_FINISH_EXISTING")=="1"


def fill_missing():
    return os.environ.get("SPANVER_V7_FILL_MISSING")=="1"


def available_artifacts():
    """Reuse completed wave2 artifacts; current missing-fold output wins by name."""
    run_ids=(["47914936641"] if fill_missing() else [])+[os.environ["GITHUB_RUN_ID"]]
    by_name={}
    for run_id in run_ids:
        for item in l.gh(f"actions/runs/{run_id}/artifacts?per_page=100")["artifacts"]:
            by_name[item["name"]]=item
    return {"total_count":len(by_name),"artifacts":list(by_name.values())}


def activate(cycle):
    if cycle!=SHARED and cycle not in PROFILES:raise ValueError("explicit fixed wave2 cycle required")
    l.OUT=OUT; l.ITERATION=cycle; l.RECIPE=recipe_for(cycle)


def ci_scope():
    """First-attempt same-source manual CI only; not a new admission wait."""
    from tools import v7_wave2_recovery as recovery
    if recovery.active():return recovery.ci_scope(l,l.source_inventory())
    if (os.environ.get("GITHUB_ACTIONS")!="true" or os.environ.get("GITHUB_EVENT_NAME")!="workflow_dispatch"
            or os.environ.get("GITHUB_REPOSITORY")!=REPOSITORY or os.environ.get("GITHUB_RUN_ATTEMPT")!="1"
            or os.environ.get("GITHUB_REF")!="refs/heads/"+BRANCH or not os.environ.get("GITHUB_RUN_ID")
            or not os.environ.get("GITHUB_SHA") or os.environ.get("SPANVER_SOURCE_SHA")!=os.environ["GITHUB_SHA"]
            or os.environ.get("SPANVER_V7_WAVE")!=WAVE):
        raise ValueError("exact-source first-attempt wave2 manual CI required before campaign IO")
    require_acceptance("User-directed measured V7 wave2: approved TRAIN only, no VAL/held or promotion")
    if finish_existing():
        # No new code pins, source proofs, auxiliary tests or admission layer.
        # Resume the existing2502 cursor and finish the registered wave.
        return {}
    current=l.gh("actions/runs/"+os.environ["GITHUB_RUN_ID"])
    if (current["path"]!=WORKFLOW or current["head_branch"]!=BRANCH
            or current["head_sha"]!=os.environ["GITHUB_SHA"] or current["event"]!="workflow_dispatch"
            or current["run_attempt"]!=1 or current["display_title"]!="V7 learning / wave2 / "+WAVE):
        raise ValueError("fixed registered wave2 workflow/source/identity required")
    history=l.gh("actions/workflows/v7-pilot-log-diagnostic.yml/runs?event=workflow_dispatch&per_page=100")
    own=[r for r in history["workflow_runs"] if r["head_branch"]==BRANCH and r["display_title"]==current["display_title"]]
    if history["total_count"]>100 or len(own)!=1 or own[0]["id"]!=current["id"]:
        raise ValueError("one wave2 dispatch only; no duplicate/favorable retry")
    plan=l.read(ROOT/PLAN)
    inventory=l.source_inventory()
    if (plan["schema"]!="v7-learning-wave2-plan-v1" or plan["wave"]!=WAVE or plan["profiles"]!=PROFILES
            or plan["shared_cycle"]!=SHARED or plan["shared_sections"]!=CHUNKS
            or plan["shared_section_updates"]!=CHUNK_UPDATES or plan["lexical_weights"]!=list(LEXICAL_WEIGHTS)
            or plan["code_sha256"]!={k:v for k,v in inventory.items() if k!=PLAN}
            or plan["VAL_or_held_authorized"] or plan["runtime_promotion_authorized"]):
        raise ValueError("unchanged fixed wave2 definitions/source pins required")
    return current


def require_completed_wave1():
    """All six existing full5-fold reports AND mandatory diagnostics, not partial."""
    diagnostic=l.require_completed_diagnostics()
    receipt=l.read(ROOT/"data/v7_learning_wave1_001_receipt.json")
    if (receipt["complete_profile_OOF_reports"]!=6 or receipt["complete_outer_folds"]!=30
            or not receipt["all_declared_gold_schedules_complete"]
            or receipt["source_sha"]!="17bf6e9b6483cbed808fa888ff7619017d0a0704"
            or len(receipt["profiles"])!=6 or {p["cycle"] for p in receipt["profiles"]}!=set(WAVE1)):
        raise ValueError("all six full wave1 results required before next training wave")
    for profile in receipt["profiles"]:
        run=l.gh(f"actions/runs/{WAVE1[profile['cycle']]}")
        if (run["id"]!=profile["run"]["id"] or run["head_sha"]!=receipt["source_sha"]
                or run["status"]!="completed" or run["conclusion"]!="success" or run["run_attempt"]!=1
                or run["head_branch"]!=BRANCH or run["event"]!="workflow_dispatch"
                or run["path"]!=".github/workflows/v7-pilot-log-diagnostic.yml"):
            raise ValueError("successful exact original wave1 run required; never redispatch it")
        reports=[s for s in profile["reports"] if s["schema"]=="v7-learning-OOF-v1"]
        if len(reports)!=1:raise ValueError("one unchanged complete OOF aggregate per wave1 profile")
        spec=reports[0]
        if sha256(ROOT/spec["path"])!=spec["sha256"]:raise ValueError("original wave1 OOF bytes differ")
        report=l.read(ROOT/spec["path"])
        if (report["iteration"]!=profile["cycle"] or report["provenance"]["sha"]!=run["head_sha"]
                or str(report["provenance"]["run_id"])!=str(run["id"])
                or not report["complete_five_fold_OOF"] or report["completed_outer_folds"]!=list(range(5))
                or report["OOF_evaluated_pairs"]!=551 or report["OOF_evaluated_spans"]!=213
                or not report["all_pass"] or report["VAL_or_held_opened"]
                or not all(f["complete_schedule"] for f in report["fit_actual_counts"])):
            raise ValueError("full551/213 plus complete schedules required; preliminary leadership is not a gate")
    return {"diagnostic":diagnostic,"full_wave1_profiles":6,"full_wave1_outer_folds":30,
            "wave1_receipt_sha256":sha256(ROOT/"data/v7_learning_wave1_001_receipt.json")}


def output(name,value):
    path=os.environ.get("GITHUB_OUTPUT")
    if not path:raise ValueError("explicit job output channel required for pinned handoff")
    if "\n" in str(value):raise ValueError("one-line typed handoff output")
    with Path(path).open("a",encoding="utf-8") as handle:handle.write(f"{name}={value}\n")


def same_run_report(report):
    if ((not fill_missing() and (report["provenance"]["sha"]!=os.environ["GITHUB_SHA"]
            or report["provenance"]["run_id"]!=os.environ["GITHUB_RUN_ID"]
            or str(report["provenance"]["run_attempt"])!="1")) or not report["all_pass"]
            or report["VAL_or_held_opened"]):
        raise ValueError("successful first-attempt same-run same-source report required")


def artifact_metadata(name):
    run_id=os.environ["GITHUB_RUN_ID"]
    payload=available_artifacts()
    if payload["total_count"]>100:raise ValueError("bounded whole wave2 artifact inventory required")
    own=[a for a in payload["artifacts"] if a["name"]==name]
    if len(own)!=1:raise ValueError("one exact preceding same-run artifact required: "+name)
    a=own[0];source=a["workflow_run"]
    if (a["expired"] or not a["digest"].startswith("sha256:") or not valid_sha(a["digest"][7:])
            or (not fill_missing() and (str(source["id"])!=run_id or source["head_sha"]!=os.environ["GITHUB_SHA"]))
            or source["head_branch"]!=BRANCH):
        raise ValueError("authenticated unexpired exact-source artifact required")
    return {k:a[k] for k in ("id","name","digest","size_in_bytes","created_at","workflow_run")}


def download(name,directory):
    meta=artifact_metadata(name);directory=Path(directory)
    _append_access_record(OUT/"input-access.jsonl",{"phase":"intent_before_same_run_artifact_download",
        **provenance(),"artifact":meta,"VAL_or_held_to_be_opened":False})
    subprocess.run(["gh","run","download",str(meta["workflow_run"]["id"]),"--name",name,"--dir",str(directory)],check=True)
    write_json(directory/"downloaded-artifact-identity.json",meta)
    return meta


def download_previous(name,directory,members):
    """Read the existing completed section/style artifacts; no new task fit.

    Reuse the existing byte-integrity archive reader. No source-compatibility
    proof or new source pins: only original archive and model/data bytes matter.
    """
    from tools.v7_wave2_handoff_diagnostic import fetch_archive,extract_one
    directory=Path(directory)
    available=l.gh("actions/runs/47875391772/artifacts?per_page=100")
    meta=next(a for a in available["artifacts"] if a["name"]==name)
    _append_access_record(OUT/"input-access.jsonl",{"phase":"reuse_existing_wave2_artifact",
        **provenance(),"artifact":meta,"VAL_or_held_to_be_opened":False})
    archive=fetch_archive(meta,directory/"transport")
    for member,limit in members.items():
        path=directory/member;path.parent.mkdir(parents=True,exist_ok=True)
        extract_one(archive,member,path,limit=limit)
    return {k:meta[k] for k in ("id","name","digest","size_in_bytes","created_at","workflow_run")}


def pinned_file(directory,name,expected):
    if not valid_sha(expected) or sha256(Path(directory)/name)!=expected:
        raise ValueError("externally pinned predecessor output SHA required before parsing: "+name)
    return l.read(Path(directory)/name)


def copy_provenance(directory):
    """Retain all actual read intents in each job's uploaded artifact root."""
    directory=Path(directory)/"provenance";directory.mkdir(parents=True,exist_ok=True)
    result={}
    for source,name in ((OUT/"inputs-gold/gold-access.jsonl","gold-access.jsonl"),
            (OUT/"input-access.jsonl","input-access.jsonl"),(OUT/"prerequisites.json","prerequisites.json")):
        if source.is_file():
            shutil.copyfile(source,directory/name);result["provenance/"+name]=sha256(directory/name)
    return result


def pretrain_section(section):
    """One fixed5004-update schedule, no restart or per-section LR warmup."""
    from safetensors.torch import save_file,load_file
    from tools.v7_engineering_pilot import offline
    if section not in range(CHUNKS) or l.ITERATION!=SHARED:raise ValueError("explicit common pretrain section0..3")
    directory=OUT/"shared"/f"section-{section}";directory.mkdir(parents=True,exist_ok=False)
    from tools import v7_wave2_recovery as recovery
    if recovery.active() and section==0:raise ValueError("recovery MUST start at1251, never repeat section0")
    parent=None;parents=[];source_transition=None;source_proof=None
    if section:
        previous=OUT/"parent-section"
        if finish_existing() and section==2:
            meta=download_previous("v7-wave2-shared-section-1",previous,{
                "section-result.json":2_000_000,"fit/fit.json":1_000_000,"fit/consumed-ids.json":4_000_000,
                "fit/checkpoint/manifest.json":32768,"fit/checkpoint/state.pt":4_000_000_000,
                "initial-model.safetensors":1_000_000_000})
            parent=l.read(previous/"section-result.json")
        elif recovery.active() and section==1:
            parent,meta,source_transition,source_proof=recovery.admit_original_prefix(l,previous,l.source_inventory())
            if (parent["schema"]!="v7-wave2-pretrain-section-v1" or parent["section"]!=0 or not parent["all_pass"]
                    or parent["recipe"]!=l.RECIPE or parent["fit"]["optimizer_updates"]!=1251
                    or not parent["fit"]["section_budget_completed"] or parent["gold_labels_used_for_synthetic_fit"]):
                raise ValueError("exact original committed1251 parent and unchanged recipe required")
            write_json(directory/"source-compatibility-proof.json",source_proof)
            write_json(directory/"explicit-source-transition.json",source_transition)
        else:
            meta=download(f"v7-wave2-shared-section-{section-1}",previous)
            parent=pinned_file(previous,"section-result.json",os.environ.get("SPANVER_V7_PARENT_SHA256"))
            same_run_report(parent)
            if (parent["schema"]!="v7-wave2-pretrain-section-v1" or parent["section"]!=section-1
                    or parent["source_sha256"]!=l.source_inventory() or parent["recipe"]!=l.RECIPE
                    or parent["fit"]["optimizer_updates"]!=section*CHUNK_UPDATES
                    or not parent["fit"]["section_budget_completed"]):
                raise ValueError("preceding complete committed section of SAME global fit required")
        if sha256(previous/"fit/fit.json")!=parent["fit_file_sha256"] or l.read(previous/"fit/fit.json")!=parent["fit"]:
            raise ValueError("exact parent fit report bytes required")
        parents=parent["parent_sections"]+[{"section":section-1,"artifact":meta,
            "report_sha256":sha256(previous/"section-result.json"),
            "manifest_sha256":parent["fit"]["checkpoint"]["manifest_sha256"]}]
    gold,gold_info=l.load_gold(OUT/"inputs-gold")
    synthetic,_=l.load_synthetic(OUT/"generation",download=True,pairs=20016)
    retained,isolation=isolate_fit(gold+synthetic,[r["pair_id"] for r in synthetic],[r["pair_id"] for r in gold])
    if len(retained)!=20016:raise ValueError("all20016 original TRAIN rows required; no prefix selection")
    model,tokenizer,upstream=l.provision_small()
    # Also preserve the original initialization asset, so a different CPU's
    # random head initialization can NEVER change the authenticated fit binding.
    initial=directory/"initial-model.safetensors"
    if parent is None:
        save_file({n:t.detach().contiguous() for n,t in model.state_dict().items()},str(initial))
    else:
        if sha256(previous/"initial-model.safetensors")!=parent["initial_model_file_sha256"]:
            raise ValueError("unchanged original common-fit initialization asset required")
        shutil.copyfile(previous/"initial-model.safetensors",initial)
        model.load_state_dict(load_file(str(initial),device="cpu"),strict=True)
        if l.tensor_sha(model.state_dict())!=parent["fit"]["initial_model_sha256"]:
            raise ValueError("parent numerical initialization differs; no new random-head substitute")
    encoded=l.Encoded(retained,tokenizer,directory)
    identity={"gold":gold_info,"generation_report_sha256":sha256(ROOT/l.SYNTHETIC_SOURCES[20016]["report"]),
              "synthetic_isolation_from_all_gold":isolation,"user_waived_old_research_and_semantic_wait":True}
    phases=[{"phase":"synthetic","epochs":2,"members":[{"pair_id":r["pair_id"],"source":"synthetic","weight":1.} for r in retained]}]
    resume=None if parent is None else {"fit_report":parent["fit"],"consumed_path":previous/"fit/consumed-ids.json",
                                      "checkpoint_directory":previous/"fit/checkpoint"}
    def progress(point):
        if point["section_start_batch"] and point["optimizer_updates"]==point["section_start_batch"]+1:
            # The already-fsynced resume event contains ONLY metadata/digests,
            # not corpus rows or state tensors. Publish the actual no-step proof
            # on first progress, rather than making users wait another3hours.
            events=(json.loads(line) for line in (directory/"fit/fit-journal.jsonl").read_text().splitlines())
            handoffs=[event for event in events if event.get("phase")=="cross_job_resumed_committed_state"]
            if len(handoffs)!=1:raise ValueError("one actual preserved-state handoff receipt required before continuing telemetry")
            receipt={"schema":"v7-wave2-stateful-handoff-v1","wave":WAVE,"iteration":SHARED,
                "section":section,"provenance":provenance(),"actual_handoff":handoffs[0],
                "source_transition":source_transition,"source_compatibility_proof_sha256":digest(source_proof) if source_proof else None,
                "committed_update_after_handoff":point["optimizer_updates"],"quality_result":None,
                "VAL_or_held_opened":False,"all_pass":True}
            write_json(directory/"handoff-receipt.json",receipt)
            try:l.public(receipt,f"wave2-shared-{section}-handoff")
            except (subprocess.SubprocessError,OSError):pass # already durable; transport cannot reset the fit
        seconds=point["section_training_seconds"];updates=point["optimizer_updates"]-point["section_start_batch"]
        point={**point,"section_remaining_seconds_linear_estimate":seconds/updates*(point["section_target_batch"]-point["optimizer_updates"]),
               "global_remaining_seconds_linear_estimate":seconds/updates*(5004-point["optimizer_updates"]),
               "estimate_not_completion_promise":True}
        write_json(directory/"progress.json",point);print(json.dumps({"pretrain_progress":point}),flush=True)
        # Only aggregate outbound telemetry, through authenticated gh transport;
        # no model/corpus/network reader is admitted by the numerical callback.
        # A transport failure is retained but must not discard committed work.
        telemetry={"schema":"v7-wave2-pretrain-progress-v1","wave":WAVE,"iteration":SHARED,
            "provenance":provenance(),"section":section,"optimizer_updates":point["optimizer_updates"],
            "point":point,"campaign_quality_result":None,"checkpoint_may_lag_committed_journal":True,
            "VAL_or_held_opened":False,"all_pass":True,
            "PASS_means":"a committed numerical progress observation, NOT complete pretrain or quality"}
        try:l.public(telemetry,f"wave2-shared-{section}-progress-{point['optimizer_updates']}")
        except (subprocess.SubprocessError,OSError) as error:
            write_json(directory/f"telemetry-error-{point['optimizer_updates']}.json",{
                "error_type":type(error).__name__,"optimizer_updates":point["optimizer_updates"],
                "fit_continues_from_committed_cursor_no_restart":True})
    if source_transition is not None:
        from spanver.v7_fit_engine import runtime_fingerprint
        diagnostic=l.read(ROOT/l.read(ROOT/recovery.DIAGNOSIS)["report"]["path"])
        old_runtime=diagnostic["parent_runtime"];current_runtime=runtime_fingerprint()
        preview={"schema":"v7-wave2-runtime-admission-preview-v1","provenance":provenance(),
            "parent_next_batch":1251,"parent_runtime":old_runtime,"current_runtime":current_runtime,
            "differing_runtime_fields":[k for k in sorted(set(old_runtime)|set(current_runtime)) if old_runtime.get(k)!=current_runtime.get(k)],
            "source_compatibility_proof_sha256":digest(source_proof),"new_optimizer_updates":0,
            "restore_performed":False,"runtime_compatibility_waiver":False,"quality_result":None,
            "VAL_or_held_opened":False,"all_pass":True,"PASS_means":"metadata observation only; actual strict restore still required"}
        write_json(directory/"runtime-admission-preview.json",preview)
        try:l.public(preview,"wave2-first-recovery-runtime-preview")
        except (subprocess.SubprocessError,OSError):pass
    with offline():
        trained=l.fit(model,encoded,phases,{"name":"synthetic-pretrain","gold_fit_ids":[]},directory/"fit",
            seconds=None,input_identity=identity,checkpoint=True,resume_from=resume,
            max_new_updates=CHUNK_UPDATES,progress=progress,source_transition=source_transition)
    if (trained["optimizer_updates"]!=(section+1)*CHUNK_UPDATES or not trained["section_budget_completed"]
            or trained["committed_counts"]["gold_pairs"]!=0 or trained["consumed_unique_gold_pairs"]!=0
            or trained["complete_schedule"]!=(section==CHUNKS-1)):
        raise ValueError("whole registered section, no reset/skipped batches/gold contamination")
    report={"schema":"v7-wave2-pretrain-section-v1","wave":WAVE,"iteration":SHARED,"section":section,
        "provenance":provenance(),"source_sha256":l.source_inventory(),"recipe":l.RECIPE,
        "generated_train_pairs":20016,"retained_train_pairs":len(retained),"fit":trained,
        "fit_file_sha256":sha256(directory/"fit/fit.json"),"parent_sections":parents,"input_journal_sha256":copy_provenance(directory),
        "initial_model_file_sha256":sha256(initial),
        "shared_pretrain_is_one_stateful_fit":True,"gold_style_statistics_in_common_pretrain":False,
        "explicit_source_transition":source_transition,"source_compatibility_proof_sha256":digest(source_proof) if source_proof else None,
        "gold_labels_used_for_synthetic_fit":False,"VAL_or_held_opened":False,"runtime_promoted":False,"all_pass":True}
    write_json(directory/"section-result.json",report);output("report_sha256",sha256(directory/"section-result.json"))
    if section==CHUNKS-1:
        if (trained["consumed_unique_synthetic_pairs"]!=20016 or trained["committed_counts"]["synthetic_pairs"]!=40032
                or trained["completed_epochs_by_phase"]!={"synthetic":2} or not verify_handoff_chain(trained,parents)):
            raise ValueError("full20,016x2epochs with3actual state handoffs required")
        final=OUT/"shared-pretrain";final.mkdir(parents=True,exist_ok=False)
        save_file({n:t.detach().contiguous() for n,t in model.state_dict().items()},str(final/"model.safetensors"))
        (final/"fit").mkdir();shutil.copyfile(directory/"fit/consumed-ids.json",final/"fit/consumed-ids.json")
        pre={"schema":"v7-wave2-shared-pretrain-v1","wave":WAVE,"iteration":SHARED,"provenance":provenance(),
            "source_sha256":l.source_inventory(),"recipe":l.RECIPE,"upstream":upstream,"inputs":identity,
            "generated_train_pairs":20016,"retained_train_pairs":len(retained),"fit":trained,
            "parent_sections":parents,"final_section_report_sha256":sha256(directory/"section-result.json"),
            "model_file":{"sha256":sha256(final/"model.safetensors"),"bytes":(final/"model.safetensors").stat().st_size},
            "gold_labels_used_for_synthetic_fit":False,"gold_style_statistics_in_common_pretrain":False,
            "training_performed":True,"semantic_review_completed":False,"VAL_or_held_opened":False,"all_pass":True}
        write_json(final/"pretrain.json",pre)
        receipt={"schema":"v7-wave2-shared-pretrain-receipt-v1","wave":WAVE,"provenance":provenance(),
            "shared_fit_count":1,"artifact_name":MODEL_ARTIFACT,"pretrain_report_sha256":sha256(final/"pretrain.json"),
            "model_file":pre["model_file"],"consumed_file_sha256":sha256(final/"fit/consumed-ids.json"),
            "source_sha256":l.source_inventory(),"actual_updates":5004,"actual_unique_synthetic":20016,
            "actual_synthetic_presentations":40032,"actual_complete_synthetic_epochs":2,
            "stateful_cross_job_handoffs":trained["cross_job_continuations"],"shared_by_profiles":list(PROFILES),
            "VAL_or_held_opened":False,"runtime_promoted":False,"all_pass":True}
        write_json(final/"shared-receipt.json",receipt);output("receipt_sha256",sha256(final/"shared-receipt.json"))
        l.public(pre,"wave2-shared-pretrain")
    l.public(report,f"wave2-shared-section-{section}")
    return report


def verify_handoff_chain(actual,parents):
    transitions=actual.get("cross_job_continuations",[])
    if len(transitions)!=3 or len(parents)!=3:return False
    for i,(handoff,parent) in enumerate(zip(transitions,parents)):
        if (handoff.get("restored_next_batch")!=(i+1)*CHUNK_UPDATES
                or handoff.get("parent_manifest_sha256")!=parent.get("manifest_sha256")
                or parent.get("section")!=i or not valid_sha(parent.get("manifest_sha256"))
                or not all(handoff.get(key) is True for key in ("handoff_has_no_optimizer_step",
                    "all_numerical_state_unchanged","stateful_continuation_NOT_optimizer_restart"))
                or handoff.get("heterogeneous_CPU_bitwise_uninterrupted_equivalence_claimed") is not False):return False
    return True


def verify_shared():
    """All lane recipes consume SAME independently pinned gold-free initializer."""
    directory=OUT/"pretrain";meta=download(MODEL_ARTIFACT,directory)
    receipt=pinned_file(directory,"shared-receipt.json",os.environ.get("SPANVER_V7_PRETRAIN_RECEIPT_SHA256"))
    same_run_report(receipt)
    pre=pinned_file(directory,"pretrain.json",receipt["pretrain_report_sha256"]);same_run_report(pre)
    actual=pre["fit"]
    if (receipt["schema"]!="v7-wave2-shared-pretrain-receipt-v1" or pre["schema"]!="v7-wave2-shared-pretrain-v1"
            or receipt["wave"]!=WAVE or (not fill_missing() and
                (receipt["source_sha256"]!=l.source_inventory() or pre["source_sha256"]!=l.source_inventory()))
            or pre["recipe"]!=recipe_for(SHARED) or pre["iteration"]!=SHARED
            or pre["gold_labels_used_for_synthetic_fit"] or pre["gold_style_statistics_in_common_pretrain"]
            or receipt["shared_fit_count"]!=1 or receipt["shared_by_profiles"]!=list(PROFILES)
            or receipt.get("stateful_cross_job_handoffs")!=actual.get("cross_job_continuations")
            or not actual["complete_schedule"] or actual["optimizer_updates"]!=5004
            or actual["completed_epochs_by_phase"]!={"synthetic":2} or actual["consumed_unique_synthetic_pairs"]!=20016
            or actual["committed_counts"]["synthetic_pairs"]!=40032 or actual["committed_counts"]["gold_pairs"]!=0
            or actual["consumed_unique_gold_pairs"]!=0 or not verify_handoff_chain(actual,pre.get("parent_sections",[]))
            or pre["model_file"]!=receipt["model_file"] or sha256(directory/"model.safetensors")!=receipt["model_file"]["sha256"]
            or (directory/"model.safetensors").stat().st_size!=receipt["model_file"]["bytes"]
            or sha256(directory/"fit/consumed-ids.json")!=receipt["consumed_file_sha256"]):
        raise ValueError("complete common20k/2epoch initializer/receipt required, never CE737 or a restarted prefix")
    return pre,{"artifact":meta,"receipt_sha256":sha256(directory/"shared-receipt.json"),"model_file":pre["model_file"],
                "new_synthetic_updates_in_consumer":0,"common_pretrain_count":1}


def replay_for(gold,retained,fitting,excluded):
    worlds=sorted({r["source_group"] for r in retained},key=lambda g:digest(["v7-replay",l.SEED,g]))[:l.RECIPE["replay_worlds"]]
    replay=[r for r in retained if r["source_group"] in set(worlds)]
    if len(replay)!=120:raise ValueError("same120-row complete-world replay budget required")
    if l.RECIPE["goldstyle"]:
        from spanver.v7_goldstyle import adapt_replay
        replay,style=adapt_replay(replay,fitting,admitted_gold=gold,excluded_ids=excluded)
        from tools.data_quality import inspect_strict
        qc=inspect_strict(replay)
        if not qc["ok"]:raise ValueError("own-A style view failed strict coordinate/TRAIN QC")
        style["strict_coordinate_QC"]={k:v for k,v in qc.items() if k not in {"examples","repeated_pair_ids"}}
    else:
        style={"generator":"unchanged_original_minimal_value_spans","replay_rows":len(replay),
               "gold_style_statistics_used":False,"C_T_used_for_style_fit":False}
    return replay,style


def style_preflight():
    if l.ITERATION!="wave2-ce-w2-e5-goldstyle":raise ValueError("fixed no-model own-A style preflight profile required")
    directory=OUT/"style-preflight";directory.mkdir(parents=True,exist_ok=False)
    if finish_existing():
        # The accepted20views are unchanged; do not run another preflight.
        download_previous("v7-wave2-own-A-style-preflight",directory,{"result.json":4_000_000})
        output("report_sha256",sha256(directory/"result.json"))
        return l.read(directory/"result.json")
    gold,gold_info=l.load_gold(OUT/"inputs-gold");retained,_=l.load_synthetic(OUT/"generation",download=True,pairs=20016)
    retained,_=isolate_fit(gold+retained,[r["pair_id"] for r in retained],[r["pair_id"] for r in gold])
    if len(retained)!=20016:raise ValueError("unchanged20k source required for style preflight")
    graph=nested_graph(gold);views=[]
    (directory/"raw-views").mkdir()
    for chain in graph["chains"]:
        for inner,node in [(None,chain["refit_A"]),*[(n["inner_fold"],n) for n in chain["inner_OOF"]]]:
            fitting,_=isolate_fit(gold,node["fit_gold_ids"],node["excluded_gold_ids"])
            replay,audit=replay_for(gold,retained,fitting,node["excluded_gold_ids"])
            name="raw-views/"+f"outer-{chain['outer_fold']}-"+("refit-A" if inner is None else f"inner-{inner}")+".json"
            write_json(directory/name,replay)
            views.append({"outer_fold":chain["outer_fold"],"inner_fold":inner,"fit_A_pairs":len(fitting),"style":audit,
                "style_audit_sha256":digest(audit),"raw_replay_view_file":name,"raw_replay_view_sha256":sha256(directory/name)})
    if len(views)!=20 or not all(v["style"]["length_acceptance_pass"] for v in views):
        raise ValueError("all20own-A/inner-A generator views must pass explicit histogram and support-mode criteria")
    report={"schema":"v7-wave2-own-A-style-preflight-v1","wave":WAVE,"iteration":l.ITERATION,
        "provenance":provenance(),"source_sha256":l.source_inventory(),"gold_source":gold_info,"style_views":views,
        "style_views_fitted_independently":20,"own_A_only_not_global551_or_C_T":True,"new_optimizer_updates":0,
        "model_or_tokenizer_opened":False,"quality_result":None,"semantic_review_completed":False,
        "input_journal_sha256":copy_provenance(directory),"VAL_or_held_opened":False,"runtime_promoted":False,"all_pass":True}
    write_json(directory/"result.json",report);output("report_sha256",sha256(directory/"result.json"))
    l.public(report,"wave2-own-A-style-preflight")
    return report


def verify_style_preflight():
    directory=OUT/"admitted-style-preflight";download("v7-wave2-own-A-style-preflight",directory)
    report=pinned_file(directory,"result.json",os.environ.get("SPANVER_V7_STYLE_PREFLIGHT_SHA256"))
    if not finish_existing():same_run_report(report)
    if (report["schema"]!="v7-wave2-own-A-style-preflight-v1" or (not finish_existing() and report["source_sha256"]!=l.source_inventory())
            or report["style_views_fitted_independently"]!=20 or report["new_optimizer_updates"]!=0
            or not report["own_A_only_not_global551_or_C_T"] or len(report["style_views"])!=20):
        raise ValueError("exact same-source no-fit all20own-A histogram/style admission required")
    return report


def fit_base(gold,retained,chain,node,pre,tokenizer,directory,*,inner=None,style_admission=None):
    """One real encoder+lexical+IDF fit with exact same exclusion membership."""
    import torch
    from safetensors.torch import load_file, save_file
    from tools.v7_engineering_pilot import load_native, offline
    from spanver.v7_token_model import build_token_classifier
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=False)
    by_id={r["pair_id"]:r for r in gold}
    fitting,isolation=isolate_fit(gold,node["fit_gold_ids"],node["excluded_gold_ids"])
    if [r["pair_id"] for r in fitting]!=node["fit_gold_ids"]:raise ValueError("frozen graph membership changed")
    targets=[by_id[pid] for pid in node["predict_ids"]]
    replay,style=replay_for(gold,retained,fitting,node["excluded_gold_ids"])
    if l.RECIPE["goldstyle"]:
        own=[v for v in style_admission["style_views"] if v["outer_fold"]==chain["outer_fold"] and v["inner_fold"]==inner] if style_admission else []
        if len(own)!=1 or own[0]["style_audit_sha256"]!=digest(style) or own[0]["fit_A_pairs"]!=len(fitting):
            raise ValueError("every goldstyle base must reproduce its OWN preflight view before any new gold update")
    write_json(directory/"style-audit.json",style);write_json(directory/"actual-replay-rows.json",replay)
    encoded=l.Encoded(gold+replay,tokenizer,directory)
    with offline():
        base,_,_=load_native(OUT/"upstream-small");model=build_token_classifier(base).train()
        model.load_state_dict(load_file(str(OUT/"pretrain/model.safetensors"),device="cpu"),strict=True)
        if l.tensor_sha(model.state_dict())!=pre["fit"]["final_model_sha256"]:raise ValueError("same full synthetic initializer required for EVERY base")
        torch.manual_seed(l.SEED+100*chain["outer_fold"]+(0 if inner is None else inner+1))
        fitted=l.fit(model,encoded,gold_phases(fitting,replay,l.RECIPE),
            {"name":f"outer-{chain['outer_fold']}-"+("refit-A" if inner is None else f"inner-{inner}"),**node},
            directory/"fit",seconds=None,input_identity={"pretrain_model":pre["model_file"],"own_A_isolation":isolation,
                "style_sha256":digest(style),"style_fit_only_own_A":True},checkpoint=False)
        if (not fitted["complete_schedule"] or fitted["consumed_unique_gold_pairs"]!=len(fitting)
                or fitted["consumed_unique_synthetic_pairs"]!=120
                or fitted["completed_epochs_by_phase"]!={"high_weight_gold_with_synthetic_replay":l.RECIPE["gold_replay_epochs"]}):
            raise ValueError("all registered own-A gold/replay epochs required, no prefix called a full fit")
        encoder=l.infer(model,encoded,targets)
        lexical,lex_info,native=l.lexical_scores(fitting,targets,encoder,directory/"lexical",
            10*chain["outer_fold"]+(0 if inner is None else inner+1),include_native=True)
        if inner is None:save_file({n:t.detach().contiguous() for n,t in model.state_dict().items()},str(directory/"refit-model.safetensors"))
    del model,base;gc.collect()
    scores={"encoder":encoder,"lexical":lexical}
    record={"inner_fold":inner,"node":node,"fit_gold_ids":{b:node["fit_gold_ids"] for b in ("encoder","lexical","idf")},
            "shared_pretrain_gold_labels_used":False,"scores":scores,"native_lexical":native}
    write_json(directory/"base-emissions-and-membership.json",record)
    summary={k:fitted[k] for k in ("optimizer_updates","complete_schedule","completed_epochs_by_phase",
        "consumed_unique_gold_pairs","consumed_unique_synthetic_pairs","committed_counts","positive_weight","training_seconds",
        "initial_model_sha256","final_model_sha256")}
    summary.update({"inner_fold":inner,"lexical":lex_info,"style":style,"fit_file_sha256":sha256(directory/"fit/fit.json"),
        "encoder_membership_sha256":sha256(directory/"fit/membership.json"),
        "lexical_membership_sha256":sha256(directory/"lexical/membership.json"),
        "emissions_sha256":sha256(directory/"base-emissions-and-membership.json"),
        "inner_model_weights_retained":False,"refit_model_weights_retained":inner is None,
        "gold_optimizer_restart_or_cross_job_resume_claimed":False})
    return record,summary


def arm_specs():
    result={}
    for weight in LEXICAL_WEIGHTS:
        key="DL" if weight==0 else "lexical_projection_only" if weight==1 else f"blend_lexical{round(weight*100):02d}_DL{round((1-weight)*100):02d}"
        for objective in ("fpr_budget","max_span_f1"):
            result[key+"__"+objective]={"source":key,"geometry":"token","lexical_weight":weight,
                "objective":objective,"category":"lexical-only" if weight==1 else "DL-diagnostic" if weight==0 else "blend-grid",
                "eligible_for_final_ensemble":weight>0 and objective=="fpr_budget"}
    for source,geometry,category in (("stack_token_inner_OOF","token","stacking"),
            ("stack_native_inner_OOF_GBM","native","stacking"),
            ("stack_native_lexical_geometry_no_DL","native","lexical-only-meta-ablation"),
            ("lexical_native_only","native","lexical-only")):
        for objective in ("fpr_budget","max_span_f1"):
            result[source+"__"+objective]={"source":source,"geometry":geometry,"objective":objective,"category":category,
                "eligible_for_final_ensemble":objective=="fpr_budget"}
    for source in ("stack_token_inner_OOF","blend_lexical95_DL05","DL"):
        for objective in ("fpr_budget","max_span_f1"):
            control=dict(result[source+"__"+objective])
            control.update(category="short-error-control",decoder_family="short_error_control")
            result[source+"__short_error_control__"+objective]=control
    return result


def native_choose(rows,scores,directory,*,configs=None,families=None):
    import numpy as np
    from spanver.v7_candidate_stacking import policy_candidates,decode_policy
    from tools.v7_diagnostics import fast_counts
    from tools.bootstrap_v6 import rates
    candidates=policy_candidates(l.THRESHOLDS,configs=configs);counts=np.empty((len(candidates),len(rows),7),dtype=np.int64)
    for j,row in enumerate(rows):
        cache={}
        for i,policy in enumerate(candidates):
            predicted=decode_policy(row["model_output"],scores[row["pair_id"]],policy)
            key=tuple((s["start"],s["end"]) for s in predicted)
            if key not in cache:cache[key]=fast_counts(row,predicted)
            counts[i,j]=cache[key]
    points=rates(counts.sum(axis=1));selected={}
    for family,accepted_configs in ({"joint":None} if families is None else families).items():
        accepted=[i for i,p in enumerate(candidates) if accepted_configs is None or p["decoder"] in accepted_configs or p["threshold"] is None]
        choices={}
        for objective in ("fpr_budget","max_span_f1"):
            eligible=[i for i in accepted if objective=="max_span_f1" or points[i,1]<=.35]
            winner=max(eligible,key=lambda i:(points[i,0],-points[i,1],candidates[i]["threshold"] is None,-i))
            choices[objective]={**candidates[winner],"grid_index":winner,"grid_sha256":digest(candidates),
                "calibration_SpanF1":float(points[winner,0]),"calibration_tokenFPR":float(points[winner,1]),
                "calibration_budget":.35 if objective=="fpr_budget" else None,"objective":objective,"family":family,
                "target_labels_used_for_policy":False,"per_type_thresholds":False}
        selected[family]=choices
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=False)
    np.savez_compressed(directory/"C-counts.npz",counts=counts)
    write_json(directory/"C-grid.json",candidates);write_json(directory/"C-row-order.json",[r["pair_id"] for r in rows])
    return selected["joint"] if families is None else selected


def fragmentation_diagnostic(rows,predictions,raw_controls,*,own_A_style=None):
    """After frozen C selection: lengths/FP fragments AND quality tradeoffs.

    A smaller FP-fragment count from predicting nothing is NOT a success. Both
    F1/FPR/counts and genuine-short-gold recall are always adjacent. T lengths
    are diagnostic only and can NEVER feed back into a selected policy.
    """
    from spanver.v7_span_style import span_statistics,compare_statistics
    from spanver.evaluate import metrics,match_spans,token_positions
    selected=span_statistics(rows,predictions);raw=span_statistics(rows,raw_controls);gold=span_statistics(rows)
    def short_recall(predicted):
        hits=total=0
        for row in rows:
            positions=token_positions(row["model_output"])
            short={i for i,s in enumerate(row["spans"]) if sum(a<=s["end"] and b>=s["start"] for a,b in positions)<=2}
            total+=len(short);hits+=len(match_spans(predicted[row["pair_id"]],row["spans"])[1]&short)
        return {"matched":hits,"gold_short_spans":total,"recall":hits/total if total else None}
    ms=metrics(rows,lambda r:predictions[r["pair_id"]]);mr=metrics(rows,lambda r:raw_controls[r["pair_id"]])
    sfp=selected["FP"]["word_tokens_touched"]["one_two_word_count"];rfp=raw["FP"]["word_tokens_touched"]["one_two_word_count"]
    result={"selected":selected,"raw_min1_C_selected_control":raw,
        "gold_for_post_selection_diagnosis_only":gold,"short_FP_count_selected":sfp,"short_FP_count_raw_control":rfp,
        "short_FP_count_delta_selected_minus_raw":sfp-rfp,"short_FP_count_reduced":sfp<rfp,
        "short_FP_reduction_fraction":(rfp-sfp)/rfp if rfp else None,
        "selected_metrics":ms,"raw_control_metrics":mr,
        "SpanF1_delta_selected_minus_raw":ms["span_level"]["f1"]-mr["span_level"]["f1"],
        "tokenFPR_delta_selected_minus_raw":ms["token_level"]["fpr"]-mr["token_level"]["fpr"],
        "genuine_short_gold_selected":short_recall(predictions),"genuine_short_gold_raw_control":short_recall(raw_controls),
        "selected_vs_T_gold_diagnostic_only":compare_statistics(selected["all"]["word_tokens_touched"],gold["all"]["word_tokens_touched"]),
        "T_labels_used_for_policy_or_histogram_fit":False,"count_reduction_alone_is_NOT_quality_success":True}
    if own_A_style is not None:
        result["selected_vs_permitted_own_A_gold_style"]=compare_statistics(selected["all"]["word_tokens_touched"],own_A_style)
    return result


def calibrate_and_measure(fitting,calibration,targets,sources,encoder_geometry,directory):
    """C-only family/threshold selection, then frozen T diagnosis; no fitting."""
    from spanver.evaluate import metrics
    from spanver import v7_candidate_stacking as native
    from spanver.v7_decoding import decode_policy,goldstyle_decoder_grid,BASE_DECODER
    from spanver.v7_span_style import span_statistics
    from tools.v7_diagnostics import choose,length_histograms
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    specs=arm_specs()
    configs,decoder_style=goldstyle_decoder_grid(fitting)
    native_configs,native_style=native.goldstyle_decoder_grid(fitting)
    short_configs=(dict(BASE_DECODER),{**BASE_DECODER,"pooling":"word_mean"})
    short_native=tuple(c for c in native.CONFIGS if c["min_span_tokens"]==1)
    own_A_style=span_statistics(fitting)["all"]["word_tokens_touched"]
    policies={};predictions={};arms={};histograms={};raw_controls={};fragmentation={}
    for name,scored in sources.items():
        geometry=next(s["geometry"] for s in specs.values() if s["source"]==name)
        policies[name]=(choose(calibration,scored,directory/"calibration",name,configs=configs,
                            families={"joint":None,"short_error_control":short_configs}) if geometry=="token" else
                        native_choose(calibration,scored,directory/"calibration"/name,configs=native_configs,
                            families={"joint":None,"short_error_control":short_native}))
    for arm,spec in specs.items():
        scored=sources[spec["source"]]
        policy=policies[spec["source"]][spec.get("decoder_family","joint")][spec["objective"]]
        raw_policy=policies[spec["source"]]["short_error_control"][spec["objective"]]
        decoder=decode_policy if spec["geometry"]=="token" else native.decode_policy
        predictions[arm]={r["pair_id"]:decoder(r["model_output"],scored[r["pair_id"]],policy) for r in targets}
        raw_controls[arm]={r["pair_id"]:decoder(r["model_output"],scored[r["pair_id"]],raw_policy) for r in targets}
        arms[arm]={"specification":spec,"policy":policy,"raw_short_error_control_policy":raw_policy,
            "outer_metrics":metrics(targets,lambda r:predictions[arm][r["pair_id"]])}
        histograms[arm]=length_histograms(targets,encoder_geometry,predictions[arm])
        fragmentation[arm]=fragmentation_diagnostic(targets,predictions[arm],raw_controls[arm],own_A_style=own_A_style)
    write_json(directory/"C-T-all-arm-emissions.json",sources);write_json(directory/"T-predictions.json",predictions)
    write_json(directory/"T-raw-short-error-controls.json",raw_controls)
    return {"arms":arms,"predicted_span_length_histograms":histograms,"fragmentation_diagnostics":fragmentation,
        "decoder_A_style_fit":decoder_style,"native_decoder_A_style_fit":native_style,"policies":policies}


def gold_fold(fold):
    import numpy as np
    from spanver.evaluate import metrics
    from spanver.v7_stacking import validate_exclusions,fit_meta,apply_meta
    from spanver import v7_candidate_stacking as native
    from spanver.v7_decoding import decode_policy,goldstyle_decoder_grid,BASE_DECODER
    from spanver.v7_span_style import span_statistics
    from tools.v7_diagnostics import choose,length_histograms
    from tools.v7_engineering_pilot import offline
    if l.ITERATION not in PROFILES or fold not in range(5):raise ValueError("one explicit profile/outer fold")
    directory=OUT/"folds"/l.ITERATION/str(fold);directory.mkdir(parents=True,exist_ok=False)
    gold,gold_info=l.load_gold(OUT/"inputs-gold");retained,_=l.load_synthetic(OUT/"generation",download=True,pairs=20016)
    retained,isolation=isolate_fit(gold+retained,[r["pair_id"] for r in retained],[r["pair_id"] for r in gold])
    if len(retained)!=20016:raise ValueError("unchanged original20k replay source required")
    pre,initialization=verify_shared();style_admission=verify_style_preflight()
    graph=nested_graph(gold);chain=graph["chains"][fold];by_id={r["pair_id"]:r for r in gold}
    write_json(directory/"executed-DAG.json",chain)
    # Provision/configure runtime ONCE. Later nodes load native local bytes;
    # none resets global interop thread configuration or imports task weights.
    unused,tokenizer,_=l.provision_small();del unused;gc.collect()
    refit,refit_info=fit_base(gold,retained,chain,chain["refit_A"],pre,tokenizer,directory/"refit-A",style_admission=style_admission)
    records,inner_info=[],[]
    for node in chain["inner_OOF"]:
        record,info=fit_base(gold,retained,chain,node,pre,tokenizer,directory/f"inner-{node['inner_fold']}",inner=node["inner_fold"],style_admission=style_admission)
        records.append(record);inner_info.append(info)
    validation=validate_exclusions(gold,chain,records,{k:v for k,v in refit.items() if k in ("fit_gold_ids","shared_pretrain_gold_labels_used","scores")})
    fitting=[by_id[i] for i in chain["A_fit_ids"]];calibration=[by_id[i] for i in chain["C_calibration_ids"]]
    targets=[by_id[i] for i in chain["outer_target_ids"]];predict_rows=[by_id[i] for i in chain["refit_A"]["predict_ids"]]
    meta,mat=fit_meta(fitting,records);np.savez_compressed(directory/"A-inner-OOF-token-meta-matrix.npz",**mat)
    write_json(directory/"token-meta-head.json",meta)
    sources={"stack_token_inner_OOF":apply_meta(refit["scores"]["encoder"],refit["scores"]["lexical"],meta),
             "lexical_native_only":refit["native_lexical"]}
    for include_DL,name in ((True,"stack_native_inner_OOF_GBM"),(False,"stack_native_lexical_geometry_no_DL")):
        head,mat=native.fit_meta(fitting,records,include_DL=include_DL)
        np.savez_compressed(directory/(name+"-A-meta-matrix.npz"),**mat);write_json(directory/(name+"-meta-head.json"),head)
        sources[name]=native.apply_meta(predict_rows,refit["scores"]["encoder"],refit["native_lexical"],head)
    specs=arm_specs()
    for spec in specs.values():
        source=spec["source"]
        if source in sources:continue
        weight=spec["lexical_weight"]
        sources[source]={pid:{"offsets":scored["offsets"],"probabilities":[(1-weight)*a+weight*b for a,b in
            zip(scored["probabilities"],refit["scores"]["lexical"][pid]["probabilities"])]} for pid,scored in refit["scores"]["encoder"].items()}
    measured=calibrate_and_measure(fitting,calibration,targets,sources,refit["scores"]["encoder"],directory)
    arms=measured["arms"];histograms=measured["predicted_span_length_histograms"]
    fragmentation=measured["fragmentation_diagnostics"]
    decoder_style=measured["decoder_A_style_fit"];native_style=measured["native_decoder_A_style_fit"]
    write_json(directory/"graph-validation.json",validation)
    access=copy_provenance(directory)
    # Memberships, learned heads and model tensors are CI-only; public evidence
    # contains aggregate counts/hashes, not A/T source identities or coefficients.
    report={"schema":"v7-wave2-gold-fold-v1","wave":WAVE,"iteration":l.ITERATION,"outer_fold":fold,
        "provenance":provenance(),"source_sha256":l.source_inventory(),"recipe":l.RECIPE,"gold_contract":l.GOLD_CONTRACT,
        "gold_source":gold_info,"role_counts":{"A":len(fitting),"C":len(calibration),"T":len(targets)},
        "synthetic_initialization":initialization,"style_preflight_report_sha256":os.environ["SPANVER_V7_STYLE_PREFLIGHT_SHA256"],"refit_actual_counts":refit_info,"inner_actual_counts":inner_info,
        "graph_validation":validation,"real_encoder_nodes":4,"real_lexical_IDF_nodes":4,
        "real_meta_nodes":3,"meta_only_A_inner_OOF":True,"goldstyle_only_own_A_per_base":True,
        "arms":arms,"predicted_span_length_histograms":histograms,"fragmentation_diagnostics":fragmentation,
        "decoder_A_style_fit":decoder_style,"native_decoder_A_style_fit":native_style,
        "gold_span_length_histograms":length_histograms(targets,refit["scores"]["encoder"]),
        "raw_files":{"T-predictions.json":sha256(directory/"T-predictions.json"),
            "T-raw-short-error-controls.json":sha256(directory/"T-raw-short-error-controls.json"),
            "C-T-all-arm-emissions.json":sha256(directory/"C-T-all-arm-emissions.json"),
            "executed-DAG.json":sha256(directory/"executed-DAG.json"),**access},
        "semantic_review_completed":False,"VAL_or_held_opened":False,"runtime_promoted":False,"all_pass":True}
    write_json(directory/"fold-result.json",report)
    l.public(report,f"wave2-{l.ITERATION}-outer-{fold}")
    return report


def collect():
    import numpy as np
    from spanver.v7_inputs import components
    from tools.bootstrap_v6 import rates,weights
    from tools.v7_diagnostics import summarize,historical_reference,add_histograms
    if l.ITERATION not in PROFILES:raise ValueError("one fixed gold profile")
    directory=OUT/"OOF"/l.ITERATION;directory.mkdir(parents=True,exist_ok=False)
    gold,gold_info=l.load_gold(OUT/"inputs-gold");graph=nested_graph(gold)
    pre,initialization=verify_shared();specs=arm_specs();predictions={a:{} for a in specs};raw_controls={a:{} for a in specs}
    folds={};sources=[];histograms={a:[] for a in specs};gold_hist=[];policies={a:[] for a in specs}
    available=available_artifacts()
    if available["total_count"]>100:raise ValueError("bounded whole wave2 artifact list")
    names={a["name"] for a in available["artifacts"]}
    for fold in range(5):
        name=f"v7-wave2-{l.ITERATION}-outer-{fold}"
        if name not in names:continue  # Missing/failed fits stay explicitly PARTIAL.
        own_dir=OUT/"downloaded-folds"/str(fold);source=download(name,own_dir)
        path=own_dir/"fold-result.json"
        if not path.is_file():continue  # Failed journal-only artifact is retained, not a numerical fold.
        own=l.read(path);same_run_report(own)
        if (own["schema"]!="v7-wave2-gold-fold-v1" or own["iteration"]!=l.ITERATION or own["outer_fold"]!=fold
                or own["recipe"]!=l.RECIPE or (not fill_missing() and own["source_sha256"]!=l.source_inventory())
                or own["synthetic_initialization"]["receipt_sha256"]!=initialization["receipt_sha256"]
                or own["synthetic_initialization"]["model_file"]!=pre["model_file"]
                or not own["refit_actual_counts"]["complete_schedule"]
                or not all(i["complete_schedule"] for i in own["inner_actual_counts"])
                or len(own["inner_actual_counts"])!=3 or not own["meta_only_A_inner_OOF"]
                or own["graph_validation"]["A_meta_pairs"]!=len(graph["chains"][fold]["A_fit_ids"])):
            raise ValueError("completed source/initializer-matched genuine nested fold required")
        for name,expected in own["raw_files"].items():
            if sha256(own_dir/name)!=expected:raise ValueError("unchanged raw fold evidence required")
        if l.read(own_dir/"executed-DAG.json")!=graph["chains"][fold]:raise ValueError("same frozen5x3 membership required")
        scored=l.read(own_dir/"T-predictions.json");raw=l.read(own_dir/"T-raw-short-error-controls.json")
        if set(scored)!=set(specs) or set(raw)!=set(specs):raise ValueError("all preregistered arms including weak outcomes and short controls required")
        for arm in specs:
            if set(scored[arm])!=set(graph["chains"][fold]["outer_target_ids"]):raise ValueError("complete excluded T in each fold")
            if set(raw[arm])!=set(scored[arm]):raise ValueError("matched complete raw min1 controls required")
            raw_controls[arm].update(raw[arm])
            predictions[arm].update(scored[arm]);histograms[arm].append(own["predicted_span_length_histograms"][arm])
            policies[arm].append({"outer_fold":fold,**own["arms"][arm]["policy"]})
        folds[fold]=own;sources.append(source);gold_hist.append(own["gold_span_length_histograms"])
    evaluated=[r for r in gold if r["pair_id"] in predictions[next(iter(specs))]]
    if not evaluated:raise ValueError("no completed numerical fold; no synthetic replacement score")
    arms=summarize(evaluated,predictions,directory/"metrics")
    # Paired conditional deltas use identical source-component draws, not two
    # unrelated marginal CIs. They exclude retraining/selection uncertainty.
    arrays=np.load(directory/"metrics/seven-counts.npz",allow_pickle=False)
    groups=components(evaluated);draws=np.load(directory/"metrics/bootstrap-weights.npz",allow_pickle=False)["weights"]
    draw_rates={a:rates(draws@np.asarray([arrays[a][g].sum(axis=0) for g in groups])) for a in specs}
    for arm,spec in specs.items():
        point=arms[arm];point["specification"]=spec
        point["eligible_for_final_ensemble"]=spec["eligible_for_final_ensemble"]
        point["contract_qualified_complete_full5fold"]=(set(folds)==set(range(5)) and
            point["contract_point_met"] and spec["eligible_for_final_ensemble"])
        point["above_user_0_372_at_actual_FPR_le_0_40"]=point["SpanF1"]>ADDED_VALUE_F1_FLOOR and point["tokenFPR"]<=.40
        point["added_value_complete_full5fold"]=(set(folds)==set(range(5)) and
            point["above_user_0_372_at_actual_FPR_le_0_40"] and spec["eligible_for_final_ensemble"])
        objective=spec["objective"]
        controls=["lexical_projection_only__"+objective,"lexical_native_only__"+objective]
        if spec["source"]=="stack_native_inner_OOF_GBM":controls.append("stack_native_lexical_geometry_no_DL__"+objective)
        point["paired_conditional_delta_vs_same_protocol_controls"]={}
        for control in controls:
            delta=draw_rates[arm]-draw_rates[control]
            point["paired_conditional_delta_vs_same_protocol_controls"][control]={
                "SpanF1_point":point["SpanF1"]-arms[control]["SpanF1"],
                "tokenFPR_point":point["tokenFPR"]-arms[control]["tokenFPR"],
                "CI95":dict(zip(("SpanF1","tokenFPR"),np.quantile(delta,[.025,.975],axis=0).T.tolist()))}
    report={"schema":"v7-wave2-OOF-v1","wave":WAVE,"iteration":l.ITERATION,"provenance":provenance(),
        "source_sha256":l.source_inventory(),"recipe":l.RECIPE,"gold_source":gold_info,"gold_contract":l.GOLD_CONTRACT,
        "synthetic_initialization":initialization,"new_synthetic_pretrain_updates_in_this_lane":0,
        "shared_pretrain_updates":5004,"shared_pretrain_unique_pairs":20016,"shared_pretrain_presentations":40032,
        "shared_complete_synthetic_epochs":2,"complete_five_fold_OOF":set(folds)==set(range(5)),
        "completed_outer_folds":sorted(folds),"OOF_pairs":len(evaluated),"OOF_spans":sum(len(r["spans"]) for r in evaluated),
        "scope":"FULL5-FOLD" if len(folds)==5 else "PARTIAL_NOT_FULL5FOLD","input_journal_sha256":copy_provenance(directory),
        "fold_actual_counts":[{"outer_fold":i,"roles":f["role_counts"],"refit":f["refit_actual_counts"],"inner":f["inner_actual_counts"]} for i,f in folds.items()],
        "real_encoder_nodes":4*len(folds),"real_lexical_IDF_nodes":4*len(folds),"real_meta_nodes":3*len(folds),
        "arms":arms,"arm_categories":["stacking","blend-grid","lexical-only","DL-diagnostic","lexical-only-meta-ablation","short-error-control"],
        "main_breakthrough_candidate":"honest A-inner-OOF stacking, lexical mandatory",
        "fragmentation_diagnostics":{a:fragmentation_diagnostic(evaluated,predictions[a],raw_controls[a]) for a in specs},
        "decoder_style_by_outer_fold":[{"outer_fold":i,"token":f["decoder_A_style_fit"],"native":f["native_decoder_A_style_fit"]} for i,f in folds.items()],
        "conditional_next_wave_target_if_goldstyle_merge_jump":.45,
        "GBM_historical_reference":historical_reference(),"policies_by_outer_fold":policies,
        "predicted_span_length_histograms":{a:add_histograms(h) for a,h in histograms.items()},
        "gold_span_length_histograms":add_histograms(gold_hist),"raw_fold_artifacts":sources,
        "same_protocol_lexical_controls_do_not_replace_historical_anchor":True,
        "CI_scope":"source-component conditional on fitted nodes/policies; NOT full retraining/selection uncertainty",
        "outer_labels_used_for_fit_or_policy":False,"development_comparison_not_new_independent_test":True,
        "VAL_or_held_opened":False,"runtime_promoted":False,"all_pass":True,
        "PASS_means":"measurement integrity including weak/partial outcomes; NOT quality acceptance"}
    write_json(directory/"OOF-predictions.json",predictions)
    write_json(directory/"OOF-raw-short-error-controls.json",raw_controls)
    write_json(directory/"row-order.json",{"pair_ids":[r["pair_id"] for r in evaluated],"source_components":groups})
    write_json(directory/"result.json",report)
    render_rows(report,directory/"RESULTS.md")
    l.public(report,"wave2-"+l.ITERATION+"-OOF")
    return report


def render_rows(report,path):
    ref=report["GBM_historical_reference"]
    lines=["# V7 wave2 — "+report["iteration"],"",f"**{report['scope']}**: {report['OOF_pairs']}pairs / {report['OOF_spans']}spans; folds {report['completed_outer_folds']}.","",
        "Main candidate: honest A-inner-OOF STACKING, lexical input mandatory. Blend-grid and lexical-only are separate controls.",
        "Historical GBM uses a different procedure, NOT a paired test. Unrestricted maxSpanF1 never waives .50/.40. Added-value >.372 at actual FPR<=.40; conditional next-wave goal .45+.","",
        "| Arm | Category | SpanF1 | tokenFPR | Span TP/FP/FN | Token TP/FP/FN/TN |",
        "|---|---|---:|---:|---|---|",
        f"| historical stack_gbm | **GBM-anchor** | {ref['SpanF1']:.6f} | {ref['tokenFPR']:.6f} | "+"/".join(map(str,ref["span_TP_FP_FN"]))+" | "+"/".join(map(str,ref["token_TP_FP_FN_TN"]))+" |"]
    priority={"stacking":0,"blend-grid":1,"lexical-only":2,"lexical-only-meta-ablation":3,"short-error-control":4,"DL-diagnostic":5}
    ordered=sorted(report["arms"],key=lambda a:(priority[report["arms"][a]["specification"]["category"]],a))
    for arm in ordered:
        point=report["arms"][arm];span,token=point["metrics"]["span_level"],point["metrics"]["token_level"]
        counts="/".join(str(span[k]) for k in ("tp","fp","fn"));tokens="/".join(str(token[k]) for k in ("tp","fp","fn","tn"))
        lines.append(f"| {arm} | {point['specification']['category']} | {point['SpanF1']:.6f} | {point['tokenFPR']:.6f} | {counts} | {tokens} |")
    lines += ["","## Fragmentation — measured, not assumed","",
        "Word-touch lengths below are NOT BPE counts. The raw min1 control has its OWN C-selected threshold, same score source/objective.",
        "Fewer1–2word FP alone is not a win: F1/FPR and genuine-short-gold recall remain adjacent in JSON. An empty decoder is not credited as successful style adaptation.","",
        "| Arm | selected p50/p90/p95 words | raw min1 p50/p90/p95 | T-gold p50/p90/p95 (diagnosis only) | FP1–2 selected/raw | ΔSpanF1 / ΔtokenFPR |",
        "|---|---|---|---|---|---|"]
    def q(summary):return "/".join("—" if summary["quantiles"][key] is None else f"{summary['quantiles'][key]:.1f}" for key in ("p50","p90","p95"))
    for arm in ordered:
        d=report["fragmentation_diagnostics"][arm]
        selected=d["selected"]["all"]["word_tokens_touched"];raw=d["raw_min1_C_selected_control"]["all"]["word_tokens_touched"]
        gold=d["gold_for_post_selection_diagnosis_only"]["all"]["word_tokens_touched"]
        lines.append(f"| {arm} | {q(selected)} | {q(raw)} | {q(gold)} | {d['short_FP_count_selected']}/{d['short_FP_count_raw_control']} | {d['SpanF1_delta_selected_minus_raw']:+.6f} / {d['tokenFPR_delta_selected_minus_raw']:+.6f} |")
    lines += ["","A-local generator acceptance includes exact integer length-histogram quotas and exact assigned donor lengths, not a cap. Every inner base uses only its own inner-A.",
        "If the domain gap remains, the next permitted lever is more gold-span adaptation/epochs and hand-tuned own-A synthetic length matching, NOT an architecture change.",
        "Raw matrices, all C grids, min1 controls, A-inner emissions, heads, memberships, journals and paired conditional deltas stay in CI. No T-derived policy, VAL/held or runtime promotion."]
    Path(path).write_text("\n".join(lines)+"\n",encoding="utf-8")
    summary=os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with Path(summary).open("a",encoding="utf-8") as handle:handle.write("\n".join(lines)+"\n")


def wave_report():
    directory=OUT/"wave-report";directory.mkdir(parents=True,exist_ok=False)
    available=available_artifacts()
    if available["total_count"]>100:raise ValueError("whole wave2 artifact inventory required")
    names={a["name"] for a in available["artifacts"]};reports=[]
    for profile in PROFILES:
        name=f"v7-wave2-{profile}-OOF"
        if name not in names:continue
        own_dir=OUT/"profile-reports"/profile;download(name,own_dir)
        path=own_dir/"result.json"
        if not path.is_file():continue
        report=l.read(path);same_run_report(report)
        if (report["schema"]!="v7-wave2-OOF-v1" or report["iteration"]!=profile
                or (not fill_missing() and report["source_sha256"]!=l.source_inventory()) or report["recipe"]!=recipe_for(profile)):
            raise ValueError("one unchanged same-source OOF report per fixed profile")
        reports.append(report);render_rows(report,directory/(profile+".md"))
    if not reports:raise ValueError("no completed OOF collector; no wave-quality score exists")
    initializers={r["synthetic_initialization"]["receipt_sha256"] for r in reports}
    if len(initializers)!=1:raise ValueError("one common initializer across ALL profiles, not8duplicated fits")
    full_candidates=[{"profile":r["iteration"],"arm":a,"SpanF1":p["SpanF1"],"tokenFPR":p["tokenFPR"],
        "span_counts":p["metrics"]["span_level"],"token_counts":p["metrics"]["token_level"]}
        for r in reports if r["complete_five_fold_OOF"] for a,p in r["arms"].items()
        if p["eligible_for_final_ensemble"] and p["tokenFPR"]<=.40]
    best=max(full_candidates,key=lambda p:(p["SpanF1"],-p["tokenFPR"],p["profile"],p["arm"])) if full_candidates else None
    report={"schema":"v7-wave2-all-profiles-v1","wave":WAVE,"provenance":provenance(),"source_sha256":l.source_inventory(),
        "best_full_wave_eligible_arm_at_actual_FPR_le_0_40":best,
        "best_full_arm_exceeds_user_0_372":best is not None and best["SpanF1"]>.372,
        "conditional_next_wave_goal_if_goldstyle_merge_jump":.45,
        "standing_contract_unchanged":{"SpanF1_min":.50,"tokenFPR_max":.40},
        "next_levers_if_gap_remains":["more gold-span adaptation/epochs","hand-tuned own-A synthetic histogram acceptance"],
        "architecture_change_authorized":False,
        "registered_profiles":list(PROFILES),"available_profile_reports":[r["iteration"] for r in reports],
        "complete_profile_reports":[r["iteration"] for r in reports if r["complete_five_fold_OOF"]],
        "all8profiles_full5fold":len(reports)==8 and all(r["complete_five_fold_OOF"] for r in reports),
        "shared_pretrain_fit_count":1,"shared_pretrain_receipt_sha256":next(iter(initializers)),
        "input_journal_sha256":copy_provenance(directory),
        "summaries":[{"profile":r["iteration"],"scope":r["scope"],"OOF_pairs":r["OOF_pairs"],"OOF_spans":r["OOF_spans"],
                      "arms":r["arms"],"GBM_historical_reference":r["GBM_historical_reference"]} for r in reports],
        "VAL_or_held_opened":False,"runtime_promoted":False,"all_pass":True}
    write_json(directory/"result.json",report);l.public(report,"wave2-all-profiles")
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage",choices=("pretrain-section","style-preflight","gold-fold","collect","wave-report"),required=True)
    parser.add_argument("--section",type=int,choices=range(4));parser.add_argument("--fold",type=int,choices=range(5))
    args=parser.parse_args();activate(os.environ.get("SPANVER_V7_CYCLE",SHARED))
    try:
        admission=ci_scope()
        prerequisites=({"completed_wave1_and_diagnostics_reused":True} if finish_existing() else require_completed_wave1())
        if "separate_source_matched_code_gate" in admission:
            prerequisites["separate_source_matched_code_gate"]=admission["separate_source_matched_code_gate"]
        write_json(OUT/"prerequisites.json",prerequisites)
        if args.stage=="pretrain-section":return pretrain_section(args.section)
        if args.stage=="style-preflight":return style_preflight()
        if args.stage=="gold-fold":return gold_fold(args.fold)
        if args.stage=="collect":return collect()
        return wave_report()
    except BaseException as error:
        # Retain errors/prefixes under the artifact selected by this exact job;
        # never manufacture predictions for a missing numerical fit.
        directory=(OUT/"shared"/f"section-{args.section}" if args.stage=="pretrain-section" else
            OUT/"style-preflight" if args.stage=="style-preflight" else
            OUT/"folds"/l.ITERATION/str(args.fold) if args.stage=="gold-fold" else
            OUT/"OOF"/l.ITERATION if args.stage=="collect" else OUT/"wave-report")
        directory.mkdir(parents=True,exist_ok=True)
        (directory/"failure-traceback.txt").write_text(traceback.format_exc(),encoding="utf-8")
        report={"schema":"v7-wave2-failure-v1","wave":WAVE,"iteration":l.ITERATION,"provenance":provenance(),
            "stage":args.stage,"section":args.section,"fold":args.fold,"error_type":type(error).__name__,
            "safe_trace":__import__("tools.v7_wave2_handoff_diagnostic",fromlist=["safe_trace"]).safe_trace(traceback.format_exc().encode()),
            "quality_result":None,"no_favorable_retry_or_substitute_score":True,"VAL_or_held_opened":False,"all_pass":False}
        copy_provenance(directory);write_json(directory/"failure.json",report)
        try:l.public(report,f"wave2-failure-{args.stage}-{l.ITERATION}-{args.fold}-{args.section}")
        except Exception:pass  # Preserve original failure + raw traceback.
        raise


if __name__=="__main__":main()
