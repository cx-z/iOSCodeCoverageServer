# Android consumed helper intermediates

The installed helper creates the following intermediates in invocation-private
staging. Published results remain immutable.

| Intermediate | Necessary facts | Last actual consumer | Frozen outputs | Publication boundary | Replay / recovery |
| --- | --- | --- | --- | --- | --- |
| `engine/method-lines.tsv` | All mapped instruction counters, class/method contributors, original coordinates, class SHA/ID and SMAP binding | `lines.normalize`, called by independent `_analyze` | Entire canonical `line-evidence.json`; source/class/chain indexes, class metadata and exact source snapshots retain ownership | After normalization, classification, all frozen outputs and graph encoding finish and staging is fsynced; before completion construction and atomic publication | Completed independent reads frozen raw; formal references its full export SHA. New Run regenerates from retained class/source/exec |
| `engine/jacoco.xml` | Real per-method instruction-counter inventory, including zero-counter / missing-line-table vetoes | `source_classification.classify`, streaming to XML EOF, together with original method structure and class metadata | `source-classification.json` freezes source/root/module/SHA, coordinates and reasons; raw measured rows take precedence. Method graph, metadata and indexes retain compiler facts | Same boundary, after classification and its source binding have succeeded | History consumes raw, graph, metadata, indexes and frozen sources. Formal copies classification; fixed-reference formal resolves fixed data through its exact independent; completed replay does not need XML |
| `engine/merged.exec` | Exact serialized same-Build JaCoCo session/probe union, useful for helper diagnosis | The helper uses the in-memory union for coverage. The serialized file was verified as a completion member and copied into formal | Independent `commands.json` records its size and SHA-256 for exact diagnostic reconstruction | After raw/classification sync, fixed dependency validation and command record fsync, remove the invocation's file before building its completion | Replay and recovery use verified completions. A later Run revalidates and ORs all original same-Build execs, with no persisted exec baseline |

The frozen classification is a decision result, not an XML mirror. The raw is the
existing complete counter/contributor contract, not a second TSV copy. Unmapped,
excluded or ambiguous origins retain the existing conservative rules. Formal
history decisions remain separate from MR raw-complete hits.

## Policy identity and compatibility

New successful independent and formal outputs use
`intermediate_storage: android-consumed-intermediates/2` and omit all three paths.
A06a's `android-consumed-intermediates/1` requires `engine/merged.exec` and forbids
XML and TSV. These policies coexist with the independent raw, formal and graph
formats. The engine source inventory binds the implementation. Readers reject
unknown policies. Selection and A07 compare the non-Run identity including this
policy, so substitution requires agreement.

Absent policy retains the old completion's exact declared output set and physical
SHA/size verification, including XML/TSV when declared. No missing old output is
excused by the new policy. Formal current-raw derivation preserves this field
while stripping only formal-only reference fields; recovery and offline cleanup
therefore protect the exact independent input/completion/export dependency.

## Durability and operational boundary

Missing or malformed helper inputs fail during consumption. The publisher
fsyncs the retained files and directories, constructs completion, atomically
renames, and fsyncs ancestry. Early helper, normalization and fixed-publication
failures preserve whatever merged file the helper produced. If publication fails
after merged pruning, the staged command receipt is already durable. A failure
after rename uses verified completed trees. Exact replay allocates no Android
staging, and an empty invocation directory can be removed on normal unwind.
The shared orchestrator creates its own workspace after Android dispatch for
LLVM analysis, or lazily to preserve a bounded failure record on error.

Original APK/bundle/class/source and exec, the frozen compiler and coverage facts,
command records and stdout/stderr retain their existing duties. Android originals
remain outside LLVM retained-profile compaction.

### Exact diagnostic reconstruction

Start from the independent completion and its `inputs.json`. Use the actual Run
order and identities recorded there. Verify Build manifest, APK, analysis bundle,
fixed Git source and each original Run's metadata and payload identity. Verify
the original helper install, jars and Java release against the engine identity.
Extract the original class bytes into a fresh private directory and regenerate
the selection from the class index and instrumentation exclusions. Run the
recorded `SameBuildReport` arguments, substituting the private class/output paths
and exact retained Run paths. A graphless reconstruction can use the ordinary
helper mode and regenerate the graph. Compare the resulting file's exact size
and SHA-256 with the independent command receipt in v2, or with the declared
completion output in v1. Normal report, retry and replay paths require no such
diagnostic reconstruction.

### Failed work and logs

Each server-spawned Android analysis writes only its own unpublished work under
`analysis/.staging/android-attempt-<cycle>-<attempt>/attachments`. A completed
result lives at its normal publication path. An empty attempt is removed.
The process owner waits for the entire process group to exit, writes a compact
`failure.json` and moves retained work into the matching `analysis/.failed`
attempt. Startup recovers owned interrupted attempts after it acquires the
runtime lease. The next analysis can begin as soon as the preceding group exits
and its attempt has been archived. An unresolved process group still holds the
existing ownership barrier.

The failure record gives the attempt, time, stage and error. An operator can read
it and its private attachments for 72 hours from the failure timestamp. Expiry
runs in the server without pausing the scheduler or waiting for review. It removes
the attachment tree while keeping the failure record. Afterward, the record still
describes the failure without its original stdout, stderr or partial outputs.

A07 continues to check exact published report, history and recovery references.
It reads current-owner dependency inputs of unexpired managed failures in the
relevant Cycle, including a stopped attempt with a durable failure record that
awaits relocation. If the first record write or sync fails, the parent keeps
the confirmed attempt identity and original failure timestamp in memory for
online maintenance to retry. A07 keeps its unresolved staging barrier until
the record is available. The maintenance thread also retries relocation using
any existing record and its timestamp. Archival and expiry traverse physical
runtime directories with directory descriptors. At the 72-hour boundary their diagnostic holds
expire independently of deletion of the attachments. Moving a stopped attempt
outside active staging lets unrelated candidates proceed. Legacy failures and
staging without a managed owner retain their existing protection for separate
review. A08 owns isolated verification copies and checkpoints.

New structured and background console streams use
`logs/retained/server.log` and `logs/retained/server-console.log`. The file names
point to the current 15-minute UTC buckets. Prior buckets remain readable in
that directory and expire by bucket start with a one-minute margin under the
72-hour cap. Each stream can roll into a fresh fallback bucket independently.
When the stream cannot open any new bucket, maintenance detaches its expired
writer and reports the error to syslog. The structured handler switches its
stream under the handler lock even if the old stream cannot flush. Closing the
old stream releases its descriptor, and the failed flush is reported to
syslog. The elapsed-time clock counters a
backward wall-clock adjustment during the running process. Scheduled maintenance
or the first sweep after a suspension, restart or filesystem recovery retires
overdue buckets and any verified temporary alias links. Time spent while the
process is suspended or stopped can delay physical removal. The shell launcher
preflights the actual buckets before stopping the previous service. Previous
append-only files in `logs/` remain available for separately authorized
disposition.

For a separately authorized rollout, record deployed sources/helper and success
dependencies, validate retained inputs in isolation, deploy reader and writer
together, and publish fresh identities through normal orchestration. Verify both
new results and old mixed-format history, full MR provenance and source details.
Do not delete old outputs. No helper/SDK rebuild or DB migration is required.

For v2 writer rollback, set `INTERMEDIATE_POLICY` to
`android-consumed-intermediates/1` while keeping both readers and cleanup
validation. It publishes fresh identities with the merged file and can still
read v2. Roll back A06a's writer separately if XML and TSV are needed. Budget
regeneration after an engine identity change. A checkpoint restore must
preserve later inputs and exact published completion and history identities.

The success-size saving applies to future results only. Helper staging still
contains XML/TSV, so temporary peak need not fall. Measure independent, formal
and complete generation separately against the immediately preceding producer;
include input/completion/command overhead, inode-deduplicated allocation and
sampled peaks. Do not count earlier gzip/raw-reuse savings or fixture reclamation.

A03a changes only new formal fixed-data ownership via
`android-formal-fixed-reference/1`; consumed policy and independent duties remain.
See [fixed references](android_formal_fixed_storage.md).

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

The orthogonal `android-raw-classes/1` policy changes only local raw identity representation. Consumption, intermediate pruning and retained merged-exec duties remain unchanged; source/policy/input identities remain real. See [raw storage](android_raw_storage.md).

The orthogonal `android-raw-occurrences/1` contract changes only the four-key per-occurrence physical representation. Consumption, intermediate pruning, merged-exec retention and real policy-source identity remain unchanged. See [raw storage](android_raw_storage.md).
