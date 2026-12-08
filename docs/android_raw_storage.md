# Canonical raw contributor identities

New independent inputs add `raw_storage: android-raw-contributors/1`, orthogonal to
`independent_format: android-independent-raw/1`, fixed and intermediate policies.
Absent raw policy retains expanded legacy JSON and its original duties. An unknown
policy, a compact document without its policy, or expanded bytes under the compact
policy rejects. This contract changes only the physical representation of one
complete immutable raw export; no old result is migrated.

## Format and exact facts

`storage/android_raw.py` owns encoding/decoding and complete logical proof.
`line-evidence.json` remains uncompressed UTF-8 JSON. The wrapper has exactly:
`schema_version:1`, `format`, `identities`, `lines`, `raw`, `logical`.
`raw` retains every original non-line schema-1 member, including engine,
exclusions, external classes and supported extension JSON. Each ordered line
retains every original field except contributor representation. Each contributor
has exactly integer `identity` plus original `original_line`, `covered`, `missed`.
The result-local identity entry has exactly `class_name`, `class_id`,
`class_sha256`, `method`, `smap_sha256`, all original strings. SHA strings are
lowercase 64 hex. Class IDs remain strings, without numeric conversion. Table
order is deterministic first occurrence; exact five-field equality alone shares
an entry. Distinct class IDs/SHAs/SMAP or methods remain distinct. Original line
and counters are occurrence facts, never identity keys. No table or decoded value
survives a codec invocation.

Indices reject booleans, floats, negatives and out-of-range values. All identities,
all contributors, first-occurrence order, table uniqueness/use and global
root/path/line uniqueness are checked, including unqueried and external rows.
Unknown or missing contributor fields reject explicitly; a future contributor
extension requires a new supported contract. All other original JSON fields and
array order survive. Unknown wrapper/identity/reference roles, duplicate JSON
keys, nonfinite numbers, mixed versions and incomplete identities reject.
Expanded input requires schema-1/jacoco; raw cannot contain formal history roles.
New physical raw is bounded independently at 2 GiB; canonical expanded proof at
4 GiB. Legacy raw retains its original capacity; ordinary metadata limits do not
apply to either whole-Build raw reader. These are protocol capacities, not an
assurance that arbitrary maximum-size inputs fit available process memory.

## Four different identities

| Identity | Exact bound object | Validation / use |
| --- | --- | --- |
| canonical input SHA | all actual Build/Run/source/tool/policy inputs, including raw_storage | existing input hashing and immutable namespace; never an export SHA |
| completion SHA/size | actual complete.json bytes and complete physical role inventory | every existing owner, edge, file and final completion check |
| complete raw export SHA/size | entire real line-evidence.json including table, metadata, indices and logical proof | completion and formal current_raw.export; public evidence SHA still names this physical object |
| additional logical SHA/size | canonical original schema-1 raw, sorted object keys, unchanged JSON types/array order, UTF-8, one final LF | codec exhaustively reconstructs and hashes all fields; never substitutes for physical export/completion |

The exact bytes passed to the raw JSON parser are counted/hashed against the
completion-bound physical export, not a prior independent path scan. This rejects
A→B→A replacement during decode even if B has a valid logical proof. Original
whole-tree scans, source/classification binding and terminal drift checks remain.
No reusable raw proof is seeded on either success or failure.

## Consumer responsibilities and lifetime

| Consumer | Actual access / order | Identity and source binding | Validation responsibility | Physical / logical representation | Lifetime |
| --- | --- | --- | --- | --- | --- |
| lines.normalize | fixed root/path/line sort; ordered full class/method/original-line contributors | validated Build class ID/SHA, metadata SMAP, SourceOrigins, root/module and source | original helper counters/origins/duplicates unchanged | full row dictionaries | one independent computation |
| analyzer independent | full normalize result, classification, entire Build | real new policy_sources and raw_storage enter input; no forged source epoch | local codec writes full proof before existing fsync/completion/rename; replay loads complete codec before re-fsync | compact raw only, with all original fields | immutable independent |
| analyzer formal / build_sources | all current raw rows then original history/diff/full-source generation | exact current_raw input/completion/full-export; resolved fixed source/metadata/snapshots | original full resolution plus complete raw decode; same full-source APIs | restored dictionaries; formal delta and materialized details unchanged | one formal computation; frozen output |
| history.inherit / origins / correspondence | all historical raw counters, exclusions and ordered contributors; missed prefix order unchanged | exact historical Build/Git/input/completion, class/probe, source/root/module, original_line/SMAP | entire historical tree/fixed graph/source proofs plus bound full raw codec | restored historical rows | existing analysis invocation; no decode cache |
| android_evidence.load | every row and full source/classification first, optional A10 main-coordinate reduction last | complete input/completion/export, unique main owner and source/sidecar | original physical inventory and all bindings; complete codec; final raw/completion hash | full transient document, then original selected row dictionaries | one load, evidence list until projection returns |
| android_formal_contract / android_formal_evidence | exact raw/fixed edge, complete formal delta proof, every ordered missed-contributor attempt | unchanged current_inputs stripping only formal_format/current_raw; raw_storage remains | full physical edge/duties; codec at formal evidence decode (or resolve for expanded formal); all delta versions retain own contracts | restored raw plus delta/1,/2,/3 | report/publication/recovery invocation |
| selection metadata / discovery | all ordered candidates, inputs, physical roles, exact Run sets | non-Run policies must match, first-hit/provenance order retained | discovery stays undecoded; complete comparison validation also proves new raw logically | physical raw descriptors compare; full proof only for candidate/keeper checks | existing cold owner or stateless offline call |
| reports / resolver | complete formal/public facts, full source; MR raw complete hits separate from formal inheritance | actual physical export and exact source evidence, all four states/reasons | existing Future/two slots, physical graph proofs, full cold decode; hot frozen snapshots add no scan | existing API and extension schema | unchanged cache/retry/eviction/detail freeze |
| publication / replay / recovery | raw before dependent formal; all historical deps including failed attempts | exact new identities, no latest alias or metadata edits | existing inventory/fsync/rename/ancestry and full raw replay proof; failure retains prior success | immutable new files only | existing worker/runtime lease |
| offline independent cleanup | full candidates/keepers/current/history/failed/recovery/fixed closure | original inputs, all physical trees/roles and own independent proof | new raw logical validation in selection.validate; original post-isolation keeper/fixed drift proof | stateless; no online proof authority | explicit offline plan/apply only |

Complete selection validation passes raw bytes through the codec even when
`raw_storage` is absent: a physically valid compact wrapper without its policy
cannot prove either a candidate or keeper. Legacy expanded data keeps its original
semantic contract; this boundary additionally parses it to reject versioned raw
bytes lacking policy. Only complete comparison/dependency validation pays this
cost; metadata discovery and warm frozen views do not decode raw.

Legacy full/raw independent, local/external fixed data, plain/gzip graph,
expanded formal and delta/1,/2,/3 retain their individual duties. Restoring full
ordered contributors before delta decoding preserves delta/2,/3 missed-contributor
position identity, including repeated names. A09 first graph proof still binds
actual descriptor/gzip bytes; A10 still validates full raw before bounding main
residency. No candidate pruning, cache, GC, slot/lock/retry or Java/helper changes.

## Durability, switch and compatible rollback

The producer writes only its private staging, fsyncs, then uses the existing
immutable completion/publish path. Original class/source/exec, old results and
all current/history/fixed/recovery dependencies remain retained. `raw_storage`
also conservatively enters fixed input identity through the existing non-Run
input rule, and the real changed/new inventoried policy source SHAs enter engine
identity. A first new producer can create new fixed/raw/formal objects alongside
all old objects; include that full cost separately from subsequent-Run savings.
No current source/helper installation manifest is edited to avoid this cost.

A future switch requires separate concrete authorization: recheck process checkout,
helper/source/install/JDK, later accepted Runs and successes; retain complete old
closures and recovery materials; validate new and mixed-format replay/complete
source/MR/A07 in isolation; deploy reader and writer together and budget first
epoch plus temporary storage. No SDK/helper rebuild or database migration is needed.
No service switch, restart, upload, device, retention or cleanup action is implied.

A compatible producer rollback removes only the new raw_storage assignment and
uses the original expanded raw writer, while retaining this raw codec, all current
readers/policy inventory and dependency protection. Its actual changed source
identity publishes a fresh object. The exact preceding reader alone cannot read
new compact success pointers; do not switch it onto them. Validate rollback in
isolation, preserve newer inputs, never rewrite published bytes/format/completion/
source inventory or restore an old DB over later Runs. There is no old-result
migration, in-place expansion, object pool or automatic retirement.
