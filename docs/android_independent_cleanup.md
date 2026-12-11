# Android independent result cleanup

This explicit offline facility does not change automatic LLVM cleanup, original
exec retention, closed-MR policy, failure retention, or formal result retention.
It deletes only whole independent directories. All surviving formal results and
their dependencies are retained, a stronger rule than current/previous success.

## Consumption proof

`storage/android_selection.py` implements `android-independent-selection/1`.
Discovery still enumerates all completed independent results. The report reader
omits only a fully validated **later** duplicate of an earlier retained consumer
in discovery order. Both results must have:

- Equal non-Run inputs: Cycle/Build, manifest/fixed Git, actual engine/helper/JDK
  and source-policy identity, history policy and structure representation.
- An exact actual-Run identity subset, including metadata and payload SHA/size.
- Equal descriptors for every output except invocation records and specified
  reproducible helper intermediates. This includes whole-Build raw counters and
  contributors, classifications, full source details, snapshots, indexes,
  class/probe, SourceFile/SMAP, root/module and method graphs. Unknown added
  outputs must match too. Missing classification contracts remain consumers.
- Equal frozen summary, plus legacy full diff where that contract requires it,
  after removing only completion time and normalizing each result's own input-reference fields.
- Valid complete output sets and actual physical SHA/size for both trees.
- Classification verified against each result's resolved source index with the
  reader's `verified_lines(..., allow_legacy=True)`: source SHA and module binding
  must match even when both sidecars have identical rebound physical descriptors.
  Legacy v1 exclusions remain ignored. Discovery does not parse this sidecar;
  candidate/keeper validation owns this check, without an online deletion proof.

Keeping the earlier reference preserves the existing projector's first complete
hit, including full input/export SHA, for arbitrary future MR heads. Monotonic
coverage improvements, equal totals, dates, more Runs and gzip existence are not
this version's proof. Different algorithms or legacy/gzip representations do not
substitute for one another. There is no persisted selection or dedicated selection
cache. Invalid replacement evidence keeps the original reference discoverable and
existing formal fallback remains available. Issued snapshots retain complete
frozen contents.

## Online view reuse

`get_mr_evidence_references` discovers all completion-bound candidates without
running full selection. Their complete ordered list, including omitted duplicates,
enters the `mr-lines/21` presentation input identity. `get_mr_evidence` selects and
loads inside the resolver's existing per-input Future and two cold-computation
slots. A successful eight-entry presentation-cache hit therefore skips selection
hashes; concurrent requests join the same proof/projection. Eviction discards this
reuse. No new cache, lock, reference pointer or persisted record is introduced.

New/changed/removed completion references trigger a new input key. Issued IDs
bind both the input key and the snapshot contents, so removing a redundant
reference changes the issued ID even when the projected contents stay equal.
A transient selection failure keeps evidence and sets an internal retry flag
even when all subsequent loads succeed. The existing 15-second degraded-view
retry recomputes the proof. Issued IDs retain their old details, and different
recovered snapshot contents get a new ID. A declared legacy contract lacking a
required sidecar remains incomparable and continues to supply evidence without
expiring a healthy view.

Warm discovery still reads/hashes completion markers and the existing resolver
still verifies formal-report/version identities. It does not continuously hash
output bodies of an already validated frozen view. Out-of-contract in-place disk
damage is detected when a cold computation, changed input or eviction next requires
loading/proof. It cannot rewrite an issued snapshot. This preserves the existing
immutable-view cache contract; it does not promise instantaneous disk monitoring.
Cold proofs still hash both prospective duplicates, and the selected result is
then independently validated by the loader. This change only removes repeated
proof scans from warm/concurrent requests.

Offline planning/apply calls stateless selection directly and independently
revalidates original inputs and exact candidate/keeper trees. Online view reuse
can never authorize deletion.

## Dependency protection and plan

`lifecycle/android_independent_cleanup.py` implements
`android-independent-cleanup/1`, plan schema 1. It reuses the read-only lifecycle
snapshot/tree collector, `RuntimeProcessLock` and `SecureRuntimeDeletion`. It is
not called by startup, periodic or online cleanup. Stopping the service drains
HTTP readers and in-memory presentations; the runtime lease excludes production
analysis and diagnostic writers.

All formal completions and orchestration references are verified. Their current
independent equivalents and every historical input/completion SHA are protected,
including post-publication recovery results. Declared historical sources of
failed attempts are retained. Independent proofs must have no history themselves,
so this closure terminates at validated same-Build raw results. Unknown dependency
shapes retain the Cycle. No formal/failed/staging directory is a candidate.
Queued/running state, pending Builds/Runs, incomplete independent results,
unresolved references or recovery pointers, and any nonempty staging block
deletion. The staging barrier is global; it never retires orphan staging.

Candidates and keepers are rebound to SQLite Build/Run ownership, manifest and
original APK/bundle/exec/metadata/upload identities. Originals are verified and
retained. Plans bind exact runtime-relative paths, complete directory/file sets,
and every physical file SHA/size, including completion. Keeper trees are bound
separately. Plans also bind the lifecycle snapshot digest and protected completion
markers, and list retention/comparison reasons and missing contract fields.
They contain private runtime identities and must stay outside Git.

Completion SHA is the physical `complete.json` SHA. Raw evidence SHA covers the
entire `line-evidence.json`. Neither is a gzip logical graph SHA or physical gzip
descriptor. Existing published proofs and inputs are never rewritten.

## Operator sequence and recovery

Create a private, previously absent plan from the configured server directory:

```sh
python3 cleanup_runtime_data.py --android-independent --plan /private/tmp/reviewed-android-plan.json
```

Dry-run changes no runtime state and may run online. It is a point-in-time
observation, not a stable live snapshot or deletion authorization. The CLI writes
a mode-0600 temporary file, fsyncs it, atomically links it without replacing an
existing plan, and fsyncs the parent. Missing/corrupt/truncated plans cannot
authorize apply. Interrupted audit temporary files authorize nothing.

After reviewing a **nonempty** list and obtaining explicit authorization:

1. Stop writers/service and drain readers. Save a consistent operator-owned
   DB/config/input checkpoint and an external exact candidate backup if byte-exact
   restoration is required. Account for backup space separately.
2. Recreate/compare the stopped-writer dry-run. Any changed state, dependency,
   candidate, keeper or identity invalidates the old plan; review the new plan.
3. Run the explicit command:

   ```sh
   python3 cleanup_runtime_data.py --android-independent --plan /private/tmp/reviewed-android-plan.json --apply
   ```

4. Apply locks before replanning, requires exact plan equality, preflights all
   candidate/keeper trees, then rechecks SQLite. For each candidate,
   `SecureRuntimeDeletion.delete_tree(..., retained_tree=...)` first isolates it,
   rechecks its required keeper through no-follow traversal, and verifies the
   isolated candidate immediately before removal. Keeper or candidate drift,
   missing bytes or symlinks abort with the candidate intact in quarantine;
   a pre-isolation keeper check cannot authorize deletion. Nonempty quarantine
   remains for inspection and must not be blindly removed. Runtime writer
   exclusion is held throughout these checks and removal.
5. Verify current/previous reports, complete source details and MR provenance,
   restart, and check health. Replanning omits already deleted directories.

Restore interrupted quarantine names only under the lock after checking the full
tree and an absent original destination. Completed deletion requires exact backup
bytes for old-completion restoration. Retained class/source/exec support fresh
analysis with a new identity, not byte-exact restoration of an old completion.
Never overwrite later Runs or DB state. Source rollback can disable this selector
and CLI without migration; deleted old-reference restoration requires its backup.

Zero candidates need no stop/apply. Record zero release. Logical bytes,
inode-deduplicated `st_blocks` and volume-free observations are distinct; do not
infer APFS-exclusive release. Keep fixture cleanup separate from real savings and
state missing real helper replay, future-head, UI or deployment verification.

## Raw-only independent contract

New `android-independent-raw/1` pairs require retained raw/classification/index/metadata/graph/snapshot duties, without full-source, formal-line or diff presentation outputs. Whole-Build facts and summaries must still match. Legacy full output pairs retain their original comparison; full/raw and different policies cannot replace each other. Current recovery derivation preserves `inputs.independent_format`, including its absence for legacy. A missing new duty is a retryable proof failure. Details: [independent storage](android_independent_storage.md).

## Formal raw-reference closure

`android-formal-raw-reference/1` binds current raw explicitly by Build, input SHA,
physical completion descriptor and complete export descriptor. Cleanup derives
expected independent inputs by removing formal-only `formal_format`/`current_raw`
and setting independent/history duties, then fully verifies the exact referenced
result. Never hash the reference into its own input identity. Every surviving
formal, Cycle-only recovery and failed attempt protects its current raw; history
refs retain their original identities. A broken or absent explicit dependency
blocks the Cycle rather than falling through to a different equal consumer.
Legacy formal current derivation preserves the producer format as before.

A formal-referenced keeper may replace an otherwise unreferenced later duplicate;
being a keeper does not make the keeper deletable. Nonempty plans, original-input
binding, offline reproof and post-isolation keeper verification remain required.
Report-only raw verification is not a full offline proof or deletion authority.


## Consumed-intermediate policy

`inputs.intermediate_storage: android-consumed-intermediates/1` omits only
method-lines/XML from new successful independent/formal outputs. Shared contracts
require retained merged exec and reject unknown policies or intermediate mirrors.
Full non-Run identity comparison keeps old/new trim policies incomparable, while
same-policy nonempty exact-fact selection and offline deletion remain supported.
Current-raw recovery preserves the policy; every surviving formal/history/failed
attempt still protects its exact completion/input/export. Absent policy continues
full physical verification of its own declared XML/TSV. No old directory is edited
and online caches remain unusable as offline deletion authority. See
[consumption boundary](android_consumed_intermediates.md).

## Formal fixed-reference closure

`android-formal-fixed-reference/1` extends that same exact current-raw edge to
graph/descriptor, metadata, indexes and frozen snapshots. No new cleanup namespace
or identity stripping field exists. Full offline resolution validates physical
fixed roles and logical graph, and protects the whole independent for every
surviving formal/history/recovery/failed attempt. A missing bound dependency blocks
the Cycle; it cannot use an equal candidate or online cache. Nonempty isolated
apply and post-isolation keeper validation remain required. See
[fixed-data contract](android_formal_fixed_storage.md).

A03b1 adds explicit independent same-Build fixed references without changing this
contract’s graph/intermediate/raw/provenance rules. Fixed object dependency trees
are validated and retained through offline apply, including after candidate
isolation; no orphan-object collection or legacy migration is enabled. See
[shared fixed storage](android_fixed_storage.md).

A03b2 additionally permits an independent to consume the exact prevalidated,
re-fsynced fixed-object graph without helper extraction or staged compression.
Fresh XML/raw classification and every other generated fixed role keep their
duties; the external graph remains completion-bound and fully codec-validated.
Independent/formal contracts, historical/source/MR facts, selection provenance
and offline whole-dependency reproof are unchanged. Old publications are never
rewritten. Paired helper source/install deployment is required; see
[fixed storage](android_fixed_storage.md).

New [raw contributor tables](android_raw_storage.md) keep the same cleanup closure and physical descriptor comparison. Non-Run policy mismatch remains incomparable. Complete selection validation proves every new raw index, identity, coordinate and logical field independently of any online view; candidate isolation and keeper/fixed rechecks remain unchanged.

Candidate/keeper proof must also check raw bytes against an absent storage policy.
A compact wrapper without `raw_storage` is unproven even when its entire physical
SHA/size matches completion; it cannot authorize omission or offline deletion.
Complete selection validation uses the raw codec for both declared and absent
policies. Legacy expanded semantic duties and undecoded discovery stay unchanged.

The same absent/mismatched-policy rejection applies to both `android-raw-contributors/1` and `android-raw-sources/1`. Rebinding complete physical SHA/size does not authorize a reader-incompatible candidate or keeper. Normal legacy and correctly declared compact replacement pairs retain nonempty apply support.

Absent raw policy requires the original string source_root_id/path and integer line on every legacy row, independently of any format/table/reference marker. Full reader and candidate/keeper validation share this boundary; removing the reference itself cannot bypass it. Other legacy facts and extensions, including source_index on a row with complete coordinates, remain unchanged. Discovery stays undecoded.

The same policy/bytes and absent-marker coordinate boundary applies to `android-raw-classes/1`. Offline candidate and keeper proof validates every class-table role/index/use/order and the complete restored raw proof independently of online state. Full physical rebinding does not authorize malformed data; existing closure, stale-plan rejection and post-isolation keeper/fixed checks remain. See [raw storage](android_raw_storage.md).

The `android-raw-occurrences/1` policy requires strict four-element occurrences and full typed logical restoration for both candidate and keeper. Missing/mismatched policy or removed markers cannot bypass original complete-coordinate gates after physical rebinding. Offline closure, stale-plan rejection and post-isolation keeper/fixed reproof remain independent of online state. See [raw storage](android_raw_storage.md).
