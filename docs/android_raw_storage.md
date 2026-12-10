# Canonical raw identities and contributor occurrences

New independent inputs add `raw_storage: android-raw-occurrences/1`. Existing
`android-raw-classes/1`,
`android-raw-sources/1` and
`android-raw-contributors/1` remain separate readable/writable contracts, orthogonal to
`independent_format: android-independent-raw/1`, fixed and intermediate policies.
Absent raw policy retains expanded legacy JSON and its original duties. An unknown
policy, a compact document without its policy, or expanded bytes under the compact
policy rejects. This contract changes only the physical representation of one
complete immutable raw export; no old result is migrated.

## Contributor format and exact facts (`android-raw-contributors/1`)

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

## Source format and exact facts (`android-raw-sources/1`)

This policy is explicit in `inputs.raw_storage` and requires raw/1 independent
inputs. It retains the preceding wrapper, contributor table, occurrence facts,
logical proof, raw metadata and schema version; the wrapper additionally requires
exactly `sources`. Its physical `format` must equal the input policy. No sources
role is accepted by the contributor-only format, and neither format can borrow
the other's policy or an absent policy, even after physical completion rebinding.

`sources` is an ordered result-local array of exactly `{source_root_id,path}`
objects. Both original strings are retained byte-for-byte in JSON; root is nonempty
and path obeys the original relative raw-coordinate rules. Only exact pair
equality shares an entry. Same path in another root and another path in the same
root remain distinct. Table order is first occurrence in the original line array,
without sorting or coalescing that array. Empty raw requires an empty source table.
Every table entry is validated, unique and used; first uses must be in table order.

Each compact row replaces only `source_root_id` and `path` with `source_index`,
a zero-based strict integer (never bool, float, negative or outside the table).
Inline/reference mixtures and missing references reject. Absent input policy
requires a legacy object with a line array and every row's original scalar
coordinates: string source_root_id/path and integer line (not bool/float).
The check is independent of format, table and reference markers: removing all
markers cannot make an unreadable row prove either a candidate or keeper.
A valid legacy row may retain any source_index extension alongside its complete
original coordinates; other metadata, row facts and extensions remain verbatim.
This is not a new legacy state/counter/contributor or path-normalization policy. All other row members
retain their original values and JSON types, including `line`, state, counters,
reason, `source`, extensions and ordered contributors. A pre-existing row member
named `source_index` explicitly rejects encoding before the output is created;
it is never overwritten. Such extensions remain supported by the older format.
The `raw` metadata object may retain unrelated members named `sources` or
`source_index`; they do not acquire wrapper or row-reference roles.

Decoding restores original full row dictionaries and their order before checking
global root/path/line uniqueness and the unchanged complete logical proof.
Contributor identities, missed-contributor positions and occurrence facts are
unchanged. Module/root/source SHA, class/probe, variant/application/process,
original-line/method/SMAP, classifications, exclusions and external/failure facts
retain their existing normalization, fixed-source and consuming proof owners.
The source table supplies no independent ownership or source-binding authority.

The same 2 GiB physical / 4 GiB logical budgets apply to both compact formats;
the new source table, every reference and all metadata/proof bytes count toward
the whole physical export. Legacy expanded capacity stays unchanged. Actual parser
bytes, complete physical inventory, terminal drift checks, source/classification,
A09 first graph byte binding and A10 full-validation-before-residency remain
mandatory. The codec introduces no state beyond one invocation or decode cache.

All consumers in the responsibility table below receive the same restored row
shape. Only the local codec and the producer's explicit policy assignment change.
Class factoring restores the original ordered five-field identity table before
any consumer sees it; each method and occurrence fact remains in its original slot.
Discovery still does not decode. Full `selection.validate` runs the same codec for
candidate and keeper under every declared or absent policy, independently of any
online proof; offline plan/apply retains full closure and post-isolation reproof.
Formal expanded and delta/1,/2,/3 use their own original contracts, including
positional missed-contributor binding. No old object is rewritten or migrated.

## Class format and exact facts (`android-raw-classes/1`)

This separate input policy requires raw/1 independent inputs. It retains the source
format's exact source table, row source references, ordered contributor occurrence
references, raw metadata and complete logical proof. Its wrapper has exactly
`classes`, `format`, `identities`, `lines`, `logical`, `raw`, `schema_version`,
`sources`; physical `format` must equal input `raw_storage`. Expanded legacy,
contributor-only and source-only formats retain their own unchanged interpretation
and bytes. New/old policy/role mixtures reject, including missing policy after full
physical completion rebinding. Discovery still does not decode.

`classes` is a result-local ordered array of exactly `class_name`, `class_id`,
`class_sha256`, `smap_sha256`. All are original nonempty strings; both SHA fields
retain lowercase 64-hex validation and class IDs are never converted to numbers.
Only equality of all four typed values shares an entry. A same-name class with a
different ID, class SHA or SMAP SHA cannot share; different names cannot share
even with equal other fields. Method is deliberately excluded from this table.

Each existing contributor identity entry now has exactly `class_index` and its
own original nonempty string `method`. No method table, method normalization or
additional occurrence index is introduced. Contributor identities keep their
original sequence and are still unique by the full restored five fields. The
class array follows first use in that identity sequence; neither identities,
lines nor contributor occurrences are reordered. Every class is fully validated,
unique and used, and first uses must be in class-table order. Empty identities
require an empty class table. Class indices reject bool, float, null, strings,
negative and out-of-range values. Missing/inline/extra identity roles, duplicate
or unused classes and semantically equivalent reordered tables reject.

The decoder restores the complete identity table before original identity-use,
first-occurrence and occurrence checks. It then restores every full contributor
with its own method, original_line, covered and missed, preserving array positions,
including missed-contributor slots used by formal delta/1,/2,/3. Source roles,
restored global coordinate uniqueness and complete logical proof still run over
the entire Build, including external and unqueried rows. A class reference is no
substitute for fixed source/root/module, class/probe, SMAP or history ownership.

The existing exact contributor-field contract explicitly rejects a `class_index`
(or other unsupported) contributor extension before creating output; it cannot
be overwritten. Unrelated metadata or line extensions named `classes` or
`class_index` retain their original JSON values and types because they do not
occupy the identity reference role. The existing source_index row-conflict check
also applies. No supported original field is silently discarded.

Both 2 GiB physical and 4 GiB expanded-proof capacities remain. The entire class
table, every reference, method, source role, metadata, version and proof byte count
toward the physical export. Ordinary metadata bounds do not apply to this
whole-Build raw. Actual parser-byte binding, final raw/completion rechecks, A09
first graph-byte proof, A10 full validation before residency reduction, Future/two
slots and stateless offline candidate/keeper proof are unchanged. New class data
and restoration dictionaries belong to one codec invocation; no cache or pool
survives it. Failure cannot seed a reusable proof.

The producer selects this policy using its actual changed analyzer/codec source
inventory. It publishes a real new fixed/raw/formal epoch, including real input,
completion and entire export SHA/size. First-epoch coexistence must include every
native role and diagnostic; same-fact codec savings are a separate comparison.
There is no migration, production reclamation or retagging of old identities.

## Fixed-position occurrences (`android-raw-occurrences/1`)

This separate `inputs.raw_storage` policy requires raw/1 independent inputs and
the same exact wrapper members as classes/1. Physical `format` must match that
policy. It changes only each `lines[].contributors[]` occurrence to exactly:

```text
[identity_index, original_line, covered, missed]
```

Position 0 references the original contributor identity table. It is neither a
method index nor a new identity. Each identity still has exactly its own
`class_index` and original `method`; class/source tables retain their exact typed
bindings, uniqueness, full use and deterministic first-use ordering. No method
table or other pool is introduced. Lines, contributors, all retained fields and
all arrays keep their original order. Repeated identities never merge occurrence
facts. Zero-covered, external, failed and unqueried facts retain their slots.

Each occurrence must be a JSON array of length four. Objects, missing/extra
elements, nested values and old/new occurrence-role mixtures reject. Every slot
must be a strict integer: bool, float, null, strings and negative values reject.
The index must be in bounds; original_line must be positive; covered and missed
are nonnegative and their sum must be positive. The existing integer rules gain
no numeric upper bound or conversion. Supported unrelated metadata/line extensions
retain their original scope, fields, types and values, including names such as
`identity_index` or `occurrences`. Contributor extensions remain unsupported under
the original strict full-field contract and reject before output creation. The
existing source_index row conflict and wrapper-format conflict rules still apply.

The codec first validates the complete class/source/contributor tables and every
reference, restores every full contributor dictionary and then proves the entire
original logical document and global coordinates. Existing consumers never see
the arrays. Legal integer swaps, covered/missed swaps and distinguishable
occurrence swaps that retain summary totals still change the complete logical
proof. Delta/1,/2,/3 and expanded formal consume original missed-contributor prefix
positions after full restoration, including repeated names and failed prefixes.

Expanded legacy and contributors/1, sources/1 and classes/1 retain their original
read/write meanings and deterministic bytes. Unknown/missing policies, mismatched
versions, incorrect tables and role mixtures reject even after complete physical
SHA/size rebinding. Complete original legacy coordinates remain mandatory when
every format/table/reference marker is removed. Valid complete-coordinate legacy
extensions keep their original behavior. Discovery never decodes raw; stateless
selection validates both candidate and keeper through the codec. Online proofs
never authorize offline A07 deletion; stale-plan and post-isolation candidate,
keeper and fixed-dependency rechecks remain required.

The entire new export includes every array, table, metadata, format and logical
proof byte. Canonical input identity, complete.json physical SHA/size, whole raw
export physical SHA/size and expanded logical proof stay distinct. Actual parser
bytes, UTF-8/duplicate-key/nonfinite/capacity/truncation gates, full inventory,
owner/source/classification closure, final raw/completion drift checks, A09 bound
graph streams and A10 full validation before residency reduction stay mandatory.
The 2 GiB physical and 4 GiB expanded-logical capacities remain independent of
ordinary metadata limits. They do not promise maximum-size inputs fit process RAM.

Production writes one compact row at a time through the existing exclusive staged
file, flush/fsync, completion, rename and ancestry sequence, with no full compact
mirror. Restoration and all mutable values remain invocation-local. No decoded
value, proof, cache, lock, slot or lifecycle state is added. A failed proof cannot
seed success. The producer selects the new policy with actual analyzer/codec source
SHAs, publishing real fresh fixed/raw/formal identities. First-source-epoch full
coexistence and diagnostic/input/completion costs must be measured separately
from same-fact token savings; old immutable results are never rewritten.

Compatible producer rollback selects `android_raw.CLASS_FORMAT` in the analyzer,
while retaining occurrences/1 plus all older readers, P2 checks, actual source
identity and complete dependency protection. Validate that concrete source in
isolation before a separately authorized switch. It creates its own real source
epoch. The preceding classes/1-only binary cannot read new success pointers;
never point it at occurrences/1 outputs, edit published bytes or restore an old
DB over later Runs. This contract grants no deployment or production cleanup.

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
| lines.normalize | fixed root/path/line sort; ordered full class/method/original-line contributors | validated Build class ID/SHA, metadata SMAP, SourceOrigins, root/module and source | original helper counters/origins/duplicates unchanged | full row dictionaries; occurrence arrays belong only to codec | one independent computation |
| analyzer independent | full normalize result, classification, entire Build | real new policy_sources and raw_storage enter input; no forged source epoch | local codec writes full proof before existing fsync/completion/rename; replay loads complete codec before re-fsync | compact raw only, with all original fields and fixed-position occurrences | immutable independent |
| analyzer formal / build_sources | all current raw rows then original history/diff/full-source generation | exact current_raw input/completion/full-export; resolved fixed source/metadata/snapshots | original full resolution plus complete raw decode; same full-source APIs | restored dictionaries; formal delta and materialized details unchanged | one formal computation; frozen output |
| history.inherit / origins / correspondence | all historical raw counters, exclusions and ordered contributors; missed prefix order unchanged | exact historical Build/Git/input/completion, class/probe, source/root/module, original_line/SMAP | entire historical tree/fixed graph/source proofs plus bound full raw codec | restored historical rows | existing analysis invocation; no decode cache |
| android_evidence.load | every row and full source/classification first, optional A10 main-coordinate reduction last | complete input/completion/export, unique main owner and source/sidecar | original physical inventory and all bindings; complete codec; final raw/completion hash | full transient document, then original selected row dictionaries | one load, evidence list until projection returns |
| android_formal_contract / android_formal_evidence | exact raw/fixed edge, complete formal delta proof, every ordered missed-contributor attempt | unchanged current_inputs stripping only formal_format/current_raw; raw_storage remains | full physical edge/duties; codec at formal evidence decode (or resolve for expanded formal); all delta versions retain own contracts | restored raw plus delta/1,/2,/3 | report/publication/recovery invocation |
| selection metadata / discovery | all ordered candidates, inputs, physical roles, exact Run sets | non-Run policies must match, first-hit/provenance order retained | discovery stays undecoded; complete comparison validation proves new raw logically and rebinds classification to resolved source/module | physical raw descriptors compare; full proof only for candidate/keeper checks | existing cold owner or stateless offline call |
| reports / resolver | complete formal/public facts, full source; MR raw complete hits separate from formal inheritance | actual physical export and exact source evidence, all four states/reasons | existing Future/two slots, physical graph proofs, full cold decode; hot frozen snapshots add no scan | existing API and extension schema | unchanged cache/retry/eviction/detail freeze |
| publication / replay / recovery | raw before dependent formal; all historical deps including failed attempts | exact new identities, no latest alias or metadata edits | existing inventory/full raw proof; verified formal and orchestration replay re-fsync files/directories/ancestry before success; failure retains prior success | immutable new files only | existing worker/runtime lease |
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

The exact preceding sources/1 reader cannot read classes/1 success pointers.
A compatible class-table producer rollback assigns `android-raw-sources/1` and
retains all three compact readers, policy/coordinate checks and dependency duties.
A further source-table producer rollback assigns `android-raw-contributors/1`
and retains all codec versions, all current readers/policy inventory and dependency
protection. A further expanded-writer rollback removes raw_storage and restores the
expanded writer while keeping all readers. Its actual changed source
identity publishes a fresh object. The exact contributor-only preceding reader cannot read source-table success
pointers; do not switch it onto them. Validate rollback in
isolation, preserve newer inputs, never rewrite published bytes/format/completion/
source inventory or restore an old DB over later Runs. There is no old-result
migration, in-place expansion, object pool or automatic retirement.
