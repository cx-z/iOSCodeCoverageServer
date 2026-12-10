# Android MR cold validation and raw residency

One `create_snapshot` invocation in the existing per-input Future/two cold slots
may reuse a successfully exhausted **external fixed-object graph** proof. This is
an optional local set of immutable identity tuples, passed explicitly through
report, selection, evidence and formal readers. It stores neither decoded rows
nor mutable descriptors. It is never stored on a report store or resolver.
Legacy local/plain graphs retain their original contracts and scans.

## MR-only raw residency

Within the same `create_snapshot` owner, analysis computes a per-Build historical
coordinate superset using `MergeRequestPresentation.android_raw_coordinates`.
It uses the original `_file_evidence` path/rename, complete-source and ambiguity
mapping over the fixed MR refs. It does not use winners, Run counts, Build recency,
current paths alone or new-side line numbers as historical identities.

| Consumer | Accessed fields / coordinates | Identity and source binding | Full validation owner | Lifetime |
| --- | --- | --- | --- | --- |
| discovery / selection | all ordered refs, non-Run inputs, actual Runs and complete physical/derived facts | original Cycle/Build/input/completion/export and first-hit order | unchanged android_selection, including every reference/fixed edge | original cold owner; discovery remains undecoded |
| coordinate planner | changed new-side paths/rows; full old/current Git blobs, fixed diff, one-to-one rename and verified historical coordinates | ready Build in Cycle, immutable Build Git SHA to exact MR head/base | analysis `_file_evidence` / `verified_line_mapping`; only a query bound, never evidence authorization | local map in one create_snapshot; absent Build entry means full raw |
| independent loader | every raw row, global main-coordinate uniqueness, full index/classification maps, full physical inventory | original inputs, owner, completion/export, fixed roles, unique main root/module and sidecar source binding | unchanged full `load` checks, including final export hash and summary decode, before reduction | one full JSON transient per load, then only queried original row dictionaries |
| Android projector | indexed `(historical_path, historical_line)`; covered/missed/state/root/line; full source bindings and compiled exclusions | original manifest/policy gates, exact source/current root/module binding and raw input/export provenance | original project / _line_evidence and four-state priority | evidence list until project returns; no cross-request state |
| returned MR | all original coordinates, states/reasons/source/evidence and array ordering | original version/key and presentation ID algorithm | existing immutable snapshot / Future / two slots | original issued-view freeze, retry and eviction |
| report/file, publication/recovery/history and A07 | complete raw and independent dependency duties | their own full physical/logical/owner proofs | omit MR-only coordinates; online state grants no deletion authority | unchanged independent consumers |

`reports.get_mr_evidence(android_coordinates=...)` passes each Build's optional
opaque coordinate set to `android_evidence.load(line_coordinates=...)`. Storage
does no Git work. It parses every selected raw, checks every original main row
and complete sidecar/source map, then reduces only the returned main index. Kept
rows retain all original fields and contributors. Source bindings and compiled
exclusions remain complete; ordinary calls return the full main index.

Mapping failure leaves the affected Build unbounded. A current-diff/source
failure leaves all Builds unbounded. The ordinary projector still runs and owns
retry/unknown decisions. Empty/new/non-instrumented paths may yield an empty set;
this never skips a candidate or any physical/logical validation. Root/module and
exact-source gates remain in the original projector and are not implied by a
coordinate. Immutable Git objects are read again by the projector; no mapping or
decoded-raw cache is introduced. The existing post-validation filesystem TOCTOU
boundary remains unchanged, as does A09's actual codec-byte first-proof binding.

Single raw JSON expansion, complete classifications/source maps, full inventories,
first fixed graph proofs and repeated raw parsing remain costs. This step changes
simultaneous retained rows only; there is no decode reuse, candidate pruning,
persistent index, format change, GC tuning or concurrency adjustment.

## Responsibility and identity

| Consumer | Facts / roles | Exact identity | Entry | Failure / invalidation responsibility |
| --- | --- | --- | --- | --- |
| MR discovery | local formal and all independent completion refs | ordered completion SHA/size + generation/MR refs | reports.get_mr_report_reference/get_mr_evidence_references | changed refs yield different input key; no graph/raw decode |
| selection metadata | independent inputs/owner/Runs, own reference, fixed roles | canonical input SHA + Cycle/Build; fixed non-Run inputs; own completion; fixed completion/roles | android_selection.metadata → fixed.resolve → resolve_object | every edge rechecked; damaged fixed or wrong owner retains evidence as unproven |
| candidate/keeper proof | entire local tree + same fixed dependency + derived semantics | each reference completion SHA/size and full output inventory | selection.validate | all original physical scans and last marker checks retained |
| selected raw load | independent output tree, source/classification, full raw/export | own input/owner/completion/export SHA/size; own Run-set | android_evidence.load → fixed.resolve | per-edge validation independent of fixed proof; no shared parsed content |
| formal/current fixed | formal-local inventory, current raw input/export, fixed source roles, full delta logical proof | formal generation/input; current_raw completion/export; exact fixed identity | reports._load_state → formal.resolve/validate_evidence | existing raw post-decode hashes retained; formal fallback cannot hide bound loss |
| fixed object | exact canonical inputs, role/snapshot inventory, all physical bytes, complete gzip logical stream | namespace + fixed key + physical completion SHA/size + complete role inventory | fixed.resolve_object | full physical SHA every call; first codec pass binds its actual descriptor/gzip bytes to completion; later path rehashes detect drift; first success is inserted only after all checks |
| cold owner | proof-key set only | single create_snapshot invocation in original Future/two slots | resolver._cached_presentation → create_snapshot | new invocation on failure/retry/eviction/new key; nothing retained on store or resolver |
| publication/replay/A07 | full independent/formal/history/keeper/fixed closure | own canonical input/physical references; full trees after quarantine | existing stateless callers | omit optional graph proofs; full logical/physical reproof always; online state cannot authorize deletion |

Original TOCTOU: whole physical inventory precedes logical graph, then completion marker is rehashed. No atomic multi-file snapshot and no continuous disk monitor on issued views. A09 keeps every original physical and terminal check. A token requires full first codec exhaustion with the descriptor bytes actually parsed and the gzip bytes actually consumed both matching completion, followed by graph/descriptor path rehash and the final marker. A hit still rehashes the complete tree and rehashes graph/descriptor at the original later graph-read boundary before relying on identical logical bytes. No stat/mtime bypass. Changes after the final check remain the original filesystem TOCTOU boundary.

## Scope and isolation

Every call still checks reference/input ownership, the entire fixed inventory,
source roles and snapshot digests, physical SHA/size of every fixed file, unsafe
ancestry/symlinks, graph policy and final completion SHA. Only the repeated gzip
codec exhaustion is omitted after those checks find an identical successful
proof. The proof includes absolute fixed namespace, canonical non-Run input SHA,
physical completion SHA/size and canonical complete inventory identity. Run-set
and formal edges are never implied by this key: their own existing checks run.

The first successful codec pass retains UTF-8, capacity, truncation, CRC/EOF and
logical SHA/size validation. Its optional `expected_physical` roles also require:

- The bounded descriptor raw bytes used by `json.loads` match its physical role,
  including whitespace and ordering; hashing a normalized JSON value is insufficient.
- A private forward-only reader hashes the exact gzip representation returned to
  the codec, including headers, trailers, every member and padding, through physical
  EOF. Its size/SHA must match the completion role. No full compressed/plaintext
  buffer or temporary file is created.

Separate path hashes before/after decoding cannot establish this first binding:
a descriptor or gzip can be replaced for decoding and restored before rehash.
Such replacement must fail without recording a reusable entry, even if the
replacement has valid logical bytes or the same parsed JSON value.

Before returning, including on a hit, the owner additionally rehashes both graph
paths against completion and rejects any new plain mirror, then checks the final
marker. Those checks detect later drift; they do not substitute for the first
codec's actual-byte binding. A later full physical scan can therefore rely on
identical logical bytes proved by that first bound stream. No failed proof is
inserted, and partial iteration cannot authorize success. Mtime, size alone and a
logical digest alone never authorize reuse.

A different MR key, generation, retry, eviction or new resolver creates fresh
state. Same-key callers wait on the original Future and never create proof sets.
Hot and issued snapshots keep their existing frozen-content semantics. Discovery
adds no graph/raw parsing. Candidate order, selection, source identities, full
raw export provenance, four states, classification gates and frozen snapshots are
unchanged. Bound damage still rejects new formal reads; selection failures retain
candidates and the existing retry flag.

Direct report/file and schema-1 reads omit the optional set. Publication,
completed replay, history and offline A07 also omit it and retain complete
physical/logical/dependency validation, including post-isolation keeper/fixed
checks. Online proofs cannot authorize deletion. No format, index, DB, Java,
helper, candidate count, concurrency limit, timeout or retention change exists.

## Verification and measurement

`tests/analysis/test_android_raw_coordinates.py` compares full versus bounded
raw projection, including complete provenance, over the fixed-Git history cases.
`tests/storage/test_android_raw_residency.py` exercises full/raw, local/external,
default completeness, unqueried corruption/duplicate coordinates, source binding,
post-inventory damage and repaired reads. `tests/server/test_android_raw_residency_owner.py`
checks that planning and loading share the real cold owner and add no warm work.
Existing resolver lifecycle, publication/recovery and nonempty offline cleanup
tests remain independent regression gates.

`tests/storage/test_android_cold_graph_proofs.py` covers shared Run-set/formal
consumers, physical drift after hits, first-stream failure, replacement-then-restoration, post-stream drift,
logical mismatch under new completion, separate input identities, mutable consumer
isolation and nonempty independent offline apply. Shared fixed resolver tests
exercise the actual Future, two slots, retry, eviction and issued views.

Compare the exact preceding reader and candidate against the same physical input,
completion, fixed/raw and ordered candidate set and fixed MR refs. Count full
physical hashes separately from graph logical decompression and final rechecks.
Additional graph-boundary hashing can make a unique-object read slightly more
expensive. Report it with CPU/wall and memory rather than promising all scales
fit a fixed request timeout. New resolver means application-cold, not OS-cold.
Network/discovery, wait time, nested phases, input preloading and snapshot encoding
must remain separately identified; nested durations cannot be added twice.

## Future switch and compatible rollback (not executed)

For the raw-residency-only change, the compatible preceding reader is the one
that already includes A09's bound first-codec proofs and all delta/1, /2 and /3
readers. Removing only `android_coordinates`/`line_coordinates` plumbing and the
analysis coordinate planner restores full residency without any stored-data
change. Validate the rollback against the same retained completions and complete
source APIs in isolation. Do not replace it with an older format-incomplete reader.
This step changes no currently inventoried `toolchain.policy_sources` file; always
compare the actual inventory before a future switch. Earlier source-epoch object
coexistence gates remain independent and open until measured.

Record the actual server checkout, runtime owner, adjacent helper source and
verified installed manifest/jars/JDK. Preserve all accepted inputs, old successes,
full dependency closure and existing recovery packages. Validate the reviewed
reader with retained facts in isolation before obtaining concrete deployment
permission. This change needs no helper/SDK/APK rebuild or database migration. New real-device
collection/upload is not a requirement of this server-reader task; future authorized
service verification can read existing facts through API/Web/Chrome.
Its real fixed/formal contract and structure-codec source SHA remain in `toolchain.policy_sources`;
normal future analysis may create a first new raw/fixed identity. Budget its
coexistence with old objects and do not forge the source inventory.

A compatible rollback is the exact preceding reader with all existing delta/1,
/2 and /3 and fixed-reference support, or removal of only the optional proof-set
plumbing/conditional while retaining all format readers and dependency duties.
The original reader simply exhausts graphs on every call. Verify the rollback in
isolation against any later inputs before separately authorized switching. Source
identities remain real; do not edit published inputs/completions/pointers, restore
an old DB over newer accepted Runs, migrate results or retire objects. No switch,
restart, cleanup, commit, push or tag is performed by this source change.

An orthogonal [raw storage contract](android_raw_storage.md) can encode contributor identities locally. The full raw codec validates all rows before the existing coordinate reduction; default readers still return complete dictionaries. No repeated-decode cache, wider coordinate scope or altered graph/Future/slot ownership is introduced.

Both `android-raw-contributors/1` and `android-raw-sources/1` fully restore and prove the entire raw before A10 coordinate reduction. Source references add no proof reuse, decode cache, discovery work, candidate pruning or hot-view body scan.

The additional `android-raw-classes/1` policy restores and proves all full contributor identities, methods and occurrence positions before the same A10 reduction. Class references add no discovery/hot scan, decode cache, graph proof reuse or candidate pruning. See [raw storage](android_raw_storage.md).

The additional `android-raw-occurrences/1` policy restores all contributor dictionaries and their original array positions before complete proof and A10 reduction. Discovery, first-hit/Future/two-slot ownership, frozen hot/issued views and A09 byte binding remain unchanged; no decode cache or online deletion authority is added. See [raw storage](android_raw_storage.md).
