# Android independent raw storage

New analyses publish `inputs.independent_format: android-independent-raw/1`.
New formal uses `android-formal-evidence-delta/3` (delta/1 and delta/2 remain readable) for compact decisions over the
exact raw/fixed edge; see [formal evidence](android_formal_evidence_storage.md) and
[fixed-data contract](android_formal_fixed_storage.md). The raw-reference-only
format below retains its original local fixed-data duties.
This independent contract limits independent results to same-Build raw facts, classification,
source/compiler ownership and a readable immutable completion. Earlier formal uses `android-formal-raw-reference/1` to reuse the exact completed
current independent raw without a second Java computation or local canonical
`line-evidence.json` copy.

Formal parses the completion-verified canonical raw with the same capacity as
the independent evidence reader. The ordinary report-metadata 128 MiB JSON
limit does not apply to this whole-Build raw file; metadata bounds and complete
physical SHA/size verification remain unchanged.

## Output duties and consumers

| Output | Actual consumer | New independent duty |
| --- | --- | --- |
| `line-evidence.json` | `history.inherit`, independent MR adapter, full evidence identity | Keep complete Build counters, contributors, states, exclusions and external classes |
| `source-classification.json` | MR compiled exclusions and formal classification | Keep frozen classifications |
| Source/class/chain indexes, source snapshots, class metadata and method graph | History origins/correspondence/compiler proof; selection | Keep complete identities and bytes locally or through explicit A03b1 fixed dependency, including root/module and SourceFile/SMAP |
| `inputs.json`, `commands.json`, `complete.json` | Replay, discovery, completion verification and cleanup | Keep actual input/tool/policy identities and physical output descriptors |
| `summary.json` | Analyzer replay and MR adapter's `completed_at` | Keep status, engine/platform, Cycle/Build/input identity, variant and actual completion time |
| `build-source-files/*.json`, `summary.build_source_files` | Formal `reports.get_file`; legacy selection comparison | Do not calculate or write for new independent |
| `formal-line-evidence.json` | Formal producer; legacy selection compares bytes; history/MR use raw instead | Do not write the no-history duplicate for new independent |
| `cumulative-line-coverage.json`, summary `lines`, `per_file`, percentage | Formal report reader; legacy selection compares frozen diff | Do not run independent `_diff` or write its display results |
| XML and method-lines | Helper/normalization/classification | Generate and fully consume in staging; `android-consumed-intermediates/1` omits them from new success |
| merged exec | Same-Build helper diagnostics | Retain; later A06 subitems may evaluate cache policy |

The branch precedes formal history/diff/full-source calculation. Files are never
produced merely to be hidden or deleted later. Formal consumes the verified current independent raw and publishes its own
history, diff and [frozen full-source projection](android_build_source_projection.md). Every
analyzable Build still publishes independent evidence when no current Build exists;
that does not create a formal Cycle success.

## Identity, compatibility and proof

`storage/android_independent_contract.py` owns required outputs and new-contract
checks. The new reader validates the entire physical completion, canonical input
SHA, output duties, one complete graph representation and completion-declared
snapshots for every source-index entry. The export SHA remains the SHA of the
**entire** `line-evidence.json`, never a line/input/completion or graph SHA.
Method graphs retain the separate physical gzip/descriptor and logical TSV
identities described in [structure storage](android_structure_storage.md).

Formal inputs retain the independent producer format. Legacy formal inputs without
`formal_format` keep their original recovery derivation: preserve every producer
field, set `independent=True`, `historical_evidence=[]`. New reference identities
follow the explicit nonrecursive contract below. Old inputs/completions/history
proofs are never rewritten.

Absent format means legacy full independent. Existing full results, plain TSV
and gzip history remain readable; no migration or in-place rewriting is provided.
Unknown formats reject consumption/proof. Full/raw, different tools/policies and
different graph contracts do not substitute for each other. Old results remain
conservatively retained.

New-format pairs use the existing exact Run subset, earlier-consumer ordering,
whole-Build output equality and complete physical verification. Their frozen
summaries compare without time/self-input differences, without requiring a
nonexistent diff. Legacy pairs still compare their frozen diff and complete full
outputs. Unknown added outputs must match too. Full selection validation also verifies
classification against the resolved source index using the reader's source/module
binding and legacy-v1 ignore policy; identical invalid sidecars cannot prove
omission. This stays within full candidate/keeper validation, not discovery.
A missing new-contract duty is a
retryable evidence failure, rather than a permanent legacy incompatibility.

Selection stays inside the resolver's existing eight-entry cache, Future sharing
and two cold slots, with `mr-lines/21` discovery identity and 15-second degraded
retry. Issued snapshots stay immutable. Offline apply independently verifies exact
inputs, dependency closure and full candidate/keeper trees, including the keeper
again after candidate isolation. See [cleanup](android_independent_cleanup.md).

## Formal current-raw reference

`storage/android_formal_contract.py` owns `android-formal-raw-reference/1`.
New formal `inputs.json` adds:

- `formal_format`: that exact version.
- `current_raw.build_id`, `input_set_sha256`: immutable independent owner and
  canonical input identity, under the same Cycle/Build's `android-build` namespace.
- `current_raw.completion`: physical size/SHA of the exact independent
  `complete.json`; not a latest pointer and not a graph descriptor.
- `current_raw.export`: physical size/SHA of the **entire canonical**
  `line-evidence.json`. The raw remains uncompressed JSON in this contract.

The independent identity is computed **before** adding these two formal-only
fields. Recovery strips `formal_format` and `current_raw`, changes only
`independent=True`, `historical_evidence=[]`, and requires that complete document
to equal the referenced independent inputs and hash to the referenced input SHA.
This binds the exact actual Run-set, Build/manifest/Git, helper/JDK, source policy,
classification and graph representation. Hashing the raw reference into its own
input identity would be circular and is forbidden. Unknown or partial contracts
reject reading/recovery and block cleanup.

| Formal facts | Independent source | Consumer / dependency |
| --- | --- | --- |
| Whole-Build raw counters, contributors, categories and four states | `line-evidence.json` | Read verified raw; no canonical raw copy in formal |
| Class/probe, root/module, SourceFile/SMAP and frozen sources | indexes, snapshots, metadata | Verified then copied into formal, retaining existing local duties |
| Graph and classification | gzip/descriptor, classification sidecar | Reuse completed bytes for history/classification; no helper invocation |
| Formal inherited hits / failed attempts | formal computation | Keep full `formal-line-evidence.json`; separate from MR raw complete hits |
| Fixed diff and full-source details | formal computation | Keep cumulative lines and all materialized source detail files |
| Accurate completion time | independent/formal own summary | Real times remain separate; replay preserves published time |

Every eligible Build is still independently computed. An identical completed
Build + exact Run-set + tool/policy is reused; a new Run changes raw identity.
Different Builds compute separately. Late old-Build Runs recompute only that
Build's raw, while current formal derivation may refresh without current Java.
No current Build still means independent-only publication followed by the existing
selection failure, never a fabricated formal success. Direct internal `_analyze`
formal calls require the independent to have already been published.

The older raw-reference formal retains copies of fixed data and merged exec.
New fixed-reference formal retains merged exec and classification locally and
resolves fixed roles through the exact same current raw completion. A06a separately versions
consumed XML/method-lines omission with `inputs.intermediate_storage`; see
[consumed intermediates](android_consumed_intermediates.md). A03b1 adds same-Build completed fixed objects under a separate
[fixed storage contract](android_fixed_storage.md); A04a compact formal history overlays are documented in
[formal evidence](android_formal_evidence_storage.md); other A04 tables and A05
lazy source materialization remain separate future work.
The older full formal decision representation retains its original duties. New
A04a formal references raw facts and stores complete ordered history attempts;
it does not change the independent raw contract.

Writers and offline cleanup fully validate all independent outputs and snapshots
before accepting the reference. Existing-result replay re-fsyncs the validated
independent files/directories and ancestry before it can supply a new reference.
Formal rechecks raw at its publication boundary and again before orchestration
publication/recovery. An already complete orchestration is not evidence that an
earlier ancestor fsync succeeded. Replay binds the stored orchestration reference
to the verified formal input, completion and summary, then applies the report
reader's publication-time check before re-fsyncing both trees and their ancestry.
Reference, publication-time and sync failures preserve the prior success.
Exact replay can retry without rewriting immutable outputs. Hardware power-loss acceptance remains separate from software fault
injection. Atomic publication remains unchanged.
Failure retains prior successes and original inputs; no published result is edited.

Report reads verify formal's complete local output set plus the external raw's
completion, exact inputs and full export bytes. Local indexes/graphs/classification
remain protected by formal's own completion, so a report read does not run a full
independent graph/selection proof outside the existing MR cold slots. An independent
fixed-data failure can therefore degrade independent MR loading while a formal
fallback still uses its valid local copies and verified external raw. A missing or
changed external completion/input/raw **rejects the formal read**, even when its
materialized display files exist. Restore only the exact bound bytes from an
operator-controlled backup, or recompute to a fresh completion/formal identity from
retained original inputs. A corrupt existing independent directory is rejected,
never overwritten. If an independent directory is completely lost, rebuilding it
from originals can yield a different completion time/SHA and therefore a new
formal identity; it does not repair the old published reference in place.

New fallback provenance names the actual independent raw input/export identity,
while the report reference still names the formal derivation input. Legacy formal
fallback retains its original local raw/formal input identity. Both preserve the
existing API and extension schema, full export SHA and selected Build/Git owner.
Inherited-only formal greens never become raw complete MR hits. Formal snapshots
also expose compiler exclusions from their completion-bound classification
sidecar, verified against the resolved fixed source index. A current Build,
identical complete source bytes and matching unique main root/module ownership
are required; measured instructions veto gray. This retains compiler-gray fallback
when independent candidates are unavailable, without inheriting old gray states.
Legacy v1 classification remains ignored. Missing bound raw/fixed dependencies
still reject the formal read. `mr-lines/21` versions the display behavior; eight
snapshots, Future merging, two cold slots and the 15-second retry remain unchanged.
Online view reuse cannot authorize offline deletion.

All surviving formal results (including Cycle-only recovery), orchestration
references, historical sources and failed attempts protect their exact raw
identities. New current refs must close, even if selection found an equal earlier
consumer. Legacy current recovery keeps its existing conservative derivation.
Offline apply still independently revalidates original inputs, candidate/keeper
trees and dependencies; keeper validation after isolation remains mandatory.

## Publication and operator rollout

The existing private staging, file/directory fsync, completion verification,
atomic rename, retained failures and post-Cycle publication recovery remain the
publication boundary. No general object framework, DB migration, new cache, retention policy
or original-input deletion is introduced. The current raw is an explicit
immutable independent dependency.

Before separately authorized rollout, record deployed source/helper and current/
previous success identities. Validate retained input replay in isolation and save
an operator-controlled consistent stopped-writer checkpoint if rollback requires
one. Deploy reader/writer together, publish new immutable results through normal
analysis, then verify MR coordinates/provenance, formal source details and recovery
protection. Keep all old results and originals. A service restart, upload, pointer
switch or real cleanup requires its own concrete authorized operation.

Prefer an A02b compatibility source rollback: restore the self-contained formal
producer (helper plus local canonical raw) from the A02a baseline while retaining
raw/1 production, both formal readers and the new dependency recognition. Use a
distinct engine/source identity so it publishes fresh results. This is a reviewed
source rollback, not a runtime configuration switch. The A02a baseline
`991af388` understands raw/1 but cannot read the external formal raw contract by
itself; keep the compatibility reader or validate regeneration from originals
before choosing an older server. Older pre-A02a producers also lack raw/1 selection.

Never edit format fields, add local raw into a published reference result, or
rewrite completion/history SHA. Restoring a stopped-writer checkpoint must preserve
later accepted inputs; rebuilding produces a fresh completion/formal identity
rather than byte-exact restoration of an old completion. Keep all retained formal
raw/history dependencies until an independently verified cleanup plan proves
otherwise. No deploy, restart, pointer switch or real deletion is part of the
source/isolated-validation operation.

A03b1 new inputs also carry `fixed_storage: android-independent-fixed-reference/1`.
Local raw/classification/merged exec remain; fixed roles resolve through a
completion-bound local reference to one completed same-Cycle/Build object. Legacy
local duties are unchanged. All consuming paths and offline cleanup follow this
explicit dependency; see [fixed storage](android_fixed_storage.md).

A03b2 additionally permits an independent to consume the exact prevalidated,
re-fsynced fixed-object graph without helper extraction or staged compression.
Fresh XML/raw classification and every other generated fixed role keep their
duties; the external graph remains completion-bound and fully codec-validated.
Independent/formal contracts, historical/source/MR facts, selection provenance
and offline whole-dependency reproof are unchanged. Old publications are never
rewritten. Paired helper source/install deployment is required; see
[fixed storage](android_fixed_storage.md).

A separately versioned `inputs.raw_storage: android-raw-contributors/1` stores contributor identities locally within the same complete canonical raw. Absent policy retains expanded bytes. Full physical export SHA/size still cover the whole real object; decoded schema-1 facts have an additional complete logical proof. All consumers and rollback duties are specified in [raw storage](android_raw_storage.md).

`android-raw-sources/1` additionally shares exact row root/path pairs within one raw export; both compact versions retain complete logical restoration, actual export-byte binding and original independent duties.

Canonical raw may additionally use `android-raw-classes/1`: the local codec restores all original contributor identities/methods and occurrence positions before consumption. Exact input, whole physical completion/export, source/fixed duties and all legacy formats remain unchanged. See [raw storage](android_raw_storage.md).

The separate `android-raw-occurrences/1` policy replaces only the four-key contributor occurrence object with a strict four-element array in the complete raw. The codec restores every original dictionary/type/order before consumption; full physical export/completion, source/fixed and recovery duties remain. See [raw storage](android_raw_storage.md).
