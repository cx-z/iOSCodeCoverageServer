# Android formal evidence overlay

New formal inputs use `formal_format: android-formal-evidence-delta/1`.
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
| formal writer | Whole current raw plus complete ordered history attempts | Fully expanded `formal-line-evidence.json` | `android_formal_evidence.encode` writes `formal-evidence-delta.json` | Reject any unsupported difference, including field/type/count/order/coordinate changes |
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

- `schema_version: 1`, `format: android-formal-evidence-delta/1`.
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

`android_formal_contract.validate_outputs` requires the new file and forbids the
expanded file for this version. Older explicit formal versions require the
expanded file and forbid the overlay. An unversioned formal cannot adopt an
overlay. Mixed declarations reject even if either file is individually readable.
Full physical output-set/SHA/size checks still apply, including nested
`complete.json` files. Fixed mirrors and local canonical raw remain forbidden
under the new fixed-reference contract.

## Publication, reading and failure

Independent/fixed publication and completed replay retain complete validation,
fsync, atomic rename and ancestry fsync before a formal reference may succeed.
The overlay writer uses the existing exclusive, fsynced JSON writer. Formal
publication re-resolves raw, validates the overlay and rechecks every declared
historical completion/owner/output. Recovery and completed replay repeat the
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
