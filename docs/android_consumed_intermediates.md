# Android consumed helper intermediates

A06a changes only new successful publication. The installed helper still creates
both intermediates in private staging. No old result or completion is edited.

| Intermediate | Necessary facts | Last actual consumer | Frozen outputs | Publication boundary | Replay / recovery |
| --- | --- | --- | --- | --- | --- |
| `engine/method-lines.tsv` | All mapped instruction counters, class/method contributors, original coordinates, class SHA/ID and SMAP binding | `lines.normalize`, called by independent `_analyze` | Entire canonical `line-evidence.json`; source/class/chain indexes, class metadata and exact source snapshots retain ownership | After normalization, classification, all frozen outputs and graph encoding finish and staging is fsynced; before completion construction and atomic publication | Completed independent reads frozen raw; formal references its full export SHA. New Run regenerates from retained class/source/exec |
| `engine/jacoco.xml` | Real per-method instruction-counter inventory, including zero-counter / missing-line-table vetoes | `source_classification.classify`, streaming to XML EOF, together with original method structure and class metadata | `source-classification.json` freezes source/root/module/SHA, coordinates and reasons; raw measured rows take precedence. Method graph, metadata and indexes retain compiler facts | Same boundary, after classification and its source binding have succeeded | History consumes raw, graph, metadata, indexes and frozen sources. Formal copies classification; fixed-reference formal resolves fixed data through its exact independent; completed replay does not need XML |

The frozen classification is a decision result, not an XML mirror. The raw is the
existing complete counter/contributor contract, not a second TSV copy. Unmapped,
excluded or ambiguous origins retain the existing conservative rules. Formal
history decisions remain separate from MR raw-complete hits.

## Policy identity and compatibility

New inputs explicitly carry `intermediate_storage: android-consumed-intermediates/1`.
It is orthogonal to `android-independent-raw/1`,
`android-formal-raw-reference/1` and the gzip graph contract. The engine source
inventory also binds the implementation. Unknown policies reject consumption.
Different policies cannot substitute for one another in selection or cleanup.
The new policy forbids both paths in successful completion outputs and retains
`engine/merged.exec`. All other duties remain unchanged.

Absent policy retains the old completion's exact declared output set and physical
SHA/size verification, including XML/TSV when declared. No missing old output is
excused by the new policy. Formal current-raw derivation preserves this field
while stripping only formal-only reference fields; recovery and offline cleanup
therefore protect the exact independent input/completion/export dependency.

## Durability and operational boundary

Missing or malformed helper inputs fail during consumption. Pruning is limited
to this invocation's private staging after frozen facts are written and fsynced.
The publisher fsyncs the retained files and directories, constructs completion,
atomically renames, and fsyncs ancestry. Failure before publication retains the
failed staging and original inputs; failure after rename uses verified recovery.
No process cache supplies persistent proof or deletion authority.

`merged.exec`, original exec/APK/bundle/class/source, class metadata, graph and
logical descriptor, snapshots, canonical raw, classification, indexes, formal
history/diff/full-source details, commands and diagnostics remain. Merged-exec
policy is a later A06 subitem. A03 sharing, A04 tables, A05 lazy details, failed
directory TTL and unknown-staging cleanup are outside A06a.

For a separately authorized rollout, record deployed sources/helper and success
dependencies, validate retained inputs in isolation, deploy reader and writer
together, and publish fresh identities through normal orchestration. Verify both
new results and old mixed-format history, full MR provenance and source details.
Do not delete old outputs. No helper/SDK rebuild or DB migration is required.

For rollback, prefer a compatibility source build that removes the new policy
assignment and staged pruning while retaining its reader/cleanup validation.
It publishes fresh identities and can still consume trimmed results. An older
server's changed engine identity may regenerate from retained inputs; verify that
path and budget it before choosing rollback. Never change published policy,
completion or history SHA. A checkpoint restore must preserve later inputs.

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
