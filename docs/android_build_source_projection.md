# Android full Build source projection

New formal inputs declare `source_projection: android-build-source-projection/1`
alongside the formal evidence delta. The declaration and projection producer
sources enter immutable result identity. Deriving the exact independent input
removes the formal-only projection field along with the formal format and
current-raw reference. The existing engine source hashes may change the
independent and fixed identities at the first publication after rollout.

## Completion contract

| Role | Source |
| --- | --- |
| File order, root/path identity, module and source digest | Exact current raw's completion-bound fixed source index |
| Complete text and coordinate order | Digest-addressed fixed UTF-8 source bytes, with v1 `splitlines()` semantics |
| Covered/uncovered, instruction counters, contributors and history | Exact canonical current raw plus its frozen formal evidence overlay |
| Not measurable and reason | Ordered `[line, reason]` entries in `build-source-projection.json` |
| Unknown and reason | Remaining source coordinates with `no_measurable_mapping` |
| File counters and opaque IDs | Existing `summary.build_source_files` |

The producer freezes source syntax and compiler exclusions in source order.
A measured row takes precedence over an exclusion. Each projection file entry
binds the stable file ID, physical line count and sparse list of exclusions.
The manifest binds the formal input hash and belongs to the formal completion.
The projection reader accepts the complete Build-wide manifest without the
ordinary report JSON size ceiling.
The new policy requires this role and forbids materialized detail files. Older
completions serve their original `build-source-files/<file-id>.json` bytes.

## Readers and proof

The public report and full-source file contracts are unchanged. Each read
captures one latest-success identity. The store verifies the complete formal
tree and the existing exact raw/fixed dependencies, including the whole raw
logical document and the complete formal overlay. A source request retains
instruction rows for its selected root/path during that proof. It verifies the
selected fixed snapshot bytes actually read, checks the frozen line count and
all file counters, then emits just that file. Source syntax and compiler
classification decisions for full-source detail are made at publication.
No derived details are written or cached.

MR discovery keeps its existing deferred external validation. The cold owner
keeps its whole-evidence checks, and issued details stay bound to their snapshot.
The browser still selects full-source detail through the existing formal file
route and uses generation and request guards. The extension reads MR lines
under its existing schema and denominator.

Publication, replay, post-rename recovery and offline Android independent
cleanup verify the whole source projection against fixed snapshot line
counts and formal rows. They retain the exact raw, fixed and historical
completion closure. The orchestrator keeps its existing reference,
publication-time and durability checks before reporting success.

## Compatible writer rollback

Set the analyzer's `SOURCE_PROJECTION` writer selection to `None` in a compatible
revision that keeps both readers and all validation. New formal results then
publish materialized detail with a fresh immutable input identity. Already
published projected results continue using their original policy, fixed source
and evidence. Include first-publication fixed/raw/formal coexistence in the
rollback budget whenever producer source hashes change.
