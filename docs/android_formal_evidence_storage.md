# Android formal evidence overlay

New formal inputs use `formal_format: android-formal-evidence-delta/3`.
Existing delta/1 and delta/2 remain readable under their original contracts.
This replaces only the whole-Build `formal-line-evidence.json` persistence duty.
Canonical raw remains complete and unchanged. Diff/cumulative output, all
materialized source details, classification, merged exec and diagnostics remain.
No old output or completion is migrated, rewritten or removed.

## Actual transformation and consumers

`history.inherit` deep-copies the ordered current raw lines. It never adds,
removes or reorders lines, changes coordinates/counters/contributors or changes
source/class/SMAP ownership. On each non-covered line it attempts missed
contributors in their existing order, stopping at the first failed resolution.
It stores that entire attempted prefix. Only an all-successful prefix covering
every missed contributor changes state to covered and adds historical evidence.
A positive prefix followed by failure remains uncovered, retaining both kinds
of attempts. With no history, formal is exactly raw.

| Producer / consumer | Required facts | Previous path assumption | New entry | Identity and failure owner |
| --- | --- | --- | --- | --- |
| normalize / independent publication | Complete counters, contributor order, class/probe/original line/SMAP, exclusions and external classes | Local `line-evidence.json` | Unchanged canonical raw | Independent completion, exact Build/Run/tool/policy inputs and full export SHA/size |
| history / origins / correspondence / classification | Current and historical raw, exact source/root/module, metadata and graphs | Exact independent and resolved fixed paths | Unchanged history calculation and fixed resolution | Existing compiler/source proofs; unresolved origins cannot grant inheritance |
| formal writer | Whole current raw plus complete ordered history attempts | Fully expanded `formal-line-evidence.json` | `android_formal_evidence.write` streams `formal-evidence-delta.json` | Reject any unsupported difference, including field/type/count/order/coordinate changes |
| report / full-source / MR snapshot | Frozen formal diff and full-source details, raw-complete MR identity | Existing materialized files and fixed/raw reference | Existing files; `validate_evidence` verifies the new complete proof before a validated read | Formal physical inventory, exact current raw/fixed dependency, complete reconstructed logical proof |
| MR identity discovery / hot views | Local immutable formal identity / issued frozen contents | `get_mr_report_reference` / existing presentation | Same entrypoints | No raw decoding or full proof in identity discovery; cold Future/two slots own new snapshot validation |
| replay / Cycle-only recovery / orchestration | Complete physical and logical proof plus exact raw/history closure | Formal expanded file as required output | Versioned duties, `validate_evidence`, `validate_history` | Recheck dependencies before dependent success; corruption never becomes a cache miss |
| selection / A07 | Full independent facts and every current/history/previous/recovery/failed dependency | Exact independent completions and fixed objects | Same raw edge, with new formal proof validation in offline planning | Fresh offline proof and candidate/keeper/object tree revalidation after isolation; no new reclamation |

The observed transformation needs no generic patch language or identity table.
An overlay entry names a zero-based `raw_line` and stores that line's complete
`history_resolutions` once. Successful `historical_evidence` is the ordered list
of those resolutions; state follows the original algorithm. This also avoids
repeating each successful resolution in two formal fields. Unsupported future
history transformations require another explicit codec/version, never silent
loss of data.

## Strict representation and identities

`storage/android_formal_evidence.py` owns the codec. The JSON has exactly:

- `schema_version: 1`, `format` matching the explicit input version (delta/1, delta/2 or delta/3).
- `input_set_sha256`: the complete formal input identity.
- `line_count`: exact length of the bound raw's ordered line array.
- `changes`: strictly increasing unique raw indexes and ordered history attempts.
- `logical: {size, sha256}`: the complete reconstructed old schema-1 formal
  document's canonical UTF-8 bytes, **including its final LF**.

Logical canonicalization uses `publication.encoded`: sorted object keys, compact
comma/colon separators, unescaped Unicode, preserved array ordering and JSON value
types. The covered object is exactly `{schema_version: 1, coverage_engine:
"jacoco", lines: [...]}`. Hashing streams one encoded line at a time and does not
produce a full formal plaintext memory buffer or temporary file. Explicit audit
`decode`/`load(..., expand=True)` can restore that complete document in memory.
Normal proof validation streams reconstructed rows without expanding the array.
Raw parsing still has whole-Build capacity, including above ordinary 128 MiB
metadata limits; the overlay is whole-Build evidence too. Ordinary metadata bounds
are unchanged.

The logical SHA is additional proof, not the canonical raw export identity.
Unchanged `inputs.current_raw` binds exact Cycle/Build, independent input,
physical completion SHA/size and **entire** raw export SHA/size. It transitively
binds the exact fixed object through that independent. No latest pointer, Build-only
lookup, single-line SHA or logical digest substitutes for these identities.

Only `formal_format` and `current_raw` are removed by `current_inputs`; independent
and history duties are reset exactly as before. All other producer policies stay
in the raw identity. The new formal format distinguishes its production strategy.
The actual codec, contract and analyzer sources also enter the real engine source
inventory. Consequently this source update can create a fresh independent and
fixed object even for old accepted inputs. Do not disguise tool/source SHA to
reuse an older object. Include that first-object coexistence cost in rollout
budgeting; a matched cold generation comparison alone is not an upgrade release.

Empty `changes` explicitly means no formal differences. Missing or null fields do
not mean not-applicable. Boolean/non-integer/out-of-range/duplicate/unordered
indexes, conflicting raw coordinates, wrong formal owner, foreign history owners,
wrong contributor order, missing/extra attempts, unknown proof or rejection
shapes, inconsistent state/history, extra fields, duplicate JSON keys, truncation
and logical mismatch reject. Proof sources must match exact declared historical
Build/Git/input/completion identities and current root/path/contributor ownership.
Encoding compares every reconstructed field/type/order with the old algorithm's
actual output; it never discards an unrecognized difference.

`android_formal_contract.validate_outputs` requires the overlay file and forbids
the expanded file for all supported delta versions. Older non-delta explicit formal
versions require the expanded file and forbid the overlay. An unversioned formal cannot adopt an
overlay. Mixed declarations reject even if either file is individually readable.
Full physical output-set/SHA/size checks still apply, including nested
`complete.json` files. Fixed mirrors and local canonical raw remain forbidden
under the new fixed-reference contract.

## Publication, reading and failure

Independent/fixed publication and completed replay retain complete validation,
fsync, atomic rename and ancestry fsync before a formal reference may succeed.
The overlay writer opens its private staged output exclusively. It checks the
complete raw coordinate inventory, then validates each formal row against exact
raw plus original attempts before writing that row's change. It serializes each
resolution directly without accumulating a complete changes list or allocating
compact attempt wrappers. Metadata follows in canonical sorted-key order, with
the same complete logical proof and sole final LF as `encoded(encode(...))`.
It flushes and fsyncs only after all rows and metadata succeed. The existing
coordinate-uniqueness set still scales with line count; row comparison and logical
hashing allocate a canonical row at a time. This does not make already-loaded
raw/formal inputs or reader JSON parsing constant-memory. Explicit audit `encode`
still materializes the compact document and is not the production write path.

A late validation/write/fsync failure may retain a partial private overlay in
failure staging; it cannot publish a formal completion or replace an old success.
Formal publication re-resolves raw, validates the overlay and rechecks every
declared historical completion/owner/output for **all supported delta versions**,
including declared dependencies that supplied no successful attempt. Version
dispatch in `validate_history` uses the supported format set, not only the current
producer version. Recovery and completed replay repeat the
complete proof; orchestration checks it again before publishing success. The
raw export and completion are rehashed after overlay decoding to reject drift.
All state is local to the invocation; no cache or object manager is added.

Report/file and cold MR snapshot readers verify physical local outputs, exact
external raw/fixed roles and the complete logical overlay. They consume frozen
decisions without rerunning history or classification. History's original inputs
remain protected by offline closure. Schema-2 discovery defers external/overlay
decoding to the existing Future/two cold slots; issued/hot snapshots remain frozen.
Direct report/file and schema 1 keep full validation on each read. This can add
raw parsing, hashing, CPU and memory to validated report reads; measure it rather
than claiming a read-performance improvement.

Bound raw/fixed loss rejects a newly validated formal read even when materialized
details exist. Absence of online candidate discovery may still use formal fallback
when that exact physical dependency is intact. MR raw-complete greens retain the
actual independent input and full raw SHA; inherited-only greens remain separate.
Compiler-gray fallback uses the formal completion's classification sidecar bound
to the resolved fixed source inventory. It requires a current Build, exact full
source and matching main ownership; measured instructions veto exclusions.
This is read-time projection only, with no change to this persisted evidence format.

An encode/decode/write/fsync/completion/rename/orchestration failure retains the
previous success and accepted inputs. Existing failure staging/recovery rules
remain; there is no repair, adoption or unlink of old published evidence. Offline
A07 validates the new complete proof and protects exact raw/history/fixed closure,
including all surviving formal/recovery and declared failed attempts. Online view
reuse never authorizes deletion. Shared objects are never collected by this task.

## Separately authorized rollout and compatible rollback

This source change does not switch a service or retire data. Before a future
authorized rollout, record the actual checkout, adjacent helper source, installed
manifest/jars/JDK, current/previous success and full dependency closure. Validate
retained inputs in isolation and budget first-source-identity fixed/independent
coexistence plus temporary peaks. Keep all old inputs/results/recovery packages;
prepare an operator-owned consistent stopped-writer checkpoint if needed.

Deploy server reader/writer together under a concrete later authorization. The
helper/SDK/host/APK need no change for this format; still verify the existing
adjacent helper/install pair before switching. Normal analysis publishes fresh
identities. Check first/new Run, completed replay, full formal/source/MR facts and
offline dependency protection before accepting the switch. No automatic cleanup
or DB migration is implied.

Prefer a reviewed compatibility rollback producer: restore the preceding
`android-formal-fixed-reference/1` assignment and expanded formal write while
retaining the delta codec/readers, exact dependency recognition and tool source
inventory. A changed real producer identity publishes fresh results and may
require fresh fixed objects. Verify it in isolation before separately authorized
deployment. A plain older server cannot read new delta formal results; do not
switch it onto their success pointers. Never add expanded files to a published
delta directory, change its format or rewrite completion/history SHA. Exact
restoration needs exact backups; regeneration yields a new completion/identity.
Preserve all later accepted inputs when using a stopped-writer checkpoint.


## Positional contributor identity (delta/2)

Delta/2 changes only the representation of each `history_resolutions` attempt:
`{"resolution": <unchanged complete resolution>}` replaces delta/1's
`{"class_name": ..., "method": ..., "resolution": ...}`. The filename,
raw-line index, complete logical proof, required output inventory and exact
raw/fixed dependency remain the same. The array is still the complete attempted
prefix, not a set of unique names. No per-attempt index or identity pool exists.

| Fact | Producer and current path | Delta/2 resolution entry | Identity/failure responsibility |
| --- | --- | --- | --- |
| Current attempted class/method | `history.inherit`: ordered raw `contributors`, skipping only `missed == 0` | kth attempt uses kth missed contributor in that exact bound raw line | Codec reconstructs by position; duplicate names are separate slots |
| Successful source/proof identity | `history.inherit`: complete resolution dictionary | Kept verbatim, including its class/method, source coordinates and historical owner | Existing proof/policy/owner checks, no source lookup or recalculation |
| Rejection and stopping | First failed attempt terminates the prefix | Unchanged policy/reason dictionary | Empty, extra, incomplete all-success and post-failure attempts reject |
| Full formal document | Encoder validates original history output before compaction | Reconstructed attempt wrappers and inherited state/evidence | Same canonical schema-1 bytes/types/array ordering/final LF and logical SHA/size |
| Reports, MR cold snapshots, recovery, offline A07 | Existing `validate_evidence` entry | Dispatch by input AND document format | Mixed v1/v2 attempt roles reject; discovery/hot/Future ownership unchanged |

The loop in `history.inherit` proves this rule for all supported transformations:
covered raw rows are skipped; zero-missed contributors never occupy attempt slots;
every attempted missed contributor appends exactly once; the first failed result
breaks; all-success inheritance uses the full list. With no attempts (including
zero missed contributors), no overlay exists. Positive prefixes followed by a
rejection remain red. Repeated class/method strings do not require or permit
name-based identity selection. Swapping indistinguishable attempt values cannot
change semantics; distinguishable order changes fail the complete logical proof.

For each row, encoding first checks full current identities through the existing inheritance
validator and compares every reconstructed JSON field/type/order against actual
formal output. Only then are the two outer members omitted. Reading delta/2
requires each attempt to contain exactly `resolution`; delta/1 requires exactly
its original three members. Missing/null/extra/mixed roles reject. Policy/reason,
successful resolution source members and canonical raw format are unchanged.

Formal format alone is stripped by the existing `current_inputs` rule along with
`current_raw`; all actual producer policies remain. Changed codec/contract source
hashes remain real engine identity inputs and may create new independent/fixed
objects on first production. Budget their coexistence with every retained old
object. Pure codec comparison over identical bound facts preserves the complete
formal logical proof; end-to-end new source identities legitimately change
historical input/completion provenance and consequently the full logical digest.
These identities must be checked against the exact new dependencies, not erased
from a purported byte-identical comparison.

A future separately authorized deployment must ship readers and producer together,
validate the actual helper/source/install pair, preserve all old results and
budget first-identity costs. Compatible producer rollback may select delta/1
while retaining both-version readers, contracts and dependency protection, with
its own real source identity. The d7bed834 reader cannot consume delta/2 success
pointers. Never rewrite a published format, completion, history owner or pointer
to make an old binary appear compatible. No migration or production cleanup is
part of this change.

## Fixed rejection role (delta/3)

New production uses `android-formal-evidence-delta/3`. Expanded legacy, delta/1
and delta/2 remain readable with their own unchanged roles and required outputs.
Delta/3 retains delta/2's exact missed-contributor positional binding, raw-line
ordering, physical inventory and full logical proof. Each attempt has exactly
one of these roles:

- `{"rejected":true}` reconstructs exactly `{"policy":inputs["history_policy"],
  "reason":"no_applicable_compiler_proof"}`. Only JSON boolean true is accepted;
  integers, floats, false, null and other truthy values reject. This version
  supports the fixed `android-method-graph/3` history policy; another policy needs
  an explicit contract change. It is read from the bound inputs, never guessed.
- `{"resolution":<complete successful resolution>}` preserves every successful
  proof and source member. Both `unchanged_method` and
  `dependency_control_slice` retain their existing validation.

Missing/null attempts, conflicting/extra roles, unknown policies/reasons and an
expanded rejection inside delta/3 reject, even with a recomputed logical digest.
Delta/1 and delta/2 reject the new rejection role. Encoding first validates the
original complete attempt and full formal row; it cannot turn an unknown result
into rejection. Absence of history, an empty change set, no missed contributors,
a rejected attempt and a successful proof remain distinct.

| Producer / consumer | Required fact / former assumption | Delta/3 entry | Identity and failure owner |
| --- | --- | --- | --- |
| `history.inherit` | Only producer; fixed two-field rejection; first failure stops | Unchanged full logical attempt | Existing compiler policy and ordered missed contributors; no algorithm changes |
| `encode` audit / `write` production | Every attempt previously stored full resolution | Validated rejection role; success kept whole | Codec checks every raw/formal field and type before compaction |
| `_restore_attempts` / `_inherited` | Recover current contributor and exact decision | Position from bound raw; policy from inputs; reason from version | Strict role/version/policy checks, unchanged owner/proof/stop checks |
| report / full-source / resolver cold | Full frozen decisions and complete raw/fixed edge | Existing `validate_evidence` dispatch over supported formats | Full physical completion/export SHA/size and schema-1 logical proof; discovery stays undecoded |
| replay / `_finish` / offline A07 | All historical inputs, including unsuccessful sources | Existing `validate_history` supported-format dispatch | Complete owner/completion/raw/fixed reproof and post-isolation keeper checks |

Production `write` still validates and writes a row/attempt at a time. It writes
the fixed rejection bytes directly, without building changes or compact attempt
arrays. The audit API remains materializing. Coordinate uniqueness still uses
memory proportional to row count; row comparison/hash memory also depends on the
largest row. Input preload, reader JSON parsing, incremental encoding/validation
allocations and process RSS are separate resource costs.

Only the codec source changes the production engine policy-source inventory for
this subitem. The real SHA must flow through toolchain identity, independent/fixed
objects and historical provenance. Identical bound facts expand to identical
schema-1 canonical JSON including types, array order and final LF. Across source
epochs, exact historical input/completion identities may change, along with the
logical digest and MR candidate order; record and verify those differences.
No dependency or provenance member may be erased to assert equality.

Future separately authorized switching must deploy delta/3 readers and producer
together, verify the adjacent helper/install pair, budget first-source raw/fixed
coexistence and retain old successes and recovery data. Compatible producer
rollback may choose delta/2 while retaining all three readers and complete
history/dependency gates, using its actual changed source identity. The previous
delta/2-only binary cannot consume delta/3 success pointers. No in-place migration,
pointer rewrite, old-result unlink, service switch or cleanup is part of this
source implementation.

Canonical raw may additionally use [local contributor identities](android_raw_storage.md). The raw codec restores full ordered dictionaries before every delta version; delta/2,/3 missed-contributor positions and the formal complete logical proof retain their original semantics. current_inputs preserves raw_storage; complete physical export identities refer to the new real bytes.

`android-raw-sources/1` restores every row root/path and ordered contributor before formal decoding. Delta/1,/2,/3 and expanded formal retain their own semantics; positional missed-contributor identities and complete failed-attempt dependencies remain bound to the real whole raw export.

With `android-raw-classes/1`, full class fields and each identity's original method are restored before formal proof. Every raw contributor/missed position and delta/1,/2,/3 role is unchanged. Full physical raw export/completion and complete logical proof remain distinct; new epoch provenance must name actual dependencies. See [raw storage](android_raw_storage.md).

With `android-raw-occurrences/1`, the codec restores every complete contributor dictionary before expanded formal or delta/1,/2,/3 consumers. All original missed-contributor prefix positions, successful/failed attempts and complete raw/history/fixed proofs retain their owners. The whole physical raw export, never a local/input/logical digest, remains the referenced identity. See [raw storage](android_raw_storage.md).
