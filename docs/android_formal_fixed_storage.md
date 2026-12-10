# Android formal fixed-data references

`android-formal-fixed-reference/1` extends the exact `current_raw` dependency.
New `android-formal-evidence-delta/3` (and existing delta/1 and delta/2) retains that same fixed/raw edge and replaces
only the expanded formal proof, described in
[formal evidence storage](android_formal_evidence_storage.md). The older version
below keeps its original expanded proof duty.
Only new formal results omit their fixed-data copies. A03a originally retained fixed data in every independent. New A03b1
independents may resolve completed same-Build fixed objects; see
[shared fixed storage](android_fixed_storage.md). Formal still follows its exact
current raw, with no separate discovery or old-result migration.

## Actual consumption and ownership

| Role | Producer | Actual consumers | Former local assumption | Reference resolution | Physical / logical identity | Recovery and cleanup |
| --- | --- | --- | --- | --- | --- | --- |
| `engine/method-structure.tsv.gz` and `.tsv.storage.json` | First-generation helper TSV, then `structure_storage.compress` | Current `history.inherit` / `structure.methods`; fresh independent classification through TSV/gzip codec; selection | Current formal staging `engine/`; historical independent `engine/` | Analyzer passes exact resolved current-independent graph path; historical paths remain their own independent | Completion binds both physical files; bounded codec exhausts gzip/CRC and verifies descriptor logical TSV SHA/size | Entire exact current independent retained; old local/plain graphs retain old duties |
| `engine/class-metadata.tsv` | Independent helper, original class SourceFile/SMAP | Normalize, classification, history `SourceOrigins`; selection | Current formal staging `engine/` | Current history reads resolved independent; historical origins retain exact history directory | Completion physical SHA/size, exact class/source/index/tool owner through canonical inputs | Same whole-independent closure |
| `source-index.json` | Registered bundle frozen by independent | Classification bindings, history correspondence/origins, full Build sources, formal MR fallback; selection | Formal local index in report reader and copied bundle | Analyzer constructs current frozen bundle from resolved independent; report reader uses resolved independent index | Completion physical SHA/size; source/root/module and each snapshot digest preserved | Missing current dependency rejects report, including materialized details |
| `class-index.json` | Registered bundle frozen by independent | Origins, class/probe correspondence and source mapping; selection | Copied current formal bundle | Same exact frozen bundle, no latest lookup | Completion SHA/size and canonical input Build/manifest/tool identity | Same whole-independent closure |
| `build-chain.json` | Registered bundle frozen by independent | Analyzer exclusions and compiler-chain inventory; selection | Formal local copy / registered bundle | Same exact frozen bundle | Completion SHA/size and exact original Build binding | Same whole-independent closure |
| `source-snapshots/<sha256>` | `history.publish_snapshots`, exact bundle bytes | Origins, correspondence and full-source materialization; selection | Formal copied snapshots | Current frozen bundle populated only from exact resolved digest paths | Completion SHA/size; descriptor SHA must equal source digest; exact inventory from source index | Same whole-independent closure; no arbitrary path accepted |

Historical `history.inherit` entries already name exact independently verified
Build/input/completion identities resolve directly to independent results.
Formal results declaring the [Build source projection](android_build_source_projection.md)
use these exact fixed snapshots and frozen formal evidence to generate full-source
detail. Earlier results retain their local materialized details. Both expose
text, coordinates, all states/reasons, raw contributors and historical decisions.
MR still distinguishes raw complete hits from formal inherited hits.

## Immutable contract and reader boundary

The existing `current_raw` carries Build, canonical independent input SHA,
physical completion SHA/size and entire raw export SHA/size. Cycle is in the
canonical inputs and trusted directory namespace. That physically bound
completion already declares every fixed role's physical descriptor: the new
formal format defines the allowed roles above without repeating thousands of
descriptors in formal inputs. Only this exact independent is eligible, including
actual Runs, helper/JDK, manifest/Git and policy identities. No path field, latest
pointer, same-name fallback or cross-Build borrowing exists.

`storage/android_formal_contract.py` owns role selection and validation. New
formal local outputs must include classification, commands, summary, inputs,
formal decisions, diff and retained merged exec under the consumed policy.
Fixed roles and canonical raw are forbidden as local output declarations.
Unknown added independent outputs retain their existing copy duties.

Writers/recovery/offline cleanup fully validate the independent output tree.
Direct report/file reads and cold MR snapshots validate their entire local
completion plus exact external completion/inputs/raw, every fixed role, snapshot
inventory and logical graph. Schema-2 discovery uses
`CoverageReportStore.get_mr_report_reference` to validate local completion/input
identity and output duties without reading the fixed-reference external tree.
It is only a cache input reference, not a validated report or deletion proof.
The existing per-input Future and two cold projection slots own
`get_mr_report_snapshot`, including the full external validation. Warm MR refreshes
reuse their issued immutable snapshot without repeating the graph scan; a cold
input, eviction or timed projection retry validates again. Direct report/file
and schema-1 reads never use this deferral. Legacy raw-reference/local formats
keep their existing validation duties. There is no separate validation cache or
new process-global state. External physical or logical damage rejects a new
validated read, rather than publishing normal unknown rows. Already issued warm
MR contents remain frozen under the existing snapshot rules. Unavailable
online candidate discovery can still use formal fallback if this physical
dependency is intact; losing its bound independent cannot.

Recovery removes only `formal_format` and `current_raw`, then sets
`independent=True`, `historical_evidence=[]`. No new formal-only field is needed.
Independent format, structure and consumed-intermediate policies remain in the
derived identity. Reference identities are never recursively hashed into their
own independent identity. Ordinary metadata bounds remain; whole canonical raw
keeps the independent reader's capacity above 128 MiB.

Legacy formal without format remains local. `android-formal-raw-reference/1`
continues to verify local fixed copies plus external raw; fixed-data damage in
that independent alone does not revoke its valid local copies. Full/raw
independent, plain/gzip graphs and old/new consumed policies remain readable by
their own contracts. No published completion is edited or unlinked.

## Durability, dependency protection and operation

Independent publication/replay verifies and fsyncs complete files/directories
before formal references them. Formal rechecks the dependency before publishing
and before orchestration completion/recovery. Private staging, complete output
validation, file/directory fsync, atomic rename, ancestor fsync and retained
failure diagnostics remain. The worker/runtime lease owns publication; all new
state is invocation-local. Failed new attempts preserve old successes.

Offline A07 follows the existing exact current-raw edge, now protecting all fixed
roles by retaining their whole independent. Every surviving formal, previous
success, Cycle-only recovery, historical source and declared failed attempt
retains its dependencies. Broken/unknown closure blocks deletion. Nonempty
same-policy duplicate selection and offline apply still require original-input
binding and complete candidate/keeper trees; keeper drift after isolation aborts
and retains quarantine. Online cache/Future reuse never authorizes deletion.

For separately authorized rollout, record deployed source/helper, current/previous
success and their dependencies; validate retained inputs in isolation; prepare
an operator-controlled stopped-writer checkpoint if needed; deploy reader/writer
together and publish fresh immutable identities. Verify full source/MR evidence,
both formal formats and exact recovery closure. No helper/SDK rebuild or DB
migration is needed. Preserve originals and old results. No restart, upload,
pointer switch or production deletion is implied by this document.

For rollback, prefer a compatibility source build using
`android-formal-raw-reference/1` as the producer and restoring its fixed-copy
loop/current history paths, while retaining both readers and cleanup recognition.
The changed source identity publishes fresh results. Verify in isolation before
deployment. Older servers cannot consume fixed-reference formal directly; do
not switch to one without a compatible reader or validated regeneration from
retained originals. Never add fixed files to an already published new formal or
rewrite completion/history identities. Exact old restoration needs exact backup
bytes; recomputation may yield new completion time/SHA. Preserve later inputs.

A03a savings concern formal copies only. A03b1 separately eliminates repeated
independent fixed persistence; its identity and accounting are documented above. Include all completion/input/command/index/log overhead in
matched measurements against the immediately preceding producer; do not recount
gzip, raw/Java reuse, independent duty reduction or XML/TSV trimming. References
retain dependencies and do not free old production bytes. Direct formal report
verification and cold MR snapshots decompress the bound external graph for logical
validation, adding read CPU/I/O even when source details are materialized. Warm MR
refreshes do not repeat this work outside their existing snapshot owner. Temporary
helper peaks can remain; stable performance and real power-loss/disk-full acceptance are
separate gates.

A03b2 additionally permits an independent to consume the exact prevalidated,
re-fsynced fixed-object graph without helper extraction or staged compression.
Fresh XML/raw classification and every other generated fixed role keep their
duties; the external graph remains completion-bound and fully codec-validated.
Independent/formal contracts, historical/source/MR facts, selection provenance
and offline whole-dependency reproof are unchanged. Old publications are never
rewritten. Paired helper source/install deployment is required; see
[fixed storage](android_fixed_storage.md).
