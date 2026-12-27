# Structured extraction roadmap

The goal is to let a caller answer two questions: **where did a value come
from, and what context could be missing?** For example, a schedule may
contain `03` twice, once under Monday and once under Tuesday. Returning
the same string twice is correct. Losing its column or combining the two
entries changes the schedule.

Blood owns document structure, visibility, source locations and warnings.
Applications own the meaning of fields, acceptable evidence, retries and
publication. Keep site selectors, identifiers, unit conversion and decisions
about which service to call outside the engine.

## Try the review build

These changes are under review in this fork. The branches build on each
other. Use the pinned revision to reproduce the example, even if a branch
has moved. Start in a fresh clone of `rocktrees/blood-browser`.

```sh
git switch --detach b7d82694fba48854716ec915248867c3d5e31a0a
./install.sh build --prefix "$PWD/out"
out/bin/blood-browser render --no-js --clean-document --outputs grids \
  --html '<h2>Schedule</h2><table><tr><th>Mon<th>Tue<tr><td>03<td>03</table>'
python3 -B tests/smoke/grids.py out/bin/blood-browser
```

The example uses inline HTML. Expect one grid with four physical cells;
the two data cells have separate node numbers and column positions. Node
numbers are local to a snapshot. A grid with missing context needs review
even when every cell is present.

| Review | Contract |
| --- | --- |
| [#1](https://github.com/rocktrees/blood-browser/pull/1), [#2](https://github.com/rocktrees/blood-browser/pull/2) | Select one article or retain multiple sections in clean Markdown. |
| [#3](https://github.com/rocktrees/blood-browser/pull/3) | Render text and Markdown from one snapshot with a shared fallback decision. |
| [#4](https://github.com/rocktrees/blood-browser/pull/4) | Build and smoke-test Linux ARM64 binaries with revision and checksums. |
| [#5](https://github.com/rocktrees/blood-browser/pull/5) | Read strict, independently labeled tables; isolate a damaged sibling. |
| [#6](https://github.com/rocktrees/blood-browser/pull/6) | Preserve physical cells, spans, header references and row groups. |

## Next contributions

Each row is independently testable. Propose the input, expected JSON and
failure cases before extending a public format. The order reflects observed
failures: in a 55-page documentation replay, 44 tables were withheld for
complex fields, 21 for adjacent text runs and nine for ragged geometry.
Those counts describe that sample only.

| Priority | Work | Acceptance example |
| --- | --- | --- |
| 1 | Locate paired omissions | Distinguish two hidden panels in different sections. Never echo hidden strings. Preserve the original fallback even if the report is truncated. |
| 2 | Preserve inline runs in table cells | Keep `A<b>02</b>` distinct from `A <b>02</b>`; preserve breaks and link boundaries. Withhold ambiguous scalar values. |
| 3 | Definition lists | Keep repeated terms, multiple descriptions, empty values and nested lists in order. Report orphan descriptions. |
| 4 | Lists and repeated records | Retain each item's own heading, links and nested children. Never transfer a missing price or label from a sibling. |
| 5 | ARIA tables | Validate explicit indices, spans and ownership. Withhold incomplete virtual rows, conflicting roles and duplicate positions. |
| 6 | Document input adapters | Specify MIME detection, byte limits, page provenance and abstention before adding optional PDF or OCR readers. |
| 7 | Batching and caching | Measure whole-request latency and peak memory. Isolate origins and request policies; test eviction, cancellation and invalidation. |

Selective retries depend on scope tests. A caller needs to show that a
missing qualifier in one section cannot change the meaning of a value
elsewhere. Until then, any whole-document fallback stays in force.

## Review and release

1. Follow [CONTRIBUTING](../CONTRIBUTING.md) and open one focused PR against
   the branch that owns the contract. Name its prerequisite PR and revision.
   Use original, minimal fixtures. Keep recorded pages and credentials out
   of the repository. Follow [SECURITY](../SECURITY.md) for vulnerabilities.
2. Keep new outputs opt-in. Specify ordering, limits, unknowns and warnings.
   Include a valid case, a damaged sibling, an ambiguous selector, a hidden
   value and a limit case. Check both CLI and HTTP behavior where applicable.
3. Run `blood check`, `blood test extract`, the relevant `blood test app -k`
   selection, format smoke tests and `node tests/smoke/smoke.mjs out/bin/blood-browser --js`.
   Report failures and pending checks. Compare existing outputs on identical
   input, including empty results and the order of warnings.
4. For a speed claim, publish corpus selection, baseline revision, host,
   repetitions, timing boundaries, median and tail latency, errors and
   retained values. Separate conversion from acquisition and retry time.
5. Before release, resolve required checks and review the diff against the
   intended base. Record the tested commit, supported architectures,
   checksums, incompatible changes and rollback revision. Deployments are
   separate consumer decisions. An experimental build carries no stability
   guarantee.
