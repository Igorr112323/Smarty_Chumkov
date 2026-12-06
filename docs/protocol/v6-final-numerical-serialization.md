# Input-only JSON roundtrip amendment before stack/freeze

The initial numerical plan SHA
`a3b9864df3f4cba7dd4fffe0fc77128d4870b9fbe02cde2a8b4e209be4591e80`
is preserved byte-for-byte in `data/v6_final_numerical_initial_plan.json`, with
the first69-test SUCCESS receipt/report retained. Its actual no-fit preflight
47652188775 succeeded. Silver47654004154 was already in progress when a
**read-only source-path audit** found a representation bug before any stack,
final freeze, final retrain or new-campaign VAL dispatch. No corpus inference,
quality calculation or tuning was used to diagnose it.

## Defect and exact intended meaning

`multispan.with_units` annotates scored tables with tuple sets of existing
input-only sentence/clause boundaries. JSON correctly persists these as arrays,
but naïvely using the arrays after load makes tuple membership tests false.
The previously registered final freeze reader did not restore those types;
that could suppress split/secondary predictions and make the final OOF policy
search use a different effective decoder from live final VAL scoring.

Silver honest OOF uses in-memory unit sets, so its ongoing fits/evaluation are
unaffected. Stack already reannotates JSON-loaded base tables with the same
frozen helper before scoring. The defective path is final pooled-OOF table
loading at freeze, which has **not run**.

The repair invokes the **same unchanged `multispan.with_units`** on each original
answer immediately after loading its scored OOF table, before any policy search
or final fit. It changes no candidate, probability, input, label, parent source,
model, estimator parameter, fold, filter, policy structure, metric or budget.
It needs only `pair_id` and `model_output`, not reference labels. An authored
two-independent-number-clause regression must demonstrate byte-exact prediction
roundtrip and witness the rejected naïve JSON behavior (two spans becoming one).
Missing/duplicate scored inputs fail closed.

## Registration and reuse, not a study reset

- Closed annotation core, workflow, guide, `.gitignore`, SELECT/QC/replay and
  their source pins are unchanged. None of those jobs is repeated.
- Every original scientific plan field is required equal to the immutable
  parent. A source-AST manifest requires the original Population, ancestry,
  exclusion DAG, estimator, score, silver/stack, calibration, margin, bootstrap,
  final VAL and execution functions to remain exactly unchanged. Only the
  final freeze's JSON-input restoration and its explicit registration/receipt
  compatibility guards are new. No scientific parameter or lever is added.
- Parent preflight and ongoing silver may be reused **only** with their exact
  original source heads, same QC gold-reference SHA/all250 admission and fixed
  budgets/exact refits. No unknown plan, head, old stack/freeze/VAL or changed
  scientific field is grandfathered in.
- A new source-pinned, corpus-free, zero-skip numerical fixture CI must succeed
  before the next affected orchestration stage. The initial69-test result and
  its serialization-coverage gap are retained, not relabelled as a failure or
  silently replaced. Authored test rerun is not a repeated corpus experiment.
- Keep every original model/proof/prediction byte. No preflight or silver fit,
  policy evaluation, bootstrap or closed quality job is repeated to validate
  this input-only correction. Stack still has54new base+12new meta bundles;
  subsequent final retrain/VAL budgets remain one selected configuration.

The continuation authority permits completing the same already authorized
sequence without a new approval round; this technical amendment does not
create a new transport gate, new scientific lever or right to rescue a result.
Failure of a corpus stage still stops, never silently re-dispatches it. Held
stays closed and no new-campaign VAL has been spent at discovery.
