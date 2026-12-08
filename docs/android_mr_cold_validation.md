# Android MR cold graph validation

One `create_snapshot` invocation in the existing per-input Future/two cold slots
may reuse a successfully exhausted **external fixed-object graph** proof. This is
an optional local set of immutable identity tuples, passed explicitly through
report, selection, evidence and formal readers. It stores neither decoded rows
nor mutable descriptors. It is never stored on a report store or resolver.
Legacy local/plain graphs retain their original contracts and scans.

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
