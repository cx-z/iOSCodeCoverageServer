# Android same-Build fixed-data storage

A03b1 shares completed fixed bytes between independent Run-sets. A03b2 also
skips method-structure extraction and compression on an exact completed-object
hit. Necessary same-Build Java validation/OR/coverage still runs once per new
independent; formal and completed replay add no Java. No published
legacy result is migrated. Formal still names its exact current independent.

## Consumption proof and sharing boundary

| Role | Fixed inputs | Producer | Consumers | Former local assumption / new entry | Physical / logical identity | Recovery / cleanup |
| --- | --- | --- | --- | --- | --- | --- |
| `engine/method-structure.tsv.gz`, `.tsv.storage.json` | Original class bytes, exact selected classes, helper/ASM/graph/codec policy | SameBuildReport → MethodStructure → compress | history / structure decoder; fresh classification via streaming codec; selection | independent engine siblings → resolved fixed directory | Object completion binds both physical files; descriptor binds logical TSV SHA/size, EOF/CRC | Independent reference binds exact object completion; retain object independently of removable Run-set |
| `engine/class-metadata.tsv` | All original class bytes and helper identity; SourceFile/SMAP | SameBuildReport class inventory before exec processing | normalize, classification, SourceOrigins, selection | independent engine sibling → resolved fixed directory | Physical SHA/size plus exact class/source/manifest/tool owner | Same closure |
| `source-index.json` | Validated immutable bundle/source inventory | Analyzer freezes bundle JSON | correspondence, origins, full source details, MR source bindings, selection | independent sibling → resolved fixed directory | Physical SHA/size, root/module/path/source digest | Same closure |
| `class-index.json` | Validated class inventory / source mappings | Analyzer freezes bundle JSON | origins, probe/class correspondence, selection | independent sibling → resolved fixed directory | Physical SHA/size; manifest binds bundle, original classes and mapping | Same closure |
| `build-chain.json` | Immutable compiler/instrumentation chain and exclusions | Analyzer freezes bundle JSON | selection, analyzer exclusions / class selection | independent sibling → resolved fixed directory | Physical SHA/size, Build/manifest/tool identity | Same closure |
| `source-snapshots/<sha256>` | Exact bundle source bytes | publish_snapshots | origins, correspondence, full-source materialization, selection | independent digest path → resolved fixed directory | Completion SHA/size; digest name equals bytes, exact source-index inventory | Same closure |

SameBuildReport passes only original class bytes into MethodStructure. Its metadata
loop reads all class attributes before exec counters; graph selection derives only
from class source status and build-chain exclusions. XML/method-lines consume Run
counters and are not shared. Classification, canonical raw, merged exec, summaries,
commands and diagnostics remain local to each independent. Formal history, diff,
classification, merged exec and all materialized source details retain their duties.

## Versioned identity and resolution

New independent inputs keep `independent_format: android-independent-raw/1` and
add `fixed_storage: android-independent-fixed-reference/1`. Their local completion
requires `fixed-reference.json` instead of fixed roles, and forbids fixed mirrors.
Absent policy means the original local contract, including every declared output;
missing local bytes cannot be interpreted as an implicit reference.

`storage/android_fixed_contract.py` owns the exact role set and resolution.
`analysis/android/fixed_storage.py` owns publication from private staging. The
object lives under `analysis/android-fixed/<cycle>/<build>/<fixed-input-sha>`.
Its canonical `inputs.json` includes **every** independent producer field except
`runs`, `independent` and `historical_evidence`. Thus it binds Cycle/Build, the
manifest SHA (transitively the validated bundle/class/source/index/exclusion
bytes), fixed Git identities, helper sources/jars/ASM/profile/JDK, all server
producer policy sources, graph/history/storage/intermediate policies and producer
format. The exact selected-class list derives from that bound class inventory,
source status and chain exclusions under the bound analyzer policy. This is a
conservative identity: unrelated producer changes may create a new object, but
cannot silently borrow old bytes. No Build-only or filename/existence reuse exists.

Object `complete.json` binds `fixed_input_sha256` and physical SHA/size of exactly
its inputs and allowed roles. A completed independent's `fixed-reference.json`
contains exactly format, fixed input SHA and physical completion SHA/size. Its own
completion binds that reference file. The reference is an **output**, outside the
independent input hash; object inputs contain no independent/formal/reference SHA.
There is no recursive identity. Snapshot digest names must equal output SHA and
match the exact source-index inventory. The graph retains separate physical
gzip/descriptor and logical TSV identities, including exhaustive EOF/CRC checks.

Formal stays `android-formal-fixed-reference/1` and continues binding exact
`current_raw` Build/input/completion/full-export identities. It neither stores a
second fixed reference nor finds a latest object. `current_inputs` preserves the
fixed policy while stripping only the two existing formal fields. Formal resolver
returns the exact independent directory for raw/classification/local duties and
its resolved fixed directory for graph/index/snapshot duties. History resolves
each exact historical independent likewise; raw-complete MR hits keep their
original full export SHA and input owner. Full-source materialization, coordinates,
text, reasons, four states and history decisions remain unchanged.

Direct report/file, schema 1, publication/recovery, evidence loading and offline
proofs validate external dependencies. MR identity discovery still defers external
reads to the existing Future/two cold slots. Hot/issued views use frozen contents;
they are not continuous disk-health checks. Cold computations, eviction and timed
retry revalidate. There is no new process-global cache or manager.

## Durability, failure and cleanup

Before invoking the helper, `fixed_storage.lookup` derives the exact object key
from fully validated Build/Run/tool inputs, binds its physical completion, and
uses `android_fixed_contract.resolve_object` to verify canonical inputs, exact
complete roles/snapshots, all physical bytes and exhaustive logical graph EOF/CRC.
It re-fsyncs the verified object and ancestry. Only exact namespace absence means
first generation; an existing partial, corrupt, unsafe or wrong-identity object
fails without a Java invocation. No validation exception becomes a cache miss.

On an exact hit the server passes `--skip-method-structure`; the helper omits
only MethodStructure extraction and the TSV output. It still validates every exec
against all originals, applies the same analysis selection, OR-merges and emits
fresh XML/method-lines/metadata/merged exec into private staging. Classification
reads fresh XML/raw/metadata with the exact external graph through
`structure_storage.rows`, exhausting bounded gzip/descriptor validation without
materializing a plaintext file. It never borrows a prior classification.

`externalize(..., external_graph=...)` authorizes omission of the gzip and
descriptor staging roles. When the caller also supplies the current validated
`bundle`, it may omit the three index copies and source snapshots. The publisher
derives the canonical index bytes including the final newline and hashes each
actual snapshot payload. It compares the complete role inventory and every
physical SHA and size with the pinned fixed completion, including the freshly
staged class metadata. Missing roles, mismatched bytes, and unexpected staged
mirrors reject publication. The publisher revalidates the pinned completion and
re-fsyncs the object and ancestry before publishing an independent reference.
Losing a dependency after lookup fails the attempt. The worker/runtime lease
owns these invocation-local values.

On absence, the default helper emits the complete original TSV; fresh
classification finishes before deterministic compression and complete object
publication. Both branches prune only the separately versioned consumed
intermediates after freezing facts. For a new fixed identity,
fixed roles move into private object staging, exact role/source/logical checks
finish, and the existing publisher fsyncs files/completion/directories, atomically
renames and fsyncs destination ancestry. Only then can an independent reference
be published. Full staging against an existing exact object compares every staged
fixed role with the completed object and re-fsyncs the object and ancestry. Equal
input identity with different produced bytes fails.
Dependent files/completion and ancestry use the existing durable publisher.
Completed independent replay also resolves and re-fsyncs its external object.

Missing/damaged/truncated roles, substituted completion, wrong Build/input/tool or
policy, logical descriptor mismatch, extra roles, traversal and symlinks reject.
Failure preserves old success and accepted inputs. An independent failure
retains the available helper command records with its staged files. A crash may leave an unknown
completed orphan or unpublished failure staging; this task never automatically
retires, repairs or adopts an unknown namespace. An exact completed object can be
validated and reused during retry; partial objects cannot. Old results are never
rewritten, migrated or unlinked.

Selection expands fixed references into the complete physical role descriptors
before comparing whole-Build facts. A reference number alone is not a replacement
proof. Existing exact Run inclusion, non-Run policy identity, summary semantics,
source order/provenance and whole raw/classification equality remain mandatory.

Offline A07 keeps every fixed object. It still deletes only proven whole
independent duplicates; it does not implement orphan-object collection. Planning
validates and records exact fixed dependency trees for all discovered independents
and declared failed references; all retained formal/history/current/previous/
recovery edges close through them. Apply preflights these trees and rechecks them
through no-follow descriptors **after candidate isolation**, alongside the keeper,
before deleting the candidate. Drift preserves quarantine. Shared objects cannot
be removed with one independent. Broken closure blocks deletion; online snapshots
never authorize it. Unknown objects and interrupted staging remain retained.

## Rollout, compatibility rollback and measurement

This source change alone authorizes no service restart, upload, pointer switch or
production deletion. Before a separately authorized switch, record deployed source/
helper and current/previous identities, validate retained inputs in isolation and
prepare a consistent operator-owned stopped-writer checkpoint if required. Deploy
reader/writer together; normal analysis creates fresh immutable identities. Verify
raw/full-source/history/MR coordinates and evidence SHA, exact dependency closure
and both old/new formats. A03b2 requires a matching helper rebuild/install, but no SDK/APK rebuild or
database migration.

A03b2 paired rollout must first prepare a separate adjacent `server/` and
`android_sdk/helper/` source layout and a fresh offline `installDist` with the
validated JDK/Gradle and pinned dependencies. `toolchain.verify_helper` compares
installed `engine.json.sources` to the adjacent helper source and its jars to
actual installation bytes. Never update the production source in advance of its
matching installation, disguise source/jar SHA, or edit a manifest to pass. First
verify the prepared pair, preserve the original pair and old successful dependency
closure, then switch only under separate concrete operator authorization with
writers/readers coordinated. Record exact process checkout, java/helper paths and
source/jar/manifest inventories; verify capability and original/default CLI,
first/new Run, formal/replay, complete source/MR and cleanup closure after switching.
A changed real helper/tool identity correctly selects a fresh fixed object; the
first new-tool Run generates it, subsequent compatible Runs reuse it.

For A03b2 rollback, restore the reviewed ab7629cc server/helper-source/installation
pair together, or build a compatibility producer that removes lookup/skip and
always generates/compresses the graph while retaining all fixed/reference readers
and dependency protection. Do not replace just source or just jar/manifest.
Existing A03b2 results use the same fixed/graph contracts and remain readable;
producer identities differ and may regenerate fresh objects from retained inputs.
Before a switch, verify the exact rollback pair and original input replay in
isolation, preserve later accepted Runs and do not rewrite any result/completion.
The former A03b1-to-local rollback is a separate deeper rollback:
remove only the analyzer fixed-policy assignment
and `externalize` call, restore local independent fixed-output validation, and keep
all new fixed readers, current-raw resolution, history and cleanup dependency
recognition. Its changed producer source identity creates fresh local results.
Validate that compatibility build in isolation before deploying. A pre-A03b1 reader
cannot consume these new independent dependencies. Never add local copies to a
published result or rewrite completion/history SHA. Exact restoration requires
exact backup bytes; regeneration may create a different completion. Preserve all
later accepted inputs and referenced objects/checkpoints.

For A03b2 measure only against server ab7629cc and its exact compatible helper;
A03b1 used its own preceding A03a baseline. Include fixed
objects, each independent/formal and entire generations, all contract/input/
completion/reference/command/log overhead, logical bytes and inode-deduplicated
`st_blocks`. The first object adds fixed contract overhead, so small workloads
can grow even while later Runs omit fixed copies. Completed replay must add no
persistent output or Java calls. A03b2 avoids only repeated graph extraction/compression and their private TSV/gzip
copies. Other fixed generation and necessary Java remain. Persistent savings can
be zero or slightly negative; sampled peaks and a single timing do not establish
continuous peaks or stable performance. No old production bytes
are released. Other A03 calculation reuse, A04/A05, object collection/TTL and input
retirement remain future scope; real oversized new input, exhaustive history,
stable repeated performance, continuous peaks and physical power-loss/disk-full
acceptance remain separate gates.


For a single online MR cold snapshot, the resolver may pass an invocation-local
set of exact external graph proofs. All physical hashes and each reference edge
still run on every call; only repeated logical graph exhaustion is reused after
an identical complete physical proof. Publication/replay/history and offline A07
remain stateless. See [cold validation](android_mr_cold_validation.md) for the
identity/TOCTOU table, scope, tests and compatible rollback.

Result-local [raw contributor tables](android_raw_storage.md) add an explicit raw_storage input policy. It remains part of the existing conservative non-Run fixed identity; first new source/policy objects can coexist with old fixed/raw objects. Fixed roles, byte comparison, publication, dependency protection and independent Java duties are unchanged.

`android-raw-sources/1` is another explicit raw policy in the same conservative non-Run fixed identity. Real codec/analyzer source SHAs require new objects; source-table persistence does not change any fixed role or permit borrowing an older source epoch.

The class-table raw policy `android-raw-classes/1` remains part of real non-Run input identity. Its changed inventoried sources can create a first new fixed epoch; the class table supplies no fixed-role ownership or reuse authority. No fixed duty, helper installation, lookup, durability or post-isolation reproof changes. See [raw storage](android_raw_storage.md).

The `android-raw-occurrences/1` policy remains in the conservative non-Run fixed identity. Real analyzer/codec source changes require a fresh first source epoch; no fixed-role, helper/install, lookup, durability or post-isolation proof duty changes. See [raw storage](android_raw_storage.md).

## A03b3 same-Build compressed graph blocks

An exact fixed hit uses A03b2. For a new fixed identity the producer generates
and compresses the full graph under the current Build, selection, toolchain and
policies. On macOS, a sibling completion under the same Cycle/Build supplies a
donor hint if its gzip SHA-256 and size match the freshly generated gzip.
`fixed_graph_clone.py` requests a private copy-on-write inode with
`fclonefileat`. The writer checks the private clone's physical size and
SHA-256 before replacing the freshly generated gzip. A missing, unsafe, or
different donor is skipped. If none qualifies or cloning is unsupported, the
fresh gzip is selected. Before publication, the writer exhausts the selected
graph against the fresh physical gzip and descriptor identities, logical size
and SHA-256, and gzip EOF/CRC. Invalid fresh evidence and unexpected
filesystem failures still abort publication.

The independent worker records `fixed_graph_clone` in its JaCoCo
`commands.json` record. It records the outcome and number of rejected matching
candidates. A failed worker retains available command evidence in its failure
staging. These are internal diagnostics.

Each completion binds the fixed-role path, size and SHA-256. The filesystem
supplies an independent inode per object. Readers and A07 verify the local
role. Removing either owner leaves the other
owner's bytes readable. The Python producer source revision participates in
the existing toolchain identity. Pre-A03b3 readers accept these objects with
the original format. Restore the previous server source to stop creating new
clones and keep both sets of completions readable with the existing helper.

The measured path requires same-filesystem APFS clone support and saves shared
extents. Logical bytes and per-inode block counts include each complete local
gzip. Each new fixed identity still incurs graph extraction, the temporary TSV
and gzip, compression and necessary Java. Assess allocated space using volume
measurements alongside logical bytes and staging-peak measurements.
