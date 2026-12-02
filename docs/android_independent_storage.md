# Android independent raw storage

New analyses publish `inputs.independent_format: android-independent-raw/1`.
This contract limits independent results to same-Build raw facts, classification,
source/compiler ownership and a readable immutable completion. It does not reuse
independent raw for formal computation or reduce formal Java calls.

## Output duties and consumers

| Output | Actual consumer | New independent duty |
| --- | --- | --- |
| `line-evidence.json` | `history.inherit`, independent MR adapter, full evidence identity | Keep complete Build counters, contributors, states, exclusions and external classes |
| `source-classification.json` | MR compiled exclusions and formal classification | Keep frozen classifications |
| Source/class/chain indexes, source snapshots, class metadata and method graph | History origins/correspondence/compiler proof; selection | Keep complete identities and bytes, including root/module and SourceFile/SMAP |
| `inputs.json`, `commands.json`, `complete.json` | Replay, discovery, completion verification and cleanup | Keep actual input/tool/policy identities and physical output descriptors |
| `summary.json` | Analyzer replay and MR adapter's `completed_at` | Keep status, engine/platform, Cycle/Build/input identity, variant and actual completion time |
| `build-source-files/*.json`, `summary.build_source_files` | Formal `reports.get_file`; legacy selection comparison | Do not calculate or write for new independent |
| `formal-line-evidence.json` | Formal producer; legacy selection compares bytes; history/MR use raw instead | Do not write the no-history duplicate for new independent |
| `cumulative-line-coverage.json`, summary `lines`, `per_file`, percentage | Formal report reader; legacy selection compares frozen diff | Do not run independent `_diff` or write its display results |
| XML, method-lines and merged exec | Helper/normalization/classification | Retain; intermediate trimming is a separate change |

The branch precedes formal history/diff/full-source calculation. Files are never
produced merely to be hidden or deleted later. Formal still invokes the helper
and publishes its own raw, history, diff and all complete source details. Every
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

Formal inputs carry the same `independent_format` as the producer contract for
current recovery. This is identity metadata, not a formal-to-current raw reference.
Cleanup derives current independent inputs by preserving that field and changing
only `independent=True`, `historical_evidence=[]`. Legacy formal inputs lack the
field and continue deriving their legacy current identity. No old input or history
completion proof is rewritten. The engine source inventory and explicit format
both change new input/completion identities normally.

Absent format means legacy full independent. Existing full results, plain TSV
and gzip history remain readable; no migration or in-place rewriting is provided.
Unknown formats reject consumption/proof. Full/raw, different tools/policies and
different graph contracts do not substitute for each other. Old results remain
conservatively retained.

New-format pairs use the existing exact Run subset, earlier-consumer ordering,
whole-Build output equality and complete physical verification. Their frozen
summaries compare without time/self-input differences, without requiring a
nonexistent diff. Legacy pairs still compare their frozen diff and complete full
outputs. Unknown added outputs must match too. A missing new-contract duty is a
retryable evidence failure, rather than a permanent legacy incompatibility.

Selection stays inside the resolver's existing eight-entry cache, Future sharing
and two cold slots, with `mr-lines/20` discovery identity and 15-second degraded
retry. Issued snapshots stay immutable. Offline apply independently verifies exact
inputs, dependency closure and full candidate/keeper trees, including the keeper
again after candidate isolation. See [cleanup](android_independent_cleanup.md).

## Publication and operator rollout

The existing private staging, file/directory fsync, completion verification,
atomic rename, retained failures and post-Cycle publication recovery remain the
publication boundary. No shared objects, DB migration, new cache, cleanup policy
or original-input deletion is introduced.

Before separately authorized rollout, record deployed source/helper and current/
previous success identities. Validate retained input replay in isolation and save
an operator-controlled consistent stopped-writer checkpoint if rollback requires
one. Deploy reader/writer together, publish new immutable results through normal
analysis, then verify MR coordinates/provenance, formal source details and recovery
protection. Keep all old results and originals. A service restart, upload, pointer
switch or real cleanup requires its own concrete authorized operation.

Prefer a compatibility source rollback that restores full independent production
while retaining raw/1 readers and dependency recognition, with a distinct format
and engine identity. The baseline producer can regenerate full results from
retained class/source/exec, but its selector does not understand raw/1; validate
that rollback in isolation before deployment. Never edit format fields, add old
presentation files into a published directory, or rewrite completion/history SHA.
Restoring a checkpoint must preserve later accepted inputs; rebuilding produces
a fresh identity rather than byte-exact restoration of an old completion.
